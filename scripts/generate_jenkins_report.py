"""Generate a JSON test report from JUnit XML and optionally send it to a receiver."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET


def parse_junit_xml(xml_path: Path) -> list[dict]:
    if not xml_path.exists():
        raise FileNotFoundError(f"JUnit XML report not found: {xml_path.resolve()}")

    root = ET.parse(xml_path).getroot()
    tests = []
    for case in root.findall(".//testcase"):
        failure = case.find("failure")
        error = case.find("error")
        skipped = case.find("skipped")

        if failure is not None or error is not None:
            result = "failed"
            issue = failure if failure is not None else error
            failure_message = issue.get("message") or (issue.text or "").strip()
        elif skipped is not None:
            result = "skipped"
            failure_message = ""
        else:
            result = "passed"
            failure_message = ""

        tests.append({
            "name": case.get("name", "unknown"),
            "classname": case.get("classname", ""),
            "time_seconds": float(case.get("time", 0.0) or 0.0),
            "result": result,
            "failure_message": failure_message,
        })
    return tests


def build_report(tests: list[dict]) -> dict:
    total = len(tests)
    passed = sum(1 for t in tests if t["result"] == "passed")
    failed = sum(1 for t in tests if t["result"] == "failed")
    skipped = sum(1 for t in tests if t["result"] == "skipped")

    return {
        "student_registration": os.environ.get("STUDENT_REG", "sp23-bcs-018"),
        "job_name": os.environ.get("JOB_NAME", "sp23-bcs-018-assignment-pipeline"),
        "build_number": os.environ.get("BUILD_NUMBER", "0"),
        "agent_name": os.environ.get("NODE_NAME", "sp23-bcs-018-linux"),
        "repository_url": os.environ.get("GIT_URL", "https://github.com/hajra-riaz10/Cloud-Based-Assignment-Submission-Portal.git"),
        "branch": os.environ.get("GIT_BRANCH", "main"),
        "commit_sha": os.environ.get("GIT_COMMIT", "unknown"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_tests": total,
        "passed_tests": passed,
        "failed_tests": failed,
        "skipped_tests": skipped,
        "overall_status": "failed" if failed > 0 or total == 0 else "passed",
        "tests": tests,
    }


def send_report(report_path: Path, receiver_url: str) -> None:
    payload = report_path.read_bytes()
    req = urllib.request.Request(
        receiver_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8")
            print(f"Report delivered to {receiver_url} (HTTP {resp.status}): {body}")
    except urllib.error.URLError as exc:
        print(f"Failed to send report to {receiver_url}: {exc}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and send Jenkins JSON test report.")
    parser.add_argument("--xml", default="", help="Input JUnit XML file to convert to JSON")
    parser.add_argument("--json", default="testreport.json", help="JSON report file path")
    parser.add_argument("--send-to", default="", help="Optional receiver URL to POST the JSON report")
    args = parser.parse_args()

    json_path = Path(args.json)
    if args.xml:
        tests = parse_junit_xml(Path(args.xml))
        report = build_report(tests)
        json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"Generated {json_path}: total={report['total_tests']}, "
            f"passed={report['passed_tests']}, failed={report['failed_tests']}, "
            f"status={report['overall_status']}"
        )

    if args.send_to:
        if not json_path.exists():
            raise FileNotFoundError(f"JSON report not found: {json_path.resolve()}")
        send_report(json_path, args.send_to)


if __name__ == "__main__":
    main()

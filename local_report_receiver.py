"""Local Flask report receiver for Jenkins CI pipeline reports.

Runs on the host machine outside Docker, listening on 0.0.0.0:5001, and
accepts JSON test reports posted by the Jenkins Agent to:
    http://host.docker.internal:5001/report
"""

from datetime import datetime, timezone
import json
from pathlib import Path

from flask import Flask, jsonify, request

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "testreport.json"


@app.route("/report", methods=["POST"])
def receive_report():
    report = request.get_json(silent=True)
    if not isinstance(report, dict):
        return jsonify({"error": "Request body must be a valid JSON object"}), 400

    report["received_at"] = datetime.now(timezone.utc).isoformat()

    OUTPUT_FILE.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("Received Jenkins Build Report")
    print(f"  Job Name       : {report.get('job_name', 'unknown')}")
    print(f"  Build Number   : {report.get('build_number', 'unknown')}")
    print(f"  Agent Node     : {report.get('agent_name', 'unknown')}")
    print(f"  Commit SHA     : {report.get('commit_sha', 'unknown')}")
    print(f"  Total Tests    : {report.get('total_tests', 0)}")
    print(f"  Passed Tests   : {report.get('passed_tests', 0)}")
    print(f"  Failed Tests   : {report.get('failed_tests', 0)}")
    print(f"  Overall Status : {report.get('overall_status', 'unknown').upper()}")
    print(f"  Saved To       : {OUTPUT_FILE}")
    print("=" * 60 + "\n", flush=True)

    return jsonify({
        "status": "received",
        "message": "Report saved successfully",
        "overall_status": report.get("overall_status"),
        "passed_tests": report.get("passed_tests"),
        "failed_tests": report.get("failed_tests"),
    }), 200


@app.route("/report", methods=["GET"])
@app.route("/", methods=["GET"])
def view_latest_report():
    if not OUTPUT_FILE.exists():
        return jsonify({"message": "No report received yet."}), 200
    data = json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
    return jsonify(data), 200


if __name__ == "__main__":
    print("Starting Flask Local Report Receiver on http://0.0.0.0:5001/report")
    print("Waiting for Jenkins Agent reports...")
    app.run(host="0.0.0.0", port=5001)

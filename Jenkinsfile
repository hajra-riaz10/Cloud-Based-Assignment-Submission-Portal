pipeline {
    agent {
        label 'sp23-bcs-018-linux'
    }

    triggers {
        pollSCM('* * * * *')
    }

    environment {
        STUDENT_REG = 'sp23-bcs-018'
        REPORT_RECEIVER_URL = 'http://host.docker.internal:5001/report'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Environment Check') {
            steps {
                echo "Job Name     : ${env.JOB_NAME}"
                echo "Build Number : ${env.BUILD_NUMBER}"
                echo "Agent Name   : ${env.NODE_NAME}"
                sh '''
                    echo "Workspace    : $(pwd)"
                    python3 --version
                    git --version
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    if [ ! -d ".venv" ]; then
                        python3 -m venv .venv
                    fi
                    .venv/bin/pip install --upgrade pip
                    .venv/bin/pip install -r requirements-dev.txt
                '''
            }
        }

        stage('Test') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        rm -f testreport.xml testreport.json
                        .venv/bin/pytest -v --junitxml=testreport.xml
                    '''
                }
            }
        }

        stage('Generate Report') {
            steps {
                sh '''
                    .venv/bin/python scripts/generate_jenkins_report.py --xml testreport.xml --json testreport.json
                    cat testreport.json | head -n 25
                '''
            }
        }

        stage('Archive Artifacts') {
            steps {
                archiveArtifacts artifacts: 'testreport.json, testreport.xml', allowEmptyArchive: false, fingerprint: true
            }
        }

        stage('Send Report') {
            steps {
                sh '''
                    .venv/bin/python scripts/generate_jenkins_report.py --json testreport.json --send-to "$REPORT_RECEIVER_URL"
                '''
            }
        }
    }
}

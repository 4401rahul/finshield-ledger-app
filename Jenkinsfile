pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    environment {
        IMAGE_NAME = "finshield-ledger"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Unit Tests') {
            steps {
                sh '''
                    docker run --rm \
                      -v "$(pwd)":/workspace \
                      -w /workspace \
                      python:3.12-slim \
                      sh -c "pip install --no-cache-dir -r requirements.txt && python -m pytest -v"
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} -t ${IMAGE_NAME}:latest .
                    docker image ls ${IMAGE_NAME}
                '''
            }
        }

        stage('Trivy SCA & Config Scan') {
            steps {
                sh '''
                    trivy fs --scanners vuln,misconfig --severity HIGH,CRITICAL .
                '''
            }
        }

        stage('Trivy Image Security Gate') {
            steps {
                sh '''
                    trivy image --exit-code 1 --severity CRITICAL ${IMAGE_NAME}:${BUILD_NUMBER}
                '''
            }
        }
    }

    post {
        success {
            echo "DevSecOps pipeline succeeded for FinShield Ledger build #${BUILD_NUMBER}!"
        }
        failure {
            echo "DevSecOps pipeline failed for FinShield Ledger build #${BUILD_NUMBER}. Check test or security gate logs."
        }
    }
}

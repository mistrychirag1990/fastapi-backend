pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                git branch: 'main',
                    credentialsId: 'github-ssh',
                    url: 'git@github.com:mistrychirag1990/fastapi-backend.git'
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                python3 -m venv venv || true
                . venv/bin/activate
                pip install -r requirements.txt
                '''
            }
        }

        stage('Run Migration') {
            steps {
                sh '''
                . venv/bin/activate
                alembic upgrade head
                '''
            }
        }

        stage('Restart App') {
            steps {
                sh 'echo "PM2 restart will be added later"'
            }
        }
    }
}

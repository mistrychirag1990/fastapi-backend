pipeline {
    agent any

    environment {
        APP_DIR = "/home/inventam/Desktop/Shree-Bhagwati/shree-bhagwati-be-camera-feature"
    }

    stages {

        stage('Pull Latest Code') {
            steps {
                sh '''
                cd $APP_DIR
                git pull origin main
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                cd $APP_DIR

                source venv/bin/activate

                pip install -r requirements.txt
                '''
            }
        }

        stage('Run Alembic Migration') {
            steps {
                sh '''
                cd $APP_DIR

                source venv/bin/activate

                alembic upgrade head
                '''
            }
        }

        stage('Restart Application') {
            steps {
                sh '''
                sudo -u inventam /home/inventam/.nvm/versions/node/v22.12.0/bin/pm2 restart all
                '''
            }
        }
    }

    post {
        success {
            echo 'Deployment Successful'
        }

        failure {
            echo 'Deployment Failed'
        }
    }
}

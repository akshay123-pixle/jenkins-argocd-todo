pipeline {
    agent any

    // Jenkins checks GitHub about every 2 minutes for new commits
    triggers { pollSCM('H/2 * * * *') }

    environment {
        IMAGE_NAME = 'todo-app'
        IMAGE_TAG  = "v${BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    // Jenkins commits back to this repo. Skip those commits, or it would loop forever.
                    def message = sh(script: 'git log -1 --pretty=%B', returnStdout: true)
                    env.SKIP = message.contains('[skip ci]').toString()
                }
            }
        }

        stage('Build image') {
            when { expression { env.SKIP != 'true' } }
            steps {
                sh 'docker build -t $IMAGE_NAME:$IMAGE_TAG .'
            }
        }

        stage('Push to Docker Hub') {
            when { expression { env.SKIP != 'true' } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub',
                        usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_TOKEN')]) {
                    sh '''
                        echo "$DOCKER_TOKEN" | docker login -u "$DOCKER_USER" --password-stdin
                        docker tag $IMAGE_NAME:$IMAGE_TAG $DOCKER_USER/$IMAGE_NAME:$IMAGE_TAG
                        docker push $DOCKER_USER/$IMAGE_NAME:$IMAGE_TAG
                    '''
                }
            }
        }

        stage('Update deployment.yaml') {
            when { expression { env.SKIP != 'true' } }
            steps {
                withCredentials([
                    usernamePassword(credentialsId: 'dockerhub',
                        usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_TOKEN'),
                    usernamePassword(credentialsId: 'github',
                        usernameVariable: 'GIT_USER', passwordVariable: 'GIT_TOKEN')
                ]) {
                    sh '''
                        sed -i "s|image: .*|image: $DOCKER_USER/$IMAGE_NAME:$IMAGE_TAG|" deploy/deployment.yaml
                        git add deploy/deployment.yaml
                        git -c user.name=jenkins -c user.email=jenkins@example.com commit -m "Deploy $IMAGE_TAG [skip ci]"
                        git -c credential.helper='!f() { echo "username=$GIT_USER"; echo "password=$GIT_TOKEN"; }; f' push origin HEAD:main
                    '''
                }
            }
        }
    }

    post {
        always {
            // The EC2 disk is small, so remove the login and the built images
            sh '''
                docker logout || true
                docker images --format "{{.Repository}}:{{.Tag}}" | grep "$IMAGE_NAME:$IMAGE_TAG$" | xargs -r docker rmi || true
            '''
        }
    }
}

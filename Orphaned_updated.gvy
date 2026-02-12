pipeline {
    agent { label 'built-in' }
  
    environment {
        // IAM Roles for both accounts
        SCANNING_ACCOUNT_ROLE = 'arn:aws:iam::123456789012:role/ci-scanning-role'
        EMAIL_ACCOUNT_ROLE = 'arn:aws:iam::123456789012:role/ci-email-role'
    }
  
    stages {
        stage('Assume IAM Roles') {
            steps {
                script {
                    echo "Assuming IAM Roles for both AWS accounts..."
                    
                    // Create Python script to assume role for account 1 (for scanning)
                    def sessionName1 = "CI-Scan-${env.BUILD_NUMBER}-${System.currentTimeMillis() % 10000}"
                    def assumeRoleScript1 = """
import boto3
import json
import sys

try:
    sts = boto3.client('sts')
    response = sts.assume_role(
        RoleArn='${env.SCANNING_ACCOUNT_ROLE}',
        RoleSessionName='${sessionName1}',
        DurationSeconds=3600
    )
    credentials = response['Credentials']
    result = {
        'AccessKeyId': credentials['AccessKeyId'],
        'SecretAccessKey': credentials['SecretAccessKey'],
        'SessionToken': credentials['SessionToken']
    }
    print(json.dumps(result))
except Exception as e:
    print(f"ERROR: Failed to assume role: {str(e)}")
    sys.exit(1)
"""
                    writeFile file: 'assume_role_helper1.py', text: assumeRoleScript1
                    
                    // Create Python script to assume role for account 2 (for sending email via SES)
                    def sessionName2 = "CI-Email-${env.BUILD_NUMBER}-${System.currentTimeMillis() % 10000}"
                    def assumeRoleScript2 = """
import boto3
import json
import sys

try:
    sts = boto3.client('sts')
    response = sts.assume_role(
        RoleArn='${env.EMAIL_ACCOUNT_ROLE}',
        RoleSessionName='${sessionName2}',
        DurationSeconds=3600
    )
    credentials = response['Credentials']
    result = {
        'AccessKeyId': credentials['AccessKeyId'],
        'SecretAccessKey': credentials['SecretAccessKey'],
        'SessionToken': credentials['SessionToken']
    }
    print(json.dumps(result))
except Exception as e:
    print(f"ERROR: Failed to assume role: {str(e)}")
    sys.exit(1)
"""
                    writeFile file: 'assume_role_helper2.py', text: assumeRoleScript2
                    
                    try {
                        // Execute assume role script 1
                        def stdout1 = bat(script: 'python assume_role_helper1.py', returnStdout: true).trim()
                        def jsonText1 = extractJsonFromOutput(stdout1)
                        if (!jsonText1) { 
                            error "No JSON found in assume role output for account 1. Full output: ${stdout1}"
                        }
                        
                        def credentials1
                        try {
                            credentials1 = readJSON text: jsonText1
                            echo "Successfully assumed IAM role for scanning account"
                        } catch (Exception e) { 
                            error "Failed to parse JSON response for account 1: ${e.message}" 
                        }
                        
                        // Validate required fields for account 1
                        def requiredFields = ['AccessKeyId', 'SecretAccessKey', 'SessionToken']
                        def missingFields1 = requiredFields.findAll { !credentials1.containsKey(it) }
                        if (missingFields1) {
                            error "Missing required credential fields for account 1: ${missingFields1.join(', ')}" 
                        }
                        
                        // Execute assume role script 2
                        def stdout2 = bat(script: 'python assume_role_helper2.py', returnStdout: true).trim()
                        def jsonText2 = extractJsonFromOutput(stdout2)
                        if (!jsonText2) { 
                            error "No JSON found in assume role output for account 2. Full output: ${stdout2}"
                        }
                        
                        def credentials2
                        try {
                            credentials2 = readJSON text: jsonText2
                            echo "Successfully assumed IAM role for SES account"
                        } catch (Exception e) { 
                            error "Failed to parse JSON response for account 2: ${e.message}" 
                        }
                        
                        // Validate required fields for account 2
                        def missingFields2 = requiredFields.findAll { !credentials2.containsKey(it) }
                        if (missingFields2) {
                            error "Missing required credential fields for account 2: ${missingFields2.join(', ')}" 
                        }
                        
                        // Store credentials in environment variables
                        env.AWS_ACCESS_KEY = credentials1.AccessKeyId
                        env.AWS_SECRET_KEY = credentials1.SecretAccessKey
                        env.AWS_SESSION_TOKEN = credentials1.SessionToken
                        
                        env.AWS_ACCESS_KEY2 = credentials2.AccessKeyId
                        env.AWS_SECRET_KEY2 = credentials2.SecretAccessKey
                        env.AWS_SESSION_TOKEN2 = credentials2.SessionToken
                        
                    } catch (err) {
                        echo "Failed to assume roles: ${err.getMessage()}"
                        currentBuild.result = 'FAILURE'
                        throw err
                    } finally {
                        // Cleanup helper scripts
                        bat 'if exist assume_role_helper1.py del assume_role_helper1.py'
                        bat 'if exist assume_role_helper2.py del assume_role_helper2.py'
                    }
                }
            }
        }

        stage('Running the Python Script') {
            steps {
                script {
                    echo "Executing Python Script to find orphaned snapshots..."
                    
                    try {
                        def command = "python.exe \"scripts/automation/snapshot-detection/Find_Orphand_Snaps_from_region_updated.py\" \"${env.AWS_ACCESS_KEY}\" \"${env.AWS_SECRET_KEY}\" \"${env.AWS_SESSION_TOKEN}\" \"${env.AWS_ACCESS_KEY2}\" \"${env.AWS_SECRET_KEY2}\" \"${env.AWS_SESSION_TOKEN2}\""
                        echo "Running command: ${command}"
                        def output = bat(script: command, returnStdout: true).trim()
                        echo "Script Output:\n${output}"
                    } catch (err) {
                        echo "Script failed with error: ${err.getMessage()}"
                        currentBuild.result = 'FAILURE'
                        throw err
                    }
                }
            }
        }
    }

    post {
        always {
            script {
                try {
                    if (fileExists(env.WORKSPACE)) {
                        echo "Cleaning up workspace: ${env.WORKSPACE}"
                        deleteDir()
                        cleanWs(
                            cleanWhenNotBuilt: false,
                            deleteDirs: true,
                            disableDeferredWipeout: true,
                            notFailBuild: true,
                            patterns: [
                                [pattern: '.gitignore', type: 'INCLUDE'],
                                [pattern: '.propsfile', type: 'EXCLUDE']
                            ]
                        )
                    } else {
                        echo "Workspace directory does not exist or already cleaned."
                    }
                } catch (Exception e) {
                    echo "Error during workspace cleanup: ${e.message}"
                }
            }
        }
        success {
            echo "Orphaned Snapshots script completed successfully!"
        }
        failure {
            echo "Orphaned Snapshots script failed!"
        }
    }
}

// Function to extract JSON from command output
def extractJsonFromOutput(String output) {
    echo "Extracting JSON from output..."
    def jsonStart = output.indexOf('{')
    def jsonEnd = output.lastIndexOf('}') + 1
    if (jsonStart >= 0 && jsonEnd > jsonStart) {
        def jsonText = output.substring(jsonStart, jsonEnd).trim()
        return jsonText
    }
    echo "No JSON found in output"
    return null
}

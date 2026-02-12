"""
Local Test Runner for AWS Orphaned Snapshots Detector

This script helps you run the snapshot detector locally by automatically
assuming the required IAM roles and executing the main script with temporary
credentials.

Prerequisites:
    - AWS CLI configured with credentials that can assume the required roles
    - boto3 installed (pip install boto3)
    - Proper IAM permissions to assume both scanning and email roles

Usage:
    python local_run.py [--dry-run]

Options:
    --dry-run    Print HTML output instead of sending email
"""

import boto3
import subprocess
import sys
import argparse
from datetime import datetime

# Configuration - Update these with your IAM role ARNs
SCANNING_ROLE_ARN = 'arn:aws:iam::123456789012:role/ci-scanning-role'
EMAIL_ROLE_ARN = 'arn:aws:iam::123456789012:role/ci-email-role'

# Script path
MAIN_SCRIPT = 'Find_Orphand_Snaps_from_region_updated.py'


def assume_role(role_arn, session_name):
    """
    Assume an IAM role and return temporary credentials.
    
    Args:
        role_arn (str): ARN of the IAM role to assume
        session_name (str): Name for the role session
        
    Returns:
        dict: Temporary credentials (AccessKeyId, SecretAccessKey, SessionToken)
    """
    print(f"Assuming role: {role_arn}")
    
    try:
        sts_client = boto3.client('sts')
        response = sts_client.assume_role(
            RoleArn=role_arn,
            RoleSessionName=session_name,
            DurationSeconds=3600  # 1 hour
        )
        
        credentials = response['Credentials']
        print(f"✓ Successfully assumed role: {session_name}")
        
        return {
            'AccessKeyId': credentials['AccessKeyId'],
            'SecretAccessKey': credentials['SecretAccessKey'],
            'SessionToken': credentials['SessionToken']
        }
    except Exception as e:
        print(f"✗ Failed to assume role: {e}")
        sys.exit(1)


def modify_script_for_dry_run(script_path):
    """
    Temporarily modify the script to print instead of sending email.
    
    Args:
        script_path (str): Path to the Python script to modify
    """
    print("Enabling dry-run mode (email will be printed, not sent)...")
    
    with open(script_path, 'r') as f:
        content = f.read()
    
    # Comment out email sending line
    modified = content.replace(
        'send_email_SES(html_body,',
        '# send_email_SES(html_body,  # DRY-RUN MODE\n    print("=== EMAIL CONTENT ===\")\n    print(html_body)\n    print("=== END EMAIL ===\")\n    # send_email_SES(html_body,'
    )
    
    with open(script_path + '.tmp', 'w') as f:
        f.write(modified)
    
    return script_path + '.tmp'


def run_snapshot_detector(scan_creds, email_creds, dry_run=False):
    """
    Execute the snapshot detector script with temporary credentials.
    
    Args:
        scan_creds (dict): Scanning account credentials
        email_creds (dict): Email account credentials
        dry_run (bool): If True, print email instead of sending
    """
    print("\nExecuting orphaned snapshots detector...\n")
    print("=" * 70)
    
    script_to_run = MAIN_SCRIPT
    if dry_run:
        script_to_run = modify_script_for_dry_run(MAIN_SCRIPT)
    
    try:
        result = subprocess.run(
            [
                'python',
                script_to_run,
                scan_creds['AccessKeyId'],
                scan_creds['SecretAccessKey'],
                scan_creds['SessionToken'],
                email_creds['AccessKeyId'],
                email_creds['SecretAccessKey'],
                email_creds['SessionToken']
            ],
            capture_output=True,
            text=True,
            timeout=600  # 10 minute timeout
        )
        
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:", result.stderr, file=sys.stderr)
        
        if result.returncode != 0:
            print(f"\n✗ Script failed with exit code {result.returncode}")
            sys.exit(result.returncode)
        else:
            print("\n" + "=" * 70)
            print("✓ Script completed successfully")
            
    except subprocess.TimeoutExpired:
        print("\n✗ Script execution timed out after 10 minutes")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Script execution failed: {e}")
        sys.exit(1)
    finally:
        # Clean up temporary file if dry-run
        if dry_run:
            import os
            try:
                os.remove(script_to_run)
            except:
                pass


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description='Local test runner for AWS Orphaned Snapshots Detector'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Print email content instead of sending'
    )
    args = parser.parse_args()
    
    print("=" * 70)
    print("AWS Orphaned Snapshots Detector - Local Test Runner")
    print("=" * 70)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Dry Run: {'Yes' if args.dry_run else 'No'}")
    print("=" * 70)
    print()
    
    # Check AWS CLI configuration
    try:
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        print(f"AWS Account: {identity['Account']}")
        print(f"IAM Principal: {identity['Arn']}")
        print()
    except Exception as e:
        print(f"✗ AWS credentials not configured: {e}")
        print("\nPlease run 'aws configure' first.")
        sys.exit(1)
    
    # Assume roles
    scan_session_name = f"LocalTest-Scan-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    email_session_name = f"LocalTest-Email-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    scan_creds = assume_role(SCANNING_ROLE_ARN, scan_session_name)
    email_creds = assume_role(EMAIL_ROLE_ARN, email_session_name)
    
    print()
    
    # Run the detector
    run_snapshot_detector(scan_creds, email_creds, dry_run=args.dry_run)


if __name__ == '__main__':
    main()

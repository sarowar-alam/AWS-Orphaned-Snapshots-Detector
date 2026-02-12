# AWS Orphaned Snapshots Detector

**Production-ready tool for identifying and reporting unused EBS snapshots across AWS regions to optimize infrastructure costs.**

---

## Table of Contents

- [Overview](#overview)
- [Business Value](#business-value)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Configuration](#configuration)
- [Running Locally](#running-locally)
- [CI/CD Deployment](#cicd-deployment)
- [Code Structure](#code-structure)
- [Operational Tasks](#operational-tasks)
- [Troubleshooting](#troubleshooting)
- [Security Considerations](#security-considerations)
- [Making Changes](#making-changes)
- [Dependencies](#dependencies)

---

## Overview

This tool automatically scans AWS infrastructure to identify **orphaned EBS snapshots**—snapshots that exist but are not associated with any Amazon Machine Images (AMIs). These snapshots accumulate over time and incur unnecessary storage costs.

### What it Does

1. **Scans** multiple AWS regions for all EBS snapshots owned by your account
2. **Identifies** snapshots not linked to any active AMI
3. **Attributes** each orphaned snapshot to its creator using AWS CloudTrail
4. **Reports** findings via email with actionable details

### Key Features

- Multi-region scanning (US, EU, APAC)
- CloudTrail integration for creator attribution
- Automated email notifications via AWS SES
- Secure credential handling using temporary IAM role credentials
- Jenkins/CI pipeline integration

---

## Business Value

### Cost Optimization

Orphaned snapshots incur storage charges that can accumulate to significant amounts:
- **Average snapshot cost**: $0.05 per GB-month (varies by region)
- **Typical savings**: 15-30% reduction in EBS snapshot costs
- **ROI**: Automated detection prevents manual audits

### Risk Management

- **Compliance**: Maintain visibility into all AWS resources
- **Security**: Identify and clean up forgotten backups that may contain sensitive data
- **Governance**: Track resource creators for accountability

---

## Architecture

### Design Decisions

#### 1. **Two-Account Model**

The system uses separate AWS accounts/roles for security isolation:

```
┌─────────────────────────┐
│  Scanning Account       │
│  (SCANNING_ACCOUNT_ROLE)│──> Reads EC2/CloudTrail data
└─────────────────────────┘

┌─────────────────────────┐
│  Email Account          │
│  (EMAIL_ACCOUNT_ROLE)   │──> Sends SES emails
└─────────────────────────┘
```

**Rationale**: Principle of least privilege. The scanning role has read-only permissions while the email role only has SES send permissions.

#### 2. **Temporary Credentials via AssumeRole**

Uses AWS STS to obtain temporary credentials (1-hour validity) instead of long-lived keys.

**Benefits**:
- Automatic expiration limits exposure window
- No secrets stored in code or environment
- Audit trail via CloudTrail STS events

#### 3. **CloudTrail for Attribution**

Queries CloudTrail to identify snapshot creators:
- Looks for `CreateSnapshot` events
- Falls back to `CopySnapshot` events if original creator info unavailable
- Handles edge cases where CloudTrail data may be incomplete

**Limitation**: CloudTrail events are retained for 90 days by default. Older snapshots may show `None` as creator.

#### 4. **Regional Iteration**

Scans regions sequentially to:
- Avoid API throttling
- Simplify error handling
- Reduce concurrent API calls

**Trade-off**: Longer execution time (~5-10 minutes for 8 regions) vs. simplified logic and reliability.

---

## Prerequisites

### Required Software

| Tool | Version | Purpose |
|------|---------|---------|
| **Python** | 3.7+ | Runtime for detection script |
| **pip** | Latest | Package management |
| **AWS CLI** | 2.x | (Optional) For local testing |
| **Git** | 2.x | Version control |

### AWS Requirements

#### 1. IAM Roles

You need two IAM roles configured:

**Scanning Role** (`SCANNING_ACCOUNT_ROLE`):
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeSnapshots",
        "ec2:DescribeImages",
        "cloudtrail:LookupEvents"
      ],
      "Resource": "*"
    }
  ]
}
```

**Email Role** (`EMAIL_ACCOUNT_ROLE`):
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ses:SendEmail",
        "ses:SendRawEmail"
      ],
      "Resource": "*"
    }
  ]
}
```

#### 2. Trust Relationships

Both roles must trust your CI/CD service (Jenkins, GitHub Actions, etc.):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::YOUR_CI_ACCOUNT_ID:role/ci-execution-role"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

#### 3. SES Configuration

- **Verified email address**: `noreply@example.com` (or your domain)
- **Verified recipients**: All email addresses in `RECIPIENT_EMAIL` list
- **SES out of sandbox**: Required to send to non-verified addresses (production use)

---

## Installation & Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd AWS-Orphaned-Snapshots-Detector
```

### 2. Set Up Python Environment

#### Option A: Using venv (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### Option B: Using conda

```bash
conda create -n aws-snapshot-detector python=3.9
conda activate aws-snapshot-detector
pip install -r requirements.txt
```

### 3. Install Dependencies

Create `requirements.txt` if not present:

```txt
boto3>=1.26.0
```

Install:

```bash
pip install boto3
```

### 4. Verify Installation

```bash
python -c "import boto3; print(boto3.__version__)"
```

Expected output: `1.26.0` or higher

---

## Configuration

### Environment Variables

The pipeline uses these environment variables (set by Jenkins or your CI tool):

| Variable | Description | Example |
|----------|-------------|---------|
| `SCANNING_ACCOUNT_ROLE` | ARN of IAM role for scanning | `arn:aws:iam::123456789012:role/ci-scanning-role` |
| `EMAIL_ACCOUNT_ROLE` | ARN of IAM role for SES | `arn:aws:iam::123456789012:role/ci-email-role` |
| `AWS_ACCESS_KEY` | Temporary key from scanning role | (Auto-generated) |
| `AWS_SECRET_KEY` | Temporary secret from scanning role | (Auto-generated) |
| `AWS_SESSION_TOKEN` | Temporary token from scanning role | (Auto-generated) |
| `AWS_ACCESS_KEY2` | Temporary key from email role | (Auto-generated) |
| `AWS_SECRET_KEY2` | Temporary secret from email role | (Auto-generated) |
| `AWS_SESSION_TOKEN2` | Temporary token from email role | (Auto-generated) |

### Script Configuration

Edit `Find_Orphand_Snaps_from_region_updated.py` to customize:

#### Regions to Scan

```python
aws_regions = [
    'us-west-2', 
    'us-west-1', 
    'us-east-1', 
    'ap-southeast-1', 
    'eu-central-1', 
    'eu-west-2', 
    'eu-west-1'
]
```

**Pro Tip**: Remove regions where you don't have resources to speed up execution.

#### Email Settings

```python
SENDER_EMAIL = 'Automation Service <noreply@example.com>'
RECIPIENT_EMAIL = [
    'user1@example.com',
    'user2@example.com',
    'devops@example.com',
    'admin@example.com'
]
SUBJECT = 'Orphaned Snapshots in Different Regions'
```

#### SES Region

```python
AWS_REGION = 'us-east-1'  # Change if SES is in different region
```

---

## Running Locally

### Method 1: Using AWS Credentials

For local testing, you can use AWS credentials configured via AWS CLI:

```bash
# Configure AWS CLI with credentials
aws configure

# Run the script with assume role
python Find_Orphand_Snaps_from_region_updated.py \
  <scanning_access_key> \
  <scanning_secret_key> \
  <scanning_session_token> \
  <email_access_key> \
  <email_secret_key> \
  <email_session_token>
```

### Method 2: Using AssumeRole Locally

Create a helper script `local_run.py`:

```python
import boto3
import subprocess
import json

# Assume scanning role
sts = boto3.client('sts')

scan_creds = sts.assume_role(
    RoleArn='arn:aws:iam::123456789012:role/ci-scanning-role',
    RoleSessionName='local-test-scan'
)['Credentials']

email_creds = sts.assume_role(
    RoleArn='arn:aws:iam::123456789012:role/ci-email-role',
    RoleSessionName='local-test-email'
)['Credentials']

# Run script with temporary credentials
subprocess.run([
    'python',
    'Find_Orphand_Snaps_from_region_updated.py',
    scan_creds['AccessKeyId'],
    scan_creds['SecretAccessKey'],
    scan_creds['SessionToken'],
    email_creds['AccessKeyId'],
    email_creds['SecretAccessKey'],
    email_creds['SessionToken']
])
```

Run:

```bash
python local_run.py
```

### Testing Without Email

To test without sending emails, comment out the email sending:

```python
if orphaned_snapshots == True: 
    # send_email_SES(html_body, aws_access_key2, aws_secret_key2, aws_session_token2)
    print(html_body)  # Print instead of sending
else:
    print (f"Nothing found in these regions: {aws_regions}")
```

---

## CI/CD Deployment

### Jenkins Pipeline

The `Orphaned_updated.gvy` file defines a Jenkins declarative pipeline.

#### Pipeline Workflow

```mermaid
graph TD
    A[Start Pipeline] --> B[Assume IAM Roles]
    B --> C[Generate Temp Credentials 1]
    B --> D[Generate Temp Credentials 2]
    C --> E[Store Scanning Credentials]
    D --> F[Store Email Credentials]
    E --> G[Execute Python Script]
    F --> G
    G --> H{Orphaned Snapshots?}
    H -->|Yes| I[Send Email Report]
    H -->|No| J[Log: Nothing Found]
    I --> K[Cleanup]
    J --> K
    K --> L[End]
```

#### Setting Up the Pipeline

1. **Create Jenkins Pipeline Job**:
   ```
   New Item → Pipeline → Name: "AWS-Orphaned-Snapshots-Detector"
   ```

2. **Configure Pipeline Source**:
   - **Definition**: Pipeline script from SCM
   - **SCM**: Git
   - **Repository URL**: `<your-repo-url>`
   - **Script Path**: `Orphaned_updated.gvy`

3. **Set Environment Variables**:
   
   In Jenkins Job Configuration → Pipeline → Environment:
   ```groovy
   SCANNING_ACCOUNT_ROLE = 'arn:aws:iam::123456789012:role/ci-scanning-role'
   EMAIL_ACCOUNT_ROLE = 'arn:aws:iam::123456789012:role/ci-email-role'
   ```

4. **Configure Trigger**:
   
   For weekly scans (recommended):
   ```
   Build Triggers → Build periodically
   Schedule: H 2 * * 1  (Every Monday at ~2 AM)
   ```

#### Pipeline Stages Explained

**Stage 1: Assume IAM Roles**
- Dynamically creates Python scripts to call AWS STS
- Assumes both scanning and email roles
- Validates credentials contain all required fields
- Stores temporary credentials in environment variables
- Cleans up helper scripts

**Stage 2: Running the Python Script**
- Executes main detection logic
- Passes all credentials as command-line arguments
- Captures and logs output
- Fails pipeline if script errors

**Post Actions**
- **Always**: Cleans workspace to remove credentials
- **Success**: Logs completion
- **Failure**: Logs error for alerting

### GitHub Actions Alternative

If using GitHub Actions, create `.github/workflows/snapshot-detector.yml`:

```yaml
name: Orphaned Snapshots Detector

on:
  schedule:
    - cron: '0 2 * * 1'  # Every Monday at 2 AM UTC
  workflow_dispatch:  # Manual trigger

jobs:
  detect-orphaned-snapshots:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      
      - name: Install dependencies
        run: pip install boto3
      
      - name: Configure AWS credentials (scanning)
        uses: aws-actions/configure-aws-credentials@v2
        with:
          role-to-assume: ${{ secrets.SCANNING_ACCOUNT_ROLE }}
          aws-region: us-east-1
          role-session-name: GHA-Scan-${{ github.run_id }}
      
      - name: Get scanning credentials
        id: scan-creds
        run: |
          echo "access_key=$AWS_ACCESS_KEY_ID" >> $GITHUB_OUTPUT
          echo "secret_key=$AWS_SECRET_ACCESS_KEY" >> $GITHUB_OUTPUT
          echo "session_token=$AWS_SESSION_TOKEN" >> $GITHUB_OUTPUT
      
      - name: Configure AWS credentials (email)
        uses: aws-actions/configure-aws-credentials@v2
        with:
          role-to-assume: ${{ secrets.EMAIL_ACCOUNT_ROLE }}
          aws-region: us-east-1
          role-session-name: GHA-Email-${{ github.run_id }}
      
      - name: Run snapshot detector
        run: |
          python Find_Orphand_Snaps_from_region_updated.py \
            ${{ steps.scan-creds.outputs.access_key }} \
            ${{ steps.scan-creds.outputs.secret_key }} \
            ${{ steps.scan-creds.outputs.session_token }} \
            ${{ env.AWS_ACCESS_KEY_ID }} \
            ${{ env.AWS_SECRET_ACCESS_KEY }} \
            ${{ env.AWS_SESSION_TOKEN }}
```

---

## Code Structure

### File Organization

```
AWS-Orphaned-Snapshots-Detector/
│
├── Find_Orphand_Snaps_from_region_updated.py  # Main detection script
├── Orphaned_updated.gvy                       # Jenkins pipeline definition
├── requirements.txt                           # Python dependencies
├── README.md                                  # This file
│
└── (optional)
    ├── local_run.py                          # Local testing helper
    └── .github/workflows/                    # GitHub Actions (if used)
```

### Main Script Components

**`Find_Orphand_Snaps_from_region_updated.py`**

#### Function: `send_email_SES()`
```python
def send_email_SES(html_body, aws_access_key, aws_secret_key, aws_session_token)
```
- **Purpose**: Sends HTML email via AWS SES
- **Parameters**: HTML content + email account credentials
- **Returns**: None (prints status)
- **Error Handling**: Catches and logs SES exceptions

#### Function: `get_amis_and_snapshots()`
```python
def get_amis_and_snapshots(region, aws_access_key, aws_secret_key, aws_session_token)
```
- **Purpose**: Identifies orphaned snapshots in a region
- **Logic**:
  1. Retrieves all AMIs owned by account
  2. Extracts snapshot IDs from AMI block device mappings
  3. Retrieves all snapshots owned by account
  4. Computes set difference to find orphans
- **Returns**: Set of orphaned snapshot IDs

#### Function: `get_snapshot_creator()`
```python
def get_snapshot_creator(snapshot_id, region, aws_access_key, aws_secret_key, aws_session_token)
```
- **Purpose**: Identifies who created a snapshot using CloudTrail
- **Logic**:
  1. Queries CloudTrail for `CreateSnapshot` events
  2. Falls back to `CopySnapshot` if create event not found
  3. Extracts `userName` from event's `userIdentity`
- **Returns**: Username string or `None`
- **Known Limitation**: CloudTrail retention is 90 days; older snapshots return `None`

#### Main Execution Block
```python
if __name__ == "__main__":
```
- Parses command-line arguments (6 credentials)
- Iterates through configured regions
- Builds HTML table with results
- Sends email if orphaned snapshots found

---

## Operational Tasks

### Running Manually

**Via Jenkins**:
1. Navigate to the job
2. Click "Build Now"
3. Monitor console output
4. Check email for report

**Via Command Line**:
```bash
python Find_Orphand_Snaps_from_region_updated.py \
  $SCAN_KEY $SCAN_SECRET $SCAN_TOKEN \
  $EMAIL_KEY $EMAIL_SECRET $EMAIL_TOKEN
```

### Monitoring

#### Key Metrics to Track

| Metric | Location | Alert Threshold |
|--------|----------|-----------------|
| Pipeline execution time | Jenkins job history | > 15 minutes |
| Number of orphaned snapshots | Email report | Trending up week-over-week |
| Failed executions | Jenkins/CloudWatch | Any failure |
| SES send failures | CloudWatch Logs | > 0 |

#### Setting Up CloudWatch Alarms

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name snapshot-detector-failures \
  --alarm-description "Alert on snapshot detector failures" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 3600 \
  --evaluation-periods 1 \
  --threshold 1 \
  --comparison-operator GreaterThanThreshold
```

### Interpreting Results

**Email Report Format**:
```
┌────┬──────────────────┬────────────┬──────────────┐
│ SL │ Snapshot ID      │ Region     │ Creator      │
├────┼──────────────────┼────────────┼──────────────┤
│ 1  │ snap-0a1b2c3d4e  │ us-east-1  │ user-1       │
│ 2  │ snap-1f2g3h4i5j  │ eu-west-1  │ None         │
└────┴──────────────────┴────────────┴──────────────┘
```

**Interpreting Creator Field**:
- **Username**: Snapshot created by this IAM user/role
- **`None`**: CloudTrail data unavailable (snapshot > 90 days old or trail not configured)

**Next Steps**:
1. Verify snapshots are truly orphaned (check AMI in different account/region)
2. Contact creator if identified
3. Tag snapshot for deletion or documentation
4. Delete after appropriate retention period

### Snapshot Cleanup (Post-Detection)

**IMPORTANT**: This tool only *detects* orphaned snapshots. Deletion requires manual or separate automation.

**Safe Deletion Process**:

1. **Verify Findings**:
   ```bash
   aws ec2 describe-snapshots \
     --snapshot-ids snap-0a1b2c3d4e \
     --region us-east-1
   ```

2. **Tag for Review**:
   ```bash
   aws ec2 create-tags \
     --resources snap-0a1b2c3d4e \
     --tags Key=Status,Value=Orphaned Key=ReviewBy,Value=2026-03-01 \
     --region us-east-1
   ```

3. **Grace Period**: Wait 30 days for objections

4. **Delete**:
   ```bash
   aws ec2 delete-snapshot \
     --snapshot-id snap-0a1b2c3d4e \
     --region us-east-1
   ```

---

## Troubleshooting

### Common Issues

#### 1. "No JSON found in assume role output"

**Cause**: STS AssumeRole failed or Python output is malformed

**Solution**:
```bash
# Check if role trust relationship allows your CI account
aws iam get-role --role-name ci-scanning-role

# Verify trust policy includes your CI account
```

**Quick Fix**: Check Jenkins console for full Python error message

---

#### 2. "Email sending failed: MessageRejected"

**Cause**: SES sender/recipient not verified, or SES still in sandbox

**Solution**:
```bash
# Verify email address
aws ses verify-email-identity --email-address noreply@example.com

# Check SES sandbox status
aws ses get-account-sending-enabled

# Request production access
# Go to AWS Console → SES → Account Dashboard → Request Production Access
```

---

#### 3. "Failed to parse JSON response"

**Cause**: Credential JSON extraction failed

**Debug**:
1. Check Jenkins console output for raw STS response
2. Look for error messages before JSON output
3. Verify `extractJsonFromOutput()` function is finding JSON correctly

**Fix**: Update pipeline to improve JSON parsing:
```groovy
def jsonText = stdout.find(/\{.*\}/s)  // Regex to extract JSON
```

---

#### 4. Script returns "Nothing found" but snapshots exist

**Possible Causes**:
- Scanning wrong AWS account
- Regions list doesn't include where snapshots exist
- Snapshots owned by different account (shared)

**Verification**:
```bash
# Check which account credentials are being used
aws sts get-caller-identity

# List snapshots in specific region
aws ec2 describe-snapshots --owner-ids self --region us-east-1
```

---

#### 5. CloudTrail returns `None` for all creators

**Causes**:
- CloudTrail not enabled in region
- Snapshots older than CloudTrail retention (90 days)
- Insufficient permissions on CloudTrail

**Solution**:
```bash
# Check CloudTrail status
aws cloudtrail describe-trails --region us-east-1

# Verify IAM permissions include cloudtrail:LookupEvents
```

---

#### 6. Pipeline times out after 10 minutes

**Cause**: Too many regions or snapshots

**Solutions**:
1. **Reduce regions**: Remove unused regions from `aws_regions` list
2. **Increase timeout**: In Jenkins, configure job timeout
3. **Pagination**: Modify script to handle large result sets:
   ```python
   paginator = ec2_client.get_paginator('describe_snapshots')
   for page in paginator.paginate(OwnerIds=['self']):
       snapshots.extend(page['Snapshots'])
   ```

---

### Debug Mode

Enable verbose logging by adding to script:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
boto3.set_stream_logger('boto3.resources', logging.DEBUG)
```

---

## Security Considerations

### Credential Management

✅ **DO**:
- Use temporary credentials via AssumeRole
- Set minimum required IAM permissions
- Rotate long-lived credentials regularly
- Log all STS AssumeRole calls in CloudTrail

❌ **DON'T**:
- Hardcode credentials in scripts
- Use root account credentials
- Share credentials across teams
- Commit credentials to Git

### IAM Best Practices

**Principle of Least Privilege**:

Scanning role should have **read-only** access:
```json
{
  "Effect": "Allow",
  "Action": [
    "ec2:Describe*",  # Avoid; use specific actions instead
    "ec2:DescribeSnapshots",
    "ec2:DescribeImages",
    "cloudtrail:LookupEvents"
  ],
  "Resource": "*"
}
```

**Condition Keys** for additional security:
```json
{
  "Condition": {
    "IpAddress": {
      "aws:SourceIp": ["203.0.113.0/24"]  # Restrict to CI IP range
    }
  }
}
```

### Data Privacy

**Snapshot Content**: This tool does NOT access snapshot data content, only metadata.

**CloudTrail Data**: Usernames are logged in email. Ensure email recipients are authorized.

**Compliance**:
- Email logs should be retained per data retention policy
- Audit CloudTrail for all `LookupEvents` API calls

---

## Making Changes

### Development Workflow

1. **Create Feature Branch**:
   ```bash
   git checkout -b feature/add-slack-notifications
   ```

2. **Make Changes**: Edit Python script or pipeline

3. **Test Locally**:
   ```bash
   python Find_Orphand_Snaps_from_region_updated.py <args>
   ```

4. **Commit**:
   ```bash
   git add .
   git commit -m "Add Slack webhook notifications"
   git push origin feature/add-slack-notifications
   ```

5. **Create Pull Request**: For peer review

6. **Test in Non-Prod**: Run pipeline in test Jenkins environment

7. **Merge to Main**: After approval

8. **Deploy**: Jenkins auto-deploys from main branch

### Testing Guidelines

**Unit Tests** (recommended addition):

Create `test_snapshot_detector.py`:
```python
import unittest
from unittest.mock import patch, MagicMock
from Find_Orphand_Snaps_from_region_updated import get_amis_and_snapshots

class TestSnapshotDetector(unittest.TestCase):
    
    @patch('boto3.Session')
    def test_get_amis_and_snapshots(self, mock_session):
        # Mock AWS API responses
        mock_ec2 = MagicMock()
        mock_session.return_value.client.return_value = mock_ec2
        
        mock_ec2.describe_images.return_value = {
            'Images': [{
                'ImageId': 'ami-12345',
                'BlockDeviceMappings': [
                    {'Ebs': {'SnapshotId': 'snap-abc'}}
                ]
            }]
        }
        
        mock_ec2.describe_snapshots.return_value = {
            'Snapshots': [
                {'SnapshotId': 'snap-abc'},
                {'SnapshotId': 'snap-orphan'}
            ]
        }
        
        result = get_amis_and_snapshots('us-east-1', 'key', 'secret', 'token')
        
        self.assertEqual(result, {'snap-orphan'})

if __name__ == '__main__':
    unittest.main()
```

Run tests:
```bash
python -m pytest test_snapshot_detector.py -v
```

### Code Quality

**Linting**:
```bash
pip install pylint
pylint Find_Orphand_Snaps_from_region_updated.py
```

**Formatting**:
```bash
pip install black
black Find_Orphand_Snaps_from_region_updated.py
```

### Adding New Features

#### Example: Add Slack Notifications

1. **Install Slack SDK**:
   ```bash
   pip install slack-sdk
   ```

2. **Add function**:
   ```python
   from slack_sdk import WebClient
   
   def send_slack_notification(message, webhook_url):
       client = WebClient(token=webhook_url)
       client.chat_postMessage(
           channel='#aws-alerts',
           text=message
       )
   ```

3. **Update main block**:
   ```python
   if orphaned_snapshots:
       send_email_SES(html_body, ...)
       send_slack_notification(
           f"Found {len(data_array)-1} orphaned snapshots",
           os.environ['SLACK_WEBHOOK']
       )
   ```

4. **Update pipeline** to pass Slack webhook

---

## Dependencies

### Python Libraries

| Package | Version | Purpose | License |
|---------|---------|---------|---------|
| **boto3** | >=1.26.0 | AWS SDK for Python | Apache 2.0 |

### AWS Services

| Service | Used For | Region |
|---------|----------|--------|
| **EC2** | Snapshot/AMI enumeration | Multi-region |
| **CloudTrail** | Event lookup for attribution | Multi-region |
| **SES** | Email notifications | us-east-1 |
| **STS** | Temporary credential generation | Global |
| **IAM** | Role-based access control | Global |

### CI/CD Platform

- **Jenkins** 2.x (or compatible)
- **Groovy** 2.x (for pipeline script)
- **Windows** environment (pipeline uses `.bat` commands)
  - For Linux, replace `bat` with `sh` in pipeline

### Network Requirements

- **Outbound HTTPS (443)** to:
  - AWS API endpoints (*.amazonaws.com)
  - STS global endpoint
  - SES endpoint (email-smtp.us-east-1.amazonaws.com)

---

## Maintenance & Support

### Regular Maintenance Tasks

| Task | Frequency | Owner |
|------|-----------|-------|
| Review orphaned snapshot reports | Weekly | DevOps Team |
| Update Python dependencies | Monthly | Engineering |
| Review IAM role permissions | Quarterly | Security Team |
| Test email delivery | Monthly | DevOps Team |
| Update recipient list | As needed | DevOps Manager |

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-12 | Initial production release |

### Getting Help

**Internal Support**:
- DevOps Team: devops@example.com
- AWS Admin: admin@example.com

**External Resources**:
- [AWS Boto3 Documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)
- [AWS CloudTrail Events](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference.html)
- [AWS SES Developer Guide](https://docs.aws.amazon.com/ses/latest/dg/)

---

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request with detailed description

---

**Last Updated**: February 12, 2026  
**Status**: Production

---

## 🧑‍💻 Author

*Md. Sarowar Alam*  
Lead DevOps Engineer, Hogarth Worldwide  
📧 Email: sarowar@hotmail.com  
🔗 LinkedIn: https://www.linkedin.com/in/sarowar/

---

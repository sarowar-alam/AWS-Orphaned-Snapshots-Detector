# Quick Start Guide

**Get up and running with AWS Orphaned Snapshots Detector in under 10 minutes.**

---

## 🚀 Quick Setup (Local Testing)

### 1. Prerequisites Check

Ensure you have:
- [ ] Python 3.7+ installed
- [ ] AWS CLI configured with valid credentials
- [ ] Access to assume required IAM roles

```bash
# Verify Python
python --version

# Verify AWS CLI
aws sts get-caller-identity
```

### 2. Clone and Install

```bash
# Clone repository
git clone <repository-url>
cd AWS-Orphaned-Snapshots-Detector

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure

```bash
# Copy configuration template
cp config.template.py config.py

# Edit with your settings
# Update: IAM role ARNs, email addresses, AWS regions
notepad config.py  # Windows
nano config.py     # Linux/Mac
```

**Minimum required changes in `config.py`:**
- `SCANNING_ACCOUNT_ROLE` → Your scanning IAM role ARN
- `EMAIL_ACCOUNT_ROLE` → Your email IAM role ARN
- `RECIPIENT_EMAILS` → Your email addresses (must be SES-verified)

### 4. Run First Test

```bash
# Dry run (prints output, doesn't send email)
python local_run.py --dry-run
```

**Expected output:**
```
==================================================================
AWS Orphaned Snapshots Detector - Local Test Runner
==================================================================
Timestamp: 2026-02-12 14:30:00
Dry Run: Yes
==================================================================

Assuming role: arn:aws:iam::123456789012:role/ci-scanning-role
✓ Successfully assumed role: LocalTest-Scan-20260212-143000
...
```

### 5. Send Real Email (Optional)

```bash
# Remove --dry-run to send actual email
python local_run.py
```

---

## 🏗️ Jenkins Pipeline Setup

### 1. Create Jenkins Job

1. **New Item** → Enter name: `AWS-Orphaned-Snapshots-Detector`
2. Select **Pipeline**
3. Click **OK**

### 2. Configure Pipeline

**Pipeline Section:**
- **Definition**: Pipeline script from SCM
- **SCM**: Git
- **Repository URL**: `<your-git-repo-url>`
- **Credentials**: Add if private repo
- **Branchecto**: `*/main`
- **Script Path**: `Orphaned_updated.gvy`

### 3. Set Environment Variables

**Environment Variables in Pipeline:**

Navigate to job → Configure → Pipeline → Add to script:

```groovy
environment {
    SCANNING_ACCOUNT_ROLE = 'arn:aws:iam::YOUR_ACCOUNT:role/ci-scanning-role'
    EMAIL_ACCOUNT_ROLE = 'arn:aws:iam::YOUR_ACCOUNT:role/ci-email-role'
}
```

Or configure in Jenkins global properties.

### 4. Schedule Execution

**Build Triggers:**
- [x] Build periodically
- **Schedule**: `H 2 * * 1` (Every Monday at ~2 AM)

### 5. Test Pipeline

Click **Build Now** and monitor console output.

---

## ⚙️ AWS Setup (One-Time)

### Create IAM Roles

#### Scanning Role

```bash
# Create trust policy file
cat > trust-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"AWS": "arn:aws:iam::YOUR_CI_ACCOUNT:root"},
    "Action": "sts:AssumeRole"
  }]
}
EOF

# Create role
aws iam create-role \
  --role-name ci-scanning-role \
  --assume-role-policy-document file://trust-policy.json

# Attach permissions
cat > scanning-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": [
      "ec2:DescribeSnapshots",
      "ec2:DescribeImages",
      "cloudtrail:LookupEvents"
    ],
    "Resource": "*"
  }]
}
EOF

aws iam put-role-policy \
  --role-name ci-scanning-role \
  --policy-name ScanningPermissions \
  --policy-document file://scanning-policy.json
```

#### Email Role

```bash
# Create email role
aws iam create-role \
  --role-name ci-email-role \
  --assume-role-policy-document file://trust-policy.json

# Attach SES permissions
cat > email-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": [
      "ses:SendEmail",
      "ses:SendRawEmail"
    ],
    "Resource": "*"
  }]
}
EOF

aws iam put-role-policy \
  --role-name ci-email-role \
  --policy-name EmailPermissions \
  --policy-document file://email-policy.json
```

### Configure AWS SES

```bash
# Verify sender email
aws ses verify-email-identity \
  --email-address noreply@example.com \
  --region us-east-1

# Verify recipient emails (if in sandbox)
aws ses verify-email-identity \
  --email-address devops@example.com \
  --region us-east-1

# Check verification status
aws ses get-identity-verification-attributes \
  --identities noreply@example.com devops@example.com \
  --region us-east-1
```

**Production Note**: Request SES production access to send to unverified addresses:
1. Go to AWS Console → SES → Account Dashboard
2. Click "Request production access"
3. Fill out the form with use case details

---

## 📋 Common Tasks

### View Recent Report

Check your email for subject: "Orphaned Snapshots in Different Regions"

### Add New Region

Edit `Find_Orphand_Snaps_from_region_updated.py`:

```python
aws_regions = [
    'us-west-2',
    'us-east-1',
    'eu-west-1',
    'ap-southeast-2',  # Add this line
]
```

### Change Email Recipients

Edit `Find_Orphand_Snaps_from_region_updated.py`:

```python
RECIPIENT_EMAIL = [
    'user1@example.com',
    'newuser@example.com',  # Add new recipient
]
```

Don't forget to verify new email in SES!

### Run for Single Region (Testing)

Edit script temporarily:

```python
# Comment out other regions
aws_regions = [
    'us-east-1',  # Test with just one region
    # 'us-west-2',
    # 'eu-west-1',
]
```

---

## 🐛 Troubleshooting

### "Failed to assume role"

**Check:**
```bash
# Verify role exists
aws iam get-role --role-name ci-scanning-role

# Test assume role manually
aws sts assume-role \
  --role-arn arn:aws:iam::123456789012:role/ci-scanning-role \
  --role-session-name test
```

**Fix**: Update trust policy to allow your account.

### "Email sending failed: MessageRejected"

**Check:**
```bash
# Verify email addresses
aws ses get-identity-verification-attributes \
  --identities noreply@example.com \
  --region us-east-1
```

**Fix**: Verify sender and recipients in SES console.

### "No orphaned snapshots found" but you know they exist

**Debug:**
```bash
# List snapshots manually
aws ec2 describe-snapshots --owner-ids self --region us-east-1

# Check which account you're using
aws sts get-caller-identity
```

**Fix**: Ensure script is scanning correct account and regions.

### Script times out

**Fix**: Reduce number of regions or increase pipeline timeout.

---

## 📚 Next Steps

1. **Read Full Documentation**: [README.md](README.md)
2. **Review Code**: Understand the detection logic
3. **Set Up Monitoring**: Configure CloudWatch alerts
4. **Plan Cleanup**: Develop snapshot deletion policy
5. **Contribute**: See [CONTRIBUTING.md](CONTRIBUTING.md)

---

## 🆘 Getting Help

**Documentation:**
- [README.md](README.md) - Complete documentation
- [CONTRIBUTING.md](CONTRIBUTING.md) - Development guidelines
- [CHANGELOG.md](CHANGELOG.md) - Version history

**Support:**
- Internal: devops@example.com
- Issues: Create GitHub issue with `[QUESTION]` tag

---

## ✅ Checklist for Production Deployment

Before deploying to production:

- [ ] IAM roles created with least privilege permissions
- [ ] SES sender and recipients verified
- [ ] SES moved out of sandbox (for production)
- [ ] Jenkins pipeline tested successfully
- [ ] Email notifications received correctly
- [ ] CloudWatch alerting configured
- [ ] Documentation reviewed by team
- [ ] Runbook created for common issues
- [ ] Security review completed
- [ ] Change request approved (if required)

---

**Estimated Time to Production**: 2-4 hours (including AWS setup)

**Questions?** Check [README.md](README.md) or contact DevOps team.

---

## 🧑‍💻 Author

*Md. Sarowar Alam*  
Lead DevOps Engineer, Hogarth Worldwide  
📧 Email: sarowar@hotmail.com  
🔗 LinkedIn: https://www.linkedin.com/in/sarowar/

---

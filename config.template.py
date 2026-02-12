"""
Configuration Template for AWS Orphaned Snapshots Detector

Copy this file to 'config.py' and customize for your environment.
DO NOT commit config.py with real values to version control!

Usage:
    1. Copy: cp config.template.py config.py
    2. Edit config.py with your values
    3. Add to .gitignore (already included)
    4. Import in scripts: from config import *
"""

# ============================================================================
# AWS IAM Roles
# ============================================================================

# Role ARN for scanning EC2/CloudTrail resources
SCANNING_ACCOUNT_ROLE = 'arn:aws:iam::123456789012:role/ci-scanning-role'

# Role ARN for sending emails via SES
EMAIL_ACCOUNT_ROLE = 'arn:aws:iam::123456789012:role/ci-email-role'


# ============================================================================
# AWS Regions to Scan
# ============================================================================

# List of AWS regions to check for orphaned snapshots
# Add or remove regions based on where your infrastructure exists
# More regions = longer execution time
AWS_REGIONS = [
    'us-east-1',      # US East (N. Virginia)
    'us-east-2',      # US East (Ohio)
    'us-west-1',      # US West (N. California)
    'us-west-2',      # US West (Oregon)
    'eu-west-1',      # Europe (Ireland)
    'eu-west-2',      # Europe (London)
    'eu-central-1',   # Europe (Frankfurt)
    'ap-southeast-1', # Asia Pacific (Singapore)
    # 'ap-southeast-2', # Asia Pacific (Sydney)
    # 'ap-northeast-1', # Asia Pacific (Tokyo)
    # 'sa-east-1',      # South America (São Paulo)
    # 'ca-central-1',   # Canada (Central)
]


# ============================================================================
# Email Configuration
# ============================================================================

# AWS SES region (where SES is configured)
SES_REGION = 'us-east-1'

# Sender email address (must be verified in SES)
SENDER_EMAIL = 'Automation Service <noreply@example.com>'

# List of recipient email addresses
# All addresses must be verified if SES is in sandbox mode
RECIPIENT_EMAILS = [
    'user1@example.com',
    'user2@example.com',
    'devops@example.com',
    'admin@example.com',
]

# Email subject line
EMAIL_SUBJECT = 'Orphaned Snapshots in Different Regions'

# Alternative: Use environment-specific subjects
# EMAIL_SUBJECT = f'[{ENVIRONMENT}] Orphaned Snapshots in Different Regions'


# ============================================================================
# Optional Features
# ============================================================================

# Enable/disable specific features
FEATURES = {
    'send_email': True,           # Send email notifications
    'print_output': False,        # Print results to console
    'save_to_file': False,        # Save results to JSON file
    'slack_notification': False,  # Send Slack notifications (requires implementation)
}

# Output file path (if FEATURES['save_to_file'] = True)
OUTPUT_FILE_PATH = 'orphaned_snapshots_report.json'


# ============================================================================
# Advanced Configuration
# ============================================================================

# CloudTrail event lookup window (days)
# Note: CloudTrail standard retention is 90 days
CLOUDTRAIL_LOOKUP_DAYS = 90

# Maximum number of snapshots to report per region
# Set to None for unlimited
MAX_SNAPSHOTS_PER_REGION = None

# Minimum snapshot age to consider (days)
# Ignore snapshots newer than this (they may be temporary)
MIN_SNAPSHOT_AGE_DAYS = 7

# Retry configuration for AWS API calls
API_RETRY_CONFIG = {
    'max_attempts': 3,
    'mode': 'adaptive'  # adaptive, standard, or legacy
}


# ============================================================================
# Logging Configuration
# ============================================================================

# Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL = 'INFO'

# Log format
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'


# ============================================================================
# Jenkins/CI Configuration (Optional)
# ============================================================================

# Pipeline execution schedule (Jenkins cron syntax)
# Example: 'H 2 * * 1' = Every Monday around 2 AM
PIPELINE_SCHEDULE = 'H 2 * * 1'

# Pipeline timeout (minutes)
PIPELINE_TIMEOUT_MINUTES = 30

# Jenkins agent label
JENKINS_AGENT_LABEL = 'built-in'


# ============================================================================
# Validation (Don't modify)
# ============================================================================

def validate_config():
    """Validate configuration values."""
    errors = []
    
    # Check required fields
    if not SCANNING_ACCOUNT_ROLE or 'arn:aws:iam' not in SCANNING_ACCOUNT_ROLE:
        errors.append("SCANNING_ACCOUNT_ROLE must be a valid IAM role ARN")
    
    if not EMAIL_ACCOUNT_ROLE or 'arn:aws:iam' not in EMAIL_ACCOUNT_ROLE:
        errors.append("EMAIL_ACCOUNT_ROLE must be a valid IAM role ARN")
    
    if not AWS_REGIONS or not isinstance(AWS_REGIONS, list):
        errors.append("AWS_REGIONS must be a non-empty list")
    
    if FEATURES['send_email']:
        if not SENDER_EMAIL or '@' not in SENDER_EMAIL:
            errors.append("SENDER_EMAIL must be a valid email address")
        
        if not RECIPIENT_EMAILS or not isinstance(RECIPIENT_EMAILS, list):
            errors.append("RECIPIENT_EMAILS must be a non-empty list")
    
    if errors:
        raise ValueError(f"Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors))
    
    return True


if __name__ == '__main__':
    # Test configuration validity
    try:
        validate_config()
        print("✓ Configuration is valid")
        print(f"  Regions to scan: {len(AWS_REGIONS)}")
        print(f"  Email recipients: {len(RECIPIENT_EMAILS)}")
    except ValueError as e:
        print(f"✗ {e}")

import boto3
import sys
import json
#For SMTP 
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders

def send_email_SES(html_body, aws_access_key, aws_secret_key, aws_session_token):
    AWS_REGION = 'us-east-1'
    SENDER_EMAIL = 'Automation Service <noreply@example.com>'
    RECIPIENT_EMAIL = ['user1@example.com', 'user2@example.com', 'devops@example.com', 'admin@example.com', 'user3@example.com']
    #RECIPIENT_EMAIL = ['user3@example.com']
    SUBJECT = 'Orphaned Snapshots in Different Regions'
    session = boto3.Session(
        aws_access_key_id=aws_access_key, 
        aws_secret_access_key=aws_secret_key,
        aws_session_token=aws_session_token
    )
    ses_client = session.client('ses', region_name=AWS_REGION)
    try:
        response = ses_client.send_email(
            Destination={'ToAddresses': RECIPIENT_EMAIL,},
            Message={
                'Body': { 'Html': {'Charset': 'UTF-8','Data': html_body,},},
                'Subject': {'Charset': 'UTF-8','Data': SUBJECT,},
            },
            Source=SENDER_EMAIL,
        )
        print("Email sent! Message ID:", response['MessageId'])
    except Exception as e:
        print("Email sending failed:", e)

def get_amis_and_snapshots(region, aws_access_key, aws_secret_key, aws_session_token):
    session = boto3.Session(
        aws_access_key_id=aws_access_key, 
        aws_secret_access_key=aws_secret_key, 
        aws_session_token=aws_session_token,
        region_name=region
    )
    ec2_client = session.client('ec2')
    amis_response = ec2_client.describe_images(Owners=['self'])
    amis = amis_response['Images']
    ami_snapshot_ids = set()
    for ami in amis:
        if 'BlockDeviceMappings' in ami:
            ami_snapshot_ids.update([bdm['Ebs']['SnapshotId'] for bdm in ami['BlockDeviceMappings'] if 'Ebs' in bdm])
    snapshots_response = ec2_client.describe_snapshots(OwnerIds=['self'])
    all_snapshots = snapshots_response['Snapshots']
    all_snapshot_ids = set([snapshot['SnapshotId'] for snapshot in all_snapshots])
    unattached_snapshots = all_snapshot_ids - ami_snapshot_ids
    return unattached_snapshots

def get_snapshot_creator(snapshot_id, region, aws_access_key, aws_secret_key, aws_session_token):
    try:
        session = boto3.Session(
            aws_access_key_id=aws_access_key, 
            aws_secret_access_key=aws_secret_key, 
            aws_session_token=aws_session_token,
            region_name=region
        )
        cloudtrail_client = session.client('cloudtrail')
        # Look for the CreateSnapshot events in CloudTrail
        response = cloudtrail_client.lookup_events(
            LookupAttributes=[
                {'AttributeKey': 'ResourceName', 'AttributeValue': snapshot_id},
                {'AttributeKey': 'EventName', 'AttributeValue': 'CreateSnapshot'}
            ]
        )
        # Filter out only the events with EventName 'CreateSnapshot'
        create_snapshot_events = [event for event in response['Events'] if event['EventName'] == 'CreateSnapshot']
        if not create_snapshot_events: 
            create_snapshot_events = [event for event in response['Events'] if event['EventName'] == 'CopySnapshot']
        # Extract the userName from the first event if exists
        return json.loads(create_snapshot_events[0]['CloudTrailEvent']).get('userIdentity', {}).get('sessionContext', {}).get('sessionIssuer', {}).get('userName', None)
    except (IndexError, KeyError, json.JSONDecodeError):
        return None

if __name__ == "__main__":

    aws_regions = ['us-west-2', 'us-west-1', 'us-east-1', 'us-east-1', 'ap-southeast-1', 'eu-central-1', 'eu-west-2', 'eu-west-1']  
  
    aws_access_key = sys.argv[1]
    aws_secret_key = sys.argv[2]
    aws_session_token = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3].strip() else None
    
    aws_access_key2 = sys.argv[4]
    aws_secret_key2 = sys.argv[5]
    aws_session_token2 = sys.argv[6] if len(sys.argv) > 6 and sys.argv[6].strip() else None
        
    i=0
    data_array = [['SL','Snapshot ID', 'Region', 'Creator']]
    orphaned_snapshots = False
 
    html_body = '<table border="1">'
    html_body += '<tr><th colspan="{}" style="background-color: #C5D9F1; color: black; font-weight: bold; padding: 10px; font-size: 16px; ">List of Orphaned Snapshots in Different Regions</th></tr>'.format(len(data_array[0]))
    html_body += '<tr>'
    html_body += ''.join([f'<th style="background-color: #C5D9F1; color: black; font-weight: bold; padding: 10px;">{header}</th>' for header in data_array[0]])
    html_body += '</tr>'

    for aws_region in aws_regions:
        unattached_snapshots = get_amis_and_snapshots(aws_region, aws_access_key, aws_secret_key, aws_session_token)
        if unattached_snapshots:
            for snapshot_id in unattached_snapshots:
                i=i+1
                data_array.append([i, snapshot_id, aws_region, get_snapshot_creator(snapshot_id, aws_region, aws_access_key, aws_secret_key, aws_session_token)])  # Replace with actual data
                orphaned_snapshots = True

    html_body += '</tr>'
    for row in data_array[1:]:
        html_body += '<tr>'
        html_body += ''.join([f'<td style="padding-left: 20px;">{value}</td>' for value in row])
        html_body += '</tr>'
    html_body += '</table>'
        
    if orphaned_snapshots == True: 
        send_email_SES(html_body, aws_access_key2, aws_secret_key2, aws_session_token2)
    else:

        print (f"Nothing found in these regions: {aws_regions}")




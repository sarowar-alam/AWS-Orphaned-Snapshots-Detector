"""
Unit Tests for AWS Orphaned Snapshots Detector

Run tests with:
    python -m pytest test_snapshot_detector.py -v
    
Or with coverage:
    python -m pytest test_snapshot_detector.py -v --cov=Find_Orphand_Snaps_from_region_updated

Install test dependencies:
    pip install pytest pytest-cov moto boto3
"""

import unittest
from unittest.mock import patch, MagicMock, call
import json
import sys

# Import functions from main script
# Note: You may need to adjust the import based on actual module structure
try:
    from Find_Orphand_Snaps_from_region_updated import (
        get_amis_and_snapshots,
        get_snapshot_creator,
        send_email_SES
    )
except ImportError:
    # If import fails, tests will be skipped
    print("Warning: Could not import main script functions")


class TestGetAmisAndSnapshots(unittest.TestCase):
    """Test cases for get_amis_and_snapshots function."""
    
    @patch('boto3.Session')
    def test_identifies_orphaned_snapshots(self, mock_session):
        """Test that orphaned snapshots are correctly identified."""
        # Setup mock EC2 client
        mock_ec2 = MagicMock()
        mock_session.return_value.client.return_value = mock_ec2
        
        # Mock describe_images response (snapshots in use)
        mock_ec2.describe_images.return_value = {
            'Images': [
                {
                    'ImageId': 'ami-12345',
                    'BlockDeviceMappings': [
                        {'Ebs': {'SnapshotId': 'snap-inuse-1'}},
                        {'Ebs': {'SnapshotId': 'snap-inuse-2'}}
                    ]
                }
            ]
        }
        
        # Mock describe_snapshots response (all snapshots)
        mock_ec2.describe_snapshots.return_value = {
            'Snapshots': [
                {'SnapshotId': 'snap-inuse-1'},
                {'SnapshotId': 'snap-inuse-2'},
                {'SnapshotId': 'snap-orphan-1'},
                {'SnapshotId': 'snap-orphan-2'}
            ]
        }
        
        # Execute
        result = get_amis_and_snapshots('us-east-1', 'test-key', 'test-secret', 'test-token')
        
        # Verify
        self.assertEqual(result, {'snap-orphan-1', 'snap-orphan-2'})
        self.assertNotIn('snap-inuse-1', result)
        self.assertNotIn('snap-inuse-2', result)
    
    @patch('boto3.Session')
    def test_handles_empty_ami_list(self, mock_session):
        """Test handling when no AMIs exist."""
        mock_ec2 = MagicMock()
        mock_session.return_value.client.return_value = mock_ec2
        
        mock_ec2.describe_images.return_value = {'Images': []}
        mock_ec2.describe_snapshots.return_value = {
            'Snapshots': [
                {'SnapshotId': 'snap-1'},
                {'SnapshotId': 'snap-2'}
            ]
        }
        
        result = get_amis_and_snapshots('us-east-1', 'key', 'secret', None)
        
        # All snapshots should be orphaned if no AMIs exist
        self.assertEqual(result, {'snap-1', 'snap-2'})
    
    @patch('boto3.Session')
    def test_handles_empty_snapshot_list(self, mock_session):
        """Test handling when no snapshots exist."""
        mock_ec2 = MagicMock()
        mock_session.return_value.client.return_value = mock_ec2
        
        mock_ec2.describe_images.return_value = {'Images': []}
        mock_ec2.describe_snapshots.return_value = {'Snapshots': []}
        
        result = get_amis_and_snapshots('us-east-1', 'key', 'secret', None)
        
        self.assertEqual(result, set())
        self.assertEqual(len(result), 0)
    
    @patch('boto3.Session')
    def test_handles_ami_without_block_device_mappings(self, mock_session):
        """Test AMIs without BlockDeviceMappings don't cause errors."""
        mock_ec2 = MagicMock()
        mock_session.return_value.client.return_value = mock_ec2
        
        mock_ec2.describe_images.return_value = {
            'Images': [
                {'ImageId': 'ami-nobdm'}  # No BlockDeviceMappings
            ]
        }
        mock_ec2.describe_snapshots.return_value = {
            'Snapshots': [{'SnapshotId': 'snap-1'}]
        }
        
        result = get_amis_and_snapshots('us-east-1', 'key', 'secret', None)
        
        self.assertEqual(result, {'snap-1'})


class TestGetSnapshotCreator(unittest.TestCase):
    """Test cases for get_snapshot_creator function."""
    
    @patch('boto3.Session')
    def test_finds_creator_from_create_snapshot_event(self, mock_session):
        """Test finding creator from CreateSnapshot CloudTrail event."""
        mock_cloudtrail = MagicMock()
        mock_session.return_value.client.return_value = mock_cloudtrail
        
        # Mock CloudTrail response
        cloudtrail_event = {
            'userIdentity': {
                'sessionContext': {
                    'sessionIssuer': {
                        'userName': 'test-user'
                    }
                }
            }
        }
        
        mock_cloudtrail.lookup_events.return_value = {
            'Events': [
                {
                    'EventName': 'CreateSnapshot',
                    'CloudTrailEvent': json.dumps(cloudtrail_event)
                }
            ]
        }
        
        result = get_snapshot_creator('snap-123', 'us-east-1', 'key', 'secret', 'token')
        
        self.assertEqual(result, 'test-user')
    
    @patch('boto3.Session')
    def test_falls_back_to_copy_snapshot_event(self, mock_session):
        """Test fallback to CopySnapshot when CreateSnapshot not found."""
        mock_cloudtrail = MagicMock()
        mock_session.return_value.client.return_value = mock_cloudtrail
        
        cloudtrail_event = {
            'userIdentity': {
                'sessionContext': {
                    'sessionIssuer': {
                        'userName': 'copy-user'
                    }
                }
            }
        }
        
        mock_cloudtrail.lookup_events.return_value = {
            'Events': [
                {
                    'EventName': 'CopySnapshot',
                    'CloudTrailEvent': json.dumps(cloudtrail_event)
                }
            ]
        }
        
        result = get_snapshot_creator('snap-456', 'us-east-1', 'key', 'secret', None)
        
        self.assertEqual(result, 'copy-user')
    
    @patch('boto3.Session')
    def test_returns_none_when_no_events_found(self, mock_session):
        """Test None returned when no CloudTrail events exist."""
        mock_cloudtrail = MagicMock()
        mock_session.return_value.client.return_value = mock_cloudtrail
        
        mock_cloudtrail.lookup_events.return_value = {'Events': []}
        
        result = get_snapshot_creator('snap-old', 'us-east-1', 'key', 'secret', 'token')
        
        self.assertIsNone(result)
    
    @patch('boto3.Session')
    def test_handles_malformed_cloudtrail_event(self, mock_session):
        """Test handling of malformed CloudTrail event JSON."""
        mock_cloudtrail = MagicMock()
        mock_session.return_value.client.return_value = mock_cloudtrail
        
        mock_cloudtrail.lookup_events.return_value = {
            'Events': [
                {
                    'EventName': 'CreateSnapshot',
                    'CloudTrailEvent': 'invalid-json'
                }
            ]
        }
        
        result = get_snapshot_creator('snap-bad', 'us-east-1', 'key', 'secret', None)
        
        self.assertIsNone(result)


class TestSendEmailSES(unittest.TestCase):
    """Test cases for send_email_SES function."""
    
    @patch('boto3.Session')
    def test_sends_email_successfully(self, mock_session):
        """Test successful email sending."""
        mock_ses = MagicMock()
        mock_session.return_value.client.return_value = mock_ses
        
        mock_ses.send_email.return_value = {'MessageId': 'test-message-id-123'}
        
        html_body = '<html><body>Test</body></html>'
        
        # Should not raise exception
        send_email_SES(html_body, 'key', 'secret', 'token')
        
        # Verify send_email was called
        mock_ses.send_email.assert_called_once()
        
        # Verify call arguments
        call_args = mock_ses.send_email.call_args[1]
        self.assertIn('ToAddresses', call_args['Destination'])
        self.assertEqual(call_args['Message']['Body']['Html']['Data'], html_body)
    
    @patch('boto3.Session')
    @patch('builtins.print')
    def test_handles_email_sending_failure(self, mock_print, mock_session):
        """Test error handling when email sending fails."""
        mock_ses = MagicMock()
        mock_session.return_value.client.return_value = mock_ses
        
        mock_ses.send_email.side_effect = Exception("SES Error")
        
        # Should not raise exception but print error
        send_email_SES('<html></html>', 'key', 'secret', None)
        
        # Verify error was printed
        mock_print.assert_called()
        print_call_args = str(mock_print.call_args)
        self.assertIn('Email sending failed', print_call_args)


class TestIntegration(unittest.TestCase):
    """Integration tests combining multiple functions."""
    
    @patch('boto3.Session')
    def test_end_to_end_no_orphaned_snapshots(self, mock_session):
        """Test complete flow when no orphaned snapshots exist."""
        mock_ec2 = MagicMock()
        mock_session.return_value.client.return_value = mock_ec2
        
        # All snapshots are in use
        mock_ec2.describe_images.return_value = {
            'Images': [{
                'ImageId': 'ami-1',
                'BlockDeviceMappings': [
                    {'Ebs': {'SnapshotId': 'snap-1'}}
                ]
            }]
        }
        mock_ec2.describe_snapshots.return_value = {
            'Snapshots': [{'SnapshotId': 'snap-1'}]
        }
        
        result = get_amis_and_snapshots('us-east-1', 'key', 'secret', 'token')
        
        self.assertEqual(result, set())


# Performance testing (optional)
class TestPerformance(unittest.TestCase):
    """Performance and edge case tests."""
    
    @patch('boto3.Session')
    def test_handles_large_snapshot_list(self, mock_session):
        """Test performance with large number of snapshots."""
        mock_ec2 = MagicMock()
        mock_session.return_value.client.return_value = mock_ec2
        
        # Simulate 1000 snapshots
        large_snapshot_list = [
            {'SnapshotId': f'snap-{i}'} for i in range(1000)
        ]
        
        mock_ec2.describe_images.return_value = {'Images': []}
        mock_ec2.describe_snapshots.return_value = {'Snapshots': large_snapshot_list}
        
        result = get_amis_and_snapshots('us-east-1', 'key', 'secret', None)
        
        self.assertEqual(len(result), 1000)


if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)

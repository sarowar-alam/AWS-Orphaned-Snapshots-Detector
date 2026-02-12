# Contributing to AWS Orphaned Snapshots Detector

Thank you for your interest in contributing! This document provides guidelines and best practices for contributing to this project.

## Code of Conduct

- Be respectful and professional
- Focus on constructive feedback
- Help maintain a welcoming environment

## How to Contribute

### Reporting Issues

1. **Search existing issues** to avoid duplicates
2. **Provide clear description** with:
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details (Python version, OS, etc.)
   - Error messages/logs (sanitize any credentials!)

### Suggesting Features

1. Open an issue with `[FEATURE]` prefix
2. Describe the use case and business value
3. Provide examples of expected behavior
4. Consider backward compatibility

### Submitting Code Changes

#### 1. Fork and Branch

```bash
git clone <your-fork-url>
cd AWS-Orphaned-Snapshots-Detector
git checkout -b feature/your-feature-name
```

**Branch Naming**:
- `feature/` - New features
- `bugfix/` - Bug fixes
- `hotfix/` - Urgent production fixes
- `docs/` - Documentation updates

#### 2. Make Changes

**Code Style**:
- Follow PEP 8 for Python code
- Use meaningful variable names
- Add docstrings to functions
- Keep functions focused (single responsibility)

**Example**:
```python
def get_snapshot_creator(snapshot_id, region, aws_access_key, aws_secret_key, aws_session_token):
    """
    Retrieve the creator of a snapshot from CloudTrail events.
    
    Args:
        snapshot_id (str): The snapshot ID to look up
        region (str): AWS region where snapshot exists
        aws_access_key (str): AWS access key with CloudTrail permissions
        aws_secret_key (str): AWS secret key
        aws_session_token (str): AWS session token (or None)
        
    Returns:
        str: Username of creator, or None if not found
        
    Note:
        CloudTrail events are typically retained for 90 days.
        Older snapshots may return None.
    """
    # Implementation...
```

#### 3. Add Tests

**For new functions**, add unit tests:

```python
# test_snapshot_detector.py
import unittest
from unittest.mock import patch, MagicMock

class TestNewFunction(unittest.TestCase):
    def test_happy_path(self):
        # Test normal operation
        pass
    
    def test_error_handling(self):
        # Test error cases
        pass
```

Run tests:
```bash
python -m pytest test_snapshot_detector.py -v
```

#### 4. Update Documentation

- Update README.md if adding features
- Add comments for complex logic
- Update CHANGELOG.md

#### 5. Commit

**Commit Message Format**:
```
<type>: <subject>

<body>

<footer>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `style`: Formatting changes
- `refactor`: Code restructuring
- `test`: Adding tests
- `chore`: Maintenance tasks

**Example**:
```bash
git commit -m "feat: Add Slack notification support

Adds optional Slack webhook integration for real-time alerts
when orphaned snapshots are detected.

Closes #42"
```

#### 6. Push and Create Pull Request

```bash
git push origin feature/your-feature-name
```

**PR Description Template**:
```markdown
## Description
Brief description of changes

## Motivation
Why is this change needed?

## Changes
- Added X
- Modified Y
- Fixed Z

## Testing
How was this tested?

## Checklist
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] No credentials in code
- [ ] Backward compatible
```

## Development Setup

### 1. Clone Repository
```bash
git clone <repository-url>
cd AWS-Orphaned-Snapshots-Detector
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
pip install pylint black pytest  # Development tools
```

### 4. Configure Pre-commit Hooks (Optional)
```bash
# Install pre-commit
pip install pre-commit

# Create .pre-commit-config.yaml
# (See example below)

# Install hooks
pre-commit install
```

**Example `.pre-commit-config.yaml`**:
```yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.1.0
    hooks:
      - id: black
        language_version: python3.9
  
  - repo: https://github.com/PyCQA/pylint
    rev: v2.15.0
    hooks:
      - id: pylint
        args: [--max-line-length=120]
```

## Code Review Process

1. **Automated Checks**: PR must pass CI/CD checks
2. **Peer Review**: At least one approval required
3. **Testing**: Reviewers should test changes locally when possible
4. **Merge**: Squash and merge to keep clean history

## Release Process

1. **Version Bump**: Update version in relevant files
2. **CHANGELOG**: Document all changes since last release
3. **Tag**: Create git tag: `v1.2.3`
4. **Deploy**: Merge to `main` triggers deployment

## Security Guidelines

### CRITICAL: Never Commit Credentials

**Before committing**:
```bash
# Check for sensitive data
git diff

# Use git-secrets (recommended)
git secrets --scan
```

**If credentials accidentally committed**:
1. Immediately rotate credentials
2. Use `git-filter-branch` or BFG Repo-Cleaner
3. Force push to rewrite history
4. Notify security team

### Code Security Best Practices

- ✅ Use IAM roles, not hardcoded keys
- ✅ Validate all user inputs
- ✅ Use least privilege permissions
- ✅ Log security-relevant events
- ❌ Never log credentials
- ❌ Don't use `eval()` on user input
- ❌ Avoid broad IAM permissions

## Testing Guidelines

### Test Coverage Expectations

- **Critical paths**: 100% coverage
- **Error handling**: Test all exception branches
- **Edge cases**: Empty lists, None values, API failures

### Writing Good Tests

**DO**:
```python
def test_get_amis_handles_empty_response(self):
    """Test that empty AMI response is handled correctly."""
    with patch('boto3.Session') as mock_session:
        mock_ec2 = MagicMock()
        mock_ec2.describe_images.return_value = {'Images': []}
        mock_session.return_value.client.return_value = mock_ec2
        
        result = get_amis_and_snapshots('us-east-1', 'key', 'secret', None)
        
        self.assertIsInstance(result, set)
        self.assertEqual(len(result), 0)
```

**DON'T**:
```python
def test_something(self):
    # Vague test that doesn't verify specific behavior
    result = some_function()
    assert result  # What is being tested?
```

## Questions?

- Open an issue with `[QUESTION]` prefix
- Contact: devops@example.com

---

Thank you for contributing! 🎉

---

## 🧑‍💻 Author

*Md. Sarowar Alam*  
Lead DevOps Engineer, Hogarth Worldwide  
📧 Email: sarowar@hotmail.com  
🔗 LinkedIn: https://www.linkedin.com/in/sarowar/

---

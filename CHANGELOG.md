# Changelog

All notable changes to the AWS Orphaned Snapshots Detector will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- Slack webhook integration for real-time notifications
- Cost calculation for orphaned snapshots
- Support for cross-account snapshot detection
- Lambda-based serverless execution option
- Support for additional AWS regions (Asia Pacific, Middle East)

---

## [1.0.0] - 2026-02-12

### Added
- Initial production release
- Multi-region EBS snapshot scanning (8 regions)
- CloudTrail integration for snapshot creator attribution
- HTML email reports via AWS SES
- Jenkins pipeline for automated execution
- Dual IAM role pattern for security isolation
- Comprehensive README and onboarding documentation
- Local testing capability with `local_run.py`
- Unit test framework structure

### Security
- Temporary credential support via AWS STS AssumeRole
- No hardcoded credentials in codebase
- Least privilege IAM permissions
- Credential cleanup in pipeline post-actions

### Known Limitations
- CloudTrail data limited to 90-day retention
- Sequential region scanning (not parallelized)
- Windows-only pipeline (uses `.bat` commands)
- SES email sending requires manual verification of recipients

---

## [0.2.0] - 2026-01-15 (Beta)

### Added
- CloudTrail lookup for snapshot creator identification
- Multiple AWS region support
- HTML email formatting with styled tables

### Changed
- Refactored credential handling to use AssumeRole
- Improved error handling in Jenkins pipeline
- Updated to boto3 1.26.0

### Fixed
- Issue where AMI snapshots were incorrectly flagged as orphaned
- Email sending failures due to unverified SES addresses
- Pipeline timeout for large AWS accounts

---

## [0.1.0] - 2025-12-01 (Alpha)

### Added
- Basic snapshot detection in single region (us-east-1)
- Simple text email notifications
- Manual execution script
- Proof of concept implementation

---

## Version History Summary

| Version | Date | Status | Key Features |
|---------|------|--------|--------------|
| 1.0.0 | 2026-02-12 | Production | Multi-region, CloudTrail, CI/CD pipeline |
| 0.2.0 | 2026-01-15 | Beta | Creator attribution, HTML emails |
| 0.1.0 | 2025-12-01 | Alpha | Basic detection, POC |

---

## How to Read This Changelog

- **Added**: New features
- **Changed**: Changes to existing functionality
- **Deprecated**: Soon-to-be removed features
- **Removed**: Removed features
- **Fixed**: Bug fixes
- **Security**: Security improvements or vulnerability fixes

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on proposing changes and updating this changelog.

When releasing a new version:
1. Move items from `[Unreleased]` to new version section
2. Update version number and date
3. Create git tag matching version
4. Update README.md version references

---

## 🧑‍💻 Author

*Md. Sarowar Alam*  
Lead DevOps Engineer, Hogarth Worldwide  
📧 Email: sarowar@hotmail.com  
🔗 LinkedIn: https://www.linkedin.com/in/sarowar/

---

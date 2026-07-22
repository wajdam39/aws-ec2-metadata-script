# EC2 Metadata & S3 Uploader Script

Python script to collect running EC2 instance metadata (IMDSv2), parse local OS users/distribution details, and upload the formatted output directly to Amazon S3.

## Features
- IMDSv2 Token authentication
- Metadata retrieval (Instance ID, Public/Private IP, Security Groups)
- System inspection (`/etc/os-release`, `/etc/passwd`)
- Automatic upload via `boto3` AWS SDK

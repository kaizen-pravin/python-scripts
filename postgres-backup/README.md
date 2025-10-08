# PostgreSQL Backup Scripts with S3 Upload

A comprehensive PostgreSQL backup solution with S3 upload functionality, organized with separate configuration files for better maintainability. This solution provides two main scripts: one for individual database backup and another for backing up all databases.

## Features

- **Two Backup Scripts**: Individual database backup and all databases backup
- **S3 Integration**: Automatic upload to Amazon S3 with configurable storage classes
- **Flexible Configuration**: Environment-based configuration with separate config files
- **Multiple Backup Formats**: Support for custom, plain, directory, and tar formats
- **Compression**: Built-in gzip and bzip2 compression support
- **Parallel Processing**: Multi-threaded backup for all databases script
- **Retention Management**: Automatic cleanup of old backups (local and S3)
- **Comprehensive Logging**: Detailed logging with rotation and error tracking
- **Backup Verification**: Integrity checking for backup files
- **Error Handling**: Robust error handling and recovery

## File Structure

```
postgres-backup/
├── config.py                 # Main configuration file
├── backup_utils.py           # Database backup utilities
├── s3_utils.py              # S3 upload/download utilities
├── logging_config.py        # Advanced logging configuration
├── backup_single_db.py      # Individual database backup script
├── backup_all_dbs.py        # All databases backup script
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variables example
└── README.md               # This file
```

## Installation

1. **Clone or download the scripts** to your desired directory
2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Install PostgreSQL client tools** (pg_dump, pg_restore, psql)
4. **Configure environment variables** (see Configuration section)

## Configuration

### Environment Variables

Create a `.env` file or set the following environment variables:

```bash
# Database Configuration
export PGHOST=localhost
export PGPORT=5432
export PGUSER=postgres
export PGPASSWORD=your_password
export PG_BACKUP_DIR=/tmp/postgres_backups
export PG_DUMP_PATH=pg_dump
export PG_RESTORE_PATH=pg_restore
export PSQL_PATH=psql

# S3 Configuration
export S3_BUCKET_NAME=your-backup-bucket
export S3_REGION=us-east-1
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export S3_PREFIX=postgres-backups
export S3_STORAGE_CLASS=STANDARD_IA

# Backup Configuration
export BACKUP_COMPRESSION=gzip
export BACKUP_FORMAT=custom
export BACKUP_INCLUDE_SCHEMA=true
export BACKUP_INCLUDE_DATA=true
export BACKUP_INCLUDE_BLOBS=true
export BACKUP_EXCLUDE_TABLES=
export BACKUP_RETENTION_DAYS=30
export BACKUP_PARALLEL_JOBS=4

# Logging Configuration
export LOG_LEVEL=INFO
export LOG_FILE=/var/log/postgres_backup.log
export LOG_MAX_SIZE=10485760
export LOG_BACKUP_COUNT=5

# Optional: Notifications
export NOTIFICATIONS_ENABLED=false
export EMAIL_SMTP_SERVER=
export EMAIL_SMTP_PORT=587
export EMAIL_USERNAME=
export EMAIL_PASSWORD=
export EMAIL_FROM=
export EMAIL_TO=
export SLACK_WEBHOOK_URL=
```

### Configuration Files

The main configuration is in `config.py` and can be customized by modifying the default values or using environment variables.

## Usage

### Individual Database Backup

Backup a single database:

```bash
# Basic backup
python backup_single_db.py my_database

# Full backup with S3 upload
python backup_single_db.py my_database --backup-type full

# Schema-only backup (no data)
python backup_single_db.py my_database --backup-type schema_only

# Data-only backup (no schema)
python backup_single_db.py my_database --backup-type data_only

# Local backup only (no S3 upload)
python backup_single_db.py my_database --no-s3

# Skip compression
python backup_single_db.py my_database --no-compress

# Clean up old backups after successful backup
python backup_single_db.py my_database --cleanup

# Verbose logging
python backup_single_db.py my_database --verbose
```

### All Databases Backup

Backup all databases:

```bash
# Backup all databases
python backup_all_dbs.py

# Backup with specific type
python backup_all_dbs.py --backup-type full

# Parallel backup with 4 processes
python backup_all_dbs.py --parallel 4

# Exclude specific databases
python backup_all_dbs.py --exclude-dbs template0 template1

# Backup only specific databases
python backup_all_dbs.py --include-dbs mydb1 mydb2

# Local backup only
python backup_all_dbs.py --no-s3

# Clean up old backups
python backup_all_dbs.py --cleanup

# Verbose logging
python backup_all_dbs.py --verbose
```

## Backup Formats

The scripts support multiple PostgreSQL backup formats:

- **Custom** (default): Binary format, fastest restore, supports parallel jobs
- **Plain**: SQL text format, human-readable, slower but portable
- **Directory**: Directory format, supports parallel jobs, good for large databases
- **Tar**: Tar archive format, single file output

## Compression

Supported compression methods:

- **gzip** (default): Good balance of speed and compression
- **bzip2**: Better compression, slower
- **none**: No compression

## S3 Storage Classes

Configure S3 storage class for cost optimization:

- **STANDARD**: Frequently accessed data
- **STANDARD_IA**: Infrequently accessed data (default)
- **GLACIER**: Long-term archival
- **DEEP_ARCHIVE**: Lowest cost for long-term archival

## Logging

The scripts provide comprehensive logging:

- **Console output**: Real-time progress and status
- **File logging**: Detailed logs with rotation
- **Error logging**: Separate error log file
- **Structured logging**: Easy to parse and monitor

Log files are automatically rotated when they reach the configured size limit.

## Monitoring and Alerts

### Log Monitoring

Monitor the log files for backup status:

```bash
# Monitor real-time logs
tail -f /var/log/postgres_backup.log

# Check for errors
grep ERROR /var/log/postgres_backup.log

# Check backup completion
grep "BACKUP COMPLETED" /var/log/postgres_backup.log
```

### S3 Monitoring

Check S3 backup status:

```bash
# List backups in S3
aws s3 ls s3://your-backup-bucket/postgres-backups/ --recursive

# Check backup metadata
aws s3api head-object --bucket your-backup-bucket --key postgres-backups/2024/01/15/mydb_full_20240115_120000.dump.gz
```

## Automation

### Cron Jobs

Set up automated backups using cron:

```bash
# Edit crontab
crontab -e

# Daily backup at 2 AM
0 2 * * * /usr/bin/python3 /path/to/backup_all_dbs.py --cleanup

# Weekly full backup on Sunday at 1 AM
0 1 * * 0 /usr/bin/python3 /path/to/backup_all_dbs.py --backup-type full --cleanup

# Individual database backup every 6 hours
0 */6 * * * /usr/bin/python3 /path/to/backup_single_db.py critical_db --cleanup
```

### Systemd Service

Create a systemd service for managed backups:

```ini
[Unit]
Description=PostgreSQL Backup Service
After=postgresql.service

[Service]
Type=oneshot
User=postgres
WorkingDirectory=/opt/postgres-backup
ExecStart=/usr/bin/python3 /opt/postgres-backup/backup_all_dbs.py --cleanup
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

## Troubleshooting

### Common Issues

1. **Permission Denied**:
   - Ensure the backup user has access to PostgreSQL
   - Check file permissions for backup directory
   - Verify S3 credentials and permissions

2. **Connection Failed**:
   - Check PostgreSQL is running
   - Verify connection parameters
   - Test with psql command

3. **S3 Upload Failed**:
   - Verify AWS credentials
   - Check S3 bucket permissions
   - Ensure network connectivity

4. **Backup Verification Failed**:
   - Check if pg_restore is available
   - Verify backup file integrity
   - Check disk space

### Debug Mode

Enable verbose logging for troubleshooting:

```bash
python backup_single_db.py my_database --verbose
```

### Test Connections

Test database and S3 connections:

```python
from backup_utils import DatabaseManager
from s3_utils import S3Manager

# Test database connection
db = DatabaseManager()
print("Database connection:", db.test_connection())

# Test S3 connection
s3 = S3Manager()
print("S3 connection:", s3.test_connection())
```

## Security Considerations

1. **Credentials**: Store sensitive credentials in environment variables or secure key management
2. **Network**: Use VPC endpoints for S3 access when possible
3. **Encryption**: Enable S3 server-side encryption
4. **Access Control**: Use IAM roles with minimal required permissions
5. **Backup Encryption**: Consider encrypting backup files before S3 upload

## Performance Optimization

1. **Parallel Processing**: Use appropriate parallel job count based on system resources
2. **Compression**: Choose compression method based on speed vs. size requirements
3. **Storage Class**: Use appropriate S3 storage class for cost optimization
4. **Network**: Ensure good network connectivity to S3
5. **Disk I/O**: Use fast storage for backup directory

## License

This project is provided as-is for educational and production use. Please review and test thoroughly before using in production environments.

## Support

For issues and questions:
1. Check the logs for error messages
2. Verify configuration settings
3. Test individual components (database connection, S3 access)
4. Review PostgreSQL and AWS documentation

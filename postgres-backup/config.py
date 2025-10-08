"""
PostgreSQL Backup Configuration
Configuration file for PostgreSQL backup scripts with S3 upload functionality
"""

import os
from datetime import datetime

# Database Configuration
DB_CONFIG = {
    'host': os.getenv('PGHOST', 'localhost'),
    'port': os.getenv('PGPORT', '5432'),
    'username': os.getenv('PGUSER', 'postgres'),
    'password': os.getenv('PGPASSWORD', ''),
    'backup_dir': os.getenv('PG_BACKUP_DIR', '/tmp/postgres_backups'),
    'pg_dump_path': os.getenv('PG_DUMP_PATH', 'pg_dump'),
    'pg_restore_path': os.getenv('PG_RESTORE_PATH', 'pg_restore'),
    'psql_path': os.getenv('PSQL_PATH', 'psql')
}

# S3 Configuration
S3_CONFIG = {
    'bucket_name': os.getenv('S3_BUCKET_NAME', 'postgres-backups'),
    'region': os.getenv('S3_REGION', 'us-east-1'),
    'access_key_id': os.getenv('AWS_ACCESS_KEY_ID', ''),
    'secret_access_key': os.getenv('AWS_SECRET_ACCESS_KEY', ''),
    's3_prefix': os.getenv('S3_PREFIX', 'postgres-backups'),
    'storage_class': os.getenv('S3_STORAGE_CLASS', 'STANDARD_IA')  # STANDARD, STANDARD_IA, GLACIER, DEEP_ARCHIVE
}

# Backup Configuration
BACKUP_CONFIG = {
    'compression': os.getenv('BACKUP_COMPRESSION', 'gzip'),  # gzip, bzip2, none
    'format': os.getenv('BACKUP_FORMAT', 'custom'),  # custom, plain, directory, tar
    'include_schema': os.getenv('BACKUP_INCLUDE_SCHEMA', 'true').lower() == 'true',
    'include_data': os.getenv('BACKUP_INCLUDE_DATA', 'true').lower() == 'true',
    'include_blobs': os.getenv('BACKUP_INCLUDE_BLOBS', 'true').lower() == 'true',
    'exclude_tables': os.getenv('BACKUP_EXCLUDE_TABLES', '').split(',') if os.getenv('BACKUP_EXCLUDE_TABLES') else [],
    'retention_days': int(os.getenv('BACKUP_RETENTION_DAYS', '30')),
    'parallel_jobs': int(os.getenv('BACKUP_PARALLEL_JOBS', '4'))
}

# Logging Configuration
LOG_CONFIG = {
    'level': os.getenv('LOG_LEVEL', 'INFO'),
    'file': os.getenv('LOG_FILE', '/var/log/postgres_backup.log'),
    'max_size': int(os.getenv('LOG_MAX_SIZE', '10485760')),  # 10MB
    'backup_count': int(os.getenv('LOG_BACKUP_COUNT', '5')),
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
}

# Notification Configuration (optional)
NOTIFICATION_CONFIG = {
    'enabled': os.getenv('NOTIFICATIONS_ENABLED', 'false').lower() == 'true',
    'email_smtp_server': os.getenv('EMAIL_SMTP_SERVER', ''),
    'email_smtp_port': int(os.getenv('EMAIL_SMTP_PORT', '587')),
    'email_username': os.getenv('EMAIL_USERNAME', ''),
    'email_password': os.getenv('EMAIL_PASSWORD', ''),
    'email_from': os.getenv('EMAIL_FROM', ''),
    'email_to': os.getenv('EMAIL_TO', '').split(',') if os.getenv('EMAIL_TO') else [],
    'slack_webhook_url': os.getenv('SLACK_WEBHOOK_URL', '')
}

# Backup file naming pattern
def get_backup_filename(database_name, backup_type='full'):
    """Generate backup filename with timestamp"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{database_name}_{backup_type}_{timestamp}"

# S3 key pattern
def get_s3_key(database_name, backup_type='full', filename=None):
    """Generate S3 key for backup file"""
    if filename is None:
        filename = get_backup_filename(database_name, backup_type)
    
    timestamp = datetime.now().strftime('%Y/%m/%d')
    return f"{S3_CONFIG['s3_prefix']}/{timestamp}/{filename}"

# Validate configuration
def validate_config():
    """Validate that all required configuration is present"""
    errors = []
    
    # Check database config
    if not DB_CONFIG['password']:
        errors.append("Database password is required (set PGPASSWORD environment variable)")
    
    # Check S3 config
    if not S3_CONFIG['access_key_id']:
        errors.append("AWS Access Key ID is required (set AWS_ACCESS_KEY_ID environment variable)")
    
    if not S3_CONFIG['secret_access_key']:
        errors.append("AWS Secret Access Key is required (set AWS_SECRET_ACCESS_KEY environment variable)")
    
    if not S3_CONFIG['bucket_name']:
        errors.append("S3 bucket name is required (set S3_BUCKET_NAME environment variable)")
    
    return errors

"""
S3 Utility Functions for PostgreSQL Backup
Handles S3 upload, download, and management operations
"""

import boto3
import os
import logging
from botocore.exceptions import ClientError, NoCredentialsError
from config import S3_CONFIG, LOG_CONFIG
from datetime import datetime, timedelta

# Setup logging
logger = logging.getLogger(__name__)

class S3Manager:
    def __init__(self):
        """Initialize S3 client with configuration"""
        try:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=S3_CONFIG['access_key_id'],
                aws_secret_access_key=S3_CONFIG['secret_access_key'],
                region_name=S3_CONFIG['region']
            )
            self.bucket_name = S3_CONFIG['bucket_name']
            logger.info(f"S3 client initialized for bucket: {self.bucket_name}")
        except NoCredentialsError:
            logger.error("AWS credentials not found")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {str(e)}")
            raise

    def upload_file(self, local_file_path, s3_key, metadata=None):
        """
        Upload a file to S3
        
        Args:
            local_file_path (str): Path to local file
            s3_key (str): S3 key for the file
            metadata (dict): Optional metadata for the file
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if not os.path.exists(local_file_path):
                logger.error(f"Local file not found: {local_file_path}")
                return False
            
            file_size = os.path.getsize(local_file_path)
            logger.info(f"Uploading {local_file_path} to s3://{self.bucket_name}/{s3_key} ({file_size} bytes)")
            
            # Prepare upload arguments
            upload_args = {
                'Bucket': self.bucket_name,
                'Key': s3_key,
                'StorageClass': S3_CONFIG['storage_class']
            }
            
            if metadata:
                upload_args['Metadata'] = metadata
            
            # Upload file
            self.s3_client.upload_file(local_file_path, self.bucket_name, s3_key, ExtraArgs=upload_args)
            
            logger.info(f"Successfully uploaded {s3_key}")
            return True
            
        except FileNotFoundError:
            logger.error(f"File not found: {local_file_path}")
            return False
        except ClientError as e:
            logger.error(f"AWS S3 error: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during upload: {str(e)}")
            return False

    def download_file(self, s3_key, local_file_path):
        """
        Download a file from S3
        
        Args:
            s3_key (str): S3 key for the file
            local_file_path (str): Local path to save the file
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            logger.info(f"Downloading s3://{self.bucket_name}/{s3_key} to {local_file_path}")
            
            self.s3_client.download_file(self.bucket_name, s3_key, local_file_path)
            
            logger.info(f"Successfully downloaded {s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"AWS S3 error: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during download: {str(e)}")
            return False

    def list_backups(self, database_name=None, prefix=None):
        """
        List backup files in S3
        
        Args:
            database_name (str): Filter by database name
            prefix (str): S3 prefix to search
        
        Returns:
            list: List of backup objects
        """
        try:
            if prefix is None:
                prefix = S3_CONFIG['s3_prefix']
            
            if database_name:
                prefix = f"{prefix}/{database_name}"
            
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )
            
            backups = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    backups.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'],
                        'storage_class': obj.get('StorageClass', 'STANDARD')
                    })
            
            logger.info(f"Found {len(backups)} backup files")
            return backups
            
        except ClientError as e:
            logger.error(f"AWS S3 error: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error listing backups: {str(e)}")
            return []

    def delete_old_backups(self, database_name, retention_days):
        """
        Delete old backup files based on retention policy
        
        Args:
            database_name (str): Database name to clean up
            retention_days (int): Number of days to retain backups
        
        Returns:
            int: Number of files deleted
        """
        try:
            backups = self.list_backups(database_name)
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            
            deleted_count = 0
            for backup in backups:
                if backup['last_modified'].replace(tzinfo=None) < cutoff_date:
                    try:
                        self.s3_client.delete_object(
                            Bucket=self.bucket_name,
                            Key=backup['key']
                        )
                        logger.info(f"Deleted old backup: {backup['key']}")
                        deleted_count += 1
                    except ClientError as e:
                        logger.error(f"Failed to delete {backup['key']}: {str(e)}")
            
            logger.info(f"Deleted {deleted_count} old backup files")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error deleting old backups: {str(e)}")
            return 0

    def get_backup_info(self, s3_key):
        """
        Get information about a specific backup file
        
        Args:
            s3_key (str): S3 key for the backup file
        
        Returns:
            dict: Backup information or None if not found
        """
        try:
            response = self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            return {
                'key': s3_key,
                'size': response['ContentLength'],
                'last_modified': response['LastModified'],
                'storage_class': response.get('StorageClass', 'STANDARD'),
                'metadata': response.get('Metadata', {})
            }
            
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                logger.warning(f"Backup not found: {s3_key}")
            else:
                logger.error(f"AWS S3 error: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error getting backup info: {str(e)}")
            return None

    def test_connection(self):
        """
        Test S3 connection and permissions
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            # Try to list objects in the bucket
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info("S3 connection test successful")
            return True
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                logger.error(f"S3 bucket not found: {self.bucket_name}")
            elif error_code == '403':
                logger.error(f"Access denied to S3 bucket: {self.bucket_name}")
            else:
                logger.error(f"S3 error: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"S3 connection test failed: {str(e)}")
            return False

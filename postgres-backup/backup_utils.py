"""
PostgreSQL Backup Utility Functions
Common utilities for database backup operations
"""

import os
import subprocess
import logging
import gzip
import bz2
from datetime import datetime
from config import DB_CONFIG, BACKUP_CONFIG, LOG_CONFIG

# Setup logging
logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        """Initialize database manager with configuration"""
        self.host = DB_CONFIG['host']
        self.port = DB_CONFIG['port']
        self.username = DB_CONFIG['username']
        self.password = DB_CONFIG['password']
        self.backup_dir = DB_CONFIG['backup_dir']
        self.pg_dump_path = DB_CONFIG['pg_dump_path']
        self.psql_path = DB_CONFIG['psql_path']
        
        # Ensure backup directory exists
        os.makedirs(self.backup_dir, exist_ok=True)

    def test_connection(self):
        """
        Test PostgreSQL connection
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            cmd = [
                self.psql_path,
                '-h', self.host,
                '-p', str(self.port),
                '-U', self.username,
                '-d', 'postgres',  # Connect to default database
                '-c', 'SELECT version();'
            ]
            
            env = os.environ.copy()
            env['PGPASSWORD'] = self.password
            
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                logger.info("PostgreSQL connection test successful")
                return True
            else:
                logger.error(f"PostgreSQL connection failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("PostgreSQL connection test timed out")
            return False
        except Exception as e:
            logger.error(f"PostgreSQL connection test failed: {str(e)}")
            return False

    def get_databases(self):
        """
        Get list of all databases
        
        Returns:
            list: List of database names
        """
        try:
            cmd = [
                self.psql_path,
                '-h', self.host,
                '-p', str(self.port),
                '-U', self.username,
                '-d', 'postgres',
                '-t', '-c', "SELECT datname FROM pg_database WHERE datistemplate = false;"
            ]
            
            env = os.environ.copy()
            env['PGPASSWORD'] = self.password
            
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                databases = [db.strip() for db in result.stdout.strip().split('\n') if db.strip()]
                logger.info(f"Found {len(databases)} databases: {', '.join(databases)}")
                return databases
            else:
                logger.error(f"Failed to get database list: {result.stderr}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting database list: {str(e)}")
            return []

    def create_backup(self, database_name, backup_file_path, backup_type='full'):
        """
        Create a PostgreSQL backup
        
        Args:
            database_name (str): Name of database to backup
            backup_file_path (str): Path for backup file
            backup_type (str): Type of backup (full, schema_only, data_only)
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Build pg_dump command
            cmd = [
                self.pg_dump_path,
                '-h', self.host,
                '-p', str(self.port),
                '-U', self.username,
                '-d', database_name,
                '--no-password',
                '--verbose'
            ]
            
            # Add format options
            if BACKUP_CONFIG['format'] == 'custom':
                cmd.extend(['-F', 'c'])
            elif BACKUP_CONFIG['format'] == 'plain':
                cmd.extend(['-F', 'p'])
            elif BACKUP_CONFIG['format'] == 'directory':
                cmd.extend(['-F', 'd'])
            elif BACKUP_CONFIG['format'] == 'tar':
                cmd.extend(['-F', 't'])
            
            # Add content options
            if backup_type == 'schema_only':
                cmd.append('--schema-only')
            elif backup_type == 'data_only':
                cmd.append('--data-only')
            
            # Add blob options
            if not BACKUP_CONFIG['include_blobs']:
                cmd.append('--no-blobs')
            
            # Add exclude tables
            for table in BACKUP_CONFIG['exclude_tables']:
                if table.strip():
                    cmd.extend(['--exclude-table', table.strip()])
            
            # Add parallel jobs
            if BACKUP_CONFIG['format'] in ['directory', 'tar']:
                cmd.extend(['-j', str(BACKUP_CONFIG['parallel_jobs'])])
            
            # Add output file
            cmd.extend(['-f', backup_file_path])
            
            logger.info(f"Creating backup for database '{database_name}' to '{backup_file_path}'")
            logger.debug(f"Command: {' '.join(cmd)}")
            
            # Set environment
            env = os.environ.copy()
            env['PGPASSWORD'] = self.password
            
            # Run backup
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour timeout
            )
            
            if result.returncode == 0:
                file_size = os.path.getsize(backup_file_path)
                logger.info(f"Backup completed successfully: {file_size} bytes")
                return True
            else:
                logger.error(f"Backup failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Backup operation timed out")
            return False
        except Exception as e:
            logger.error(f"Backup operation failed: {str(e)}")
            return False

    def compress_backup(self, backup_file_path, compression_type=None):
        """
        Compress backup file
        
        Args:
            backup_file_path (str): Path to backup file
            compression_type (str): Type of compression (gzip, bzip2, none)
        
        Returns:
            str: Path to compressed file, or original path if no compression
        """
        if compression_type is None:
            compression_type = BACKUP_CONFIG['compression']
        
        if compression_type == 'none':
            return backup_file_path
        
        compressed_file = f"{backup_file_path}.{compression_type}"
        
        try:
            logger.info(f"Compressing backup file: {compression_type}")
            
            if compression_type == 'gzip':
                with open(backup_file_path, 'rb') as f_in:
                    with gzip.open(compressed_file, 'wb') as f_out:
                        f_out.writelines(f_in)
            elif compression_type == 'bzip2':
                with open(backup_file_path, 'rb') as f_in:
                    with bz2.open(compressed_file, 'wb') as f_out:
                        f_out.writelines(f_in)
            else:
                logger.warning(f"Unknown compression type: {compression_type}")
                return backup_file_path
            
            # Remove original file
            os.remove(backup_file_path)
            
            # Get compressed file size
            compressed_size = os.path.getsize(compressed_file)
            logger.info(f"Compression completed: {compressed_size} bytes")
            
            return compressed_file
            
        except Exception as e:
            logger.error(f"Compression failed: {str(e)}")
            return backup_file_path

    def verify_backup(self, backup_file_path):
        """
        Verify backup file integrity
        
        Args:
            backup_file_path (str): Path to backup file
        
        Returns:
            bool: True if backup is valid, False otherwise
        """
        try:
            if not os.path.exists(backup_file_path):
                logger.error(f"Backup file not found: {backup_file_path}")
                return False
            
            file_size = os.path.getsize(backup_file_path)
            if file_size == 0:
                logger.error("Backup file is empty")
                return False
            
            # For custom format, we can use pg_restore to verify
            if backup_file_path.endswith('.dump') or BACKUP_CONFIG['format'] == 'custom':
                cmd = [
                    'pg_restore',
                    '--list',
                    backup_file_path
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                if result.returncode == 0:
                    logger.info("Backup file verification successful")
                    return True
                else:
                    logger.error(f"Backup file verification failed: {result.stderr}")
                    return False
            else:
                # For other formats, just check if file exists and has content
                logger.info("Backup file verification completed (basic check)")
                return True
                
        except Exception as e:
            logger.error(f"Backup verification failed: {str(e)}")
            return False

    def cleanup_old_backups(self, backup_dir, retention_days):
        """
        Clean up old backup files from local directory
        
        Args:
            backup_dir (str): Directory containing backup files
            retention_days (int): Number of days to retain backups
        
        Returns:
            int: Number of files deleted
        """
        try:
            from datetime import datetime, timedelta
            
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            deleted_count = 0
            
            for filename in os.listdir(backup_dir):
                file_path = os.path.join(backup_dir, filename)
                
                if os.path.isfile(file_path):
                    file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                    
                    if file_time < cutoff_date:
                        try:
                            os.remove(file_path)
                            logger.info(f"Deleted old backup: {filename}")
                            deleted_count += 1
                        except Exception as e:
                            logger.error(f"Failed to delete {filename}: {str(e)}")
            
            logger.info(f"Cleaned up {deleted_count} old backup files")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up old backups: {str(e)}")
            return 0

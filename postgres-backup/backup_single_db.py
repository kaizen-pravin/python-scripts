#!/usr/bin/env python3
"""
PostgreSQL Single Database Backup Script
Backs up a single PostgreSQL database and uploads to S3
"""

import os
import sys
import argparse
import logging
from datetime import datetime
from config import DB_CONFIG, BACKUP_CONFIG, LOG_CONFIG, get_backup_filename, get_s3_key, validate_config
from backup_utils import DatabaseManager
from s3_utils import S3Manager

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, LOG_CONFIG['level']),
        format=LOG_CONFIG['format'],
        handlers=[
            logging.FileHandler(LOG_CONFIG['file']),
            logging.StreamHandler(sys.stdout)
        ]
    )

def main():
    """Main backup function"""
    parser = argparse.ArgumentParser(description='PostgreSQL Single Database Backup')
    parser.add_argument('database', help='Database name to backup')
    parser.add_argument('--backup-type', choices=['full', 'schema_only', 'data_only'], 
                       default='full', help='Type of backup to perform')
    parser.add_argument('--no-s3', action='store_true', 
                       help='Skip S3 upload (local backup only)')
    parser.add_argument('--no-compress', action='store_true', 
                       help='Skip compression')
    parser.add_argument('--verify-only', action='store_true', 
                       help='Only verify existing backup, do not create new one')
    parser.add_argument('--cleanup', action='store_true', 
                       help='Clean up old backups after successful backup')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    logger.info(f"Starting backup for database: {args.database}")
    logger.info(f"Backup type: {args.backup_type}")
    
    # Validate configuration
    config_errors = validate_config()
    if config_errors:
        logger.error("Configuration validation failed:")
        for error in config_errors:
            logger.error(f"  - {error}")
        sys.exit(1)
    
    try:
        # Initialize managers
        db_manager = DatabaseManager()
        s3_manager = S3Manager() if not args.no_s3 else None
        
        # Test connections
        logger.info("Testing database connection...")
        if not db_manager.test_connection():
            logger.error("Database connection failed")
            sys.exit(1)
        
        if s3_manager:
            logger.info("Testing S3 connection...")
            if not s3_manager.test_connection():
                logger.error("S3 connection failed")
                sys.exit(1)
        
        # Check if database exists
        databases = db_manager.get_databases()
        if args.database not in databases:
            logger.error(f"Database '{args.database}' not found")
            logger.info(f"Available databases: {', '.join(databases)}")
            sys.exit(1)
        
        # Generate backup filename
        backup_filename = get_backup_filename(args.database, args.backup_type)
        backup_file_path = os.path.join(DB_CONFIG['backup_dir'], backup_filename)
        
        # Add appropriate extension based on format
        if BACKUP_CONFIG['format'] == 'custom':
            backup_file_path += '.dump'
        elif BACKUP_CONFIG['format'] == 'plain':
            backup_file_path += '.sql'
        elif BACKUP_CONFIG['format'] == 'directory':
            backup_file_path += '_dir'
        elif BACKUP_CONFIG['format'] == 'tar':
            backup_file_path += '.tar'
        
        logger.info(f"Backup file: {backup_file_path}")
        
        # Create backup
        logger.info("Creating database backup...")
        start_time = datetime.now()
        
        if not db_manager.create_backup(args.database, backup_file_path, args.backup_type):
            logger.error("Backup creation failed")
            sys.exit(1)
        
        backup_duration = datetime.now() - start_time
        logger.info(f"Backup created in {backup_duration.total_seconds():.2f} seconds")
        
        # Verify backup
        logger.info("Verifying backup...")
        if not db_manager.verify_backup(backup_file_path):
            logger.error("Backup verification failed")
            sys.exit(1)
        
        # Compress backup if requested
        if not args.no_compress and BACKUP_CONFIG['compression'] != 'none':
            logger.info("Compressing backup...")
            backup_file_path = db_manager.compress_backup(backup_file_path)
        
        # Upload to S3 if requested
        if s3_manager:
            logger.info("Uploading backup to S3...")
            s3_key = get_s3_key(args.database, args.backup_type, os.path.basename(backup_file_path))
            
            # Prepare metadata
            metadata = {
                'database': args.database,
                'backup_type': args.backup_type,
                'backup_date': datetime.now().isoformat(),
                'format': BACKUP_CONFIG['format'],
                'compression': BACKUP_CONFIG['compression']
            }
            
            if s3_manager.upload_file(backup_file_path, s3_key, metadata):
                logger.info(f"Backup uploaded successfully to s3://{S3_CONFIG['bucket_name']}/{s3_key}")
            else:
                logger.error("S3 upload failed")
                sys.exit(1)
        
        # Clean up old backups if requested
        if args.cleanup:
            logger.info("Cleaning up old backups...")
            
            # Clean local backups
            local_cleaned = db_manager.cleanup_old_backups(
                DB_CONFIG['backup_dir'], 
                BACKUP_CONFIG['retention_days']
            )
            
            # Clean S3 backups
            if s3_manager:
                s3_cleaned = s3_manager.delete_old_backups(
                    args.database, 
                    BACKUP_CONFIG['retention_days']
                )
                logger.info(f"Cleaned up {s3_cleaned} old S3 backups")
            
            logger.info(f"Cleaned up {local_cleaned} old local backups")
        
        # Final statistics
        file_size = os.path.getsize(backup_file_path)
        total_duration = datetime.now() - start_time
        
        logger.info("=" * 60)
        logger.info("BACKUP COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)
        logger.info(f"Database: {args.database}")
        logger.info(f"Backup type: {args.backup_type}")
        logger.info(f"Backup file: {backup_file_path}")
        logger.info(f"File size: {file_size:,} bytes ({file_size / 1024 / 1024:.2f} MB)")
        logger.info(f"Total duration: {total_duration.total_seconds():.2f} seconds")
        if s3_manager:
            logger.info(f"S3 location: s3://{S3_CONFIG['bucket_name']}/{s3_key}")
        logger.info("=" * 60)
        
    except KeyboardInterrupt:
        logger.warning("Backup interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()

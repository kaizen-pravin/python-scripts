#!/usr/bin/env python3
"""
PostgreSQL All Databases Backup Script
Backs up all PostgreSQL databases and uploads to S3
"""

import os
import sys
import argparse
import logging
import concurrent.futures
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

def backup_single_database(db_manager, s3_manager, database, backup_type, no_s3, no_compress, cleanup):
    """
    Backup a single database (used for parallel processing)
    
    Args:
        db_manager: DatabaseManager instance
        s3_manager: S3Manager instance or None
        database: Database name
        backup_type: Type of backup
        no_s3: Skip S3 upload
        no_compress: Skip compression
        cleanup: Clean up old backups
    
    Returns:
        dict: Backup result information
    """
    logger = logging.getLogger(__name__)
    
    result = {
        'database': database,
        'success': False,
        'error': None,
        'backup_file': None,
        'file_size': 0,
        'duration': 0,
        's3_key': None
    }
    
    try:
        start_time = datetime.now()
        
        # Generate backup filename
        backup_filename = get_backup_filename(database, backup_type)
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
        
        logger.info(f"Starting backup for database: {database}")
        
        # Create backup
        if not db_manager.create_backup(database, backup_file_path, backup_type):
            result['error'] = "Backup creation failed"
            return result
        
        # Verify backup
        if not db_manager.verify_backup(backup_file_path):
            result['error'] = "Backup verification failed"
            return result
        
        # Compress backup if requested
        if not no_compress and BACKUP_CONFIG['compression'] != 'none':
            backup_file_path = db_manager.compress_backup(backup_file_path)
        
        # Upload to S3 if requested
        s3_key = None
        if s3_manager and not no_s3:
            s3_key = get_s3_key(database, backup_type, os.path.basename(backup_file_path))
            
            # Prepare metadata
            metadata = {
                'database': database,
                'backup_type': backup_type,
                'backup_date': datetime.now().isoformat(),
                'format': BACKUP_CONFIG['format'],
                'compression': BACKUP_CONFIG['compression']
            }
            
            if not s3_manager.upload_file(backup_file_path, s3_key, metadata):
                result['error'] = "S3 upload failed"
                return result
        
        # Clean up old backups if requested
        if cleanup:
            if s3_manager:
                s3_manager.delete_old_backups(database, BACKUP_CONFIG['retention_days'])
            db_manager.cleanup_old_backups(DB_CONFIG['backup_dir'], BACKUP_CONFIG['retention_days'])
        
        # Calculate final statistics
        file_size = os.path.getsize(backup_file_path)
        duration = datetime.now() - start_time
        
        result.update({
            'success': True,
            'backup_file': backup_file_path,
            'file_size': file_size,
            'duration': duration.total_seconds(),
            's3_key': s3_key
        })
        
        logger.info(f"Backup completed for {database}: {file_size:,} bytes in {duration.total_seconds():.2f}s")
        
    except Exception as e:
        result['error'] = str(e)
        logger.error(f"Backup failed for {database}: {str(e)}")
    
    return result

def main():
    """Main backup function"""
    parser = argparse.ArgumentParser(description='PostgreSQL All Databases Backup')
    parser.add_argument('--backup-type', choices=['full', 'schema_only', 'data_only'], 
                       default='full', help='Type of backup to perform')
    parser.add_argument('--no-s3', action='store_true', 
                       help='Skip S3 upload (local backup only)')
    parser.add_argument('--no-compress', action='store_true', 
                       help='Skip compression')
    parser.add_argument('--cleanup', action='store_true', 
                       help='Clean up old backups after successful backup')
    parser.add_argument('--parallel', type=int, default=2,
                       help='Number of parallel backup processes (default: 2)')
    parser.add_argument('--exclude-dbs', nargs='+', default=[],
                       help='Databases to exclude from backup')
    parser.add_argument('--include-dbs', nargs='+', default=[],
                       help='Only backup these databases (if not specified, backup all)')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    logger.info("Starting backup for all databases")
    logger.info(f"Backup type: {args.backup_type}")
    logger.info(f"Parallel processes: {args.parallel}")
    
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
        
        # Get list of databases
        all_databases = db_manager.get_databases()
        
        # Filter databases based on include/exclude lists
        if args.include_dbs:
            databases = [db for db in all_databases if db in args.include_dbs]
            logger.info(f"Backing up specified databases: {', '.join(databases)}")
        else:
            databases = [db for db in all_databases if db not in args.exclude_dbs]
            logger.info(f"Backing up all databases except: {', '.join(args.exclude_dbs)}")
        
        if not databases:
            logger.warning("No databases to backup")
            sys.exit(0)
        
        logger.info(f"Found {len(databases)} databases to backup: {', '.join(databases)}")
        
        # Start backup process
        start_time = datetime.now()
        results = []
        
        if args.parallel > 1 and len(databases) > 1:
            # Parallel backup
            logger.info(f"Starting parallel backup with {args.parallel} processes...")
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as executor:
                # Submit all backup tasks
                future_to_db = {
                    executor.submit(
                        backup_single_database,
                        db_manager,
                        s3_manager,
                        database,
                        args.backup_type,
                        args.no_s3,
                        args.no_compress,
                        args.cleanup
                    ): database for database in databases
                }
                
                # Collect results as they complete
                for future in concurrent.futures.as_completed(future_to_db):
                    database = future_to_db[future]
                    try:
                        result = future.result()
                        results.append(result)
                    except Exception as e:
                        logger.error(f"Backup failed for {database}: {str(e)}")
                        results.append({
                            'database': database,
                            'success': False,
                            'error': str(e),
                            'backup_file': None,
                            'file_size': 0,
                            'duration': 0,
                            's3_key': None
                        })
        else:
            # Sequential backup
            logger.info("Starting sequential backup...")
            
            for database in databases:
                result = backup_single_database(
                    db_manager, s3_manager, database, args.backup_type,
                    args.no_s3, args.no_compress, args.cleanup
                )
                results.append(result)
        
        # Calculate summary statistics
        total_duration = datetime.now() - start_time
        successful_backups = [r for r in results if r['success']]
        failed_backups = [r for r in results if not r['success']]
        
        total_size = sum(r['file_size'] for r in successful_backups)
        total_duration_seconds = sum(r['duration'] for r in successful_backups)
        
        # Print summary
        logger.info("=" * 80)
        logger.info("BACKUP SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total databases processed: {len(databases)}")
        logger.info(f"Successful backups: {len(successful_backups)}")
        logger.info(f"Failed backups: {len(failed_backups)}")
        logger.info(f"Total backup size: {total_size:,} bytes ({total_size / 1024 / 1024:.2f} MB)")
        logger.info(f"Total wall time: {total_duration.total_seconds():.2f} seconds")
        logger.info(f"Total backup time: {total_duration_seconds:.2f} seconds")
        logger.info(f"Parallel efficiency: {(total_duration_seconds / total_duration.total_seconds() * 100):.1f}%")
        
        if successful_backups:
            logger.info("\nSuccessful backups:")
            for result in successful_backups:
                logger.info(f"  ✓ {result['database']}: {result['file_size']:,} bytes in {result['duration']:.2f}s")
                if result['s3_key']:
                    logger.info(f"    S3: s3://{S3_CONFIG['bucket_name']}/{result['s3_key']}")
        
        if failed_backups:
            logger.info("\nFailed backups:")
            for result in failed_backups:
                logger.info(f"  ✗ {result['database']}: {result['error']}")
        
        logger.info("=" * 80)
        
        # Exit with error code if any backups failed
        if failed_backups:
            sys.exit(1)
        
    except KeyboardInterrupt:
        logger.warning("Backup interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()

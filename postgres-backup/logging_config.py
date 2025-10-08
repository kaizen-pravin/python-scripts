"""
Logging Configuration for PostgreSQL Backup Scripts
Provides advanced logging setup with rotation and formatting
"""

import os
import logging
import logging.handlers
from datetime import datetime
from config import LOG_CONFIG

def setup_logging(script_name="postgres_backup", log_level=None):
    """
    Setup advanced logging configuration
    
    Args:
        script_name (str): Name of the script for log identification
        log_level (str): Override log level from config
    
    Returns:
        logging.Logger: Configured logger instance
    """
    
    # Determine log level
    if log_level is None:
        log_level = LOG_CONFIG['level']
    
    # Create logger
    logger = logging.getLogger(script_name)
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)
    
    # File handler with rotation
    try:
        # Ensure log directory exists
        log_dir = os.path.dirname(LOG_CONFIG['file'])
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            LOG_CONFIG['file'],
            maxBytes=LOG_CONFIG['max_size'],
            backupCount=LOG_CONFIG['backup_count']
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        logger.addHandler(file_handler)
        
    except (OSError, PermissionError) as e:
        logger.warning(f"Could not setup file logging: {e}")
        logger.warning("Continuing with console logging only")
    
    # Error file handler (separate file for errors)
    try:
        error_log_file = LOG_CONFIG['file'].replace('.log', '_errors.log')
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=LOG_CONFIG['max_size'],
            backupCount=LOG_CONFIG['backup_count']
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        logger.addHandler(error_handler)
        
    except (OSError, PermissionError) as e:
        logger.warning(f"Could not setup error file logging: {e}")
    
    return logger

def get_backup_logger(script_name="postgres_backup"):
    """
    Get a logger specifically configured for backup operations
    
    Args:
        script_name (str): Name of the script
    
    Returns:
        logging.Logger: Backup-specific logger
    """
    return setup_logging(script_name)

class BackupLogger:
    """
    Custom logger class for backup operations with structured logging
    """
    
    def __init__(self, script_name="postgres_backup"):
        self.logger = setup_logging(script_name)
        self.start_time = datetime.now()
    
    def log_backup_start(self, database_name, backup_type="full"):
        """Log backup start with structured information"""
        self.logger.info("=" * 60)
        self.logger.info(f"BACKUP STARTED")
        self.logger.info(f"Database: {database_name}")
        self.logger.info(f"Type: {backup_type}")
        self.logger.info(f"Start Time: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info("=" * 60)
    
    def log_backup_progress(self, message, level="info"):
        """Log backup progress with timestamp"""
        getattr(self.logger, level.lower())(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
    
    def log_backup_complete(self, database_name, file_path, file_size, duration, s3_key=None):
        """Log backup completion with summary"""
        self.logger.info("=" * 60)
        self.logger.info(f"BACKUP COMPLETED SUCCESSFULLY")
        self.logger.info(f"Database: {database_name}")
        self.logger.info(f"File: {file_path}")
        self.logger.info(f"Size: {file_size:,} bytes ({file_size / 1024 / 1024:.2f} MB)")
        self.logger.info(f"Duration: {duration.total_seconds():.2f} seconds")
        if s3_key:
            self.logger.info(f"S3 Key: {s3_key}")
        self.logger.info(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info("=" * 60)
    
    def log_backup_error(self, database_name, error_message, duration=None):
        """Log backup error with details"""
        self.logger.error("=" * 60)
        self.logger.error(f"BACKUP FAILED")
        self.logger.error(f"Database: {database_name}")
        self.logger.error(f"Error: {error_message}")
        if duration:
            self.logger.error(f"Duration: {duration.total_seconds():.2f} seconds")
        self.logger.error(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.error("=" * 60)
    
    def log_summary(self, total_databases, successful, failed, total_size, total_duration):
        """Log backup summary for multiple databases"""
        self.logger.info("=" * 80)
        self.logger.info(f"BACKUP SUMMARY")
        self.logger.info("=" * 80)
        self.logger.info(f"Total Databases: {total_databases}")
        self.logger.info(f"Successful: {successful}")
        self.logger.info(f"Failed: {failed}")
        self.logger.info(f"Total Size: {total_size:,} bytes ({total_size / 1024 / 1024:.2f} MB)")
        self.logger.info(f"Total Duration: {total_duration.total_seconds():.2f} seconds")
        self.logger.info("=" * 80)

# Convenience function for quick setup
def quick_setup_logging(script_name="postgres_backup", verbose=False):
    """
    Quick setup for logging with common configurations
    
    Args:
        script_name (str): Name of the script
        verbose (bool): Enable verbose logging
    
    Returns:
        logging.Logger: Configured logger
    """
    log_level = "DEBUG" if verbose else LOG_CONFIG['level']
    return setup_logging(script_name, log_level)

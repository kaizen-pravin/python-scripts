#!/usr/bin/env python3
"""
PostgreSQL Backup Scripts Test Setup
Test script to verify installation and configuration
"""

import os
import sys
import subprocess
from config import validate_config, DB_CONFIG, S3_CONFIG, BACKUP_CONFIG, LOG_CONFIG

def test_python_dependencies():
    """Test if all required Python packages are installed"""
    print("Testing Python dependencies...")
    
    required_packages = [
        'boto3',
        'psycopg2',
        'python-dateutil'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        print("Install with: pip install -r requirements.txt")
        return False
    
    print("All Python dependencies are installed.\n")
    return True

def test_postgresql_tools():
    """Test if PostgreSQL client tools are available"""
    print("Testing PostgreSQL client tools...")
    
    tools = ['pg_dump', 'pg_restore', 'psql']
    missing_tools = []
    
    for tool in tools:
        try:
            result = subprocess.run([tool, '--version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                version = result.stdout.split('\n')[0]
                print(f"  ✓ {tool}: {version}")
            else:
                print(f"  ✗ {tool} - Not working")
                missing_tools.append(tool)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            print(f"  ✗ {tool} - Not found")
            missing_tools.append(tool)
    
    if missing_tools:
        print(f"\nMissing PostgreSQL tools: {', '.join(missing_tools)}")
        print("Install PostgreSQL client tools for your system")
        return False
    
    print("All PostgreSQL tools are available.\n")
    return True

def test_configuration():
    """Test configuration validation"""
    print("Testing configuration...")
    
    errors = validate_config()
    
    if errors:
        print("Configuration issues found:")
        for error in errors:
            print(f"  ✗ {error}")
        print("\nPlease check your environment variables or .env file")
        return False
    
    print("Configuration is valid.\n")
    return True

def test_database_connection():
    """Test database connection"""
    print("Testing database connection...")
    
    try:
        from backup_utils import DatabaseManager
        db_manager = DatabaseManager()
        
        if db_manager.test_connection():
            print("  ✓ Database connection successful")
            return True
        else:
            print("  ✗ Database connection failed")
            return False
    except Exception as e:
        print(f"  ✗ Database connection error: {str(e)}")
        return False

def test_s3_connection():
    """Test S3 connection"""
    print("Testing S3 connection...")
    
    try:
        from s3_utils import S3Manager
        s3_manager = S3Manager()
        
        if s3_manager.test_connection():
            print("  ✓ S3 connection successful")
            return True
        else:
            print("  ✗ S3 connection failed")
            return False
    except Exception as e:
        print(f"  ✗ S3 connection error: {str(e)}")
        return False

def test_backup_directory():
    """Test backup directory creation and permissions"""
    print("Testing backup directory...")
    
    backup_dir = DB_CONFIG['backup_dir']
    
    try:
        os.makedirs(backup_dir, exist_ok=True)
        
        # Test write permission
        test_file = os.path.join(backup_dir, 'test_write.tmp')
        with open(test_file, 'w') as f:
            f.write('test')
        
        # Clean up
        os.remove(test_file)
        
        print(f"  ✓ Backup directory: {backup_dir}")
        return True
    except Exception as e:
        print(f"  ✗ Backup directory error: {str(e)}")
        return False

def print_configuration_summary():
    """Print current configuration summary"""
    print("Current Configuration Summary:")
    print("=" * 50)
    print(f"Database Host: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print(f"Database User: {DB_CONFIG['username']}")
    print(f"Backup Directory: {DB_CONFIG['backup_dir']}")
    print(f"Backup Format: {BACKUP_CONFIG['format']}")
    print(f"Compression: {BACKUP_CONFIG['compression']}")
    print(f"S3 Bucket: {S3_CONFIG['bucket_name']}")
    print(f"S3 Region: {S3_CONFIG['region']}")
    print(f"Log File: {LOG_CONFIG['file']}")
    print(f"Retention Days: {BACKUP_CONFIG['retention_days']}")
    print("=" * 50)

def main():
    """Run all tests"""
    print("PostgreSQL Backup Scripts - Setup Test")
    print("=" * 50)
    
    tests = [
        ("Python Dependencies", test_python_dependencies),
        ("PostgreSQL Tools", test_postgresql_tools),
        ("Configuration", test_configuration),
        ("Backup Directory", test_backup_directory),
        ("Database Connection", test_database_connection),
        ("S3 Connection", test_s3_connection)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        if test_func():
            passed += 1
        else:
            print(f"  {test_name} test failed")
    
    print("\n" + "=" * 50)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! Setup is complete.")
        print_configuration_summary()
        return 0
    else:
        print("✗ Some tests failed. Please fix the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

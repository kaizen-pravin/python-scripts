#!/bin/bash
# PostgreSQL Backup Scripts Setup Script
# This script sets up the backup environment and makes scripts executable

set -e

echo "PostgreSQL Backup Scripts Setup"
echo "==============================="

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    exit 1
fi

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo "Error: pip3 is required but not installed."
    exit 1
fi

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt

# Make scripts executable
echo "Making scripts executable..."
chmod +x backup_single_db.py
chmod +x backup_all_dbs.py
chmod +x test_setup.py

# Create backup directory if it doesn't exist
BACKUP_DIR=${PG_BACKUP_DIR:-/tmp/postgres_backups}
echo "Creating backup directory: $BACKUP_DIR"
mkdir -p "$BACKUP_DIR"

# Create log directory if it doesn't exist
LOG_DIR=$(dirname ${LOG_FILE:-/var/log/postgres_backup.log})
if [ ! -d "$LOG_DIR" ]; then
    echo "Creating log directory: $LOG_DIR"
    sudo mkdir -p "$LOG_DIR"
    sudo chown $(whoami):$(whoami) "$LOG_DIR" 2>/dev/null || true
fi

# Copy environment example if .env doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp env.example .env
    echo "Please edit .env file with your configuration"
fi

echo ""
echo "Setup completed successfully!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your configuration"
echo "2. Run test: python3 test_setup.py"
echo "3. Test single database backup: python3 backup_single_db.py your_database"
echo "4. Test all databases backup: python3 backup_all_dbs.py"
echo ""
echo "For more information, see README.md"

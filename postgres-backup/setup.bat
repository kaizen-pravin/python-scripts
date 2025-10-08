@echo off
REM PostgreSQL Backup Scripts Setup Script for Windows
REM This script sets up the backup environment

echo PostgreSQL Backup Scripts Setup
echo ===============================

REM Check if Python 3 is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python 3 is required but not installed.
    exit /b 1
)

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo Error: pip is required but not installed.
    exit /b 1
)

REM Install Python dependencies
echo Installing Python dependencies...
pip install -r requirements.txt

REM Create backup directory if it doesn't exist
if not defined PG_BACKUP_DIR set PG_BACKUP_DIR=C:\temp\postgres_backups
echo Creating backup directory: %PG_BACKUP_DIR%
if not exist "%PG_BACKUP_DIR%" mkdir "%PG_BACKUP_DIR%"

REM Create log directory if it doesn't exist
if not defined LOG_FILE set LOG_FILE=C:\logs\postgres_backup.log
for %%i in ("%LOG_FILE%") do set LOG_DIR=%%~dpi
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

REM Copy environment example if .env doesn't exist
if not exist ".env" (
    echo Creating .env file from template...
    copy env.example .env
    echo Please edit .env file with your configuration
)

echo.
echo Setup completed successfully!
echo.
echo Next steps:
echo 1. Edit .env file with your configuration
echo 2. Run test: python test_setup.py
echo 3. Test single database backup: python backup_single_db.py your_database
echo 4. Test all databases backup: python backup_all_dbs.py
echo.
echo For more information, see README.md
pause

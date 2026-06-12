#!/bin/bash

# Database Backup Script
# This script backs up the PostgreSQL database every hour

# Set the script directory (scripts folder)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Set the project root directory (parent of scripts folder)
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Load environment variables from .env file
if [ -f "$PROJECT_ROOT/.env" ]; then
    export $(cat "$PROJECT_ROOT/.env" | grep -v '^#' | grep -v '^$' | xargs)
else
    echo "Error: .env file not found at $PROJECT_ROOT/.env"
    exit 1
fi

# Set backup directory
BACKUP_DIR="$PROJECT_ROOT/backups"

# Create backup directory if it doesn't exist
mkdir -p "$BACKUP_DIR"

# Set date and timestamp
DATE_FOLDER=$(date +"%Y-%m-%d")
TIMESTAMP=$(date +"%H%M%S")

# Create date-based subdirectory
DATE_BACKUP_DIR="$BACKUP_DIR/$DATE_FOLDER"
mkdir -p "$DATE_BACKUP_DIR"

# Set backup filename with timestamp (time only, since date is in folder name)
BACKUP_FILE="$DATE_BACKUP_DIR/${DB_NAME}_backup_$TIMESTAMP.sql"

# Log file - date-specific log inside the date folder
LOG_FILE="$DATE_BACKUP_DIR/backup.log"

# Function to log messages
log_message() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Start backup
log_message "Starting database backup..."
log_message "Database: $DB_NAME"
log_message "Host: $DB_HOST:$DB_PORT"
log_message "Backup file: $BACKUP_FILE"

# Set PostgreSQL password environment variable
export PGPASSWORD="$DB_PASS"

# Perform backup using pg_dump
if pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -F c -b -v -f "$BACKUP_FILE" 2>> "$LOG_FILE"; then
    log_message "Backup completed successfully!"
    
    # Compress the backup file
    log_message "Compressing backup file..."
    gzip "$BACKUP_FILE"
    
    if [ $? -eq 0 ]; then
        log_message "Compression completed: ${BACKUP_FILE}.gz"
        BACKUP_FILE="${BACKUP_FILE}.gz"
    else
        log_message "Warning: Compression failed, keeping uncompressed backup"
    fi
    
    # Get backup file size
    BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    log_message "Backup size: $BACKUP_SIZE"
    
    # Delete backup folders older than 7 days
    log_message "Cleaning up old backups (older than 7 days)..."
    find "$BACKUP_DIR" -maxdepth 1 -type d -name "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]" -mtime +7 -exec rm -rf {} \;
    
    # Count remaining backup folders and files
    FOLDER_COUNT=$(find "$BACKUP_DIR" -maxdepth 1 -type d -name "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]" | wc -l)
    BACKUP_COUNT=$(find "$BACKUP_DIR" -name "${DB_NAME}_backup_*.sql*" -type f | wc -l)
    log_message "Total backup folders: $FOLDER_COUNT"
    log_message "Total backup files: $BACKUP_COUNT"
    
    log_message "Backup process finished successfully!"
    exit 0
else
    log_message "ERROR: Backup failed!"
    exit 1
fi

# Unset password
unset PGPASSWORD

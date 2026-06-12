#!/bin/bash

# Setup Cron Job for Database Backup
# This script sets up a cron job to run the database backup every hour

# Set the script directory (scripts folder)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Set the project root directory (parent of scripts folder)
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

BACKUP_SCRIPT="$SCRIPT_DIR/backup_database.sh"

# Check if backup script exists
if [ ! -f "$BACKUP_SCRIPT" ]; then
    echo "Error: Backup script not found at $BACKUP_SCRIPT"
    exit 1
fi

# Make backup script executable
chmod +x "$BACKUP_SCRIPT"
echo "Made backup script executable"

# Cron job entry - runs every hour at minute 0
CRON_JOB="0 * * * * $BACKUP_SCRIPT >> $PROJECT_ROOT/backups/backup_cron.log 2>&1"

# Check if cron job already exists
(crontab -l 2>/dev/null | grep -F "$BACKUP_SCRIPT") && CRON_EXISTS=1 || CRON_EXISTS=0

if [ $CRON_EXISTS -eq 1 ]; then
    echo "Cron job already exists for this backup script"
    echo "Current crontab entries for backup:"
    crontab -l | grep -F "$BACKUP_SCRIPT"
    echo ""
    read -p "Do you want to remove the existing cron job and add a new one? (y/n): " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        # Remove existing cron job
        (crontab -l 2>/dev/null | grep -v -F "$BACKUP_SCRIPT") | crontab -
        echo "Removed existing cron job"
    else
        echo "Keeping existing cron job. Exiting."
        exit 0
    fi
fi

# Add new cron job
(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -

echo "Cron job added successfully!"
echo ""
echo "Cron schedule: Every hour (at minute 0)"
echo "Backup script: $BACKUP_SCRIPT"
echo "Backup directory: $PROJECT_ROOT/backups"
echo ""
echo "Current crontab:"
crontab -l | grep -F "$BACKUP_SCRIPT"
echo ""
echo "To view all cron jobs: crontab -l"
echo "To edit cron jobs: crontab -e"
echo "To remove this cron job: crontab -e (then delete the line)"
echo ""
echo "You can also run the backup manually: $BACKUP_SCRIPT"
echo ""
echo "Setup complete!"

#!/bin/bash

# Remove Cron Job for Database Backup
# This script removes the cron job that runs database backups

# Set the script directory (scripts folder)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

BACKUP_SCRIPT="$SCRIPT_DIR/backup_database.sh"

# Check if cron job exists
(crontab -l 2>/dev/null | grep -F "$BACKUP_SCRIPT") && CRON_EXISTS=1 || CRON_EXISTS=0

if [ $CRON_EXISTS -eq 0 ]; then
    echo "No cron job found for backup script"
    exit 0
fi

echo "Found existing cron job:"
crontab -l | grep -F "$BACKUP_SCRIPT"
echo ""

# Remove the cron job
(crontab -l 2>/dev/null | grep -v -F "$BACKUP_SCRIPT") | crontab -

echo "Cron job removed successfully!"
echo ""
echo "To view all remaining cron jobs: crontab -l"
echo "To manually add the cron job again, run: ./setup_backup_cron.sh"
echo "Or simply restart the FastAPI server (it will auto-configure)"

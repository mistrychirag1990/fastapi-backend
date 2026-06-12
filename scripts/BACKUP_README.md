# Database Backup Scripts

This directory contains scripts for automated PostgreSQL database backups.

## Files

1. **backup_database.sh** - Main backup script that performs the database backup
2. **setup_backup_cron.sh** - Setup script to configure cron job for hourly backups
3. **../backups/** - Directory (in project root) where backup files are stored

## Prerequisites

Make sure the following are installed on your system:
- PostgreSQL client tools (`pg_dump`)
- `gzip` for compression

To install PostgreSQL client tools on Ubuntu/Debian:
```bash
sudo apt-get update
sudo apt-get install postgresql-client
```

## Setup Instructions

### 1. Navigate to Scripts Directory

```bash
cd scripts
```

### 2. Make Scripts Executable

```bash
chmod +x backup_database.sh
chmod +x setup_backup_cron.sh
```

### 3. Test Manual Backup

Before setting up the cron job, test the backup script manually:

```bash
./backup_database.sh
```

This will:
- Read database credentials from `.env` file
- Create a backup in the `backups/YYYY-MM-DD/` directory
- Compress the backup with gzip
- Log the operation to `backups/YYYY-MM-DD/backup.log`

### 4. Setup Cron Job

Run the setup script to configure automatic hourly backups:

```bash
./setup_backup_cron.sh
```

This will:
- Make the backup script executable
- Add a cron job to run backups every hour (at minute 0)
- Display the configured cron job

## Backup Details

### Backup Schedule
- **Frequency**: Every hour (at minute 0 of each hour)
- **Cron Expression**: `0 * * * *`

### Backup File Format
- **Folder Structure**: `backups/YYYY-MM-DD/`
- **File Naming**: `{DB_NAME}_backup_HHMMSS.sql.gz`
- **Example**: `backups/2025-10-27/wscale_db_backup_162500.sql.gz`
- **Format**: PostgreSQL custom format (compressed)

Backups are organized by date folders for better organization:
```
backups/
├── 2025-10-27/
│   ├── backup.log                      (Date-specific log)
│   ├── wscale_db_backup_162500.sql.gz  (4:25 PM)
│   ├── wscale_db_backup_170000.sql.gz  (5:00 PM)
│   └── wscale_db_backup_180000.sql.gz  (6:00 PM)
├── 2025-10-28/
│   ├── backup.log
│   └── wscale_db_backup_160000.sql.gz
└── backup_cron.log                     (Cron execution log)
```

### Backup Retention
- Backup **folders** (and all their contents) older than **7 days** are automatically deleted
- This prevents disk space issues from accumulating backups
- All backups for a given date are kept together and deleted together

### Logs
- **Backup Log**: `backups/YYYY-MM-DD/backup.log` - Detailed backup operation logs (date-specific)
- **Cron Log**: `backups/backup_cron.log` - Cron job execution logs

## Manual Operations

### Run Backup Manually
```bash
cd scripts
./backup_database.sh
```

Or from project root:
```bash
./scripts/backup_database.sh
```

### View Cron Jobs
```bash
crontab -l
```

### Edit Cron Jobs
```bash
crontab -e
```

### Remove Cron Job
```bash
crontab -e
# Then delete the line containing backup_database.sh
```

### View Backup Logs
```bash
# From project root - view today's log
tail -f backups/$(date +"%Y-%m-%d")/backup.log

# View a specific date's log
tail -f backups/2025-10-27/backup.log

# View cron execution log
tail -f backups/backup_cron.log
```

### List All Backups
```bash
# From project root - list by date
ls -lh backups/

# List backups for a specific date
ls -lh backups/2025-10-27/

# Find all backup files
find backups -name "*.sql.gz" -type f
```

## Restoring from Backup

To restore a database from a backup:

```bash
# Uncompress the backup file
gunzip backups/2025-10-27/wscale_db_backup_162500.sql.gz

# Restore using pg_restore
pg_restore -h localhost -p 5432 -U your_username -d your_database -v backups/2025-10-27/wscale_db_backup_162500.sql

# Or if you need to drop and recreate the database:
dropdb -h localhost -p 5432 -U your_username your_database
createdb -h localhost -p 5432 -U your_username your_database
pg_restore -h localhost -p 5432 -U your_username -d your_database -v backups/2025-10-27/wscale_db_backup_162500.sql
```

## Customization

### Change Backup Frequency

Edit the cron expression in `setup_backup_cron.sh`:

- **Every hour**: `0 * * * *` (current)
- **Every 2 hours**: `0 */2 * * *`
- **Every 6 hours**: `0 */6 * * *`
- **Daily at 2 AM**: `0 2 * * *`
- **Twice daily (2 AM and 2 PM)**: `0 2,14 * * *`

Then run `./setup_backup_cron.sh` again.

### Change Backup Retention Period

Edit `backup_database.sh` and change the `-mtime +7` value:

```bash
# Keep for 30 days instead of 7
find "$BACKUP_DIR" -maxdepth 1 -type d -name "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]" -mtime +30 -exec rm -rf {} \;
```

## Troubleshooting

### Check if pg_dump is installed
```bash
which pg_dump
pg_dump --version
```

### Check cron service status
```bash
sudo systemctl status cron
```

### View cron logs
```bash
grep CRON /var/log/syslog
```

### Test database connection
```bash
# Load .env variables
source .env

# Test connection
psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c "SELECT version();"
```

### Permissions Issues
Make sure the backup directory is writable:
```bash
chmod 755 backups
```

## Security Notes

- The `.env` file contains sensitive database credentials - keep it secure
- Backup files may contain sensitive data - restrict access appropriately
- Consider encrypting backups for production environments
- Never commit `.env` file or backup files to version control

## Monitoring

Check backup success regularly:
```bash
# View recent backup logs for today
tail -20 backups/$(date +"%Y-%m-%d")/backup.log

# View recent backup logs for a specific date
tail -20 backups/2025-10-27/backup.log

# List all backup dates
ls -lth backups/

# Check latest backup for today
ls -lth backups/$(date +"%Y-%m-%d")/*.sql.gz | head -1

# Count total backup folders
find backups -maxdepth 1 -type d -name "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]" | wc -l

# Count total backup files
find backups -name "*.sql.gz" -type f | wc -l
```

Set up alerts for backup failures by monitoring the exit code or log file.

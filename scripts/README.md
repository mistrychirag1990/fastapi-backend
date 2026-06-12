# Scripts Directory

This directory contains utility scripts for the wscale-backend project.

## Available Scripts

### Database Backup Scripts

- **[backup_database.sh](backup_database.sh)** - Automated PostgreSQL database backup script
- **[setup_backup_cron.sh](setup_backup_cron.sh)** - Configure cron job for hourly database backups
- **[BACKUP_README.md](BACKUP_README.md)** - Detailed documentation for backup scripts

## Quick Start - Database Backups

### Automatic Setup (Recommended)

The database backup cron job is **automatically configured** when you start the FastAPI server:

```bash
# From project root
python main.py
# or
uvicorn V1.loader.server:app --host 0.0.0.0 --port 8000
```

The server startup process will:
- Automatically create the `backups/` directory
- Make the backup script executable
- Add the cron job (if not already exists)
- Schedule hourly backups at minute 0 of every hour

No manual intervention required! ✅

### Manual Setup (Optional)

If you need to manually configure the cron job:

1. Navigate to the scripts directory:
   ```bash
   cd scripts
   ```

2. Make scripts executable:
   ```bash
   chmod +x backup_database.sh setup_backup_cron.sh
   ```

3. Test manual backup:
   ```bash
   ./backup_database.sh
   ```

4. Setup automated hourly backups:
   ```bash
   ./setup_backup_cron.sh
   ```

### Verification

To verify the cron job is set up:
```bash
crontab -l | grep backup_database
```

For detailed documentation, see [BACKUP_README.md](BACKUP_README.md).

## Adding New Scripts

When adding new utility scripts to this directory:

1. Make them executable: `chmod +x script_name.sh`
2. Add appropriate documentation
3. Update this README with a reference to the new script
4. Use the project root (parent directory) for accessing `.env` and other project files:
   ```bash
   PROJECT_ROOT="$(dirname "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)")"
   ```

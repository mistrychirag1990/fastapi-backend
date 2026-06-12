# # ===============================
# # PostgreSQL Backup Script (Windows)
# # ===============================
# $ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
# $ProjectRoot = Split-Path -Parent $ScriptDir
# $EnvFile = Join-Path $ProjectRoot ".env"
# if (-Not (Test-Path $EnvFile)) {
#     Write-Host ":x: .env file not found"
#     exit 1
# }
# # ---------------- LOAD .ENV ----------------
# Get-Content $EnvFile | ForEach-Object {
#     if ($_ -and $_ -notmatch "^#") {
#         $name, $value = $_ -split "=", 2
#         [System.Environment]::SetEnvironmentVariable($name.Trim(), $value.Trim())
#     }
# }
# # ---------------- PATHS ----------------
# $BackupsDir = Join-Path $ProjectRoot "backups"
# # :red_circle: CHANGE THIS DRIVE IF NEEDED
# $PermanentRoot = "C:\Amneal_Backups"
# $DateFolder = Get-Date -Format "yyyy-MM-dd"
# $TimeStamp  = Get-Date -Format "HHmmss"
# # Rolling backup (7 days)
# $DateBackupDir = Join-Path $BackupsDir $DateFolder
# New-Item -ItemType Directory -Force -Path $DateBackupDir | Out-Null
# # Permanent backup structure
# $Year  = Get-Date -Format "yyyy"
# $Month = Get-Date -Format "MM"
# $Day   = Get-Date -Format "dd-MM-yyyy"
# $PermanentDir = Join-Path $PermanentRoot "$Year\$Month\$Day"
# New-Item -ItemType Directory -Force -Path $PermanentDir | Out-Null
# # ---------------- FILES ----------------
# $BackupFile = Join-Path $DateBackupDir "$($env:DB_NAME)_backup_$TimeStamp.dump"
# $ZipFile    = "$BackupFile.zip"
# $LogFile          = Join-Path $DateBackupDir "backup.log"
# $PermanentLogFile = Join-Path $PermanentDir "backup.log"
# # ---------------- LOG FUNCTION ----------------
# function Log($msg) {
#     $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
#     $line | Tee-Object -Append -FilePath $LogFile
# }
# # ---------------- START ----------------
# Log "Starting database backup"
# Log "Database: $($env:DB_NAME)"
# Log "Host: $($env:DB_HOST):$($env:DB_PORT)"
# $env:PGPASSWORD = $env:DB_PASS
# $PgDump = "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe"
# & $PgDump `
#  -h $env:DB_HOST `
#  -p $env:DB_PORT `
#  -U $env:DB_USER `
#  -d $env:DB_NAME `
#  -F c -b -v `
#  -f $BackupFile 2>> $LogFile
# if ($LASTEXITCODE -ne 0) {
#     Log ":x: Backup failed"
#     exit 1
# }
# # ---------------- COMPRESS ----------------
# Log "Compressing backup"
# Compress-Archive -Path $BackupFile -DestinationPath $ZipFile -Force
# Remove-Item $BackupFile
# # ---------------- COPY TO PERMANENT DRIVE ----------------
# $PermanentZip = Join-Path $PermanentDir (Split-Path $ZipFile -Leaf)
# Copy-Item $ZipFile $PermanentZip -Force
# # Copy logs also
# Get-Content $LogFile | Add-Content $PermanentLogFile
# $SizeMB = (Get-Item $ZipFile).Length / 1MB
# Log ("Backup size: {0:N2} MB" -f $SizeMB)
# Log "Permanent backup saved to: $PermanentZip"
# # ---------------- CLEANUP (ROLLING ONLY) ----------------
# Log "Cleaning rolling backups older than 7 days"
# Get-ChildItem $BackupsDir -Directory |
#     Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) } |
#     Remove-Item -Recurse -Force
# Log "Backup process finished successfully"
# exit 0
# ===============================
# PostgreSQL Backup Script (Windows)
# ===============================
#---------------------------------------------------------------------------------------------------------------
# ---- FORCE WORKING DIRECTORY (CRITICAL FOR TASK SCHEDULER) ----
# Set-Location -Path (Split-Path -Parent $MyInvocation.MyCommand.Path)
# # ---- DEBUG LOG FOR TASK SCHEDULER ----
# $SchedulerDebugLog = "C:\Amneal_Backups\scheduler_debug.log"
# Start-Transcript -Path $SchedulerDebugLog -Append
# try {
#     $ScriptDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
#     $ProjectRoot = Split-Path -Parent $ScriptDir
#     $EnvFile     = Join-Path $ProjectRoot ".env"
#     if (-Not (Test-Path $EnvFile)) {
#         Write-Host ":x: .env file not found at $EnvFile"
#         exit 1
#     }
#     # ---------------- LOAD .ENV ----------------
#     Get-Content $EnvFile | ForEach-Object {
#         if ($_ -and $_ -notmatch "^#") {
#             $name, $value = $_ -split "=", 2
#             [System.Environment]::SetEnvironmentVariable(
#                 $name.Trim(),
#                 $value.Trim(),
#                 "Process"
#             )
#         }
#     }
#     # ---------------- PATHS ----------------
#     $BackupsDir = Join-Path $ProjectRoot "backups"
#     # :red_circle: CHANGE THIS DRIVE IF NEEDED
#     $PermanentRoot = "C:\Amneal_Backups"
#     $DateFolder = Get-Date -Format "yyyy-MM-dd"
#     $TimeStamp  = Get-Date -Format "HHmmss"
#     # Rolling backup (7 days)
#     $DateBackupDir = Join-Path $BackupsDir $DateFolder
#     New-Item -ItemType Directory -Force -Path $DateBackupDir | Out-Null
#     # Permanent backup structure
#     $Year  = Get-Date -Format "yyyy"
#     $Month = Get-Date -Format "MM"
#     $Day   = Get-Date -Format "dd-MM-yyyy"
#     $PermanentDir = Join-Path $PermanentRoot "$Year\$Month\$Day"
#     New-Item -ItemType Directory -Force -Path $PermanentDir | Out-Null
#     # ---------------- FILES ----------------
#     $BackupFile = Join-Path $DateBackupDir "$($env:DB_NAME)_backup_$TimeStamp.dump"
#     $ZipFile    = "$BackupFile.zip"
#     $LogFile          = Join-Path $DateBackupDir "backup.log"
#     $PermanentLogFile = Join-Path $PermanentDir "backup.log"
#     # ---------------- LOG FUNCTION ----------------
#     function Log($msg) {
#         $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
#         $line | Tee-Object -Append -FilePath $LogFile
#     }
#     # ---------------- START ----------------
#     Log "Starting database backup"
#     Log "Database: $($env:DB_NAME)"
#     Log "Host: $($env:DB_HOST):$($env:DB_PORT)"
#     # PostgreSQL credentials
#     $env:PGPASSWORD = $env:DB_PASS
#     # SAFER pg_dump path
#     $PgDump = "$env:ProgramFiles\PostgreSQL\18\bin\pg_dump.exe"
#     if (-Not (Test-Path $PgDump)) {
#         Log ":x: pg_dump not found at $PgDump"
#         exit 1
#     }
#     & $PgDump `
#         -h $env:DB_HOST `
#         -p $env:DB_PORT `
#         -U $env:DB_USER `
#         -d $env:DB_NAME `
#         -F c -b -v `
#         -f $BackupFile 2>> $LogFile
#     if ($LASTEXITCODE -ne 0) {
#         Log ":x: Backup failed"
#         exit 1
#     }
#     # ---------------- COMPRESS ----------------
#     Log "Compressing backup"
#     Compress-Archive -Path $BackupFile -DestinationPath $ZipFile -Force
#     Remove-Item $BackupFile -Force
#     # ---------------- COPY TO PERMANENT DRIVE ----------------
#     $PermanentZip = Join-Path $PermanentDir (Split-Path $ZipFile -Leaf)
#     Copy-Item $ZipFile $PermanentZip -Force
#     # Copy logs also
#     Get-Content $LogFile | Add-Content $PermanentLogFile
#     $SizeMB = (Get-Item $ZipFile).Length / 1MB
#     Log ("Backup size: {0:N2} MB" -f $SizeMB)
#     Log "Permanent backup saved to: $PermanentZip"
#     # ---------------- CLEANUP (ROLLING ONLY) ----------------
#     Log "Cleaning rolling backups older than 7 days"
#     Get-ChildItem $BackupsDir -Directory |
#         Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) } |
#         Remove-Item -Recurse -Force
#     Log "Backup process finished successfully"
#     exit 0
# }
# finally {
#     Stop-Transcript
# }
# ===============================
# PostgreSQL Backup Script (Windows)
# ===============================
# ---- FORCE WORKING DIRECTORY (CRITICAL) ----
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -Path $ScriptDir
$ProjectRoot = Split-Path -Parent $ScriptDir
$LogFile = Join-Path $ProjectRoot "logs\backup_task.log"
New-Item -ItemType Directory -Force -Path (Split-Path $LogFile -Parent) | Out-Null
"[$(Get-Date)] Backup started" | Out-File -Append $LogFile
# ---- DEBUG LOG (Scheduler proof) ----
$SchedulerDebugLog = "C:\Database_Backups\scheduler_debug.log"
New-Item -ItemType Directory -Force -Path "C:\Database_Backups" | Out-Null
Start-Transcript -Path $SchedulerDebugLog -Append
try {
    $EnvFile = Join-Path $ProjectRoot ".env"
    if (-Not (Test-Path $EnvFile)) {
        Write-Host ":x: .env not found: $EnvFile"
        exit 1
    }
    # ---- LOAD .ENV ----
    Get-Content $EnvFile | ForEach-Object {
        if ($_ -and $_ -notmatch "^#") {
            $name, $value = $_ -split "=", 2
            [System.Environment]::SetEnvironmentVariable(
                $name.Trim(),
                $value.Trim(),
                "Process"
            )
        }
    }
    # ---- PATHS ----
    $BackupsDir = Join-Path $ProjectRoot "backups"
    $PermanentRoot = "C:\Database_Backups"
    $DateFolder = Get-Date -Format "yyyy-MM-dd"
    $TimeStamp  = Get-Date -Format "HHmmss"
    $RollingDir = Join-Path $BackupsDir $DateFolder
    New-Item -ItemType Directory -Force -Path $RollingDir | Out-Null
    $Year  = Get-Date -Format "yyyy"
    $Month = Get-Date -Format "MM"
    $Day   = Get-Date -Format "dd-MM-yyyy"
    $PermanentDir = Join-Path $PermanentRoot "$Year\$Month\$Day"
    New-Item -ItemType Directory -Force -Path $PermanentDir | Out-Null
    # ---- FILES ----
    $BackupFile = Join-Path $RollingDir "$($env:DB_NAME)_$TimeStamp.dump"
    $ZipFile    = "$BackupFile.zip"
    $LogFile          = Join-Path $RollingDir "backup.log"
    $PermanentLogFile = Join-Path $PermanentDir "backup.log"
    function Log($msg) {
        $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
        $line | Tee-Object -Append -FilePath $LogFile
    }
    Log "Backup started"
    Log "DB: $($env:DB_NAME)"
    $env:PGPASSWORD = $env:DB_PASS
    $PgDump = "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe"
    if (-Not (Test-Path $PgDump)) {
        Log ":x: pg_dump not found at $PgDump"
        exit 1
    }
    & $PgDump `
        -h $env:DB_HOST `
        -p $env:DB_PORT `
        -U $env:DB_USER `
        -d $env:DB_NAME `
        -F c -b `
        -f $BackupFile 2>> $LogFile
    if ($LASTEXITCODE -ne 0) {
        Log ":x: pg_dump failed"
        exit 1
    }
    Log "Compressing"
    Compress-Archive -Path $BackupFile -DestinationPath $ZipFile -Force
    Remove-Item $BackupFile -Force
    Copy-Item $ZipFile $PermanentDir -Force
    Get-Content $LogFile | Add-Content $PermanentLogFile
    Log "Backup successful"
    # ---- CLEANUP (7 days rolling) ----
    Get-ChildItem $BackupsDir -Directory |
        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) } |
        Remove-Item -Recurse -Force
    exit 0
}
finally {
    Stop-Transcript
}
"[$(Get-Date)] Backup finished" | Out-File -Append $LogFile
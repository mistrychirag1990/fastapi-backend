# """
# Utility module for setting up scheduled database backups automatically
# Works on both Linux/macOS (cron) and Windows (Task Scheduler)
# """

# import os
# import platform
# import subprocess
# import logging
# from pathlib import Path

# logger = logging.getLogger(__name__)

# def setup_backup_cron():
#     """
#     Automatically set up the database backup schedule.
#     Works cross-platform.
#     """
#     try:
#         project_root = Path(__file__).parent.parent.parent
#         scripts_dir = project_root / "scripts"
#         backup_script = scripts_dir / "backup_database.sh"
#         backups_dir = project_root / "backups"

#         backups_dir.mkdir(exist_ok=True)
#         msg = f"Ensured backups directory exists at {backups_dir}"
#         logger.info(msg)
#         print(f"[SCHEDULER SETUP] {msg}")

#         os_type = platform.system().lower()

#         # ---------------- LINUX / MAC ----------------
#         if os_type in ["linux", "darwin"]:
#             if not backup_script.exists():
#                 print(f"[SCHEDULER SETUP] ❌ Backup script not found at {backup_script}")
#                 return False

#             os.chmod(backup_script, 0o755)
#             cron_job = f"0 * * * * {backup_script} >> {project_root}/backups/backup_cron.log 2>&1"

#             # Check existing crontab
#             result = subprocess.run(["crontab", "-l"], capture_output=True, text=True, check=False)
#             current_crontab = result.stdout

#             if str(backup_script) in current_crontab:
#                 print("[SCHEDULER SETUP] ✅ Cron job already exists")
#                 return True

#             new_crontab = current_crontab.rstrip() + "\n" + cron_job + "\n"
#             subprocess.run(["crontab", "-"], input=new_crontab, text=True, check=True)
#             print("[SCHEDULER SETUP] ✅ Cron job added successfully (Linux/macOS)")
#             return True

#         # ---------------- WINDOWS ----------------
#         elif os_type == "windows":
#             backup_script_win = scripts_dir / "backup_database.bat"

#             # Generate a Windows .bat file to wrap bash command if not exists
#             if not backup_script_win.exists():
#                 with open(backup_script_win, "w") as f:
#                     f.write(f'@echo off\n')
#                     f.write(f'cd /d "{scripts_dir}"\n')
#                     f.write(f'bash backup_database.sh\n')
#                     f.write(f'echo Backup completed >> "{backups_dir}\\backup_log.txt"\n')
#                 print(f"[SCHEDULER SETUP] ✅ Created Windows batch file: {backup_script_win}")

#             # Define task name
#             task_name = "AmnealDBBackup"

#             # Check if the task already exists
#             existing = subprocess.run(
#                 ["schtasks", "/Query", "/TN", task_name],
#                 capture_output=True,
#                 text=True
#             )

#             if existing.returncode == 0:
#                 print(f"[SCHEDULER SETUP] ✅ Task '{task_name}' already exists in Windows Task Scheduler")
#                 return True

#             # Create new scheduled task to run every hour
#             subprocess.run([
#                 "schtasks", "/Create",
#                 "/SC", "HOURLY",
#                 "/TN", task_name,
#                 "/TR", f'"{backup_script_win}"',
#                 "/F"
#             ], check=True)

#             print(f"[SCHEDULER SETUP] ✅ Windows Task Scheduler job created (runs every hour)")
#             print(f"[SCHEDULER SETUP] 🗓 Task name: {task_name}")
#             print(f"[SCHEDULER SETUP] 📁 Backup directory: {backups_dir}")
#             return True

#         # ---------------- UNSUPPORTED OS ----------------
#         else:
#             print(f"[SCHEDULER SETUP] ⚠️ Unsupported OS: {os_type}")
#             return False

#     except Exception as e:
#         error_msg = f"Failed to set up scheduled backup: {str(e)}"
#         logger.error(error_msg)
#         print(f"[SCHEDULER SETUP] ❌ ERROR: {error_msg}")
#         return False


# def remove_backup_cron():
#     """
#     Remove scheduled backup task (Linux cron or Windows Task Scheduler)
#     """
#     try:
#         project_root = Path(__file__).parent.parent.parent
#         backup_script = project_root / "scripts" / "backup_database.sh"
#         os_type = platform.system().lower()

#         # Linux/macOS
#         if os_type in ["linux", "darwin"]:
#             result = subprocess.run(["crontab", "-l"], capture_output=True, text=True, check=False)
#             if result.returncode != 0:
#                 print("[SCHEDULER REMOVE] No crontab found")
#                 return True

#             current_crontab = result.stdout
#             new_crontab = "\n".join(
#                 line for line in current_crontab.split("\n")
#                 if str(backup_script) not in line
#             )
#             subprocess.run(["crontab", "-"], input=new_crontab, text=True, check=True)
#             print("[SCHEDULER REMOVE] ✅ Cron job removed successfully")
#             return True

#         # Windows
#         elif os_type == "windows":
#             task_name = "AmnealDBBackup"
#             subprocess.run(["schtasks", "/Delete", "/TN", task_name, "/F"], check=False)
#             print(f"[SCHEDULER REMOVE] ✅ Task '{task_name}' removed from Windows Task Scheduler")
#             return True

#         else:
#             print(f"[SCHEDULER REMOVE] ⚠️ Unsupported OS: {os_type}")
#             return False

#     except Exception as e:
#         print(f"[SCHEDULER REMOVE] ❌ ERROR: Failed to remove schedule: {e}")
#         return False



"""
Utility module for setting up scheduled database backups automatic
/]
/al lly
Work                                          s on both Linux/macOS (cron) and Windows (Task Scheduler)
"""
import os
import platform
import subprocess
import logging
from pathlib import Path
import getpass
logger = logging.getLogger(__name__)
def setup_backup_cron():
    """
    Automatically set up the database backup schedule.
    Works cross-platform.
    """
    try:
        user = getpass.getuser()
        print("userd", Path(__file__).resolve().parents)
        project_root = Path(__file__).resolve()
        while not (project_root / "scripts").exists():
            project_root = project_root.parent
        print("root path",project_root)
        scripts_dir = project_root / "scripts"
        backup_script = scripts_dir / "backup_database.sh"
        backup_script_ps = scripts_dir / "backup_database.ps1"
        backups_dir = project_root / "backups"
        backups_dir.mkdir(exist_ok=True)
        msg = f"Ensured backups directory exists at {backups_dir}"
        logger.info(msg)
        print(f"[SCHEDULER SETUP] {msg}")
        os_type = platform.system().lower()
        TASK_NAME = "DBBackup"
        ps_script =  scripts_dir / "backup_database.ps1"
        # ---------------- LINUX / MAC ----------------
        if os_type in ["linux", "darwin"]:
            if not backup_script.exists():
                print(f"[SCHEDULER SETUP] :x: Backup script not found at {backup_script}")
                return False
            os.chmod(backup_script, 0o755)
            cron_job = f"0 * * * * {backup_script} >> {project_root}/backups/backup_cron.log 2>&1"
            # Check existing crontab
            result = subprocess.run(["crontab", "-l"], capture_output=True, text=True, check=False)
            current_crontab = result.stdout
            if str(backup_script) in current_crontab:
                print("[SCHEDULER SETUP] :white_check_mark: Cron job already exists")
                return True
            new_crontab = current_crontab.rstrip() + "\n" + cron_job + "\n"
            subprocess.run(["crontab", "-"], input=new_crontab, text=True, check=True)
            print("[SCHEDULER SETUP] :white_check_mark: Cron job added successfully (Linux/macOS)")
            return True
        # ---------------- WINDOWS ----------------
        # elif os_type == "windows":
        #     task_name = "PostgresDBBackup"
        #     ps_script = scripts_dir / "backup_database.ps1"
        #     if not ps_script.exists():
        #         print(":x: PowerShell backup script not found")
        #         return False
        #     # Create scheduled task
        #     subprocess.run([
        #         "schtasks", "/Create",
        #         "/SC", "HOURLY",
        #         "/TN", task_name,
        #         "/TR", f'powershell -ExecutionPolicy Bypass -File "{ps_script}"',
        #         "/F"
        #     ], check=True)
        #     print(":white_check_mark: Windows Task Scheduler job created")
        #     print(f":spiral_calendar_pad: Task name: {task_name}")
        #     print(f":file_folder: Backup directory: {backups_dir}")
            # return True
        elif os_type == "windows":
            print("[DEBUG] Setting up Windows Task Scheduler job")
            if not ps_script.exists():
                print(f"[ERROR] PowerShell script not found at {ps_script}")
                return False
            # Delete existing task first (safe)
            print(f"[DEBUG] Deleting existing task '{TASK_NAME}' if it exists")
            subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
            # Temporarily set to every 15 minutes for testing
            # cmd = [
            #     "schtasks", "/Create",
            #     "/SC", "MINUTE",
            #     "/MO", "2",
            #     "/TN", TASK_NAME,
            #     "/TR", f'powershell.exe -ExecutionPolicy Bypass -File "{ps_script}"',
            #     "/RU", user,
            #     "/RL", "HIGHEST",
            #     "/F",
            # ]
            cmd = [
                "schtasks", "/Create",
                "/SC", "HOURLY",
                "/TN", TASK_NAME,
                "/TR", f'powershell.exe -ExecutionPolicy Bypass -File "{ps_script}" >> "{project_root}\\logs\\scheduler.log" 2>&1',
                "/RU", "SYSTEM",
                "/RL", "HIGHEST",
                "/F",
            ]
            print(f"[DEBUG] Running command:\n{' '.join(cmd)}")
            subprocess.run(cmd, check=True)
            print(f"[INFO] Windows task '{TASK_NAME}' created to run every 15 minutes (for testing)")
            print(f"[INFO] You can change it back to HOURLY after testing")
            return True
            # if not backup_script_ps.exists():
            #     print(":x: PowerShell backup script not found")
            #     return False
            # user = os.getlogin()
            # cmd = [
            #     "schtasks",
            #     "/Create",
            #     "/SC", "HOURLY",
            #     "/TN", TASK_NAME,
            #     "/TR", f'powershell.exe -ExecutionPolicy Bypass -File "{backup_script_ps}"',
            #     "/RU", user,
            #     "/RL", "HIGHEST",
            #     "/F"
            # ]
            # subprocess.run(cmd, check=True)
            # print(":white_check_mark: Windows Task Scheduler job created")
            # print(f":spiral_calendar_pad: Task name: {TASK_NAME}")
            # print(f":bust_in_silhouette: Run as user: {user}")
            # print(f":file_folder: Backup directory: {backups_dir}")
            # return True
           # print(f"[SCHEDULER SETUP] :white_check_mark: Windows Task Scheduler job created (runs every hour)")
          #  print(f"[SCHEDULER SETUP] :spiral_calendar_pad: Task name: {task_name}")
          #  print(f"[SCHEDULER SETUP] :file_folder: Backup directory: {backups_dir}")
           # return True
        # ---------------- UNSUPPORTED OS ----------------
        else:
            print(f"[SCHEDULER SETUP] :warning: Unsupported OS: {os_type}")
            return False
    except Exception as e:
        error_msg = f"Failed to set up scheduled backup: {str(e)}"
        logger.error(error_msg)
        print(f"[SCHEDULER SETUP] :x: ERROR: {error_msg}")
        return False
    
def remove_backup_cron():
    """
    Remove scheduled backup task (Linux cron or Windows Task Scheduler)
    """
    try:
        # project_root = Path(__file__).parent.parent.parent
        project_root = Path(__file__).resolve()
        while not (project_root / "scripts").exists():
            project_root = project_root.parent
        print("[DEBUG] Project root:", project_root)
        backup_script = project_root / "scripts" / "backup_database.sh"
        os_type = platform.system().lower()
        # Linux/macOS
        if os_type in ["linux", "darwin"]:
            result = subprocess.run(["crontab", "-l"], capture_output=True, text=True, check=False)
            if result.returncode != 0:
                print("[SCHEDULER REMOVE] No crontab found")
                return True
            current_crontab = result.stdout
            new_crontab = "\n".join(
                line for line in current_crontab.split("\n")
                if str(backup_script) not in line
            )
            subprocess.run(["crontab", "-"], input=new_crontab, text=True, check=True)
            print("[SCHEDULER REMOVE] :white_check_mark: Cron job removed successfully")
            return True
        # Windows
        elif os_type == "windows":
            task_name = "DBBackup"
            print(f"[DEBUG] Deleting Windows Task Scheduler task: {task_name}")
            subprocess.run(["schtasks", "/Delete", "/TN", task_name, "/F"], check=False)
            print(f"[INFO] Task '{task_name}' removed from Windows Task Scheduler")
            return True
        else:
            print(f"[SCHEDULER REMOVE] :warning: Unsupported OS: {os_type}")
            return False
    except Exception as e:
        print(f"[SCHEDULER REMOVE] :x: ERROR: Failed to remove schedule: {e}")
        return False                                                                                          
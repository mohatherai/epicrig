"""Back up EpicRigData to a new file and prove that the file can be read. The database itself is not changed.

Run: python -I scripts/backup_db.py                 into SQL Server's own backup folder
     python -I scripts/backup_db.py D:\\Backups      another folder ON THE SERVER, which SQL Server may write to
     python -I scripts/backup_db.py --check         also look for damaged pages (DBCC CHECKDB)
COPY_ONLY: other backup plans are not disturbed. The file holds PassMark data: keep it private.
How to restore: docs/BACKEND_REVIEW.md. This script never restores and never deletes old files.
"""
import argparse
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import DATABASE, connect

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("folder", nargs="?")
parser.add_argument("--check", action="store_true")
args = parser.parse_args()

connection = connect("master", autocommit=True)            # BACKUP cannot run inside a transaction
cursor = connection.cursor()


def run(sql, *values):
    cursor.execute(sql, *values)
    while cursor.nextset():                                # BACKUP reports errors in later result sets
        pass


folder = args.folder or cursor.execute("SELECT CAST(SERVERPROPERTY('InstanceDefaultBackupPath') AS NVARCHAR(400))").fetchval()
path = f"{folder.rstrip(chr(92))}\\{DATABASE}_{datetime.datetime.now():%Y%m%d_%H%M%S}.bak"
if args.check:
    run(f"DBCC CHECKDB ({DATABASE}) WITH NO_INFOMSGS")
    print("CHECKDB: no damage found")
run(f"BACKUP DATABASE {DATABASE} TO DISK = ? WITH COPY_ONLY, COMPRESSION, CHECKSUM, FORMAT, INIT", path)
run("RESTORE VERIFYONLY FROM DISK = ? WITH CHECKSUM", path)
size = cursor.execute("SELECT TOP 1 compressed_backup_size / 1048576.0 FROM msdb.dbo.backupset WHERE database_name = ? "
                      "ORDER BY backup_set_id DESC", DATABASE).fetchval()
connection.close()
print(f"Backed up and verified: {path} ({size:.0f} MB)")

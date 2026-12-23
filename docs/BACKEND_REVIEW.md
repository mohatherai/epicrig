# Database and backend review

State on 2026-12-23. VERIFIED = measured or read on this computer. INFERRED = judged, not tested.

## In short

- The schema is sound: every table has a key, every link between tables is enforced and trusted, limits are checked by the database.
- The queries are fast. No index is missing for the website.
- **EpicRigData had never been backed up.** It has one backup now, on the same disk. That is not enough yet.
- **The website still connects as administrator of the whole SQL Server.** This must change before going online.

## Done now (additive, nothing removed)

| What | Where | Status |
|---|---|---|
| Backup that is checked after writing (101 MB, 14 seconds together with the damage check) | `scripts/backup_db.py` | VERIFIED |
| First damage check of the database: no damage found | `scripts/backup_db.py --check` | VERIFIED |
| API answers slower than 1 second go to the server log: method, path and time, never what the visitor asked | `backend/security.py`, `EPICRIG_SLOW_MS` | VERIFIED (unit test) |
| One thread per prediction. With several, a busy computer took 5 to 65 seconds for one answer; now under 0.2 seconds. Same numbers | `backend/config.py` | VERIFIED |
| The site folder is a setting, so the old and new site can be swapped without touching code | `EPICRIG_FRONTEND` | VERIFIED |

## Needs your decision

| Order | What | Why | Effect |
|---|---|---|---|
| 1 | Run `sql/setup/readonly_login.sql` with a separate Windows account | A break-in through the site could today change or delete **every** database on this server | Creates an account; no data changes |
| 2 | Copy the backups to another disk, once a day | One broken disk loses the database and its backup together | A scheduled task |
| 3 | Try a real restore once (below) | A backup is proven only when it was restored. The file was checked, not restored | A second database, about 1.6 GB |
| 4 | Recovery model from FULL to SIMPLE | FULL is useful only with log backups, and there are none. The log file is 904 MB with 40 MB in use; after a first normal full backup it would grow without end | One setting. You can then lose changes since the last backup, which is already so today |
| 5 | A memory limit for SQL Server | It has none (the default), so it may take memory from the model and the browser | One server setting; affects all your databases |

Commands for 4 and 5, for SQL Server Management Studio, after your decision (2048 is a suggestion for this computer, INFERRED):

```sql
ALTER DATABASE EpicRigData SET RECOVERY SIMPLE;
EXEC sp_configure 'show advanced options', 1; RECONFIGURE;
EXEC sp_configure 'max server memory (MB)', 2048; RECONFIGURE;
```

## Backup and restore

```powershell
python -I scripts/backup_db.py --check
```

The file goes to SQL Server's own backup folder. It holds PassMark data, so it must stay private. A trial restore, next to the real
database and never over it (replace the file name and the folder):

```sql
RESTORE DATABASE EpicRigData_trial FROM DISK = N'...\EpicRigData_YYYYMMDD_HHMMSS.bak'
WITH MOVE 'EpicRigData' TO N'...\EpicRigData_trial.mdf', MOVE 'EpicRigData_log' TO N'...\EpicRigData_trial.ldf', CHECKSUM;
SELECT COUNT(*) FROM EpicRigData_trial.dbo.fps_measurements;   -- 71,498 on 2026-12-23
```

## Schema

14 tables and 1 view. 23 links between tables, all enforced and trusted; 40 value checks, all trusted. VERIFIED.

| Finding | Weight | Suggestion (not done: it changes the schema) |
|---|---|---|
| `requirement_index` and `site_hardware` are copies made for speed; nothing tells when they were built | Low | A small `build_info` table: name, time, row count |
| `site_games` has key names made by SQL Server (`PK__site_gam__331A…`) | Low | Give them readable names in the next migration |
| Nothing records which migrations were run | Medium before shops | A `schema_migrations` table: file, time |
| `fps_measurements` keeps the name and the matched id side by side | None | Right as it is: the name is the evidence, the id is our judgement |

SQL Server lists 17 index hints. They come from the loading and checking scripts, not from the site, so nothing was added.

## Query times

Median of several runs on this computer. VERIFIED.

| Query | When | Time |
|---|---|---|
| 24 Steam games by number | Every search | 2.5 ms |
| The 15 games | Every game list | 1.2 ms |
| Hardware scores | Server start | 2.5 ms |
| Sample counts, 5,167 rows | Server start | 137 ms |
| All 154,642 Steam rows | Server start | 891 ms |

## The two failing name checks

They fail for a true reason and were left failing.

| | Names without a match | Training rows | Why |
|---|---|---|---|
| Graphics cards | 60 | 3,796 | About half the rows are cards you already rejected after reading the evidence (different hardware under a similar name). The largest open one is "Radeon RX 580 OEM", 907 rows: no official page confirms its core count |
| Processors | 52 | 411 | No processor with the same model number exists in the Blender data, mostly old Pentium and Athlon models |

More matching would be guessing. The rows themselves are measured results and stay valid; only the link to a benchmark score is
missing. **Suggestion:** count the rejected names apart from the open ones, so that the check fails only for work that is really open.
That changes what the check means, so it is your decision.

## Backend

| Part | Finding |
|---|---|
| Rate limit | 300 requests a minute per address, then 429. Counts per process; behind a proxy, limit there too |
| Errors | One shape for every `/api/v1` error; details only in the log |
| Logging | Errors and slow answers. Still missing for a public site: a request number and log rotation |
| Settings | All in `backend/config.py`; a wrong value stops the start instead of switching a protection off |
| Secrets | `.env` is ignored by git and holds no password (Windows sign-in) |
| Connections | Opened per query and reused by the driver: 1.6 ms |

Security in detail: [SECURITY.md](SECURITY.md). Shops: [MARKETPLACE_DATA_MODEL.md](MARKETPLACE_DATA_MODEL.md).

# Backup and going back

Close the site first: press Ctrl+C in its window. Run everything in PowerShell, in `C:\EpicRig`.

## What was saved before the switch (2026-12-26)

| Where in `C:\EpicRig_archive` | What |
|---|---|
| `backup_before_phase6\epicrig.dump` | The whole PostgreSQL database. It was restored into a separate PostgreSQL and all 30 tables were equal |
| `backup_before_phase6\project_before_switch.zip` | Every project file that is in git, before the switch |
| `old_site_2026-12-26\` | The old site, its scripts, SQL files, tests and guides |
| `restore_point_before_restructure\` | The two SQL Server `.bak` files. The SQL Server databases are still there too |

The dump holds names, phone numbers and private benchmark scores: do not share it. There was no `media` folder yet, because no photo
had been uploaded. From the first photo on, copy `media` together with the database.

## Make a new backup

    & "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" -Fc -h 127.0.0.1 -U epicrig -f C:\EpicRig_archive\epicrig.dump epicrig

It asks for the `epicrig` password and overwrites the file of that name. If there is a `media` folder, copy it too. Keep a copy on another disk.

## Back to the old site

The databases stay as they are; nothing entered since is lost.

    git revert --no-edit training-on-postgresql switch-to-new-site
    Move-Item frontend\node_modules, frontend\dist frontend_v2\
    $env:EPICRIG_FULL_MODEL = "on"
    python -I -m uvicorn backend.main:app --port 8000

The old site is then on port 8000 and the new one starts with `python -I scripts/serve_v2.py` on port 8002, as before the switch.
To return to the new site: move the two folders back, then `git revert --no-edit HEAD`.

## Bring the database back to 2026-12-26

**Everything entered after the backup is lost**, so make a new backup first, under another file name. Only for a damaged database. The first
command empties the PostgreSQL database `epicrig`, the second fills it from the backup:

    & "C:\Program Files\PostgreSQL\17\bin\psql.exe" -v ON_ERROR_STOP=1 -h 127.0.0.1 -U epicrig -d epicrig -c "DROP SCHEMA shop, public CASCADE; CREATE SCHEMA public;"
    & "C:\Program Files\PostgreSQL\17\bin\pg_restore.exe" --no-owner --single-transaction -h 127.0.0.1 -U epicrig -d epicrig C:\EpicRig_archive\backup_before_phase6\epicrig.dump

Tested on 2026-12-26 on a separate PostgreSQL: afterwards every table was equal to the backup.
That backup is older than the table for own measurements. Add it again: `python -I database/load_data.py --measurements`

# PostgreSQL database

The only database of the site. The old SQL Server databases are not used any more; they are kept. Backup: [BACKUP.md](BACKUP.md).

## Create it (once)

1. Click Start, type `PowerShell`, right-click **Windows PowerShell** and choose **Run as administrator**.
2. Paste this line and press Enter:

       powershell -ExecutionPolicy Bypass -File C:\EpicRig\database\setup_postgres.ps1

3. Type the two new passwords it asks for, each one twice. Nothing is shown while you type. Use at least 12 English letters and
   digits, and write them down.
4. Wait for **ALL DONE**. If it says **STOPPED**, read the line, fix it and run the same line again.

The first password is for `postgres`, the PostgreSQL administrator. The second is for `epicrig`, which the site uses; the script writes
it to `.env`. You do not need the old `postgres` password: for a few seconds the script lets that user in without one, only from this
computer, and then puts `pg_hba.conf` back. A backup stays beside it as `pg_hba.conf.epicrig-<date>`.
**Do not close the window during step 3.** If that happens, run the script again: it first puts the file back.

**Undo:** the script deletes nothing. To remove the database, sign in with
`& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h 127.0.0.1 -U postgres` and run `DROP DATABASE epicrig;`. The files in
`data/import/` stay, so it can be loaded again.

## Files

| File | What it does |
|---|---|
| `database/schema.sql` | Hardware, games, store requirements, FPS results (10 tables) |
| `database/shop_schema.sql` | Shops, listings, reservations and money, in the schema `shop` (15 tables, empty) |
| `database/measurement_schema.sql` | Our own measurements on real laptops; `python -I database/load_data.py --measurements` adds the table to a loaded database |
| `database/training_data.py` | What the training and the own measurements read and save |
| `database/setup_postgres.ps1` | Does all of the above setup in one go |
| `database/load_data.py` | Creates and fills the tables from `data/import/`, after checking each file's checksum |
| `database/account_schema.sql`, `database/listing_schema.sql`, `database/reservation_schema.sql`, `database/seller_schema.sql` | Private sellers ([SELLERS.md](SELLERS.md)), sign-in, invites, agreements and their end, what visitors may see ([ACCOUNTS.md](ACCOUNTS.md)), and the state of reservations ([RESERVATIONS.md](RESERVATIONS.md)); `python -I database/load_data.py --shops` adds them to a loaded database |
| `database/extra_names.sql` | Approved extra names for graphics cards; `python -I database/load_data.py --names` adds them to a loaded database |
| `database/checks.sql` | Rules that must hold; each query counts the rows that break one |
| `database/connection.py` | Connection settings: `EPICRIG_PG_PASSWORD`, and optionally `_HOST`, `_PORT`, `_DATABASE`, `_USER` |

`data/import/` is not in git because it holds private PassMark scores. A copy is in `C:\EpicRig_archive`.

## What to know

- **FPS rows:** all 83,325 are there with their original labels. `quality` is clean, repaired, low or unusable, and `quality_reason` says why.
- **Empty means unknown.** A graphics card, processor or game is never guessed.
- **`is_approximate`** marks a graphics score shared by versions with different memory.
- **`videos.is_test_only`** marks the locked test videos. Never train on them.
- **Shop rules** (grace days, private listing limit and length) are one row in `shop.rules`.
- **Money:** `shop.charges` is what someone owes, `shop.payments` what was received. Rows are never changed; a mistake gets a correcting row.

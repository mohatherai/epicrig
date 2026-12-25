# PostgreSQL database

The new database of the restructure. The current site still uses the old one; the switch comes in a later phase.

## Create it (once)

1. Open PowerShell and sign in as the administrator. It asks for the password chosen when PostgreSQL was installed:

       & "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h 127.0.0.1 -U postgres

2. Run these lines one at a time. `\password` asks for a new password twice; nothing is shown while you type.

       CREATE ROLE epicrig LOGIN;
       \password epicrig
       CREATE DATABASE epicrig OWNER epicrig TEMPLATE template0 ENCODING 'UTF8' LOCALE_PROVIDER builtin BUILTIN_LOCALE 'C.UTF-8' LOCALE 'C';
       \q

3. Add one line to `.env` (never commit it). Use letters and digits only, so nothing needs quoting:

       EPICRIG_PG_PASSWORD=the_password_you_chose

4. In the project folder, load and test:

       python -m pip install -r requirements.txt
       python -I database/load_data.py
       python -I tests/test_database.py

`load_data.py` saves everything or nothing, and stops if the tables already exist.
To undo, sign in as in step 1 and run `DROP DATABASE epicrig;`. The files in `data/import/` stay, so it can be loaded again.

## Files

| File | What it does |
|---|---|
| `database/schema.sql` | Hardware, games, store requirements, FPS results (10 tables) |
| `database/shop_schema.sql` | Shops, listings, reservations and money, in the schema `shop` (15 tables, empty) |
| `database/load_data.py` | Creates and fills the tables from `data/import/`, after checking each file's checksum |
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

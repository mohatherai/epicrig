"""Create the PostgreSQL tables and fill them from data/import/. Everything or nothing: one transaction.

Run: python -I database/load_data.py        (about a minute; the database must exist and be empty, see docs/DATABASE.md)
     python -I database/load_data.py --names      (only adds the names of extra_names.sql to a loaded database)
     python -I database/load_data.py --shops      (only adds the account, listing and reservation parts to a loaded database)
     python -I database/load_data.py --measurements      (only adds the table for own measurements to a loaded database)
"""
import csv
import gzip
import hashlib
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from connection import ROOT, connect  # noqa: E402

IMPORT = ROOT / "data" / "import"
# In this order, so that every row finds the rows it points to.
TABLES = ("sources", "gpus", "cpus", "gpu_aliases", "cpu_aliases", "games", "game_aliases", "game_requirements", "videos", "fps_results")


def manifest():
    """{table: rows}. Stops when a file changed since it was made."""
    expected = {}
    with open(IMPORT / "MANIFEST.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if hashlib.sha256((IMPORT / row["file"]).read_bytes()).hexdigest() != row["sha256"]:
                raise SystemExit(f"{row['file']} is damaged: its checksum differs from MANIFEST.csv")
            expected[row["file"].removesuffix(".csv.gz")] = int(row["rows"])
    if set(expected) != set(TABLES):
        raise SystemExit("MANIFEST.csv does not list the expected files")
    return expected


def copy_table(cursor, table):
    """PostgreSQL reads an empty field without quotes as NULL, and "" as empty text."""
    with gzip.open(IMPORT / f"{table}.csv.gz", "rb") as f:
        columns = ", ".join(re.findall(r"\w+", f.readline().decode("utf-8")))
        with cursor.copy(f"COPY {table} ({columns}) FROM STDIN WITH (FORMAT csv, ENCODING 'UTF8')") as copy:
            while block := f.read(1 << 20):
                copy.write(block)
    return cursor.rowcount


def run_checks(cursor):
    """[(rule, rows that break it)] of database/checks.sql."""
    parts = re.split(r"^-- name: (.+)$", (HERE / "checks.sql").read_text(encoding="utf-8"), flags=re.M)[1:]
    return [(name, cursor.execute(sql).fetchone()[0]) for name, sql in zip(parts[::2], parts[1::2])]


def add_extra_names(cursor):
    cursor.execute((HERE / "extra_names.sql").read_text(encoding="utf-8"))


def add_measurement_table(cursor):
    cursor.execute((HERE / "measurement_schema.sql").read_text(encoding="utf-8"))


def only_measurement_table():
    with connect() as connection, connection.cursor() as cursor:
        add_measurement_table(cursor)
    print("The table for own measurements is ready")


def add_shop_parts(cursor):
    for name in ("account_schema.sql", "listing_schema.sql", "reservation_schema.sql", "seller_schema.sql"):
        cursor.execute((HERE / name).read_text(encoding="utf-8"))


def only_shop_parts():
    with connect() as connection, connection.cursor() as cursor:
        add_shop_parts(cursor)
        stop_if_broken(cursor)
    print("The tables for accounts, agreements, laptops and reservations are up to date")


def stop_if_broken(cursor):
    broken = [(name, count) for name, count in run_checks(cursor) if count]
    if broken:
        raise SystemExit(f"Checks failed, nothing was saved: {broken}")


def only_names():
    count = "SELECT count(*) FROM gpu_aliases"
    with connect() as connection, connection.cursor() as cursor:
        before = cursor.execute(count).fetchone()[0]
        add_extra_names(cursor)
        stop_if_broken(cursor)
        print(f"{cursor.execute(count).fetchone()[0] - before} names added")


def main():
    started, expected = time.time(), manifest()
    with connect() as connection, connection.cursor() as cursor:
        if cursor.execute("SELECT to_regclass('public.sources') IS NOT NULL").fetchone()[0]:
            raise SystemExit("The tables already exist. Nothing was changed.")
        cursor.execute((HERE / "schema.sql").read_text(encoding="utf-8"))
        for table in TABLES:
            rows = copy_table(cursor, table)
            if rows != expected[table]:
                raise SystemExit(f"{table}: {rows} rows loaded, {expected[table]} expected. Nothing was saved.")
            print(f"{rows:>9,}  {table}")
        add_extra_names(cursor)
        add_measurement_table(cursor)
        cursor.execute((HERE / "shop_schema.sql").read_text(encoding="utf-8"))
        add_shop_parts(cursor)
        cursor.execute("ANALYZE")
        stop_if_broken(cursor)
    print(f"Loaded and checked in {time.time() - started:.0f} seconds")


if __name__ == "__main__":
    jobs = {(): main, ("--names",): only_names, ("--shops",): only_shop_parts, ("--measurements",): only_measurement_table}
    if tuple(sys.argv[1:]) not in jobs:
        raise SystemExit(__doc__)
    jobs[tuple(sys.argv[1:])]()

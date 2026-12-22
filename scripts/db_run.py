"""Shared database helpers, and a runner for .sql files with GO batches.

The connection comes from EPICRIG_DB in .env (the same server as the website), but always to the
EpicRigData database. Run:  python -I scripts/db_run.py sql/clean_schema.sql
"""
import re
import sys
from pathlib import Path

import pyodbc

ROOT = Path(__file__).resolve().parents[1]
DATABASE = "EpicRigData"


def connection_string(database=DATABASE):
    """EPICRIG_DB from .env with DATABASE replaced. Never printed: it may name the server."""
    text = (ROOT / ".env").read_text(encoding="utf-8")
    match = re.search(r"^EPICRIG_DB=(.*)$", text, re.M)
    if not match:
        raise RuntimeError("EPICRIG_DB is not set in .env")
    parts = [p for p in match.group(1).strip().strip('"').split(";") if p and not p.upper().startswith("DATABASE=")]
    return ";".join(parts + [f"DATABASE={database}"])


def connect(database=DATABASE, autocommit=False):
    return pyodbc.connect(connection_string(database), autocommit=autocommit, timeout=15)


def run_sql_file(path, database="master"):
    """Run each GO-separated batch in order; stops at the first error."""
    batches = [b.strip() for b in re.split(r"^\s*GO\s*$", Path(path).read_text(encoding="utf-8"), flags=re.M | re.I)]
    connection = connect(database, autocommit=True)
    try:
        cursor = connection.cursor()
        for batch in filter(None, batches):
            cursor.execute(batch)
            while cursor.nextset():
                pass
    finally:
        connection.close()
    return len([b for b in batches if b])


def sources_by_code(cursor):
    return {code: (source_id, collected) for source_id, code, collected in
            cursor.execute("SELECT source_id, code, collected_date FROM dbo.sources")}


if __name__ == "__main__":
    for file in sys.argv[1:]:
        print(f"{file}: {run_sql_file(ROOT / file)} batches OK")

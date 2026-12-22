"""Database access (SQL Server through pyodbc). The website reads EpicRigData only."""
import os
import re
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

# Read the .env file in the project root, if there is one.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def get_connection():
    """Open a new connection to EpicRigData. The caller must close it.

    The server and login come from EPICRIG_DB; its database name is replaced, so an .env
    written for the old EpicRig database keeps working. EPICRIG_DB_NAME overrides the name.
    """
    connection_string = os.environ.get("EPICRIG_DB")
    if not connection_string:
        raise RuntimeError("EPICRIG_DB is not set. Copy .env.example to .env and edit it.")
    database = os.environ.get("EPICRIG_DB_NAME", "EpicRigData")
    parts = [p for p in connection_string.split(";")
             if p and not re.match(r"\s*(database|initial catalog)\s*=", p, re.I)]
    return pyodbc.connect(";".join(parts + [f"DATABASE={database}"]), timeout=5)


def _rows(sql):
    connection = get_connection()
    connection.timeout = 10    # seconds: a locked table raises an error instead of waiting forever
    try:
        cursor = connection.cursor()
        cursor.execute(sql)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        connection.close()


def ping():
    """Raise when the database cannot be reached."""
    _rows("SELECT 1 AS ok")


def list_games():
    """The website's games as a list of dicts."""
    return _rows("SELECT * FROM dbo.site_games ORDER BY sort_id")


def trusted_counts():
    """Trusted measurements per GPU, game, resolution and setting."""
    return _rows("SELECT gpu_name, game_key, resolution, setting, SUM(n_measurements) AS n "
                 "FROM dbo.v_training_rows GROUP BY gpu_name, game_key, resolution, setting")

"""Database access (SQL Server through pyodbc). The website only reads, and only from EpicRigData.

Every query goes through query(): values are always sent as parameters, never put into the SQL text.
"""
import re

import pyodbc

from backend import config

CONNECT_SECONDS, QUERY_SECONDS = 5, 10      # a locked table raises an error instead of waiting forever


def get_connection():
    """Open a new connection to EpicRigData. The caller must close it.

    The server and login come from EPICRIG_DB; its database name is replaced, so an .env
    written for the old EpicRig database keeps working. EPICRIG_DB_NAME overrides the name.
    """
    text, database = config.database_settings()
    parts = [p for p in text.split(";") if p and not re.match(r"\s*(database|initial catalog)\s*=", p, re.I)]
    connection = pyodbc.connect(";".join(parts + [f"DATABASE={database}"]), timeout=CONNECT_SECONDS)
    connection.timeout = QUERY_SECONDS
    return connection


def query(sql, *values):
    """All rows of one SELECT."""
    connection = get_connection()
    try:
        return connection.cursor().execute(sql, *values).fetchall()
    finally:
        connection.close()


def ping():
    """Raise when the database cannot be reached."""
    query("SELECT 1 AS ok")


GAME_COLUMNS = ("game_key", "display_name", "release_year", "genre", "description", "age_rating")


def list_games():
    """The website's games as a list of dicts."""
    rows = query(f"SELECT {', '.join(GAME_COLUMNS)} FROM dbo.site_games ORDER BY sort_id")
    return [dict(zip(GAME_COLUMNS, row)) for row in rows]


def trusted_counts():
    """(gpu name, game key, resolution, setting, trusted measurements)."""
    return query("SELECT gpu_name, game_key, resolution, setting, SUM(n_measurements) AS n "
                 "FROM dbo.v_training_rows GROUP BY gpu_name, game_key, resolution, setting")

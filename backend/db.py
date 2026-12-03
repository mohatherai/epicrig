"""Database access for the games catalog (SQL Server through pyodbc)."""
import os
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

# Read the .env file in the project root, if there is one.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def get_connection():
    """Open a new connection. The caller must close it."""
    connection_string = os.environ.get("EPICRIG_DB")
    if not connection_string:
        raise RuntimeError("EPICRIG_DB is not set. Copy .env.example to .env and edit it.")
    return pyodbc.connect(connection_string)


def list_games():
    """Return every row of the games table as a list of dicts."""
    connection = get_connection()
    connection.timeout = 10    # seconds: a locked table raises an error instead of waiting forever
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM games ORDER BY id")
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        connection.close()

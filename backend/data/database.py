"""The PostgreSQL connection. Only the data layer uses it.

query() only reads: every thread keeps one open connection for it. changes() is the only way to write: one short transaction.
 Values are always sent as parameters, never put into the SQL text.
"""
import threading
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from ..config import database_settings

_thread = threading.local()
# The server itself refuses any change made through this connection, and stops a query after 10 seconds.
OPTIONS = "-c default_transaction_read_only=on -c statement_timeout=10000"


class DatabaseUnavailable(Exception):
    pass


class Conflict(Exception):
    """The change breaks a rule of the tables, for example a phone number that is already used. Nothing was saved."""


def _connection(fresh=False):
    current = getattr(_thread, "connection", None)
    if fresh or current is None or current.closed:
        if current is not None:
            current.close()
        _thread.connection = psycopg.connect(**database_settings(), options=OPTIONS, connect_timeout=5, autocommit=True, row_factory=dict_row)
    return _thread.connection


def query(sql, **values):
    """All rows of one SELECT, each row a dict."""
    try:
        try:
            return _connection().execute(sql, values).fetchall()
        except (psycopg.OperationalError, psycopg.InterfaceError) as error:
            if isinstance(error, psycopg.errors.QueryCanceled):
                raise
            return _connection(fresh=True).execute(sql, values).fetchall()     # the database was restarted: try once more
    except (psycopg.Error, RuntimeError) as error:
        raise DatabaseUnavailable(str(error)) from error


def _write_connection():
    return psycopg.connect(**database_settings(), options="-c statement_timeout=10000", connect_timeout=5, autocommit=True, row_factory=dict_row)


@contextmanager
def changes():
    """Everything inside is saved together, or nothing is. Gives run(sql, **values) -> rows."""
    connection = None
    try:
        connection = _write_connection()

        def run(sql, **values):
            cursor = connection.execute(sql, values)
            return cursor.fetchall() if cursor.description else []
        with connection.transaction():
            yield run
    except psycopg.IntegrityError as error:
        raise Conflict(str(error)) from error
    except (psycopg.Error, RuntimeError) as error:
        raise DatabaseUnavailable(str(error)) from error
    finally:
        if connection is not None:
            connection.close()


def ping():
    query("SELECT 1 AS ok")

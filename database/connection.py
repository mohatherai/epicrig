"""The PostgreSQL connection. Settings come from environment variables or .env; only the password has no default."""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def connect():
    password = os.environ.get("EPICRIG_PG_PASSWORD")
    if not password:
        raise SystemExit("EPICRIG_PG_PASSWORD is not set in .env (see docs/DATABASE.md)")
    return psycopg.connect(host=os.environ.get("EPICRIG_PG_HOST", "127.0.0.1"), port=os.environ.get("EPICRIG_PG_PORT", "5432"),
                           dbname=os.environ.get("EPICRIG_PG_DATABASE", "epicrig"), user=os.environ.get("EPICRIG_PG_USER", "epicrig"),
                           password=password, connect_timeout=10)

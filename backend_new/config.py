"""Every setting that comes from the environment, in one place. Locally the values come from .env."""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
# One thread per prediction: with several, small predictions wait for each other. Must be set before scikit-learn is loaded.
os.environ.setdefault("OMP_NUM_THREADS", "1")

log = logging.getLogger("uvicorn.error")          # the one server log


def _text(name, default=""):
    return os.environ.get(name, default).strip()


def _list(name):
    return [part.strip() for part in _text(name).split(",") if part.strip()]


def _number(name, default):
    text = _text(name)
    if not text:
        return default
    if not text.isdigit():                         # a typing mistake must stop the start, not switch a protection off
        raise ValueError(f"{name} must be a whole number, 0 or more")
    return int(text)


PRODUCTION = _text("EPICRIG_ENV").lower() == "production"
ALLOWED_HOSTS = _list("EPICRIG_ALLOWED_HOSTS")     # host names the site answers to; empty = any (fine on one computer only)
if PRODUCTION and not ALLOWED_HOSTS:
    raise RuntimeError("EPICRIG_ENV=production needs EPICRIG_ALLOWED_HOSTS (your domain name)")
CORS_ORIGINS = [origin.rstrip("/") for origin in _list("EPICRIG_CORS_ORIGINS")]
RATE_LIMIT = _number("EPICRIG_RATE_LIMIT", 300)    # API requests per minute from one address; 0 = no limit
SLOW_MS = _number("EPICRIG_SLOW_MS", 1000)         # slower API answers are written to the log; 0 = off
MAX_BODY_BYTES = 16_384
MAX_PHOTO_BYTES = 5 * 1024 * 1024
MEDIA_FOLDER = Path(_text("EPICRIG_MEDIA_FOLDER") or ROOT / "media")     # photos of the shops; back it up with the database
MODEL_FOLDER = ROOT / "models" / "full"
PAGES_FOLDER = ROOT / "frontend_v2" / "dist"        # written by "npm run build"


def database_settings():
    """Read when needed, so a missing password gives a clear message in the log instead of a start that fails."""
    password = _text("EPICRIG_PG_PASSWORD")
    if not password:
        raise RuntimeError("EPICRIG_PG_PASSWORD is not set in .env (see docs/DATABASE.md)")
    return {"host": _text("EPICRIG_PG_HOST", "127.0.0.1"), "port": _text("EPICRIG_PG_PORT", "5432"),
            "dbname": _text("EPICRIG_PG_DATABASE", "epicrig"), "user": _text("EPICRIG_PG_USER", "epicrig"), "password": password}

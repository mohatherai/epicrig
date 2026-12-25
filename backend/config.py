"""Every setting that comes from the environment, in one place. Nothing else in backend/ reads os.environ.

Locally the values come from .env (see .env.example). On a host, set real environment variables: they win over .env.
"""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
# One thread per prediction. With several, the threads of one small prediction wait for each other, and on a busy
# computer a single answer took 5 to 60 seconds (measured 2026-12-23). The numbers are the same either way.
# Must be set before scikit-learn is loaded, so main.py imports this file first.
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
# Host names the site answers to, e.g. "epicrig.example". Empty = any name (fine on one computer only).
ALLOWED_HOSTS = _list("EPICRIG_ALLOWED_HOSTS")
if PRODUCTION and not ALLOWED_HOSTS:
    raise RuntimeError("EPICRIG_ENV=production needs EPICRIG_ALLOWED_HOSTS (your domain name)")
# Other browser origins that may call the API. The site itself is on the same origin and needs none.
CORS_ORIGINS = [origin.rstrip("/") for origin in _list("EPICRIG_CORS_ORIGINS")]
RATE_LIMIT = _number("EPICRIG_RATE_LIMIT", 300)   # API requests per minute from one address; 0 = no limit
SLOW_MS = _number("EPICRIG_SLOW_MS", 1000)          # API answers slower than this are written to the log; 0 = off
MAX_BODY_BYTES = 16_384                            # the largest real request is under 1 KB
# The folder with the built pages: "frontend" (default) or "frontend_v2/dist". Must be inside the project.
FRONTEND = (ROOT / (_text("EPICRIG_FRONTEND") or "frontend")).resolve()
if not FRONTEND.is_relative_to(ROOT) or not (FRONTEND / "index.html").is_file():
    raise RuntimeError("EPICRIG_FRONTEND must name a folder of this project with a built index.html")
MODEL_MODE = _text("EPICRIG_MODEL").lower()        # "" (default), "v2" or "old"
# "on" adds the full-coverage routes (/api/v1/full, every game and card) and the pages then use them. Off by default.
if _text("EPICRIG_FULL_MODEL").lower() not in ("", "off", "on"):
    raise ValueError("EPICRIG_FULL_MODEL must be on or off")
FULL_MODEL = _text("EPICRIG_FULL_MODEL").lower() == "on"


def database_settings():
    """(connection string, database name). Read when needed, so the server starts without a database."""
    text = _text("EPICRIG_DB")
    if not text:
        raise RuntimeError("EPICRIG_DB is not set. Copy .env.example to .env and edit it.")
    return text, _text("EPICRIG_DB_NAME", "EpicRigData")

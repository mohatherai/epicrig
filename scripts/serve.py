"""Start EpicRig: the pages and the API.

Run: python -I scripts/serve.py [port] [--host ADDRESS]      (first: npm run build in frontend)
Default: port 8000, this computer only. --host 0.0.0.0 also lets other devices on the local network open it.
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description="Start EpicRig.")
parser.add_argument("port", nargs="?", type=int, default=8000)
parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 = the whole local network (default: this computer only)")
args = parser.parse_args()

sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import uvicorn  # noqa: E402  (after the path is set)

uvicorn.run("backend.main:app", host=args.host, port=args.port)

"""Show the new site (frontend_v2) on its own port. The current site is not touched.

Run: python -I scripts/serve_v2.py [port] [--host ADDRESS]      (first: npm run build in frontend_v2)
Default: port 8002, this computer only. --host 0.0.0.0 also lets other devices on the local network open it.
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description="Show the new site (frontend_v2) on its own port.")
parser.add_argument("port", nargs="?", type=int, default=8002)
parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 = the whole local network (default: this computer only)")
args = parser.parse_args()

sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ["EPICRIG_FRONTEND"] = "frontend_v2/dist"

import uvicorn  # noqa: E402  (after the path is set)

uvicorn.run("backend.main:app", host=args.host, port=args.port)

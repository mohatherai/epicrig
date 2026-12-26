"""The built pages: which files are public, how long a browser may keep them, and what the pages may load."""
import base64
import hashlib
import re
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.middleware.gzip import GZipMiddleware
from starlette.responses import FileResponse
from starlette.staticfiles import StaticFiles

ALREADY_COMPRESSED = (".webp", ".jpg", ".jpeg", ".png", ".ico", ".woff2")
PAGES = {".", *(f"{name}.html" for name in ("index", "compare", "games", "about", "protocol", "shops", "shop", "laptop", "login", "join", "dashboard", "admin", "reservation", "sales", "sell", "seller", "sellers"))}
PUBLIC_FILES = PAGES | {"favicon.ico", "favicon.svg", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "og-image.png", "site.webmanifest"}
PUBLIC_FOLDERS = {"js", "assets"}
HASHED_NAME = re.compile(r"^js/[\w-]+-[A-Z0-9]{8}\.(js|css)$")            # js/home-1A2B3C4D.js: this content never changes
YEAR, WEEK = 31_536_000, 604_800
STEAM_PICTURES = "https://shared.fastly.steamstatic.com"                  # game pictures load from Steam in the visitor's browser
INLINE_SCRIPT = re.compile(rb"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.S)


class GZipText(GZipMiddleware):
    """Compresses text. Pictures and fonts are compressed already."""

    async def __call__(self, scope, receive, send):
        packed = scope["type"] == "http" and scope["path"].lower().endswith(ALREADY_COMPRESSED)
        await (self.app if packed else super().__call__)(scope, receive, send)


class Pages(StaticFiles):
    async def get_response(self, path, scope):
        clean = path.replace("\\", "/")
        if clean not in PUBLIC_FILES and clean.split("/")[0] not in PUBLIC_FOLDERS:
            return self.lost(scope)
        response = await super().get_response(path, scope)
        if response.status_code in (200, 304):
            response.headers["Cache-Control"] = self.keep(clean)
        return response

    def lost(self, scope):
        """People get a page that helps them on, programs the usual short answer."""
        page, wants = Path(self.directory) / "404.html", dict(scope["headers"]).get(b"accept", b"")
        if scope["path"].startswith("/api/") or b"text/html" not in wants or not page.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(page, status_code=404, headers={"Cache-Control": "no-cache"})

    @staticmethod
    def keep(path):
        if HASHED_NAME.search(path):
            return f"public, max-age={YEAR}, immutable"
        if path.startswith("assets/") or path.endswith(ALREADY_COMPRESSED):
            return f"public, max-age={WEEK}"
        return "no-cache"                          # ask every time: a small "not changed" answer


class PagePolicy:
    """What a browser may load for our pages (Content-Security-Policy). Inline scripts are named by their hash.
    Worked out again only when a page file changes (after a build)."""

    def __init__(self, folder):
        self.folder, self._seen, self._policy = folder, None, ""

    def __call__(self):
        files = sorted(self.folder.glob("*.html"))
        seen = [(f.name, f.stat().st_mtime_ns) for f in files]
        if seen != self._seen:
            hashes = {base64.b64encode(hashlib.sha256(code).digest()).decode() for f in files for code in INLINE_SCRIPT.findall(f.read_bytes())}
            scripts = " ".join(["script-src 'self'", *(f"'sha256-{h}'" for h in sorted(hashes))])
            self._policy = "; ".join(["default-src 'self'", scripts, f"img-src 'self' data: {STEAM_PICTURES}", "object-src 'none'",
                                      "base-uri 'self'", "form-action 'self'", "frame-ancestors 'none'"])
            self._seen = seen
        return self._policy

"""Serving the web page quickly: compression for text files and cache headers for static files."""
import re

from starlette.exceptions import HTTPException
from starlette.middleware.gzip import GZipMiddleware
from starlette.staticfiles import StaticFiles

# Pictures and fonts are already compressed; gzip would only cost time.
ALREADY_COMPRESSED = (".webp", ".jpg", ".jpeg", ".png", ".ico", ".woff2")
YEAR = 31_536_000
WEEK = 604_800
HASHED_NAME = re.compile(r"^js/[\w-]+-[A-Z0-9]{8}\.(js|css)$")


class SelectiveGZip(GZipMiddleware):
    """GZip for text (HTML, CSS, JS, JSON, SVG) but not for files that are already compressed."""

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].lower().endswith(ALREADY_COMPRESSED):
            await self.app(scope, receive, send)
            return
        await super().__call__(scope, receive, send)


class CachedStaticFiles(StaticFiles):
    """Static files with a cache rule per kind of file.

    - JS and CSS asked for with ?v=<hash> never change under that address: cache for a year.
    - Pictures, fonts and icons: cache for a week.
    - Everything else (index.html, the manifest): always ask the server; the ETag makes it a tiny 304.
    """

    # Only the built page is public: not the TypeScript sources, node_modules or build files.
    PUBLIC_FILES = {".", "index.html", "compare.html", "games.html", "about.html", "protocol.html",
                    "shops.html", "shop.html", "laptop.html", "dashboard.html",      # only in frontend_v2
                    "style.css", "favicon.ico", "favicon.svg", "apple-touch-icon.png",
                    "icon-192.png", "icon-512.png", "og-image.png", "site.webmanifest"}
    PUBLIC_FOLDERS = {"js", "assets"}

    async def get_response(self, path, scope):
        clean = path.replace("\\", "/")
        if clean not in self.PUBLIC_FILES and clean.split("/")[0] not in self.PUBLIC_FOLDERS:
            raise HTTPException(status_code=404)
        response = await super().get_response(path, scope)
        if response.status_code in (200, 304):
            response.headers["Cache-Control"] = self.policy(path, scope)
        return response

    @staticmethod
    def policy(path: str, scope) -> str:
        versioned = b"v=" in scope.get("query_string", b"")
        # frontend_v2 writes the hash into the name: js/home-1A2B3C4D.js
        versioned = versioned or HASHED_NAME.search(path.replace("\\", "/")) is not None
        if versioned and path.endswith((".js", ".css")):
            return f"public, max-age={YEAR}, immutable"
        if path.startswith("assets/") or path.endswith(ALREADY_COMPRESSED):
            return f"public, max-age={WEEK}"
        return "no-cache"

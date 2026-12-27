"""Protection around every answer: security headers, a limit on request size and a limit on request rate.

Plain ASGI classes: they cover every answer and cost almost nothing.
"""
import logging
import re
import time

from starlette.datastructures import Headers, MutableHeaders

from .errors import error_response

DOCS = ("/docs", "/redoc")
PERSONAL = ("/api/v2/account", "/api/v2/invites", "/api/v2/admin", "/api/v2/reservations", "/api/v2/sellers")


class SecurityHeaders:
    """policy: a function that gives the Content-Security-Policy (static_files.PagePolicy)."""

    def __init__(self, app, policy, production=False):
        self.app, self.policy, self.production = app, policy, production

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
                headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
                headers["Cross-Origin-Opener-Policy"] = "same-origin"
                if not scope["path"].startswith(DOCS):         # the API explorer loads its code from a CDN; off in production
                    headers["Content-Security-Policy"] = self.policy()
                if scope["path"].startswith(PERSONAL):         # no browser or proxy may keep a copy
                    headers["Cache-Control"] = "no-store"
                if self.production:
                    headers["Strict-Transport-Security"] = "max-age=31536000"
            await send(message)

        await self.app(scope, receive, send_with_headers)


class SlowLog:
    """One log line for an API answer that took too long. Method, path and time only: never the query or the address."""

    def __init__(self, app, limit_ms, log=logging.getLogger("uvicorn.error")):
        self.app, self.limit_ms, self.log = app, limit_ms, log

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not self.limit_ms or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        start = time.perf_counter()
        try:
            await self.app(scope, receive, send)
        finally:
            took = (time.perf_counter() - start) * 1000
            if took > self.limit_ms:
                self.log.warning("slow: %s %r took %.0f ms", scope["method"], scope["path"], took)


class BodyLimit:
    """413 for a request body over max_bytes, whether or not it states its size. Only a photo may be as large as photo_bytes."""
    PHOTO = re.compile(r"/api/v2/account/laptops/\d+/photos")

    def __init__(self, app, max_bytes, photo_bytes):
        self.app, self.max_bytes, self.photo_bytes = app, max_bytes, photo_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] in ("GET", "HEAD", "OPTIONS"):
            return await self.app(scope, receive, send)
        most = self.photo_bytes if self.PHOTO.fullmatch(scope["path"]) else self.max_bytes
        stated = Headers(scope=scope).get("content-length", "0")
        chunks, size, more = [], int(stated) if stated.isdigit() else 0, True
        if size <= most:
            size = 0
            while more and size <= most:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunks.append(message.get("body", b""))
                size += len(chunks[-1])
                more = message.get("more_body", False)
        if size > most:
            return await error_response(413, "payload_too_large", "The request is too large.")(scope, receive, send)
        body = {"type": "http.request", "body": b"".join(chunks), "more_body": False}

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            message, body = body, None
            return message

        await self.app(scope, replay, send)


class RateLimit:
    """At most `limit` API requests a minute from one address (429 after that). Only /api/ is counted.

    Kept in this process: with several server processes each one counts alone, so a public site also needs
    a limit in its proxy. Behind a proxy, start uvicorn with --proxy-headers and --forwarded-allow-ips,
    otherwise every visitor looks like the proxy.
    """
    WINDOW = 60
    MAX_ADDRESSES = 10_000                         # memory stays bounded however many addresses appear

    def __init__(self, app, limit, clock=time.monotonic):
        self.app, self.limit, self.clock = app, limit, clock
        self.started, self.counts = clock(), {}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not self.limit or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        now = self.clock()
        if now - self.started >= self.WINDOW:
            self.started, self.counts = now, {}
        address = (scope.get("client") or ("unknown",))[0]
        if address not in self.counts and len(self.counts) >= self.MAX_ADDRESSES:
            address = "others"
        self.counts[address] = self.counts.get(address, 0) + 1
        if self.counts[address] > self.limit:
            wait = max(1, int(self.WINDOW - (now - self.started)) + 1)
            return await error_response(429, "rate_limited", "Too many requests. Please wait a minute.",
                                        headers={"Retry-After": str(wait)})(scope, receive, send)
        await self.app(scope, receive, send)

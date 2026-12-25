"""Puts the new backend together. Run from the project folder:

    python -I -m uvicorn backend_new.main:app --port 8003

Then open http://127.0.0.1:8003/docs. The pages are connected in phase 4.
"""
from contextlib import asynccontextmanager

from . import config  # first: it sets the number of model threads  # noqa: I001

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .business import startup
from .presentation import errors, routes_fps, routes_games, routes_hardware, routes_shops
from .presentation.security import BodyLimit, RateLimit, SecurityHeaders, SlowLog


@asynccontextmanager
async def lifespan(_app):
    await run_in_threadpool(startup.prepare)
    yield


# The API explorer (/docs) helps while developing; a public site does not need it.
app = FastAPI(title="EpicRig API", version="2", lifespan=lifespan,
              **({"docs_url": None, "redoc_url": None, "openapi_url": None} if config.PRODUCTION else {}))

# The last one added is the outermost: headers go on every answer, also on refusals.
app.add_middleware(BodyLimit, max_bytes=config.MAX_BODY_BYTES)
app.add_middleware(RateLimit, limit=config.RATE_LIMIT)
app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
                   allow_origin_regex=None if config.PRODUCTION else r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$")
if config.ALLOWED_HOSTS:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.ALLOWED_HOSTS)
app.add_middleware(SlowLog, limit_ms=config.SLOW_MS)
app.add_middleware(SecurityHeaders, production=config.PRODUCTION)

errors.install(app)
for routes in (routes_fps, routes_hardware, routes_games, routes_shops):
    app.include_router(routes.router)

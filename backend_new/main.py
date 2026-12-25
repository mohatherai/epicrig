"""Puts the new backend together. Run from the project folder:

    python -I scripts/serve_v2.py

Then open http://127.0.0.1:8002 (the pages) or http://127.0.0.1:8002/docs (every address of the API).
"""
from contextlib import asynccontextmanager

from . import config  # first: it sets the number of model threads  # noqa: I001

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .business import startup
from .presentation import errors, routes_accounts, routes_fps, routes_games, routes_hardware, routes_laptops, routes_reservations, routes_sellers, routes_shops
from .presentation.security import BodyLimit, RateLimit, SecurityHeaders, SlowLog
from .presentation.static_files import GZipText, PagePolicy, Pages

if not (config.PAGES_FOLDER / "index.html").is_file():
    raise RuntimeError(f"The pages are not built yet: run \"npm ci\" and \"npm run build\" in {config.PAGES_FOLDER.parent}")


@asynccontextmanager
async def lifespan(_app):
    await run_in_threadpool(startup.prepare)
    yield


# The API explorer (/docs) helps while developing; a public site does not need it.
app = FastAPI(title="EpicRig API", version="2", lifespan=lifespan,
              **({"docs_url": None, "redoc_url": None, "openapi_url": None} if config.PRODUCTION else {}))

# The last one added is the outermost: headers go on every answer, also on refusals.
app.add_middleware(BodyLimit, max_bytes=config.MAX_BODY_BYTES, photo_bytes=config.MAX_PHOTO_BYTES)
app.add_middleware(RateLimit, limit=config.RATE_LIMIT)
app.add_middleware(GZipText, minimum_size=500)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
                   allow_origin_regex=None if config.PRODUCTION else r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$")
if config.ALLOWED_HOSTS:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.ALLOWED_HOSTS)
app.add_middleware(SlowLog, limit_ms=config.SLOW_MS)
app.add_middleware(SecurityHeaders, policy=PagePolicy(config.PAGES_FOLDER), production=config.PRODUCTION)

errors.install(app)
for routes in (routes_fps, routes_hardware, routes_games, routes_shops, routes_accounts, routes_laptops, routes_reservations, routes_sellers):
    app.include_router(routes.router)
app.include_router(routes_laptops.pictures)
app.mount("/", Pages(directory=config.PAGES_FOLDER, html=True), name="pages")      # last, so it never hides an API address

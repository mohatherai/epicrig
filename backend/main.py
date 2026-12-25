"""EpicRig: builds the app out of its parts. Settings are in config.py, routes in api_v1.py and api_legacy.py.

Run from the project root:
    uvicorn backend.main:app --reload
Then open http://127.0.0.1:8000
"""
from contextlib import asynccontextmanager

from backend import config  # first: it sets the number of model threads  # noqa: I001

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend import api_legacy, api_v1, errors, warmup
from backend.security import BodyLimit, RateLimit, SecurityHeaders, SlowLog
from backend.web import CachedStaticFiles, SelectiveGZip

FRONTEND = config.FRONTEND


@asynccontextmanager
async def lifespan(_app):
    """Before the first request: do the slow one-time work (see backend/warmup.py)."""
    await run_in_threadpool(warmup.run)
    yield


# The API explorer (/docs) helps while developing; a public site does not need it.
app = FastAPI(title="EpicRig API", lifespan=lifespan,
              **({"docs_url": None, "redoc_url": None, "openapi_url": None} if config.PRODUCTION else {}))

# The last one added is the outermost: headers go on every answer, also on refusals.
app.add_middleware(BodyLimit, max_bytes=config.MAX_BODY_BYTES)
app.add_middleware(RateLimit, limit=config.RATE_LIMIT)
app.add_middleware(SelectiveGZip, minimum_size=500)
# Pages on this computer may call the API from another port. A frontend hosted elsewhere must be named in
# EPICRIG_CORS_ORIGINS. (The site itself is on the same origin and does not need CORS.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_origin_regex=None if config.PRODUCTION else r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
if config.ALLOWED_HOSTS:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.ALLOWED_HOSTS)
app.add_middleware(SlowLog, limit_ms=config.SLOW_MS)
app.add_middleware(SecurityHeaders, pages=FRONTEND, production=config.PRODUCTION)

routers = [api_v1.router, api_legacy.router]
if config.FULL_MODEL:                   # off by default
    from backend import api_full, api_full_site
    routers.append(api_full.router)
    if api_full_site.READY:             # first: it adds a field to /api/v1/options, which tells the pages
        routers.insert(0, api_full_site.router)
errors.install(app, routers=routers)
for router in routers:
    app.include_router(router)
# The web page. Mounted last so it never shadows the /api routes.
app.mount("/", CachedStaticFiles(directory=FRONTEND, html=True), name="frontend")

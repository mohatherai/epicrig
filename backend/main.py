"""EpicRig API.

Run from the project root:
    uvicorn backend.main:app --reload
Then open http://127.0.0.1:8000
"""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend import api_v1, services, warmup
from backend.schemas import (CatalogResponse, OptionRow, Options, PredictRequest, PredictResponse,
                             SettingsRequest, SettingsResponse)
from backend.web import CachedStaticFiles, SelectiveGZip


@asynccontextmanager
async def lifespan(_app):
    """Before the first request: do the slow one-time work (see backend/warmup.py)."""
    await run_in_threadpool(warmup.run)
    yield


app = FastAPI(title="EpicRig API", lifespan=lifespan)
app.add_middleware(SelectiveGZip, minimum_size=500)
# Only home-network pages may call the API from another origin: localhost, 192.168.x.x and 10.x.x.x.
# (The page itself is served by this app, so it uses the same origin and does not need CORS.)
# A frontend hosted elsewhere must be named in EPICRIG_CORS_ORIGINS, e.g. "https://epicrig.example".
EXTRA_ORIGINS = [o.strip().rstrip("/") for o in os.environ.get("EPICRIG_CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=EXTRA_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}"
                       r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3})(:\d+)?$",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _error(status, code, message, fields=None):
    body = {"code": code, "message": message}
    if fields:
        body["fields"] = fields
    return JSONResponse({"error": body}, status_code=status)


def _is_v1(request):
    return request.url.path.startswith("/api/v1/")


@app.exception_handler(api_v1.ApiError)
async def api_error(_request, e):
    return _error(e.status, e.code, e.message)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, e):
    if not _is_v1(request):
        return await request_validation_exception_handler(request, e)
    fields = [{"field": ".".join(str(part) for part in x["loc"][1:]) or "body", "message": x["msg"]}
              for x in e.errors()]                       # never the submitted values or internals
    if any(x["type"] == "json_invalid" for x in e.errors()):
        fields = [{"field": "body", "message": "The body is not valid JSON."}]
    return _error(422, "validation_error", "Some values are missing or not allowed.", fields)


def _allowed_methods(path):
    """Methods the API offers on this path (empty = no such endpoint)."""
    routes = [*api_v1.router.routes, *app.routes]
    return sorted({m for r in routes if getattr(r, "methods", None) and r.path_regex.match(path)
                   for m in r.methods})


@app.exception_handler(StarletteHTTPException)
async def http_error(request, e):
    # The page's static files are mounted at "/", which would answer a wrong method with 404 (or 405 for
    # a path that does not exist). Under /api/ the status is decided by the API's own routes.
    if e.status_code in (404, 405) and request.url.path.startswith("/api/"):
        allowed = _allowed_methods(request.url.path)
        if allowed and request.method not in allowed:
            response = (_error(405, "method_not_allowed", f"Use {', '.join(allowed)} for this path.")
                        if _is_v1(request) else JSONResponse({"detail": "Method Not Allowed"}, status_code=405))
            response.headers["Allow"] = ", ".join(allowed)
            return response
        if not allowed:
            e = StarletteHTTPException(404)
    if not _is_v1(request):
        return await http_exception_handler(request, e)
    code = {404: "not_found", 405: "method_not_allowed"}.get(e.status_code, "request_error")
    return _error(e.status_code, code, str(e.detail))


@app.exception_handler(Exception)
async def server_error(_request, _e):                   # the traceback stays in the server log
    return _error(500, "internal_error", "Something went wrong on the server.")


app.include_router(api_v1.router)


# ---- routes without a version: kept for older pages; new frontends use /api/v1 ----
@app.get("/api/health")
def health():
    """Is the server up?"""
    return {"status": "ok"}


@app.get("/api/options", response_model=Options)
def options():
    """Values for the dropdowns in the page."""
    return services.get_options()


@app.post("/api/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    """FPS range for one computer, game, resolution and graphics setting."""
    try:
        return services.predict(req.gpu, req.cpu, req.game, req.resolution, req.setting, req.ram_gb)
    except ValueError as e:                      # unknown name -> a clear 422 instead of a crash
        raise HTTPException(status_code=422, detail=str(e))


@app.get("/api/catalog", response_model=CatalogResponse)
def get_catalog(gpu: str = Query(max_length=100), cpu: str = Query(max_length=100),
                resolution: int = Query(ge=1, le=10000), setting: str = Query(max_length=10),
                ram_gb: int | None = Query(None, ge=1, le=256)):
    """One estimate per game in the database. Only this route needs the database."""
    unavailable = HTTPException(status_code=503,
                                detail="The games catalog is unavailable right now.")
    log = logging.getLogger("uvicorn.error")     # details go to the server console only
    try:
        # Imported here, not at the top: this loads backend.db and pyodbc, so if they
        # are broken or missing, the rest of the app still starts and works.
        from backend import catalog
    except Exception:
        log.exception("Could not load the catalog code")
        raise unavailable
    try:
        return catalog.build_catalog(gpu, cpu, resolution, setting, ram_gb)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except ConnectionError:
        log.exception("Could not read the games database")
        raise unavailable


@app.post("/api/settings", response_model=SettingsResponse)
def best_settings(req: SettingsRequest):
    """Best resolution and level whose cautious low-end estimate is 30 FPS or more."""
    unavailable = HTTPException(status_code=503, detail="Best settings are unavailable right now.")
    try:
        # Imported here, like the catalog: a missing file must not stop the rest of the app.
        from backend import optimizer
        optimizer.load_constants()
    except Exception:
        logging.getLogger("uvicorn.error").exception("Could not load the settings optimizer")
        raise unavailable
    try:
        return optimizer.best_settings_cached(req.gpu, req.cpu, req.game)
    except ValueError as e:                      # unknown name, or no figures for this hardware
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/api/settings/options", response_model=list[OptionRow])
def setting_options(req: SettingsRequest):
    """Display only: which model accepts each of the 12 menu options."""
    unavailable = HTTPException(status_code=503, detail="Best settings are unavailable right now.")
    try:
        from backend import optimizer
        optimizer.load_constants()
    except Exception:
        logging.getLogger("uvicorn.error").exception("Could not load the settings optimizer")
        raise unavailable
    try:
        return optimizer.option_table_cached(req.gpu, req.cpu, req.game)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# The web page. Mounted last so it never shadows the /api routes.
FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
app.mount("/", CachedStaticFiles(directory=FRONTEND, html=True), name="frontend")

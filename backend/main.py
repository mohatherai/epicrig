"""EpicRig API.

Run from the project root:
    uvicorn backend.main:app --reload
Then open http://127.0.0.1:8000
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from backend import services, warmup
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
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}"
                       r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3})(:\d+)?$",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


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
        return services.predict(req.gpu, req.cpu, req.game, req.resolution, req.setting)
    except ValueError as e:                      # unknown name -> a clear 422 instead of a crash
        raise HTTPException(status_code=422, detail=str(e))


@app.get("/api/catalog", response_model=CatalogResponse)
def get_catalog(gpu: str, cpu: str, resolution: int, setting: str):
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
        return catalog.build_catalog(gpu, cpu, resolution, setting)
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

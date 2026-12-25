"""Routes without a version (/api/...), kept as they were for older pages. New code uses /api/v1 (api_v1.py).

The website itself no longer calls these. They can be removed once nobody else does.
"""
from fastapi import APIRouter, HTTPException, Query

from backend import catalog, services
from backend.schemas import CatalogResponse, Options, PredictRequest, PredictResponse

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    """Is the server up?"""
    return {"status": "ok"}


@router.get("/options", response_model=Options)
def options():
    """Values for the dropdowns in the page."""
    return services.get_options()


@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    """FPS range for one computer, game, resolution and graphics setting."""
    try:
        return services.predict(req.gpu, req.cpu, req.game, req.resolution, req.setting, req.ram_gb)
    except ValueError as e:                      # unknown name -> a clear 422 instead of a crash
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/catalog", response_model=CatalogResponse)
def get_catalog(gpu: str = Query(max_length=100), cpu: str = Query(max_length=100),
                resolution: int = Query(ge=1, le=10000), setting: str = Query(max_length=10),
                ram_gb: int | None = Query(None, ge=1, le=256)):
    """One estimate per game in the database. Needs the database."""
    try:
        return catalog.build_catalog(gpu, cpu, resolution, setting, ram_gb)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except ConnectionError:                      # already in the log
        raise HTTPException(status_code=503, detail="The games catalog is unavailable right now.")

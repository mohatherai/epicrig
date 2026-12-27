"""FPS estimates."""
from fastapi import APIRouter

from ..business import fps_check, fps_estimator, startup
from ..business.fps_features import SETTINGS
from .schemas import FpsAnswer, FpsRequest, Health, Options

router = APIRouter(prefix="/api/v2", tags=["fps"])


@router.get("/health", response_model=Health)
def health():
    state = "ok" if startup.database_answers() else "unavailable"
    return {"status": state, "database": state}


@router.get("/options", response_model=Options)
def options():
    return {"resolutions": list(fps_estimator.RESOLUTIONS), "settings": list(SETTINGS)}


@router.post("/fps", response_model=FpsAnswer)
def fps(req: FpsRequest):
    return fps_check.check(req.gpu, req.cpu, req.resolution, req.setting, req.game, req.ram_gb)

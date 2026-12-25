"""The full-coverage routes: /api/v1/full/... They exist only when EPICRIG_FULL_MODEL=on (see backend/main.py).

Every answer carries its confidence. One single FPS number is given only for high confidence.
"""
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend import full_model
from backend.config import ROOT, log
from backend.errors import ApiError
from backend.schemas import Name

router = APIRouter(prefix="/api/v1/full")
Search = Annotated[str, Query(max_length=100)]
Limit = Annotated[int, Query(ge=1, le=1000)]
MODEL_PATH = ROOT / "models" / "full" / "model.joblib"

try:
    _model = full_model.FullModel(MODEL_PATH)
except Exception:                       # the rest of the site must start anyway
    log.exception("Could not load the full-coverage model; its routes will answer 503")
    _model = None


# ---------------------------------------------------------------- shapes
class Names(BaseModel):
    total: int
    items: list[str]


class SteamGame(BaseModel):
    steam_appid: int
    name: str
    steam_release_year: int | None


class SteamGames(BaseModel):
    total: int
    items: list[SteamGame]


class PredictIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    gpu: Name
    cpu: Name
    resolution: Literal[720, 1080, 1440, 2160]
    setting: Literal["low", "med", "high", "max"]
    game: Name | None = None                                       # a measured game, from /full/games
    steam_appid: Annotated[int, Field(ge=1, le=2**31 - 1)] | None = None   # or any other game, from /full/steam-games

    @model_validator(mode="after")
    def one_game(self):
        if self.game is not None and self.steam_appid is not None:
            raise ValueError("Send game or steam_appid, not both.")
        return self


class Estimate(BaseModel):
    game: str
    confidence: Literal["high", "medium", "low", "none"]           # always show it
    confidence_label: str
    reason: str                  # what stands behind the estimate, or why there is none
    fps_low: int | None          # null only when confidence is none
    fps_high: int | None
    fps_likely: int | None       # only for high confidence
    tests_of_card_in_game: int   # independent videos
    tests_of_card: int
    tests_of_game: int


class PredictOut(BaseModel):
    label: str                   # always show it
    count: int
    results: list[Estimate]


# ---------------------------------------------------------------- routes
def model():
    if _model is None:
        raise ApiError(503, "unavailable", "The full-coverage model is unavailable right now.")
    return _model


@router.get("/games", response_model=Names)
def games(q: Search = "", limit: Limit = 1000):
    total, items = model().find(model().games, q, limit)
    return {"total": total, "items": items}


@router.get("/gpus", response_model=Names)
def gpus(q: Search = "", limit: Limit = 20):
    total, items = model().find(model().card_by_name, q, limit)
    return {"total": total, "items": items}


@router.get("/cpus", response_model=Names)
def cpus(q: Search = "", limit: Limit = 20):
    total, items = model().find(model().cpu_by_name, q, limit)
    return {"total": total, "items": items}


@router.get("/steam-games", response_model=SteamGames)
def steam_games(q: Search = "", limit: Annotated[int, Query(ge=1, le=50)] = 20):
    """Games without measurements but with store page requirements: they get a low-confidence estimate."""
    total, found = model().find_steam(q, limit)
    return {"total": total, "items": [
        {"steam_appid": int(appid), "name": row["name"],
         "steam_release_year": None if row["release_year"] != row["release_year"] else int(row["release_year"])}
        for appid, row in found.iterrows()]}


@router.post("/predict", response_model=PredictOut)
def predict(req: PredictIn):
    try:
        results = model().predict(req.gpu, req.cpu, req.resolution, req.setting, req.game, req.steam_appid)
    except ValueError as e:
        raise ApiError(422, "unknown_value", str(e))
    order = {level: i for i, level in enumerate(("high", "medium", "low", "none"))}
    results.sort(key=lambda r: (order[r["confidence"]], -(r["fps_low"] or 0), r["game"]))
    return {"label": "Estimate, not measured", "count": len(results), "results": results}

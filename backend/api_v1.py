"""Version 1 of the API: the stable contract for any frontend. Documented in docs/API.md.

Inside /api/v1 fields are only ever added. A breaking change goes to /api/v2.
"""
import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, StringConstraints

from backend import catalog, model_v2, services
from backend.schemas import Name, OptionRow, RamGb, Resolution, SettingsRequest, SettingsResponse

router = APIRouter(prefix="/api/v1")
log = logging.getLogger("uvicorn.error")
Search = Annotated[str, Query(max_length=100)]
Limit = Annotated[int, Query(ge=1, le=1000)]


class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


# ---------------------------------------------------------------- shapes
class Health(BaseModel):
    status: str                  # ok
    api_version: str
    model: str                   # v2 | old
    database: str                # ok | unavailable


class Options(BaseModel):
    resolutions: list[int]
    settings: list[str]


class Game(BaseModel):
    game_key: str
    name: str
    steam_release_year: int | None   # year on Steam, not the first release
    genre: str | None
    genre_reliable: bool             # false: do not show it
    description: str | None
    age_rating: str | None
    min_ram_gb: float | None     # from the store page; null = unknown


class Games(BaseModel):
    details_available: bool      # false = database unreachable: names are the keys, details are null
    count: int
    games: list[Game]


class Gpu(BaseModel):
    name: str
    integrated: bool
    low_confidence: bool
    trusted_samples: int | None


class Cpu(BaseModel):
    name: str
    added_laptop_cpu: bool       # not in the FPS data; ranges are wider


class GpuSearch(BaseModel):
    total: int
    items: list[Gpu]


class CpuSearch(BaseModel):
    total: int
    items: list[Cpu]


class PredictIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    gpu: Name
    cpu: Name
    resolution: Resolution
    setting: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10)]
    game: Name | None = None     # leave out for every game
    ram_gb: RamGb | None = None


class Flags(BaseModel):
    estimate: bool               # always true: nothing here is a measurement of this computer
    low_confidence: bool         # this graphics card was sold in variants with other memory or clocks
    ram_warning: bool            # given RAM is below the store page's minimum (a rule, not measured)


class Result(BaseModel):
    game_key: str
    game_name: str
    fps_low: int
    fps_mid: int
    fps_high: int
    likely_low: int | None       # "most likely" band inside the range (about half of the results); null = old model
    likely_high: int | None
    verdict: str                 # smooth | playable | borderline | unknown | poor
    verdict_label: str
    confidence: str              # low | medium
    sample_count: int | None     # trusted measurements of this card, game and settings; null = unknown
    gpu_sample_count: int | None
    game_sample_count: int | None   # trusted measurements of this card in this game, any settings; 0 = pure estimate
    label: str                   # "Estimate, not measured" | "Estimate"
    model: str                   # v2 | old (old = fallback for hardware without a benchmark score)
    flags: Flags
    note: str                    # one plain sentence or three, ready to show
    details: list[str]
    ram_note: str | None


class PredictOut(BaseModel):
    input: PredictIn
    count: int
    results: list[Result]


class RequirementPart(BaseModel):
    part: str                    # gpu | cpu | ram
    yours: str | None
    minimum: str | None          # what the store page names; null = it names nothing we can compare
    recommended: str | None
    minimum_ok: bool | None      # null = cannot tell
    recommended_ok: bool | None


class RequirementGame(BaseModel):
    steam_appid: int
    name: str
    steam_release_year: int | None
    measured_game_key: str | None   # set when /predict can estimate this game from measured FPS data
    status: str | None              # recommended | minimum | below | cannot_tell; null when no computer was given
    status_label: str | None
    reason: str | None
    tier: str | None             # light | medium_or_heavier: how demanding the game is, estimated from its requirements
    tier_label: str | None       # "Estimated from requirements, not measured": show it with the tier
    parts: list[RequirementPart]


class RequirementPage(BaseModel):
    label: str                   # "Requirements check, not an FPS prediction": always show it
    total: int
    page: int
    page_size: int
    pages: int
    items: list[RequirementGame]


# ---------------------------------------------------------------- helpers
VERDICT_TEXT = {
    "smooth": "Likely smooth.", "playable": "Likely playable (30+ FPS).",
    "borderline": "It may drop below 30 FPS.", "poor": "Likely not playable.",
    "unknown": "We do not have enough data to say whether it runs well.",
}


def _games():
    """The website's games from the database, or None when it cannot be read."""
    try:
        from backend.db import list_games
        return list_games()
    except Exception:
        log.exception("Could not read the games table")
        return None


def _result(game_key, name, r, gpu):
    lead = "Estimate, not measured." if r["estimate_label"] != "Estimate" else "Estimate from similar devices."
    likely = f", most likely {r['likely_low']} to {r['likely_high']}" if r["likely_low"] is not None else ""
    note = f"{lead} Expect about {r['fps_low']} to {r['fps_high']} FPS{likely}. {VERDICT_TEXT[r['verdict']]}"
    if r["ram_warning"]:
        note += " Your RAM is below this game's stated minimum."
    keep = ("fps_low", "fps_mid", "fps_high", "likely_low", "likely_high", "verdict", "verdict_label", "confidence",
            "sample_count", "gpu_sample_count", "game_sample_count", "model")
    return {**{k: r[k] for k in keep}, "game_key": game_key, "game_name": name, "label": r["estimate_label"],
            "flags": {"estimate": True, "low_confidence": gpu in services.LOW_CONFIDENCE,
                      "ram_warning": r["ram_warning"] is not None},
            "note": note, "details": r["warnings"], "ram_note": r["ram_warning"]}


def _search(names, q):
    """Names containing every word of q; names that start with q come first."""
    words = q.lower().split()
    found = [n for n in names if all(w in n.lower() for w in words)]
    return sorted(found, key=lambda n: (not n.lower().startswith(q.lower().strip()), n))


# ---------------------------------------------------------------- routes
@router.get("/health", response_model=Health)
def health():
    try:
        from backend.db import ping
        ping()
        database = "ok"
    except Exception:
        log.exception("Database check failed")
        database = "unavailable"
    return {"status": "ok", "api_version": "1", "model": "v2" if model_v2.ENABLED else "old",
            "database": database}


@router.get("/options", response_model=Options)
def options():
    return {"resolutions": services.RESOLUTIONS, "settings": services.SETTINGS}


@router.get("/games", response_model=Games)
def games():
    rows = _games()
    available = rows is not None
    if not available:                     # the estimator must keep working without the database
        rows = [{"game_key": k, "display_name": k, "release_year": None, "genre": None,
                 "description": None, "age_rating": None} for k in sorted(services.GAMES)]
    items = []
    for row in rows:
        game = catalog.game_details(row)
        game["name"] = game.pop("display_name")
        items.append({**game, "min_ram_gb": services.min_ram(game["game_key"])})
    return {"details_available": available, "count": len(items), "games": items}


@router.get("/gpus", response_model=GpuSearch)
def gpus(q: Search = "", limit: Limit = 20):
    found = _search(services.GPU_SPECS, q)
    return {"total": len(found), "items": [
        {"name": n, "integrated": services.is_integrated(n), "low_confidence": n in services.LOW_CONFIDENCE,
         "trusted_samples": services.evidence.gpu_count(n)} for n in found[:limit]]}


@router.get("/cpus", response_model=CpuSearch)
def cpus(q: Search = "", limit: Limit = 20):
    found = _search(services.CPU_SPECS, q)
    return {"total": len(found), "items": [
        {"name": n, "added_laptop_cpu": n in services.UNSEEN_CPUS} for n in found[:limit]]}


@router.post("/predict", response_model=PredictOut)
def predict(req: PredictIn):
    rows = _games()                         # names only: estimates work without the database
    names = {g["game_key"]: g["display_name"] for g in rows or []}
    keys = [req.game] if req.game else [k for k in (names or services.GAMES) if k in services.GAMES]
    try:
        found = services.predict_many(req.gpu, req.cpu, [(k, req.resolution, req.setting) for k in keys],
                                      req.ram_gb)
    except ValueError as e:
        raise ApiError(422, "unknown_value", str(e))
    results = [_result(k, names.get(k, k), r, req.gpu) for k, r in zip(keys, found)]
    results.sort(key=lambda r: (catalog.SORT_ORDER[r["verdict"]], -r["fps_low"]))
    return {"input": req, "count": len(results), "results": results}


def _optimizer():
    try:
        from backend import optimizer
        optimizer.load_constants()
        return optimizer
    except Exception:
        log.exception("Could not load the settings optimizer")
        raise ApiError(503, "unavailable", "Best settings are unavailable right now.")


@router.post("/settings", response_model=SettingsResponse)
def best_settings(req: SettingsRequest):
    optimizer = _optimizer()
    try:
        return optimizer.best_settings_cached(req.gpu, req.cpu, req.game)
    except ValueError as e:
        raise ApiError(422, "unknown_value", str(e))


@router.post("/settings/options", response_model=list[OptionRow])
def setting_options(req: SettingsRequest):
    optimizer = _optimizer()
    try:
        return optimizer.option_table_cached(req.gpu, req.cpu, req.game)
    except ValueError as e:
        raise ApiError(422, "unknown_value", str(e))


@router.get("/requirements", response_model=RequirementPage)
def requirements_check(
        q: Search = "", gpu: Annotated[str | None, Query(max_length=100)] = None,
        cpu: Annotated[str | None, Query(max_length=100)] = None, ram_gb: Annotated[int | None, Query(ge=1, le=256)] = None,
        status: Literal["recommended", "minimum", "below", "cannot_tell"] | None = None,
        year_from: Annotated[int | None, Query(ge=1980, le=2100)] = None,
        year_to: Annotated[int | None, Query(ge=1980, le=2100)] = None, measured: bool | None = None,
        sort: Literal["popular", "name", "newest"] = "popular",
        page: Annotated[int, Query(ge=1, le=10000)] = 1, page_size: Annotated[int, Query(ge=1, le=50)] = 24):
    if (gpu is None) != (cpu is None):
        raise ApiError(422, "validation_error", "Send both gpu and cpu, or neither.")
    if status and gpu is None:
        raise ApiError(422, "validation_error", "The status filter needs gpu and cpu.")
    for name, known, kind in ((gpu, services.GPU_SPECS, "GPU"), (cpu, services.CPU_SPECS, "CPU")):
        if name is not None and name not in known:
            raise ApiError(422, "unknown_value", f"Unknown {kind}: {name!r}")
    try:
        from backend import requirements        # here: a broken database driver must not stop the app
        return requirements.search(gpu, cpu, ram_gb, q, status, year_from, year_to, measured, sort, page, page_size)
    except Exception:
        log.exception("Could not search the requirements")
        raise ApiError(503, "unavailable", "The requirements check is unavailable right now.")

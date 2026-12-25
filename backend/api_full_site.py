"""What the site's own pages ask when EPICRIG_FULL_MODEL=on (see backend/main.py). With the flag off this file is not loaded.

The pages keep the site's names (presets, pictures and shared links use them), and get the full model's names on top.
models/full/site_names.json says which site name is which card, processor and game in the full model; it holds certain
matches only (scripts/link_site_names.py). Where the full model cannot answer (hardware or a game without a certain
match), the site's current model does, and the answer says so.

/api/v1/options says "full_model": true, which is how the pages know. It has no such field with the flag off.
"""
import json
from typing import Annotated, Literal

import pandas as pd
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from backend import catalog, full_model, services
from backend.api_full import _model as MODEL
from backend.api_v1 import Options
from backend.config import ROOT, log
from backend.errors import ApiError
from backend.schemas import Name, RamGb

router = APIRouter(prefix="/api/v1")
LINKS_PATH = ROOT / "models" / "full" / "site_names.json"

try:
    LINKS = json.loads(LINKS_PATH.read_text(encoding="utf-8"))
except Exception:                       # then the pages work as they do with the flag off
    log.exception("Could not read models/full/site_names.json: the pages stay on the current model")
    LINKS = None
READY = MODEL is not None and LINKS is not None

CURRENT = "This answer comes from the site's current model: the full-coverage model has no certain match for this game or hardware."
APPROXIMATE = "The benchmark score of this graphics card is approximate: versions with different memory share one score."
NO_MATCH = "We have no certain match for this hardware, so there is no estimate for this game."


# ---------------------------------------------------------------- shapes
class SiteOptions(Options):
    full_model: bool


class SiteGame(BaseModel):
    game_key: str
    name: str
    steam_release_year: int | None


class SiteLists(BaseModel):
    gpus: list[str]
    cpus: list[str]
    games: list[SiteGame]
    resolutions: list[int]
    settings: list[str]


class SitePredictIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    gpu: Name
    cpu: Name
    resolution: Literal[720, 1080, 1440, 2160]
    setting: Literal["low", "med", "high", "max"]
    game: Name | None = None     # leave out for every game
    ram_gb: RamGb | None = None


class SiteResult(BaseModel):
    game_key: str
    game_name: str
    confidence: Literal["high", "medium", "low", "none"]
    fps_low: int | None          # null only when confidence is none
    fps_high: int | None
    fps_likely: int | None       # only for high confidence
    verdict: str | None
    tests_of_card_in_game: int | None
    tests_of_card: int | None
    source: Literal["full", "current"]
    details: list[str]           # what to know about this answer, or why there is none
    ram_note: str | None


class SitePredictOut(BaseModel):
    label: str
    count: int
    results: list[SiteResult]


# ---------------------------------------------------------------- names
def _lists():
    """Site names first; a full-model name is added only when no site name already stands for it."""
    def merged(site, linked, full):
        return sorted(set(site) | (set(full) - linked))
    return (merged(services.GPU_SPECS, {g["name"] for g in LINKS["gpus"].values()}, MODEL.card_by_name),
            merged(services.CPU_SPECS, set(LINKS["cpus"].values()), MODEL.cpu_by_name))


def _games():
    """{key: (name, year)}. The site's games keep their keys; the other games use their name as the key."""
    rows = catalog.games()
    named = {r["game_key"]: (r["display_name"], r["release_year"]) for r in rows or []}
    games = {key: named.get(key, (LINKS["games"].get(key, key), None)) for key in (named or services.GAMES)}
    linked = {LINKS["games"][key] for key in games if key in LINKS["games"]}
    return {**games, **{name: (name, None) for name in MODEL.games if name not in linked}}


def _full_name(name, site, links, full):
    """The full model's name for a name from our lists, or None when there is no certain match."""
    if name in site:
        return links.get(name)
    return name if name in full else None


if READY:
    GPUS, CPUS = _lists()
    GPU_SET, CPU_SET = set(GPUS), set(CPUS)
    GPU_LINKS = {name: g["name"] for name, g in LINKS["gpus"].items()}


# ---------------------------------------------------------------- answers
def _ram_note(key, full_name, ram_gb):
    """The same rule and sentence as the current site; the store page data covers more games here."""
    if key in services.GAMES:
        return services._ram_warning(key, ram_gb)
    minimum = MODEL.b["store"].min_ram.get(full_name)
    if ram_gb is None or minimum is None or pd.isna(minimum) or ram_gb >= minimum:
        return None
    return (f"Below the game's minimum RAM ({minimum:g} GB). This is a rule from its store page, "
            "not a measured effect; the FPS range does not account for it.")


def _nothing(reason):
    return {"confidence": "none", "fps_low": None, "fps_high": None, "fps_likely": None, "verdict": None,
            "tests_of_card_in_game": None, "tests_of_card": None, "source": "full", "details": [reason], "ram_note": None}


def _from_full(r, built_in, approximate):
    reason = r["reason"]
    if "independent tests of this card" in reason:      # the counts have their own fields: keep what follows them
        reason = reason.partition(" of the game.")[2].strip()
    given = r["confidence"] != "none"
    notes = [reason] if reason else []
    if given and approximate:
        notes.append(APPROXIMATE)
    if given and built_in:
        notes.append(services.SHARED_MEMORY_NOTE)
    verdict = services._verdict(r["fps_low"], r["fps_high"], built_in or r["tests_of_card"] == 0)[0] if given else None
    keep = ("confidence", "fps_low", "fps_high", "fps_likely", "tests_of_card_in_game", "tests_of_card")
    return {**{k: r[k] for k in keep}, "verdict": verdict, "source": "full", "details": notes}


def _from_current(r):
    return {"confidence": r["confidence"], "fps_low": r["fps_low"], "fps_high": r["fps_high"], "fps_likely": None,
            "verdict": r["verdict"], "tests_of_card_in_game": r["game_sample_count"], "tests_of_card": r["gpu_sample_count"],
            "source": "current", "ram_note": r["ram_warning"],
            "details": [CURRENT, *(w for w in r["warnings"] if w != services.INNER_NOTE)]}     # that band is not shown here


def _predict(req, games):
    """{key: answer} for the asked games."""
    keys = [req.game] if req.game is not None else list(games)
    gpu = _full_name(req.gpu, services.GPU_SPECS, GPU_LINKS, MODEL.card_by_name)
    cpu = _full_name(req.cpu, services.CPU_SPECS, LINKS["cpus"], MODEL.cpu_by_name)
    answers = {}
    if gpu and cpu:
        full_names = {key: LINKS["games"].get(key) if key in services.GAMES else key for key in keys}
        asked = {key: name for key, name in full_names.items() if name in MODEL.b["game_weight"].index}
        one = next(iter(asked.values())) if len(asked) == 1 else None
        found = {r["game"]: r for r in MODEL.predict(gpu, cpu, req.resolution, req.setting, one)} if asked else {}
        built_in = bool(MODEL.cards.built_in[MODEL.card_by_name[gpu]])
        approximate = req.gpu in GPU_LINKS and LINKS["gpus"][req.gpu]["approximate"]
        for key, name in asked.items():
            answers[key] = {**_from_full(found[name], built_in, approximate), "ram_note": _ram_note(key, name, req.ram_gb)}
    rest = [key for key in keys if key not in answers]
    known = [key for key in rest if key in services.GAMES]
    if known and req.gpu in services.GPU_SPECS and req.cpu in services.CPU_SPECS and req.resolution in services.RESOLUTIONS:
        try:
            current = services.predict_many(req.gpu, req.cpu, [(key, req.resolution, req.setting) for key in known], req.ram_gb)
            answers.update({key: _from_current(r) for key, r in zip(known, current)})
        except ValueError:                   # the current model cannot answer either
            pass
    return {key: answers.get(key) or _nothing(NO_MATCH) for key in keys}


# ---------------------------------------------------------------- routes
@router.get("/options", response_model=SiteOptions, response_model_exclude_unset=True)
def site_flag():
    """The usual answer of /options, plus the sign for the pages. This route stands before the one in api_v1.py."""
    return {"resolutions": services.RESOLUTIONS, "settings": services.SETTINGS, "full_model": True}


@router.get("/full/site/options", response_model=SiteLists)
def site_options():
    games = [{"game_key": key, "name": name, "steam_release_year": year} for key, (name, year) in _games().items()]
    return {"gpus": GPUS, "cpus": CPUS, "games": games, "resolutions": list(full_model.RESOLUTIONS), "settings": services.SETTINGS}


@router.post("/full/site/predict", response_model=SitePredictOut)
def site_predict(req: SitePredictIn):
    games = _games()
    for name, known, kind in ((req.gpu, GPU_SET, "GPU"), (req.cpu, CPU_SET, "CPU"), (req.game, games, "game")):
        if name is not None and name not in known:
            raise ApiError(422, "unknown_value", f"Unknown {kind}: {name!r}")
    results = [{"game_key": key, "game_name": games[key][0], **answer} for key, answer in _predict(req, games).items()]
    results.sort(key=lambda r: (catalog.SORT_ORDER[r["verdict"]], -(r["fps_low"] or 0), r["game_name"]))
    return {"label": "Estimate, not measured", "count": len(results), "results": results}

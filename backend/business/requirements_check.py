"""Is this computer above what a game's Steam page asks for? Not an FPS prediction.

Each part is compared with the model named on the store page, using private benchmark scores that never leave the server.
A missing part of the answer stays missing: "Cannot tell". The columns that filter and sort are read once and kept in memory:
the same check as one SQL query took 0.8 seconds (measured 2026-12-25), from memory it takes a few milliseconds.
"""
import re
import string
import unicodedata
from functools import lru_cache
from types import SimpleNamespace

import numpy as np

from ..data import requirement_queries
from . import hardware_search
from .fps_check import pick
from .game_list import games

LABEL = "Requirements check, not an FPS prediction"
NEAR = 0.95                 # within 5% of the named model counts as equal (scores vary by about that)
STATUS = {"recommended": "Meets recommended", "minimum": "Meets minimum", "below": "Below the stated minimum, may still run",
          "cannot_tell": "Cannot tell"}
TIERS = {"light": "light", "medium": "medium_or_heavier"}     # the test cannot tell medium from heavy
TIER_LABEL = "Estimated from requirements, not measured"
PARTS = {"gpu": "graphics card", "cpu": "processor", "ram": "RAM"}
LEVELS = ("min", "rec")
MAX_WORDS = 8

# signs sort before digits and digits before letters, as people expect in a list of names
_SIGNS_FIRST = {ord(sign): chr(i + 1) for i, sign in enumerate(" " + string.punctuation)}


def name_order(name):
    plain = name if name.isascii() else "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    return plain.translate(_SIGNS_FIRST)


def short_name(name):
    """'Intel(R) Core(TM) i5-2500K CPU @ 3.30GHz' -> 'Intel Core i5-2500K'."""
    if not name:
        return None
    name = re.sub(r"\((R|TM|tm|r)\)", "", re.sub(r"\s+", " ", name))
    name = re.sub(r"\s*(CPU)?\s*@.*$| CPU$| (Two|Dual|Quad|Four|Six|Eight|\d+)-Core Processor$| Processor$", "", name)
    return re.sub(r"\s+", " ", name).replace("CPU ", "").strip()


@lru_cache(maxsize=1)
def index():
    rows, known = requirement_queries.all_needs(), games()
    column = {name: [row[name] for row in rows] for name in rows[0]}
    ids, reviews = np.array(column["steam_appid"]), np.array(column["reviews"])
    years = np.array([year or 0 for year in column["year"]])
    keys = [key if key in known else None for key in column["fps_key"]]
    order = [name_order(name.lower()) for name in column["name"]]
    return SimpleNamespace(
        rows=rows, keys=keys, search=[name.lower() for name in column["name"]], years=years, measured=np.array([k is not None for k in keys]),
        needs={f"{level}_{part}": np.array(column[f"{level}_{part}"], dtype=float) for level in LEVELS for part in PARTS},   # None -> NaN
        orders={"popular": np.lexsort((ids, -reviews)), "newest": np.lexsort((ids, -reviews, -years)),
                "name": np.array(sorted(range(len(rows)), key=lambda i: (order[i], ids[i])))})


def compare(have, need):
    """True / False / None (= cannot tell)."""
    return None if have is None or need is None else have >= NEAR * need


def statuses(needs, scores):
    """The answer for every game. One part below = below; else one part we cannot compare = cannot_tell;
    else recommended when all three parts reach that level, otherwise minimum. Same rule per part as compare()."""
    have = {part: np.nan if scores[part] is None else scores[part] for part in PARTS}
    level = {name: [(needs[f"{name}_{p}"], have[p]) for p in PARTS] for name in LEVELS}
    below = np.logical_or.reduce([mine < NEAR * need for need, mine in level["min"]])        # NaN compares as False
    unknown = np.logical_or.reduce([np.isnan(need) | np.isnan(mine) for need, mine in level["min"]])
    best = np.logical_and.reduce([mine >= NEAR * need for need, mine in level["rec"]])
    return np.select([below, unknown, best], ["below", "cannot_tell", "recommended"], "minimum")


def _reason(status, parts):
    """One plain sentence naming what decided the answer. The website translates these sentences by their start."""
    def named(items):
        return ", ".join(PARTS[p["part"]] for p in items) + "."
    if status == "below":
        return "Below the stated minimum: " + named(p for p in parts if p["minimum_ok"] is False)
    if status == "recommended":
        return "Graphics card, processor and RAM all reach the recommended level."
    if status == "minimum":
        short = [p for p in parts if p["recommended_ok"] is False]
        return ("Reaches the minimum. Below the recommended level: " + named(short) if short
                else "Reaches the minimum. The recommended level could not be compared in full.")
    unnamed = [p for p in parts if p["minimum"] is None]
    if unnamed:
        return "The store page gives nothing we can compare for: " + named(unnamed)
    missing = [p for p in parts if p["minimum_ok"] is None]
    if [p["part"] for p in missing] == ["ram"]:
        return "Add your RAM to get an answer."
    return "We have no benchmark score for your: " + named(p for p in missing if p["part"] != "ram")


def _game(row, key, names, status, asked, scores):
    def stated(level, part):
        if part != "ram":
            return short_name(names[f"{level}_{part}"])
        return None if row[f"{level}_ram"] is None else f"{row[f'{level}_ram']:g} GB"
    parts = [{"part": part, "yours": asked[part], "minimum": stated("min", part), "recommended": stated("rec", part),
              "minimum_ok": compare(scores[part], row[f"min_{part}"]), "recommended_ok": compare(scores[part], row[f"rec_{part}"])}
             for part in PARTS]
    return {"steam_appid": row["steam_appid"], "name": row["name"], "steam_release_year": row["year"], "fps_game_key": key,
            "status": status, "status_label": STATUS.get(status), "reason": _reason(status, parts) if status else None,
            "tier": TIERS.get(row["load_tier"]), "tier_label": TIER_LABEL if row["load_tier"] else None, "parts": parts}


def search(gpu=None, cpu=None, ram_gb=None, q="", status=None, year_from=None, year_to=None, measured=None,
           sort="popular", page=1, page_size=24):
    """One page of games, each with its check. Without a computer: a plain list of games."""
    scores = {"gpu": pick(hardware_search.graphics_cards(), gpu, "GPU").score if gpu else None,
              "cpu": pick(hardware_search.processors(), cpu, "CPU").score if cpu else None, "ram": ram_gb}
    asked = {"gpu": gpu, "cpu": cpu, "ram": None if ram_gb is None else f"{ram_gb} GB"}
    all_games = index()
    status_of = statuses(all_games.needs, scores) if gpu else None
    fits = np.ones(len(all_games.rows), dtype=bool)
    if status and gpu:
        fits &= status_of == status
    if year_from is not None:
        fits &= all_games.years >= year_from
    if year_to is not None:
        fits &= (all_games.years <= year_to) & (all_games.years > 0)         # 0 = year unknown
    if measured is not None:
        fits &= all_games.measured == measured
    found = all_games.orders[sort][fits[all_games.orders[sort]]]
    words = q.lower().split()[:MAX_WORDS]
    if words:
        found = [i for i in found.tolist() if all(word in all_games.search[i] for word in words)]
    shown = [int(i) for i in found[(page - 1) * page_size:page * page_size]]
    names = {row["steam_appid"]: row for row in requirement_queries.hardware_names(
        [all_games.rows[i]["steam_appid"] for i in shown])} if shown else {}
    return {"label": LABEL, "total": len(found), "page": page, "page_size": page_size, "pages": -(-len(found) // page_size),
            "items": [_game(all_games.rows[i], all_games.keys[i], names[all_games.rows[i]["steam_appid"]],
                            str(status_of[i]) if gpu else None, asked, scores) for i in shown]}

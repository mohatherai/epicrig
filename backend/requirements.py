"""Requirements check: is this computer above what a game's Steam page asks for? Not an FPS prediction.

Each part (graphics card, processor, RAM) is compared with the model named on the store page, using private
benchmark scores that never leave the server. A missing part of the answer stays missing: "Cannot tell".
The data is filled by scripts/build_requirement_index.py; restart the server after running it.

Searching happens in memory: the few columns that filter and sort are read once (about 155,000 games). Sorting
in the database needed more memory than a small SQL Server has, and such searches failed after 10 seconds.
Only the page that is shown is read from the database, by its keys.
"""
import string
import threading
import unicodedata
from functools import lru_cache
from types import SimpleNamespace

import numpy as np

from backend.db import query

LABEL = "Requirements check, not an FPS prediction"
NEAR = 0.95                 # our choice: within 5% of the named model counts as equal (scores vary by about that)
STATUS = {"recommended": "Meets recommended", "minimum": "Meets minimum", "below": "Below the stated minimum, may still run",
          "cannot_tell": "Cannot tell"}
TIERS = {"light": "light", "medium": "medium_or_heavier"}     # the test cannot tell medium from heavy
TIER_LABEL = "Estimated from requirements, not measured"
MAX_WORDS = 8               # a longer search never helps
PARTS = ("gpu", "cpu", "ram")
PART_NAME = {"gpu": "graphics card", "cpu": "processor", "ram": "RAM"}


@lru_cache(maxsize=1)
def _scores():
    """{(kind, name): score} of the hardware the site offers. A failure is not remembered."""
    return {(kind.strip(), name): score for kind, name, score in query("SELECT kind, name, score FROM dbo.site_hardware")}


def compare(have, need):
    """True / False / None (= cannot tell)."""
    return None if have is None or need is None else have >= NEAR * need


# signs sort before digits and digits before letters, as people expect in a list of names
_SIGNS_FIRST = {ord(sign): chr(i + 1) for i, sign in enumerate(" " + string.punctuation)}


def _name_order(name):
    plain = name if name.isascii() else "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    return plain.translate(_SIGNS_FIRST)


def _read_index():
    columns = [f"{level}_{part}" for level in ("min", "rec") for part in PARTS]
    rows = query(f"SELECT steam_appid, search_name, release_year, reviews, game_key, {', '.join(columns)} FROM dbo.requirement_index")
    ids, names, years, reviews, keys, *needs = zip(*rows)
    index = SimpleNamespace(
        ids=np.array(ids), names=names, years=np.array([y or 0 for y in years]), reviews=np.array(reviews),
        measured=np.array([k is not None for k in keys]),
        needs={c: np.array(values, dtype=float) for c, values in zip(columns, needs)})       # None becomes NaN
    order = [_name_order(name) for name in names]
    index.orders = {"popular": np.lexsort((index.ids, -index.reviews)),
                    "newest": np.lexsort((index.ids, -index.reviews, -index.years)),
                    "name": np.array(sorted(range(len(names)), key=lambda i: (order[i], ids[i])))}
    return index


_index = None
_reading = threading.Lock()


def index():
    """The columns that filter and sort. Read once; a failure is not remembered."""
    global _index
    if _index is None:
        with _reading:                              # the first visitors wait for one reading, not one each
            if _index is None:
                _index = _read_index()
    return _index


def _statuses(needs, scores):
    """The answer for every game. One part below = below; else one part we cannot compare = cannot_tell;
    else recommended when all three parts reach that level, otherwise minimum. Same rule per part as compare()."""
    have = {part: np.nan if scores[part] is None else scores[part] for part in PARTS}
    level = {name: [(needs[f"{name}_{p}"], have[p]) for p in PARTS] for name in ("min", "rec")}
    below = np.logical_or.reduce([mine < NEAR * need for need, mine in level["min"]])        # NaN compares as False
    unknown = np.logical_or.reduce([np.isnan(need) | np.isnan(mine) for need, mine in level["min"]])
    best = np.logical_and.reduce([mine >= NEAR * need for need, mine in level["rec"]])
    return np.select([below, unknown, best], ["below", "cannot_tell", "recommended"], "minimum")


def _reason(status, parts):
    """One plain sentence naming what decided the answer. The website translates these sentences by their start."""
    named = lambda items: ", ".join(PART_NAME[p["part"]] for p in items) + "."  # noqa: E731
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


def _game(row, status, asked, scores):
    parts = []
    for part in PARTS:
        text = (lambda level: getattr(row, f"{level}_{part}_name")) if part != "ram" else (
            lambda level: None if getattr(row, f"{level}_ram") is None else f"{getattr(row, f'{level}_ram'):g} GB")
        yours = asked[part] if part != "ram" or asked["ram"] is None else f"{asked['ram']} GB"
        parts.append({"part": part, "yours": yours, "minimum": text("min"), "recommended": text("rec"),
                      "minimum_ok": compare(scores[part], getattr(row, f"min_{part}")),
                      "recommended_ok": compare(scores[part], getattr(row, f"rec_{part}"))})
    return {"steam_appid": row.steam_appid, "name": row.name, "steam_release_year": row.release_year,
            "measured_game_key": row.game_key, "status": status, "status_label": STATUS.get(status),
            "reason": _reason(status, parts) if status else None,
            "tier": TIERS.get(row.tier), "tier_label": TIER_LABEL if row.tier else None, "parts": parts}


def search(gpu=None, cpu=None, ram_gb=None, q="", status=None, year_from=None, year_to=None, measured=None,
           sort="popular", page=1, page_size=24):
    """One page of games, each with its check. gpu and cpu must be names the site offers (checked by the caller)."""
    known = _scores()
    asked = {"gpu": gpu, "cpu": cpu, "ram": ram_gb}
    scores = {"gpu": known.get(("gpu", gpu)), "cpu": known.get(("cpu", cpu)), "ram": ram_gb}
    games = index()
    status_of = _statuses(games.needs, scores) if gpu else None      # no computer given: a plain list of games
    fits = np.ones(len(games.ids), dtype=bool)
    if status and gpu:
        fits &= status_of == status
    if year_from is not None:
        fits &= games.years >= year_from
    if year_to is not None:
        fits &= (games.years <= year_to) & (games.years > 0)         # 0 = year unknown
    if measured is not None:
        fits &= games.measured == measured
    found = games.orders[sort][fits[games.orders[sort]]]
    words = q.lower().split()[:MAX_WORDS]
    if words:
        found = [i for i in found.tolist() if all(word in games.names[i] for word in words)]
    total = len(found)
    shown = {int(games.ids[i]): str(status_of[i]) if gpu else None for i in found[(page - 1) * page_size:page * page_size]}
    rows = {row.steam_appid: row for row in query(
        f"SELECT * FROM dbo.requirement_index WHERE steam_appid IN ({', '.join('?' * len(shown))})", *shown)} if shown else {}
    return {"label": LABEL, "total": total, "page": page, "page_size": page_size, "pages": -(-total // page_size),
            "items": [_game(rows[appid], answer, asked, scores) for appid, answer in shown.items() if appid in rows]}

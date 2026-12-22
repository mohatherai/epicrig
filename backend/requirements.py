"""Requirements check: is this computer above what a game's Steam page asks for? Not an FPS prediction.

Each part (graphics card, processor, RAM) is compared with the model named on the store page, using private
benchmark scores that never leave the server. A missing part of the answer stays missing: "Cannot tell".
The data is filled by scripts/build_requirement_index.py.
"""
from functools import lru_cache

from backend.db import get_connection

LABEL = "Requirements check, not an FPS prediction"
NEAR = 0.95                 # our choice: within 5% of the named model counts as equal (scores vary by about that)
STATUS = {"recommended": "Meets recommended", "minimum": "Meets minimum", "below": "Below the stated minimum, may still run",
          "cannot_tell": "Cannot tell"}
TIERS = {"light": "light", "medium": "medium_or_heavier"}     # the test cannot tell medium from heavy
TIER_LABEL = "Estimated from requirements, not measured"
SORTS = {"popular": "g.reviews DESC, g.steam_appid", "name": "g.name, g.steam_appid",
         "newest": "g.release_year DESC, g.reviews DESC, g.steam_appid"}
PARTS = ("gpu", "cpu", "ram")
PART_NAME = {"gpu": "graphics card", "cpu": "processor", "ram": "RAM"}


@lru_cache(maxsize=1)
def _scores():
    """{(kind, name): score} of the hardware the site offers. A failure is not remembered."""
    return {(kind.strip(), name): score for kind, name, score in _run("SELECT kind, name, score FROM dbo.site_hardware")}


def _run(sql, *values):
    connection = get_connection()
    connection.timeout = 10
    try:
        return connection.cursor().execute(sql, *values).fetchall()
    finally:
        connection.close()


def compare(have, need):
    """True / False / None (= cannot tell)."""
    return None if have is None or need is None else have >= NEAR * need


def overall(minimum, recommended):
    """The rule for one game, from the three answers per level. _STATUS_SQL says the same in SQL."""
    if False in minimum:
        return "below"
    if None in minimum:
        return "cannot_tell"
    return "recommended" if all(recommended) else "minimum"


def _ok(level, part):
    need = f"g.{level}_{part}"
    return f"CASE WHEN me.{part} IS NULL OR {need} IS NULL THEN NULL WHEN me.{part} >= {NEAR} * {need} THEN 1 ELSE 0 END"


_STATUS_SQL = ("CASE WHEN 0 IN (a.min_gpu, a.min_cpu, a.min_ram) THEN 'below' "
               "WHEN a.min_gpu + a.min_cpu + a.min_ram IS NULL THEN 'cannot_tell' "
               "WHEN a.rec_gpu + a.rec_cpu + a.rec_ram = 3 THEN 'recommended' ELSE 'minimum' END")
_FROM = ("FROM dbo.requirement_index g CROSS JOIN (SELECT CAST(? AS REAL) gpu, CAST(? AS REAL) cpu, CAST(? AS REAL) ram) me "
         "CROSS APPLY (SELECT " + ", ".join(f"{_ok(level, p)} AS {level}_{p}" for level in ("min", "rec") for p in PARTS) + ") a "
         f"CROSS APPLY (SELECT {_STATUS_SQL} AS status) s ")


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


def _game(row, asked, scores):
    parts = []
    for part in PARTS:
        text = (lambda level: getattr(row, f"{level}_{part}_name")) if part != "ram" else (
            lambda level: None if getattr(row, f"{level}_ram") is None else f"{getattr(row, f'{level}_ram'):g} GB")
        yours = asked[part] if part != "ram" or asked["ram"] is None else f"{asked['ram']} GB"
        parts.append({"part": part, "yours": yours, "minimum": text("min"), "recommended": text("rec"),
                      "minimum_ok": compare(scores[part], getattr(row, f"min_{part}")),
                      "recommended_ok": compare(scores[part], getattr(row, f"rec_{part}"))})
    status = row.status if asked["gpu"] else None           # no computer given: a plain list of games
    return {"steam_appid": row.steam_appid, "name": row.name, "steam_release_year": row.release_year,
            "measured_game_key": row.game_key, "status": status, "status_label": STATUS.get(status),
            "reason": _reason(status, parts) if status else None,
            "tier": TIERS.get(row.tier), "tier_label": TIER_LABEL if row.tier else None, "parts": parts}


def _like(word):
    return "%" + word.replace("[", "[[]").replace("%", "[%]").replace("_", "[_]") + "%"


def search(gpu=None, cpu=None, ram_gb=None, q="", status=None, year_from=None, year_to=None, measured=None,
           sort="popular", page=1, page_size=24):
    """One page of games, each with its check. gpu and cpu must be names the site offers (checked by the caller)."""
    known = _scores()
    asked = {"gpu": gpu, "cpu": cpu, "ram": ram_gb}
    scores = {"gpu": known.get(("gpu", gpu)), "cpu": known.get(("cpu", cpu)), "ram": ram_gb}
    where, values = [], [scores[p] for p in PARTS]
    for word in q.lower().split():
        where.append("g.search_name LIKE ? COLLATE Latin1_General_BIN2")
        values.append(_like(word))
    for test, value in (("s.status = ?", status), ("g.release_year >= ?", year_from), ("g.release_year <= ?", year_to)):
        if value is not None:
            where.append(test)
            values.append(value)
    if measured is not None:
        where.append(f"g.game_key IS {'NOT ' if measured else ''}NULL")
    rule = "WHERE " + " AND ".join(where) + " " if where else ""
    total = _run(f"SELECT COUNT(*) {_FROM}{rule}", *values)[0][0]
    rows = _run(f"SELECT g.*, s.status {_FROM}{rule}ORDER BY {SORTS[sort]} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
                *values, (page - 1) * page_size, page_size) if total else []
    return {"label": LABEL, "total": total, "page": page, "page_size": page_size,
            "pages": -(-total // page_size), "items": [_game(row, asked, scores) for row in rows]}

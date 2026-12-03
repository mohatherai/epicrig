"""Games for this PC: one FPS estimate for every game in the database."""
from backend import services
from backend.db import list_games

# None = no estimate
SORT_ORDER = {"smooth": 0, "playable": 1, "borderline": 2, "poor": 3, None: 4}
INFO_FIELDS = ["game_key", "display_name", "release_year", "genre", "description", "age_rating"]
ESTIMATE_FIELDS = ["fps_low", "fps_mid", "fps_high", "verdict", "verdict_label"]


def build_catalog(gpu, cpu, resolution, setting):
    """Return {"cards": [...], "warnings": [...]}, best games first.

    Raises ValueError for a bad choice and ConnectionError if the database fails.
    """
    if gpu not in services.GPU_SPECS:
        raise ValueError(f"Unknown GPU: {gpu!r}")
    if cpu not in services.CPU_SPECS:
        raise ValueError(f"Unknown CPU: {cpu!r}")

    try:
        games = list_games()
    except Exception as error:
        raise ConnectionError("Could not read the games table.") from error

    cards = []
    warnings = {}                                    # a dict keeps order and drops repeats
    for game in games:
        card = {field: game[field] for field in INFO_FIELDS}
        card.update({field: None for field in ESTIMATE_FIELDS})
        card["status"] = "no_estimate"
        if game["game_key"] in services.GAMES:       # the same check predict() makes
            result = services.predict(gpu, cpu, game["game_key"], resolution, setting)
            card.update({field: result[field] for field in ESTIMATE_FIELDS})
            card["status"] = "ok"
            warnings.update(dict.fromkeys(result["warnings"]))
        cards.append(card)

    # By verdict first, then the higher low-end FPS first.
    cards.sort(key=lambda c: (SORT_ORDER[c["verdict"]], -(c["fps_low"] or 0)))
    return {"cards": cards, "warnings": list(warnings)}

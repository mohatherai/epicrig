"""Games for this PC: one FPS estimate for every game in the database."""
from backend import services
from backend.db import list_games

# None = no estimate
SORT_ORDER = {"smooth": 0, "playable": 1, "borderline": 2, "unknown": 3, "poor": 4, None: 5}
INFO_FIELDS = ["game_key", "display_name", "description", "age_rating"]
ESTIMATE_FIELDS = ["fps_low", "fps_mid", "fps_high", "likely_low", "likely_high", "verdict", "verdict_label",
                   "sample_count", "game_sample_count", "confidence", "estimate_label", "ram_warning"]


def game_details(row):
    """A site_games row under the API's names. The year is the one on Steam. The genre is marked unreliable:
    Steam's primary genre is "Action" for every game that has one."""
    return {**{field: row[field] for field in INFO_FIELDS},
            "steam_release_year": row["release_year"], "genre": row["genre"], "genre_reliable": False}


def build_catalog(gpu, cpu, resolution, setting, ram_gb=None):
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

    # One batch for every game the model knows (same numbers as one predict() per game).
    known = [game["game_key"] for game in games if game["game_key"] in services.GAMES]
    estimates = dict(zip(known, services.predict_many(
        gpu, cpu, [(key, resolution, setting) for key in known], ram_gb)))

    cards = []
    warnings = {}                                    # a dict keeps order and drops repeats
    for game in games:
        card = game_details(game)
        card.update({field: None for field in ESTIMATE_FIELDS})
        card["status"] = "no_estimate"
        if game["game_key"] in estimates:
            result = estimates[game["game_key"]]
            card.update({field: result[field] for field in ESTIMATE_FIELDS})
            card["status"] = "ok"
            warnings.update(dict.fromkeys(result["warnings"]))
        cards.append(card)

    # By verdict first, then the higher low-end FPS first.
    cards.sort(key=lambda c: (SORT_ORDER[c["verdict"]], -(c["fps_low"] or 0)))
    return {"cards": cards, "warnings": list(warnings)}

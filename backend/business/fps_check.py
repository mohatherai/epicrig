"""The Check and Compare pages: names in, one answer per game out."""
from . import fps_estimator, hardware_search
from .game_list import games

LABEL = "Estimate, not measured"
APPROXIMATE = "The benchmark score of this graphics card is approximate: versions with different memory share one score."
ORDER = {"smooth": 0, "playable": 1, "borderline": 2, "unknown": 3, "poor": 4, None: 5}


class UnknownName(ValueError):
    pass


def pick(menu, name, kind):
    if name not in menu:
        raise UnknownName(f"Unknown {kind}: {name!r}")
    return menu[name]


def _ram_note(game, ram_gb):
    """A rule from the store page. The FPS model knows nothing about RAM."""
    if ram_gb is None or not game.min_ram_gb or ram_gb >= game.min_ram_gb:
        return None
    return (f"Below the game's minimum RAM ({game.min_ram_gb:g} GB). This is a rule from its store page, "
            "not a measured effect; the FPS range does not account for it.")


def results(card, processor, resolution, setting, game=None, ram_gb=None):
    """card and processor: hardware from hardware_search. All games when none is named; the best ones first."""
    chosen = {game: pick(games(), game, "game")} if game is not None else games()
    found = fps_estimator.answers(card.key, processor.key, resolution, setting, {key: g.name for key, g in chosen.items()})
    items = []
    for key, answer in found.items():
        if card.approximate and answer["confidence"] != "none":
            answer["details"].append(APPROXIMATE)
        items.append({"game_key": key, "game_name": chosen[key].name, **answer, "ram_note": _ram_note(chosen[key], ram_gb)})
    return sorted(items, key=lambda r: (ORDER[r["verdict"]], -(r["fps_low"] or 0), r["game_name"]))


def check(gpu, cpu, resolution, setting, game=None, ram_gb=None):
    card = pick(hardware_search.graphics_cards(), gpu, "GPU")
    processor = pick(hardware_search.processors(), cpu, "CPU")
    items = results(card, processor, resolution, setting, game, ram_gb)
    return {"label": LABEL, "count": len(items), "results": items}

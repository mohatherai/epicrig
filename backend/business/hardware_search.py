"""The names a visitor can pick, and which card or processor each one is. A name is linked exactly or not at all."""
from functools import lru_cache
from types import SimpleNamespace

from ..data import hardware_queries
from . import fps_estimator


def _menu(rows, id_column, site_names, model_key, extra_names=()):
    """{name: hardware}. The site's own names come first; any other name is added when no site name stands for it.
    An extra name stands beside the hardware's own name and never replaces it.

    model_key: a database row -> its key in the FPS model, or None. Hardware without one is left out: it can get no estimate."""
    by_id = {row[id_column]: row for row in rows}
    menu, taken = {}, set()

    def add(name, row, approximate=False, replaces=True):
        key = model_key(row)
        if key is not None:
            menu[name] = SimpleNamespace(name=name, id=row[id_column], key=key, score=row["score"], approximate=approximate)
            if replaces:
                taken.add(key)
    for alias in site_names:
        add(alias["alias"], by_id[alias[id_column]], alias.get("is_approximate", False))
    for alias in extra_names:
        add(alias["alias"], by_id[alias[id_column]], alias["is_approximate"], replaces=False)
    for row in rows:
        if model_key(row) not in taken:
            add(row["name"], row)
    return menu


@lru_cache(maxsize=1)
def graphics_cards():
    cards = fps_estimator.model()["cards"]
    menu = _menu(hardware_queries.graphics_cards(), "gpu_id", hardware_queries.graphics_card_site_names(),
                 lambda row: row["match_key"] if row["match_key"] in cards.index else None,
                 hardware_queries.graphics_card_extra_names())
    # Not a card of its own in the benchmark list: its score belongs to the processor.
    vega = fps_estimator.VEGA_7
    menu[cards.name[vega]] = SimpleNamespace(name=cards.name[vega], id=None, key=vega, score=None, approximate=False)
    return menu


@lru_cache(maxsize=1)
def processors():
    by_name = {name: key for key, name in fps_estimator.model()["cpus"].name.items()}
    return _menu(hardware_queries.processors(), "cpu_id", hardware_queries.processor_site_names(), lambda row: by_name.get(row["name"]))


@lru_cache(maxsize=2)
def by_id(kind):
    """{database id: hardware}, for the devices in shops. kind: gpu or cpu."""
    return {item.id: item for item in (graphics_cards() if kind == "gpu" else processors()).values() if item.id is not None}


def of_listing(row):
    """(card, processor) of a device in a shop, or None when one of them gets no estimate."""
    card = by_id("gpu").get(row["gpu_id"]) or graphics_cards().get(row["gpu_name"])
    processor = by_id("cpu").get(row["cpu_id"]) or processors().get(row["cpu_name"])
    return (card, processor) if card and processor else None


def search(menu, q, limit):
    """(how many, names containing every word). The names starting with the text come first."""
    words, start = q.lower().split(), q.lower().strip()
    found = [name for name in menu if all(word in name.lower() for word in words)]
    found.sort(key=lambda name: (not name.lower().startswith(start), name))
    return len(found), found[:limit]

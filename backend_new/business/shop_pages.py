"""What a visitor sees of a shop. The FPS of a device is never stored: it comes from the same estimator as the Check page."""
from ..data import shop_queries
from . import fps_check, hardware_search

NO_ESTIMATE = "No estimate for this device."
PRIVATE_COLUMNS = ("gpu_id", "cpu_id")
SMOOTH_ENOUGH = 30


class NotFound(LookupError):
    pass


def _found(row, what):
    if row is None:
        raise NotFound(f"This {what} does not exist or is not available now.")
    return row


def _public(listing):
    return {name: value for name, value in listing.items() if name not in PRIVATE_COLUMNS}


def shops():
    return shop_queries.active_shops()


def shop(slug):
    found = _found(shop_queries.shop(slug), "shop")
    return {**found, "listings": [_public(row) for row in shop_queries.listings_of(slug)]}


def listing(listing_id):
    return _public(_found(shop_queries.listing(listing_id), "device"))


def listing_fps(listing_id, resolution, setting):
    """How strong the device is (games whose low end reaches 30 FPS) and the answer for every game."""
    row = _found(shop_queries.listing(listing_id), "device")
    card, processor = hardware_search.by_id("gpu").get(row["gpu_id"]), hardware_search.by_id("cpu").get(row["cpu_id"])
    if card is None or processor is None:
        return {"label": fps_check.LABEL, "note": NO_ESTIMATE, "games_at_30": None, "games_estimated": 0, "results": []}
    results = fps_check.results(card, processor, resolution, setting, ram_gb=row["ram_gb"])
    given = [r for r in results if r["fps_low"] is not None]
    return {"label": fps_check.LABEL, "note": None if given else NO_ESTIMATE, "games_estimated": len(given),
            "games_at_30": sum(r["fps_low"] >= SMOOTH_ENOUGH for r in given) if given else None, "results": results}

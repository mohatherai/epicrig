"""What a visitor sees of a shop. The FPS of a device is never stored: it comes from the same estimator as the Check page."""
from functools import lru_cache

from ..data import shop_queries
from . import fees, fps_check, hardware_search

NO_ESTIMATE = "No estimate for this device."
PRIVATE_COLUMNS = ("gpu_id", "cpu_id", "shop_id", "seller_name", "seller_city", "seller_whatsapp")
SMOOTH_ENOUGH = 30
STRENGTH_AT = (720, "low")


class NotFound(LookupError):
    pass


def _found(row, what):
    if row is None:
        raise NotFound(f"This {what} does not exist or is not available now.")
    return row


@lru_cache(maxsize=1000)
def _strength(gpu_name, cpu_name):
    """The same two parts always get the same answer, so a shop's page does not calculate it again for every visitor."""
    results = fps_check.results(hardware_search.graphics_cards()[gpu_name], hardware_search.processors()[cpu_name], *STRENGTH_AT)
    given = [r for r in results if r["fps_low"] is not None]
    return {"games_at_30": sum(r["fps_low"] >= SMOOTH_ENOUGH for r in given) if given else None, "games_estimated": len(given)}


def _public(listing, with_number=False):
    """strength: at 720p on Low, where the Check page starts too. The number of a private seller stands only on the laptop's own page."""
    parts = hardware_search.of_listing(listing)
    strength = _strength(parts[0].name, parts[1].name) if parts else {"games_at_30": None, "games_estimated": 0}
    seller = None if listing["shop_id"] else {"name": listing["seller_name"], "city": listing["seller_city"], "whatsapp": listing["seller_whatsapp"] if with_number else None}
    return {**{name: value for name, value in listing.items() if name not in PRIVATE_COLUMNS}, **strength, "seller": seller}


def shops():
    return shop_queries.active_shops()


def shop(slug):
    fees.write_down()
    found = _found(shop_queries.shop(slug), "shop")
    return {**found, "listings": [_public(row) for row in shop_queries.listings_of(slug)]}


def private_listings():
    return [_public(row) for row in shop_queries.private_listings()]


def listing(listing_id):
    fees.write_down()
    return _public(_found(shop_queries.listing(listing_id), "device"), with_number=True)


def listing_fps(listing_id, resolution, setting):
    """How strong the device is (games whose low end reaches 30 FPS) and the answer for every game."""
    row = _found(shop_queries.listing(listing_id), "device")
    parts = hardware_search.of_listing(row)
    if parts is None:
        return {"label": fps_check.LABEL, "note": NO_ESTIMATE, "games_at_30": None, "games_estimated": 0, "results": []}
    results = fps_check.results(*parts, resolution, setting, ram_gb=row["ram_gb"])
    given = [r for r in results if r["fps_low"] is not None]
    return {"label": fps_check.LABEL, "note": None if given else NO_ESTIMATE, "games_estimated": len(given),
            "games_at_30": sum(r["fps_low"] >= SMOOTH_ENOUGH for r in given) if given else None, "results": results}

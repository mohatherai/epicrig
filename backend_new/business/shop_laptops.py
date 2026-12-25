"""What a shop does with its own laptops. The shop always comes from the sign-in, never from the request."""
from ..data import account_queries, laptop_queries, photo_files
from . import accounts, hardware_search, photos
from .problems import Problem

MOST_PHOTOS = 8


def _my_shop(code):
    user = accounts.signed_in(code)
    shop = account_queries.shop_of(user["user_id"])
    if shop is None:
        raise Problem("not_allowed")
    return user, shop


def _open_shop(code):
    """Only an activated shop whose agreement has not ended may change anything."""
    user, shop = _my_shop(code)
    if shop["status"] != "active" or shop["ended"]:
        raise Problem("shop_closed")
    return user["user_id"], shop["shop_id"]


def _mine(found):
    """The same answer for a laptop of another shop and for one that does not exist."""
    if not found:
        raise Problem("not_yours")
    return found


def _with_hardware(values):
    """A name from our lists is linked to its card or processor. Any other name is kept as written and gets no estimate."""
    card, processor = hardware_search.graphics_cards().get(values["gpu_name"]), hardware_search.processors().get(values["cpu_name"])
    return {**values, "gpu_id": card and card.id, "cpu_id": processor and processor.id}


def _shown(row):
    known = hardware_search.of_listing(row) is not None
    return {**{name: value for name, value in row.items() if name not in ("gpu_id", "cpu_id")}, "has_estimate": known}


def laptops(code):
    _, shop = _my_shop(code)
    return [_shown(row) for row in laptop_queries.of_shop(shop["shop_id"])]


def _one(shop_id, listing_id):
    return _shown(_mine(laptop_queries.one(shop_id, listing_id)))


def add(code, values):
    user_id, shop_id = _open_shop(code)
    return _one(shop_id, laptop_queries.add(shop_id, user_id, _with_hardware(values)))


def change(code, listing_id, values):
    user_id, shop_id = _open_shop(code)
    _mine(laptop_queries.change(shop_id, user_id, listing_id, _with_hardware(values)))
    return _one(shop_id, listing_id)


def show(code, listing_id, visible):
    user_id, shop_id = _open_shop(code)
    _mine(laptop_queries.show(shop_id, user_id, listing_id, visible))
    return _one(shop_id, listing_id)


def add_photo(code, listing_id, content):
    _, shop_id = _open_shop(code)
    if len(_mine(laptop_queries.one(shop_id, listing_id))["photos"]) >= MOST_PHOTOS:
        raise Problem("photo_count")
    path = photo_files.save(listing_id, photos.cleaned(content))
    saved = False
    try:
        saved = laptop_queries.add_photo(shop_id, listing_id, path, MOST_PHOTOS)
    finally:
        if not saved:                              # no file without its row
            photo_files.remove(path)
    if not saved:
        raise Problem("photo_count")
    return _one(shop_id, listing_id)


def remove_photo(code, listing_id, photo_id):
    _, shop_id = _open_shop(code)
    photo_files.remove(_mine(laptop_queries.remove_photo(shop_id, listing_id, photo_id)))
    return _one(shop_id, listing_id)


def first_photo(code, listing_id, photo_id):
    _, shop_id = _open_shop(code)
    _mine(laptop_queries.first_photo(shop_id, listing_id, photo_id))
    return _one(shop_id, listing_id)


def photo_file(code, path):
    """Everyone sees the photos of a visible laptop. Those of a hidden one only its shop sees. None = not there."""
    owner = laptop_queries.photo_shop(path)
    if owner is None:
        return None
    if not owner["visible"]:
        try:
            _, shop = _my_shop(code)
        except Problem:
            return None
        if shop["shop_id"] != owner["shop_id"]:
            return None
    return photo_files.find(path)

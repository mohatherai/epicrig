"""What a shop or a private seller does with the own laptops. The owner always comes from the sign-in, never from the request."""
from ..data import account_queries, laptop_queries, photo_files, seller_queries
from . import accounts, hardware_search, photos
from .problems import Problem

MOST_PHOTOS = 8
NEW_PRIVATE_A_DAY = 10


def _owner(code):
    """The person, and the person's shop or None for a private seller. The admin sells nothing."""
    user = accounts.signed_in(code)
    shop = account_queries.shop_of(user["user_id"])
    if shop is None and user["is_admin"]:
        raise Problem("not_allowed")
    return user, shop


def open_owner(code):
    """Only an activated shop whose agreement has not ended, or a seller whose phone was checked, may change anything."""
    user, shop = _owner(code)
    if shop is None:
        if user["status"] != "active":
            raise Problem("phone_unchecked")
        return user["user_id"], None
    if shop["status"] != "active" or shop["ended"]:
        raise Problem("shop_closed")
    return user["user_id"], shop["shop_id"]


def _mine(found):
    """The same answer for a laptop of somebody else and for one that does not exist."""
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
    user, shop = _owner(code)
    return [_shown(row) for row in laptop_queries.of_owner(user["user_id"], shop and shop["shop_id"])]


def one(user_id, shop_id, listing_id):
    return _shown(_mine(laptop_queries.one(user_id, shop_id, listing_id)))


def add(code, values):
    user_id, shop_id = open_owner(code)
    if shop_id is None and seller_queries.added_today(user_id) >= NEW_PRIVATE_A_DAY:
        raise Problem("too_many_laptops")
    return one(user_id, shop_id, laptop_queries.add(user_id, shop_id, _with_hardware(values)))


def change(code, listing_id, values):
    user_id, shop_id = open_owner(code)
    _mine(laptop_queries.change(user_id, shop_id, listing_id, _with_hardware(values)))
    return one(user_id, shop_id, listing_id)


def show(code, listing_id, visible):
    """A private laptop is never shown by its seller: the admin approves it."""
    user_id, shop_id = open_owner(code)
    if shop_id is None:
        raise Problem("not_allowed")
    _mine(laptop_queries.show(user_id, shop_id, listing_id, visible))
    return one(user_id, shop_id, listing_id)


def add_photo(code, listing_id, content):
    user_id, shop_id = open_owner(code)
    if len(_mine(laptop_queries.one(user_id, shop_id, listing_id))["photos"]) >= MOST_PHOTOS:
        raise Problem("photo_count")
    path = photo_files.save(listing_id, photos.cleaned(content))
    saved = False
    try:
        saved = laptop_queries.add_photo(user_id, shop_id, listing_id, path, MOST_PHOTOS)
    finally:
        if not saved:                              # no file without its row
            photo_files.remove(path)
    if not saved:
        raise Problem("photo_count")
    return one(user_id, shop_id, listing_id)


def remove_photo(code, listing_id, photo_id):
    user_id, shop_id = open_owner(code)
    photo_files.remove(_mine(laptop_queries.remove_photo(user_id, shop_id, listing_id, photo_id)))
    return one(user_id, shop_id, listing_id)


def first_photo(code, listing_id, photo_id):
    user_id, shop_id = open_owner(code)
    _mine(laptop_queries.first_photo(user_id, shop_id, listing_id, photo_id))
    return one(user_id, shop_id, listing_id)


def photo_file(code, path):
    """Everyone sees the photos of a visible laptop. Those of a hidden one only its owner sees, and the admin when a private laptop waits for approval. None = not there."""
    owner = laptop_queries.photo_owner(path)
    if owner is None:
        return None
    if not owner["visible"]:
        try:
            user = accounts.signed_in(code)
        except Problem:
            return None
        shop = account_queries.shop_of(user["user_id"])
        mine = shop["shop_id"] == owner["shop_id"] if shop else owner["shop_id"] is None and user["user_id"] == owner["user_id"]
        to_approve = user["is_admin"] and owner["shop_id"] is None and owner["status"] == "waiting"
        if not (mine or to_approve):
            return None
    return photo_files.find(path)

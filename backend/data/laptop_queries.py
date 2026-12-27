"""The laptops of one owner: a shop, or a private seller (then shop_id is None). Every statement names the owner, so somebody else's laptop is simply not found."""
from .audit import log
from .database import changes, query
from .seller_queries import STATE

FIELDS = ("title", "condition", "gpu_id", "cpu_id", "gpu_name", "cpu_name", "ram_gb", "storage_gb", "storage_type", "screen_inches",
          "screen_resolution", "refresh_hz", "warranty_months", "description", "price_iqd")
OWNER = "(shop_id = %(shop)s OR (%(shop)s::integer IS NULL AND shop_id IS NULL AND user_id = %(user)s))"
MINE = f"listing_id = %(id)s AND {OWNER}"
# An approved private laptop that is changed has to be approved again; one whose days are over becomes a draft.
BACK = "CASE WHEN shop_id IS NOT NULL OR status <> 'active' THEN status WHEN expires_on < current_date THEN 'draft' ELSE 'waiting' END"
OWN = f"""SELECT l.listing_id, l.title, l.condition, l.gpu_name, l.cpu_name, l.gpu_id, l.cpu_id, l.ram_gb, l.storage_gb, l.storage_type,
                l.screen_inches::float AS screen_inches, l.screen_resolution, l.refresh_hz, l.warranty_months, l.description, l.price_iqd, {STATE} AS status,
                l.reject_reason, l.expires_on, f.featured,
                coalesce(p.photos, '[]') AS photos
         FROM shop.listings l
         LEFT JOIN LATERAL (SELECT json_agg(json_build_object('photo_id', photo_id, 'file_path', file_path) ORDER BY position) AS photos
                            FROM shop.listing_photos WHERE listing_id = l.listing_id) p ON true
         LEFT JOIN LATERAL (SELECT json_build_object('price_iqd', price_iqd, 'days', days, 'ends_on', ends_on) AS featured FROM shop.featured_periods
                            WHERE listing_id = l.listing_id AND cancelled_at IS NULL AND (starts_on IS NULL OR ends_on >= current_date) LIMIT 1) f ON true
         WHERE {OWNER.replace('shop_id =', 'l.shop_id =').replace('AND shop_id', 'AND l.shop_id').replace('user_id', 'l.user_id')}"""


def of_owner(user_id, shop_id):
    return query(f"{OWN} ORDER BY l.listing_id DESC", user=user_id, shop=shop_id)


def one(user_id, shop_id, listing_id):
    rows = query(f"{OWN} AND l.listing_id = %(id)s", user=user_id, shop=shop_id, id=listing_id)
    return rows[0] if rows else None


def add(user_id, shop_id, values):
    """Hidden at first: the photos come next, then the shop shows it or the seller sends it for approval."""
    names = ", ".join(FIELDS)
    slots = ", ".join(f"%({name})s" for name in FIELDS)
    with changes() as run:
        listing_id = run(f"""INSERT INTO shop.listings (shop_id, user_id, device_type, status, {names})
                             VALUES (%(shop)s, %(user)s, 'laptop', %(status)s, {slots}) RETURNING listing_id""",
                         shop=shop_id, user=user_id, status="hidden" if shop_id else "draft", **values)[0]["listing_id"]
        log(run, user_id, "laptop added", "listings", listing_id, {"price_iqd": values["price_iqd"]})
        return listing_id


def change(user_id, shop_id, listing_id, values):
    """Only the price of an approved private laptop may change without a new approval."""
    content = [name for name in FIELDS if name != "price_iqd"]
    same = f"({', '.join(content)}) IS NOT DISTINCT FROM ({', '.join(f'%({name})s' for name in content)})"
    settings = ", ".join(f"{name} = %({name})s" for name in FIELDS)
    with changes() as run:
        found = run(f"""UPDATE shop.listings SET {settings}, changed_at = clock_timestamp(), status = CASE WHEN {same} THEN status ELSE {BACK} END,
                               price_updated_at = CASE WHEN price_iqd = %(price_iqd)s THEN price_updated_at ELSE now() END
                        WHERE {MINE} RETURNING listing_id""", id=listing_id, user=user_id, shop=shop_id, **values)
        if found:
            log(run, user_id, "laptop changed", "listings", listing_id, {"price_iqd": values["price_iqd"]})
        return bool(found)


def show(user_id, shop_id, listing_id, visible):
    """Only for a shop: a private laptop goes through the admin (seller_queries)."""
    with changes() as run:
        # showing a sold one again means the shop has another of the same
        found = run(f"""UPDATE shop.listings SET status = %(status)s, quantity = greatest(quantity, 1)
                        WHERE listing_id = %(id)s AND shop_id = %(shop)s AND status IN ('active', 'hidden', 'sold') RETURNING listing_id""",
                    status="active" if visible else "hidden", id=listing_id, shop=shop_id)
        if found:
            log(run, user_id, "laptop shown" if visible else "laptop hidden", "listings", listing_id)
        return bool(found)


# ---- photos: here only their paths, the files are in photo_files.py
def _touched(run, listing_id):
    run(f"UPDATE shop.listings SET changed_at = clock_timestamp(), status = {BACK} WHERE listing_id = %(id)s", id=listing_id)


def add_photo(user_id, shop_id, listing_id, file_path, most):
    """False when the laptop is not this owner's or has enough photos. FOR UPDATE: two uploads at once wait for each other."""
    with changes() as run:
        if not run(f"SELECT 1 FROM shop.listings WHERE {MINE} FOR UPDATE", id=listing_id, user=user_id, shop=shop_id):
            return False
        added = bool(run("""INSERT INTO shop.listing_photos (listing_id, file_path, position)
                           SELECT %(id)s, %(path)s, coalesce(max(position), 0) + 1 FROM shop.listing_photos WHERE listing_id = %(id)s
                           HAVING count(*) < %(most)s RETURNING photo_id""", id=listing_id, path=file_path, most=most))
        if added:
            _touched(run, listing_id)
        return added


def remove_photo(user_id, shop_id, listing_id, photo_id):
    """The path of the file that is no longer needed, or None."""
    with changes() as run:
        found = run(f"""DELETE FROM shop.listing_photos WHERE photo_id = %(photo)s AND listing_id = (SELECT listing_id FROM shop.listings WHERE {MINE})
                        RETURNING file_path""", photo=photo_id, id=listing_id, user=user_id, shop=shop_id)
        if found:
            _touched(run, listing_id)
        return found[0]["file_path"] if found else None


def first_photo(user_id, shop_id, listing_id, photo_id):
    with changes() as run:
        photos = run(f"""SELECT photo_id, position FROM shop.listing_photos
                         WHERE listing_id = (SELECT listing_id FROM shop.listings WHERE {MINE} FOR UPDATE) ORDER BY position""", id=listing_id, user=user_id, shop=shop_id)
        if photo_id not in [row["photo_id"] for row in photos]:
            return False
        # Two photos never share a place, not even for a moment: all move behind the last one, the chosen one first.
        last = photos[-1]["position"]
        for step, row in enumerate(sorted(photos, key=lambda row: row["photo_id"] != photo_id), start=1):
            run("UPDATE shop.listing_photos SET position = %(place)s WHERE photo_id = %(photo)s", place=last + step, photo=row["photo_id"])
        _touched(run, listing_id)
        return True


def photo_owner(file_path):
    """Whose photo it is and whether visitors may see it now."""
    rows = query("""SELECT l.shop_id, l.user_id, l.status, EXISTS (SELECT 1 FROM shop.visible_listings v WHERE v.listing_id = l.listing_id) AS visible
                    FROM shop.listing_photos p JOIN shop.listings l USING (listing_id) WHERE p.file_path = %(path)s""", path=file_path)
    return rows[0] if rows else None

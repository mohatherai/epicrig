"""Private sellers: their accounts, the admin's approval and paid featured listings. A seller is a person without a shop."""
from .audit import log
from .database import changes, query

SELLER = "NOT u.is_admin AND NOT EXISTS (SELECT 1 FROM shop.shop_members m WHERE m.user_id = u.user_id)"
STATE = "CASE WHEN l.status = 'active' AND l.expires_on < current_date THEN 'expired' ELSE l.status END"
FREE_PLACE = """SELECT count(*) < (SELECT private_listing_limit FROM shop.rules) AS free FROM shop.listings l
                WHERE l.user_id = %(user)s AND l.shop_id IS NULL AND l.listing_id <> %(id)s AND """


def rules():
    return query("SELECT private_listing_limit AS listing_limit, private_listing_days AS listing_days, featured_price_iqd, featured_days FROM shop.rules")[0]


def set_featured(admin_id, price_iqd, days):
    with changes() as run:
        run("UPDATE shop.rules SET featured_price_iqd = %(price)s, featured_days = %(days)s", price=price_iqd, days=days)
        log(run, admin_id, "featured price changed", "rules", 0, {"price_iqd": price_iqd, "days": days})


# ---- accounts
def register(name, city, phone, password_hash, phone_code):
    """The log names no person here, so an account that was never checked can still be removed completely."""
    with changes() as run:
        user_id = run("""INSERT INTO shop.users (name, city, phone, whatsapp, password_hash, phone_code)
                         VALUES (%(name)s, %(city)s, %(phone)s, %(phone)s, %(hash)s, %(code)s) RETURNING user_id""",
                      name=name, city=city, phone=phone, hash=password_hash, code=phone_code)[0]["user_id"]
        log(run, None, "seller registered", "users", user_id)
        return user_id


def sellers():
    return query(f"""SELECT u.user_id, u.name, u.city, u.phone, u.status, u.phone_code, u.created_at,
                            (SELECT count(*) FROM shop.listings l WHERE l.user_id = u.user_id AND l.shop_id IS NULL AND {STATE} = 'active') AS active
                     FROM shop.users u WHERE {SELLER} ORDER BY u.user_id DESC LIMIT 300""")


def _set(admin_id, user_id, change, where, action):
    with changes() as run:
        found = run(f"UPDATE shop.users u SET {change} WHERE u.user_id = %(user)s AND {where} AND {SELLER} RETURNING u.user_id", user=user_id, admin=admin_id)
        if found:
            log(run, admin_id, action, "users", user_id)
        return bool(found)


def phone_checked(admin_id, user_id):
    return _set(admin_id, user_id, "status = 'active', phone_verified_at = now(), phone_verified_by = %(admin)s, phone_code = NULL", "u.status = 'waiting'", "phone checked")


def block(admin_id, user_id, blocked):
    if blocked:
        return _set(admin_id, user_id, "status = 'blocked'", "u.status = 'active'", "seller blocked")
    return _set(admin_id, user_id, "status = 'active'", "u.status = 'blocked'", "seller unblocked")


def remove(admin_id, user_id):
    """Only an account whose phone was never checked. It holds no laptops, so nothing else goes with it."""
    with changes() as run:
        if not run(f"SELECT 1 FROM shop.users u WHERE u.user_id = %(user)s AND u.status = 'waiting' AND u.phone_verified_at IS NULL AND {SELLER} FOR UPDATE", user=user_id):
            return False
        run("DELETE FROM shop.sessions WHERE user_id = %(user)s", user=user_id)
        run("DELETE FROM shop.users WHERE user_id = %(user)s", user=user_id)
        log(run, admin_id, "unchecked seller removed", "users", user_id)
        return True


# ---- a seller's laptop. Two steps for the same seller wait for each other: the seller's row is taken first.
def _lock(run, user_id):
    run("SELECT 1 FROM shop.users WHERE user_id = %(user)s FOR UPDATE", user=user_id)


def added_today(user_id):
    return query("SELECT count(*) AS n FROM shop.listings WHERE user_id = %(user)s AND shop_id IS NULL AND created_at > now() - interval '24 hours'", user=user_id)[0]["n"]


def send(user_id, listing_id):
    """To the admin for approval. None when it is done, otherwise why not: limit or gone."""
    with changes() as run:
        _lock(run, user_id)
        if not run(f"{FREE_PLACE} {STATE} IN ('active', 'waiting')", user=user_id, id=listing_id)[0]["free"]:
            return "limit"
        found = run(f"""UPDATE shop.listings l SET status = 'waiting', reject_reason = NULL, changed_at = clock_timestamp()
                        WHERE l.listing_id = %(id)s AND l.shop_id IS NULL AND l.user_id = %(user)s AND {STATE} NOT IN ('active', 'waiting') RETURNING 1""", id=listing_id, user=user_id)
        if not found:
            return "gone"
        log(run, user_id, "laptop sent for approval", "listings", listing_id)
        return None


def take_off(user_id, listing_id, sold):
    with changes() as run:
        found = run("""UPDATE shop.listings SET status = %(status)s, changed_at = clock_timestamp()
                       WHERE listing_id = %(id)s AND shop_id IS NULL AND user_id = %(user)s AND status IN ('active', 'waiting') RETURNING 1""",
                    status="sold" if sold else "hidden", id=listing_id, user=user_id)
        if found:
            run("UPDATE shop.featured_periods SET cancelled_at = now() WHERE listing_id = %(id)s AND starts_on IS NULL AND cancelled_at IS NULL", id=listing_id)
            log(run, user_id, "laptop sold" if sold else "laptop hidden", "listings", listing_id)
        return bool(found)


def waiting():
    """What the admin has to look at, the oldest first."""
    return query("""SELECT l.listing_id, l.title, l.condition, l.gpu_name, l.cpu_name, l.ram_gb, l.storage_gb, l.storage_type, l.screen_inches::float AS screen_inches,
                           l.screen_resolution, l.refresh_hz, l.warranty_months, l.description, l.price_iqd, l.changed_at, u.name AS seller_name, u.city AS seller_city, u.phone,
                           array(SELECT file_path FROM shop.listing_photos p WHERE p.listing_id = l.listing_id ORDER BY position) AS photos
                    FROM shop.listings l JOIN shop.users u USING (user_id) WHERE l.shop_id IS NULL AND l.status = 'waiting' AND u.status = 'active'
                    ORDER BY l.changed_at LIMIT 100""")


def approve(admin_id, listing_id, changed_at):
    """None when it is done, otherwise why not: limit, or gone when the seller changed it after the admin looked."""
    with changes() as run:
        owner = run("SELECT user_id FROM shop.listings WHERE listing_id = %(id)s AND shop_id IS NULL", id=listing_id)
        if not owner:
            return "gone"
        user_id = owner[0]["user_id"]
        _lock(run, user_id)
        if not run(f"{FREE_PLACE} {STATE} = 'active'", user=user_id, id=listing_id)[0]["free"]:
            return "limit"
        found = run("""UPDATE shop.listings SET status = 'active', approved_by = %(admin)s, approved_at = now(),
                              expires_on = current_date + (SELECT private_listing_days FROM shop.rules)
                       WHERE listing_id = %(id)s AND shop_id IS NULL AND status = 'waiting' AND changed_at = %(seen)s
                             AND (SELECT status FROM shop.users WHERE user_id = %(user)s) = 'active' RETURNING 1""", id=listing_id, admin=admin_id, seen=changed_at, user=user_id)
        if not found:
            return "gone"
        log(run, admin_id, "laptop approved", "listings", listing_id)
        return None


def refuse(admin_id, listing_id, reason):
    with changes() as run:
        found = run("""UPDATE shop.listings SET status = 'rejected', reject_reason = %(reason)s
                       WHERE listing_id = %(id)s AND shop_id IS NULL AND status = 'waiting' RETURNING 1""", id=listing_id, reason=reason)
        if found:
            log(run, admin_id, "laptop refused", "listings", listing_id, {"reason": reason})
        return bool(found)


# ---- featured
def ask_featured(user_id, listing_id):
    """At the price and days of now. False when it is not visible, already asked for or already featured, or while no price is set."""
    with changes() as run:
        _lock(run, user_id)
        found = run("""INSERT INTO shop.featured_periods (listing_id, price_iqd, days)
                       SELECT l.listing_id, r.featured_price_iqd, r.featured_days FROM shop.visible_listings l CROSS JOIN shop.rules r
                       WHERE l.listing_id = %(id)s AND l.shop_id IS NULL AND l.user_id = %(user)s AND r.featured_price_iqd IS NOT NULL AND r.featured_days IS NOT NULL
                             AND NOT EXISTS (SELECT 1 FROM shop.featured_periods f WHERE f.listing_id = l.listing_id AND f.cancelled_at IS NULL
                                                                                    AND (f.starts_on IS NULL OR f.ends_on >= current_date))
                       RETURNING featured_id""", id=listing_id, user=user_id)
        if found:
            log(run, user_id, "featured asked", "featured_periods", found[0]["featured_id"])
        return bool(found)


def cancel_featured(user_id, listing_id):
    with changes() as run:
        return bool(run("""UPDATE shop.featured_periods f SET cancelled_at = now() FROM shop.listings l
                           WHERE l.listing_id = f.listing_id AND l.listing_id = %(id)s AND l.shop_id IS NULL AND l.user_id = %(user)s
                                 AND f.starts_on IS NULL AND f.cancelled_at IS NULL RETURNING 1""", id=listing_id, user=user_id))


def featured():
    """Asked and not paid yet, and those running now."""
    return query("""SELECT f.featured_id, f.price_iqd, f.days, f.asked_at, f.starts_on, f.ends_on, l.listing_id, l.title, u.name AS seller_name, u.phone
                    FROM shop.featured_periods f JOIN shop.listings l USING (listing_id) JOIN shop.users u USING (user_id)
                    WHERE f.cancelled_at IS NULL AND (f.starts_on IS NULL OR f.ends_on >= current_date) ORDER BY f.starts_on NULLS FIRST, f.featured_id LIMIT 200""")


def featured_paid(admin_id, featured_id, method, received_on, receipt_no):
    """The debt, its payment and the start of the days, in one step. The laptop stays on the site until the paid days are over."""
    with changes() as run:
        found = run("""UPDATE shop.featured_periods f SET starts_on = current_date, ends_on = current_date + f.days - 1 FROM shop.listings l
                       WHERE f.featured_id = %(id)s AND l.listing_id = f.listing_id AND f.starts_on IS NULL AND f.cancelled_at IS NULL
                             AND l.status = 'active' AND l.expires_on >= current_date
                       RETURNING f.listing_id, f.price_iqd, f.ends_on, l.user_id""", id=featured_id)
        if not found:
            return False
        row = found[0]
        run("UPDATE shop.listings SET expires_on = greatest(expires_on, %(end)s) WHERE listing_id = %(id)s", end=row["ends_on"], id=row["listing_id"])
        charge = run("""INSERT INTO shop.charges (user_id, kind, amount_iqd, due_on, featured_id)
                        VALUES (%(user)s, 'featured', %(amount)s, current_date, %(id)s) RETURNING charge_id""", user=row["user_id"], amount=row["price_iqd"], id=featured_id)[0]
        run("""INSERT INTO shop.payments (charge_id, amount_iqd, method, received_on, receipt_no, recorded_by)
               VALUES (%(charge)s, %(amount)s, %(method)s, %(day)s, %(receipt)s, %(admin)s)""",
            charge=charge["charge_id"], amount=row["price_iqd"], method=method, day=received_on, receipt=receipt_no, admin=admin_id)
        log(run, admin_id, "featured paid", "featured_periods", featured_id, {"amount_iqd": row["price_iqd"]})
        return True

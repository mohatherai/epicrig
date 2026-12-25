"""Reservations and what they lead to: a laptop leaves the shop, a commission becomes due. One transaction for each step.

Everybody takes the laptop's row first and the reservation's row second, so two presses at the same moment wait for each other."""
from .audit import log
from .database import changes, query

ROW = """SELECT r.reservation_id, r.code, r.listing_id, r.shop_id, r.buyer_phone, r.price_iqd, r.commission_iqd, r.shop_answer, r.shop_answered_at, r.buyer_answer,
                r.buyer_answered_at, r.settled_by IS NOT NULL AS settled, r.buyer_reward, r.reward_given_at IS NOT NULL AS reward_given, r.created_at, r.expires_at, r.state, r.needs_decision,
                l.title, l.gpu_name, l.cpu_name, l.ram_gb, l.status = 'active' AS listed, s.name AS shop_name, s.slug AS shop_slug, s.city, s.address, s.whatsapp
         FROM shop.reservation_states r JOIN shop.listings l USING (listing_id) JOIN shop.shops s ON s.shop_id = r.shop_id"""


# ---- a new code
def offer(listing_id):
    """The laptop a visitor wants, with the plan its shop accepted. None when visitors cannot see it."""
    rows = query("""SELECT l.listing_id, l.shop_id, l.price_iqd, a.plan, a.commission_bands,
                           array(SELECT unnest(ARRAY[s.phone, s.whatsapp]) UNION SELECT u.phone FROM shop.shop_members m JOIN shop.users u USING (user_id)
                                 WHERE m.shop_id = s.shop_id) AS shop_phones
                    FROM shop.visible_listings l JOIN shop.shops s USING (shop_id)
                    JOIN LATERAL (SELECT plan, commission_bands FROM shop.agreements WHERE shop_id = l.shop_id ORDER BY agreement_id DESC LIMIT 1) a ON true
                    WHERE l.listing_id = %(id)s""", id=listing_id)
    return rows[0] if rows else None


def _tidy(run):
    run("""UPDATE shop.reservations SET outcome = 'expired'
           WHERE outcome = 'open' AND expires_at <= now() AND shop_answer IS NULL AND buyer_answer IS NULL""")
    run("""UPDATE shop.reservations SET buyer_phone = NULL WHERE buyer_phone IS NOT NULL AND outcome NOT IN ('open', 'dispute')
           AND created_at < now() - (SELECT make_interval(days => buyer_phone_days) FROM shop.rules)""")


def reserve(listing_id, phone, price_iqd, commission_iqd, code, link_hash):
    """None when it is saved, otherwise why not: gone, repeated or limit."""
    with changes() as run:
        run("SELECT pg_advisory_xact_lock(hashtext('reserve ' || %(phone)s))", phone=phone)      # one number, one request at a time
        run("SELECT 1 FROM shop.listings WHERE listing_id = %(id)s FOR SHARE", id=listing_id)
        _tidy(run)
        use = run("""SELECT count(*) FILTER (WHERE outcome = 'open' AND listing_id = %(id)s) AS here, count(*) FILTER (WHERE outcome = 'open') AS open,
                            count(*) FILTER (WHERE created_at > now() - interval '24 hours') AS today, r.buyer_open_limit, r.buyer_daily_limit
                     FROM shop.rules r LEFT JOIN shop.reservations ON buyer_phone = %(phone)s GROUP BY r.buyer_open_limit, r.buyer_daily_limit""",
                  id=listing_id, phone=phone)[0]
        if use["here"]:
            return "repeated"
        if use["open"] >= use["buyer_open_limit"] or use["today"] >= use["buyer_daily_limit"]:
            return "limit"
        made = run("""INSERT INTO shop.reservations (code, buyer_link_hash, listing_id, shop_id, buyer_phone, price_iqd, commission_iqd, buyer_reward, expires_at)
                      SELECT %(code)s, %(link)s, listing_id, shop_id, %(phone)s, price_iqd, %(commission)s, (SELECT buyer_reward FROM shop.shops s WHERE s.shop_id = l.shop_id), now() + make_interval(days => reservation_days)
                      FROM shop.visible_listings l CROSS JOIN shop.rules WHERE listing_id = %(id)s AND shop_id IS NOT NULL AND price_iqd = %(price)s
                      RETURNING reservation_id""", code=code, link=link_hash, id=listing_id, phone=phone, price=price_iqd, commission=commission_iqd)
        if not made:
            return "gone"
        log(run, None, "laptop reserved", "reservations", made[0]["reservation_id"])
        return None


# ---- reading
def _one(where, **values):
    rows = query(f"{ROW} WHERE {where}", **values)
    return rows[0] if rows else None


def by_link(link_hash):
    return _one("r.buyer_link_hash = %(link)s", link=link_hash)


def by_code(shop_id, code):
    return _one("r.shop_id = %(shop)s AND r.code = %(code)s", shop=shop_id, code=code)


def of_shop(shop_id, row=None):
    if row is not None:
        return _one("r.shop_id = %(shop)s AND r.reservation_id = %(id)s", shop=shop_id, id=row)
    return query(f"{ROW} WHERE r.shop_id = %(shop)s ORDER BY r.reservation_id DESC LIMIT 200", shop=shop_id)


def newest():
    return query(f"{ROW} ORDER BY r.needs_decision DESC, r.reservation_id DESC LIMIT 300")


def one(row):
    return _one("r.reservation_id = %(id)s", id=row)


# ---- an answer or a decision
def _taken(row):
    """Is the laptop gone from the shop?"""
    return row["outcome"] == "sold" or (row["shop_answer"] == "sold" and row["outcome"] != "not_sold")


def _move_laptop(run, listing_id, reservation_id, taken):
    if not taken:
        run("""UPDATE shop.listings SET quantity = quantity + 1, status = CASE status WHEN 'sold' THEN 'hidden' ELSE status END
               WHERE listing_id = %(id)s""", id=listing_id)
        return
    left = run("""UPDATE shop.listings SET quantity = greatest(quantity - 1, 0), status = CASE WHEN quantity <= 1 THEN 'sold' ELSE status END
                  WHERE listing_id = %(id)s RETURNING quantity""", id=listing_id)[0]["quantity"]
    if not left:                                   # nobody else can buy it now
        run("""UPDATE shop.reservations SET outcome = 'cancelled' WHERE listing_id = %(id)s AND reservation_id <> %(row)s AND outcome = 'open'
               AND shop_answer IS NULL AND buyer_answer IS NULL""", id=listing_id, row=reservation_id)


def _charge(run, row):
    """The commission is owed for a sale and only for a sale. A change of mind gets a correcting row, never an edit."""
    due = row["commission_iqd"] if row["outcome"] == "sold" else 0
    found = run("""SELECT b.charge_id, b.charged_iqd::bigint AS charged_iqd FROM shop.charge_balances b JOIN shop.charges c USING (charge_id)
                   WHERE c.reservation_id = %(id)s""", id=row["reservation_id"])
    if not found and due:
        run("""INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on, reservation_id)
               VALUES (%(shop)s, 'commission', %(amount)s, current_date, %(id)s)""", shop=row["shop_id"], amount=due, id=row["reservation_id"])
    elif found and found[0]["charged_iqd"] != due:
        run("""INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on, corrects_charge_id, note)
               VALUES (%(shop)s, 'commission', %(amount)s, current_date, %(charge)s, %(note)s)""", shop=row["shop_id"], amount=due - found[0]["charged_iqd"],
            charge=found[0]["charge_id"], note="sale counted again" if due else "sale cancelled")


def give_reward(shop_id, user_id, reservation_id):
    """Only for a sale the buyer confirmed. False when there is nothing to give."""
    with changes() as run:
        found = run("""UPDATE shop.reservations SET reward_given_at = now()
                       WHERE reservation_id = %(id)s AND shop_id = %(shop)s AND outcome = 'sold' AND buyer_answer = 'bought'
                             AND buyer_reward IS NOT NULL AND reward_given_at IS NULL RETURNING 1""", id=reservation_id, shop=shop_id)
        if found:
            log(run, user_id, "reward given", "reservations", reservation_id)
        return bool(found)


def answer(reservation_id, decide, user_id, action):
    """decide(row) gives the columns to change, or None when it is too late. It sees the row while nobody else can change it."""
    with changes() as run:
        run("""SELECT 1 FROM shop.listings WHERE listing_id = (SELECT listing_id FROM shop.reservations WHERE reservation_id = %(id)s) FOR UPDATE""",
            id=reservation_id)
        run("SELECT 1 FROM shop.reservations WHERE reservation_id = %(id)s FOR UPDATE", id=reservation_id)
        old = run("SELECT * FROM shop.reservation_states WHERE reservation_id = %(id)s", id=reservation_id)[0]
        new = decide(old)
        if new is None:
            return False
        row = {**old, **new}
        run("""UPDATE shop.reservations SET outcome = %(outcome)s, settled_by = %(settled_by)s, shop_answer = %(shop_answer)s, buyer_answer = %(buyer_answer)s,
                      shop_answered_at = CASE WHEN shop_answer IS DISTINCT FROM %(shop_answer)s THEN now() ELSE shop_answered_at END,
                      buyer_answered_at = CASE WHEN buyer_answer IS DISTINCT FROM %(buyer_answer)s THEN now() ELSE buyer_answered_at END
               WHERE reservation_id = %(reservation_id)s""",
            **{name: row[name] for name in ("outcome", "settled_by", "shop_answer", "buyer_answer", "reservation_id")})
        if _taken(old) != _taken(row):
            _move_laptop(run, row["listing_id"], reservation_id, _taken(row))
        _charge(run, row)
        log(run, user_id, action, "reservations", reservation_id, {"outcome": row["outcome"]})
        return True

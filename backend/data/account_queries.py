"""Accounts and sign-in. Codes and passwords arrive here already hashed."""
from .audit import log
from .database import changes, query

USER = "SELECT user_id, name, phone, password_hash, is_admin, status, city, phone_code FROM shop.users"


def by_phone(phone):
    rows = query(f"{USER} WHERE phone = %(phone)s", phone=phone)
    return rows[0] if rows else None


def by_session(token_hash):
    rows = query(f"""{USER} WHERE status <> 'blocked' AND user_id = (SELECT user_id FROM shop.sessions
                                                                     WHERE token_hash = %(token)s AND expires_at > now())""", token=token_hash)
    return rows[0] if rows else None


def start_session(user_id, token_hash, hours):
    with changes() as run:
        run("DELETE FROM shop.sessions WHERE expires_at <= now()")
        run("""INSERT INTO shop.sessions (token_hash, user_id, expires_at)
               VALUES (%(token)s, %(user)s, now() + make_interval(hours => %(hours)s))""", token=token_hash, user=user_id, hours=hours)


def end_session(token_hash):
    with changes() as run:
        run("DELETE FROM shop.sessions WHERE token_hash = %(token)s", token=token_hash)


def set_password(user_id, password_hash, keep_session=""):
    """Every other device is signed out."""
    with changes() as run:
        run("UPDATE shop.users SET password_hash = %(hash)s WHERE user_id = %(user)s", hash=password_hash, user=user_id)
        run("DELETE FROM shop.sessions WHERE user_id = %(user)s AND token_hash <> %(keep)s", user=user_id, keep=keep_session)
        run("""INSERT INTO shop.audit_log (user_id, action, table_name, row_id)
               SELECT CASE WHEN status <> 'waiting' THEN user_id END, 'password changed', 'users', user_id FROM shop.users WHERE user_id = %(user)s""", user=user_id)


def add_admin(name, phone, password_hash):
    with changes() as run:
        run("""INSERT INTO shop.users (name, phone, whatsapp, password_hash, is_admin, status, phone_verified_at)
               VALUES (%(name)s, %(phone)s, %(phone)s, %(hash)s, true, 'active', now())""", name=name, phone=phone, hash=password_hash)


def set_reward(user_id, shop_id, text):
    """What the shop gives a buyer who confirms. Codes that exist already keep the reward they were made with."""
    with changes() as run:
        run("UPDATE shop.shops SET buyer_reward = %(text)s WHERE shop_id = %(shop)s", text=text, shop=shop_id)
        log(run, user_id, "buyer reward changed", "shops", shop_id, {"reward": text})


def shop_of(user_id):
    """The shop this person belongs to, with the agreement in force and its text."""
    rows = query("""SELECT s.shop_id, s.slug, s.name, s.owner_name, s.city, s.address, s.phone, s.whatsapp, s.status, s.buyer_reward, e.ends_at, e.given_by AS ended_by,
                           coalesce(e.ends_at <= now(), false) AS ended,
                           (SELECT coalesce(sum(owed_iqd), 0)::bigint FROM shop.charge_balances b WHERE b.shop_id = s.shop_id) AS owed_iqd, a.plan, a.monthly_fee_iqd,
                           a.commission_bands, a.terms_version, a.accepted_at, a.language, t.text_en, t.text_ar
                    FROM shop.shop_members m
                    JOIN shop.shops s USING (shop_id)
                    JOIN LATERAL (SELECT * FROM shop.agreements WHERE shop_id = s.shop_id ORDER BY agreement_id DESC LIMIT 1) a ON true
                    LEFT JOIN shop.endings e ON e.shop_id = s.shop_id
                    JOIN shop.terms t ON t.version = a.terms_version
                    WHERE m.user_id = %(user)s""", user=user_id)
    return rows[0] if rows else None

"""Invites, registration, activation and the settings behind them. Every change is one transaction and leaves a line in the audit log."""
import json

from .audit import log
from .database import changes, query

USABLE = "token_hash = %(token)s AND used_at IS NULL AND cancelled_at IS NULL AND expires_at > now()"


# ---- settings
def current_terms():
    rows = query("SELECT version, text_en, text_ar, valid_from FROM shop.terms ORDER BY version DESC LIMIT 1")
    return rows[0] if rows else None


def add_terms(admin_id, text_en, text_ar):
    with changes() as run:
        run("LOCK TABLE shop.terms IN EXCLUSIVE MODE")
        version = run("""INSERT INTO shop.terms (version, text_en, text_ar, created_by)
                         SELECT coalesce(max(version), 0) + 1, %(en)s, %(ar)s, %(admin)s FROM shop.terms RETURNING version""",
                      en=text_en, ar=text_ar, admin=admin_id)[0]["version"]
        log(run, admin_id, "agreement published", "terms", version)


def commission_bands():
    return query("SELECT min_price_iqd, max_price_iqd, commission_iqd FROM shop.commission_bands WHERE is_active ORDER BY min_price_iqd")


def replace_commission_bands(admin_id, bands):
    """The old amounts stay in the table, switched off."""
    with changes() as run:
        run("LOCK TABLE shop.commission_bands IN EXCLUSIVE MODE")
        run("UPDATE shop.commission_bands SET is_active = false WHERE is_active")
        for band in bands:
            run("""INSERT INTO shop.commission_bands (min_price_iqd, max_price_iqd, commission_iqd)
                   VALUES (%(min_price_iqd)s, %(max_price_iqd)s, %(commission_iqd)s)""", **band)
        log(run, admin_id, "commission amounts changed", "commission_bands", 0, bands)


# ---- invites
def add_invite(admin_id, token_hash, shop_name, whatsapp, plan, monthly_fee_iqd, bands):
    """A new invite for the same number cancels the old one."""
    with changes() as run:
        run("""UPDATE shop.invites SET cancelled_at = now()
               WHERE whatsapp = %(whatsapp)s AND used_at IS NULL AND cancelled_at IS NULL""", whatsapp=whatsapp)
        invite = run("""INSERT INTO shop.invites (token_hash, shop_name, whatsapp, plan, monthly_fee_iqd, commission_bands, created_by, expires_at)
                        SELECT %(token)s, %(name)s, %(whatsapp)s, %(plan)s, %(fee)s, %(bands)s::jsonb, %(admin)s,
                               now() + make_interval(days => invite_days) FROM shop.rules
                        RETURNING invite_id, expires_at""", token=token_hash, name=shop_name, whatsapp=whatsapp, plan=plan,
                     fee=monthly_fee_iqd, bands=None if bands is None else json.dumps(bands), admin=admin_id)[0]
        log(run, admin_id, "invite made", "invites", invite["invite_id"])
        return invite


def cancel_invite(admin_id, invite_id):
    with changes() as run:
        found = run("""UPDATE shop.invites SET cancelled_at = now() WHERE invite_id = %(id)s AND used_at IS NULL AND cancelled_at IS NULL
                       RETURNING invite_id""", id=invite_id)
        if found:
            log(run, admin_id, "invite cancelled", "invites", invite_id)
        return bool(found)


def usable_invite(token_hash):
    rows = query(f"""SELECT shop_name, whatsapp, plan, monthly_fee_iqd, commission_bands, expires_at
                     FROM shop.invites WHERE {USABLE}""", token=token_hash)
    return rows[0] if rows else None


def register(token_hash, person, shop, slugs, password_hash, terms_version, language):
    """Uses the invite up and makes the account, the shop and the agreement in one step. None when the invite no longer works.

    FOR UPDATE makes a second person with the same link wait, and then find it used."""
    with changes() as run:
        found = run(f"SELECT * FROM shop.invites WHERE {USABLE} FOR UPDATE", token=token_hash)
        if not found:
            return None
        invite = found[0]
        user_id = run("""INSERT INTO shop.users (name, phone, whatsapp, password_hash)
                         VALUES (%(name)s, %(phone)s, %(phone)s, %(hash)s) RETURNING user_id""",
                      name=person, phone=invite["whatsapp"], hash=password_hash)[0]["user_id"]
        for slug in slugs:
            made = run("""INSERT INTO shop.shops (slug, name, owner_name, city, address, whatsapp)
                          VALUES (%(slug)s, %(name)s, %(owner)s, %(city)s, %(address)s, %(whatsapp)s)
                          ON CONFLICT (slug) DO NOTHING RETURNING shop_id""", slug=slug, owner=person, whatsapp=invite["whatsapp"], **shop)
            if made:
                break
        shop_id = made[0]["shop_id"]
        run("INSERT INTO shop.shop_members (shop_id, user_id, role) VALUES (%(shop)s, %(user)s, 'owner')", shop=shop_id, user=user_id)
        run("""INSERT INTO shop.agreements (shop_id, user_id, terms_version, language, plan, monthly_fee_iqd, commission_bands)
               SELECT %(shop)s, %(user)s, %(version)s, %(language)s, plan, monthly_fee_iqd, commission_bands
               FROM shop.invites WHERE invite_id = %(invite)s""",
            shop=shop_id, user=user_id, version=terms_version, language=language, invite=invite["invite_id"])
        run("UPDATE shop.invites SET used_at = now(), shop_id = %(shop)s WHERE invite_id = %(invite)s", shop=shop_id, invite=invite["invite_id"])
        log(run, user_id, "shop registered", "shops", shop_id)
        return user_id


# ---- the admin's lists and decisions
def invites():
    return query("""SELECT invite_id, shop_name, whatsapp, plan, monthly_fee_iqd, commission_bands, created_at, expires_at,
                           CASE WHEN used_at IS NOT NULL THEN 'used' WHEN cancelled_at IS NOT NULL THEN 'cancelled'
                                WHEN expires_at <= now() THEN 'expired' ELSE 'open' END AS status
                    FROM shop.invites ORDER BY invite_id DESC LIMIT 100""")


def shops():
    return query("""SELECT s.shop_id, s.slug, s.name, s.owner_name, s.city, s.address, s.phone, s.whatsapp, s.status, s.buyer_reward, s.created_at,
                           i.shop_name AS invited_name, e.ends_at, e.given_by AS ended_by, coalesce(e.ends_at <= now(), false) AS ended,
                           (SELECT coalesce(sum(owed_iqd), 0)::bigint FROM shop.charge_balances b WHERE b.shop_id = s.shop_id) AS owed_iqd, a.plan, a.monthly_fee_iqd, a.commission_bands, a.terms_version, a.accepted_at
                    FROM shop.shops s
                    JOIN shop.invites i USING (shop_id)
                    JOIN LATERAL (SELECT * FROM shop.agreements WHERE shop_id = s.shop_id ORDER BY agreement_id DESC LIMIT 1) a ON true
                    LEFT JOIN shop.endings e ON e.shop_id = s.shop_id
                    ORDER BY s.shop_id DESC""")


def activate(admin_id, shop_id):
    """The shop, its owner and the plan the owner accepted. Pressing it twice changes nothing."""
    with changes() as run:
        if not run("UPDATE shop.shops SET status = 'active' WHERE shop_id = %(shop)s AND status <> 'active' RETURNING shop_id", shop=shop_id):
            return False
        run("""UPDATE shop.users SET status = 'active', phone_verified_at = coalesce(phone_verified_at, now()),
                                     phone_verified_by = coalesce(phone_verified_by, %(admin)s)
               WHERE status = 'waiting' AND user_id IN (SELECT user_id FROM shop.shop_members WHERE shop_id = %(shop)s)""",
            shop=shop_id, admin=admin_id)
        run("""INSERT INTO shop.shop_plans (shop_id, plan, monthly_fee_iqd, starts_on)
               SELECT shop_id, plan, monthly_fee_iqd, current_date FROM shop.agreements a
               WHERE shop_id = %(shop)s AND NOT EXISTS (SELECT 1 FROM shop.shop_plans p WHERE p.shop_id = a.shop_id AND p.ends_on IS NULL)
                     AND NOT EXISTS (SELECT 1 FROM shop.endings e WHERE e.shop_id = a.shop_id)
               ORDER BY agreement_id DESC LIMIT 1""", shop=shop_id)
        log(run, admin_id, "shop activated", "shops", shop_id)
        return True


def block(admin_id, shop_id):
    with changes() as run:
        found = run("UPDATE shop.shops SET status = 'blocked' WHERE shop_id = %(shop)s AND status <> 'blocked' RETURNING shop_id", shop=shop_id)
        if found:
            log(run, admin_id, "shop blocked", "shops", shop_id)
        return bool(found)

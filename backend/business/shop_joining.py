"""How a shop joins: the admin makes an invite, the owner registers and accepts the agreement once, the admin activates the shop."""
import re

from ..data import account_queries, ending_queries, invite_queries
from ..data.database import Conflict
from . import accounts, fees, passwords, terms_draft
from .problems import Problem

OPEN_POINT = "[["


# ---- settings
def settings():
    terms = invite_queries.current_terms()
    return {"commission_bands": invite_queries.commission_bands(), "terms": terms,
            "draft": None if terms else {"text_en": terms_draft.ENGLISH, "text_ar": terms_draft.ARABIC}}


def set_commission(admin_id, bands):
    """bands: [(price up to, or None for the last one; commission)]. Each starts where the one before ends, so no price is left out."""
    start, rows = 0, []
    for i, (up_to, commission) in enumerate(bands):
        if (up_to is None) != (i == len(bands) - 1) or (up_to is not None and up_to <= start):
            raise Problem("bad_bands")
        rows.append({"min_price_iqd": start, "max_price_iqd": up_to, "commission_iqd": commission})
        start = up_to
    invite_queries.replace_commission_bands(admin_id, rows)


def publish_terms(admin_id, text_en, text_ar):
    if OPEN_POINT in text_en or OPEN_POINT in text_ar:
        raise Problem("open_points")
    invite_queries.add_terms(admin_id, text_en, text_ar)


# ---- the admin
def overview():
    return {"shops": invite_queries.shops(), "invites": invite_queries.invites(), "notice_days": ending_queries.notice_days()}


def invite(admin_id, shop_name, whatsapp, plan, monthly_fee_iqd):
    """The code of the link. It is shown once and cannot be read again: only its hash is stored."""
    phone, bands = accounts.phone_number(whatsapp), None
    if invite_queries.current_terms() is None:
        raise Problem("no_terms")
    if plan == "commission":
        bands, monthly_fee_iqd = invite_queries.commission_bands(), None
        if not bands:
            raise Problem("no_commission")
    elif monthly_fee_iqd is None:
        raise Problem("fee_needed")
    if account_queries.by_phone(phone):
        raise Problem("phone_used")
    code, code_hash = passwords.new_code()
    try:
        made = invite_queries.add_invite(admin_id, code_hash, shop_name, phone, plan, monthly_fee_iqd, bands)
    except Conflict:                               # the same invite was made twice at the same moment
        raise Problem("nothing_changed") from None
    return {"code": code, "whatsapp": phone, **made}


def _changed(done):
    if not done:
        raise Problem("nothing_changed")


def cancel_invite(admin_id, invite_id):
    _changed(invite_queries.cancel_invite(admin_id, invite_id))


def activate(admin_id, shop_id):
    _changed(invite_queries.activate(admin_id, shop_id))
    fees.write_down(again=True)                    # the first month is due today


def block(admin_id, shop_id):
    _changed(invite_queries.block(admin_id, shop_id))


# ---- the owner of an invited shop
def _usable(code, address):
    accounts.tries.check((("invite", address), 20))
    found = invite_queries.usable_invite(passwords.code_hash(code))
    if found is None:
        accounts.tries.failed(("invite", address))
        raise Problem("link_invalid")
    return found


def open_invite(code, address):
    """What the form shows. Opening a link never uses it up: WhatsApp opens links by itself."""
    return {**_usable(code, address), "terms": invite_queries.current_terms()}


def _slugs(name):
    """The shop's address on the site: its name in plain letters, otherwise shop-1, shop-2..."""
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60].strip("-")
    if len(base) > 2:
        yield base
    yield from (f"{base if len(base) > 2 else 'shop'}-{n}" for n in range(1, 100_000))


def register(code, address, owner_name, shop, password, terms_version, language):
    """Uses the invite up. Returns the code for the browser's cookie: the owner is signed in and waits for the admin."""
    _usable(code, address)
    if invite_queries.current_terms()["version"] != terms_version:
        raise Problem("terms_changed")
    try:
        user_id = invite_queries.register(passwords.code_hash(code), owner_name, shop, _slugs(shop["name"]), passwords.hashed(password),
                                          terms_version, language)
    except Conflict:
        raise Problem("phone_used") from None
    if user_id is None:
        raise Problem("link_invalid")
    return accounts.new_session(user_id)

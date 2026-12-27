"""Private sellers. An account is free; the admin checks the phone on WhatsApp, then approves every laptop: docs/SELLERS.md."""
import secrets
from datetime import date

from ..data import seller_queries
from ..data.database import Conflict
from . import accounts, passwords, shop_laptops
from .problems import Problem
from .reservations import LETTERS


class Arrivals(accounts.Tries):
    """New accounts from one address in an hour."""
    WINDOW, PROBLEM, MOST = 60 * 60, "too_many_accounts", 5


arrivals = Arrivals()


def _done(done):
    if not done:
        raise Problem("nothing_changed")


def _free(why):
    if why:
        raise Problem("private_limit" if why == "limit" else "nothing_changed")


# ---- the seller
def register(name, city, phone, password, address):
    """The code for the browser's cookie. Until the admin has checked the phone, nothing can be added."""
    phone = accounts.phone_number(phone)
    arrivals.check((address, arrivals.MOST))
    arrivals.failed(address)
    try:
        user_id = seller_queries.register(name, city, phone, passwords.hashed(password), "".join(secrets.choice(LETTERS) for _ in range(5)))
    except Conflict:
        raise Problem("phone_used") from None
    return accounts.new_session(user_id)


def _seller(code):
    user_id, shop_id = shop_laptops.open_owner(code)
    if shop_id is not None:
        raise Problem("not_allowed")
    return user_id


def send(code, listing_id):
    user_id = _seller(code)
    shop_laptops.one(user_id, None, listing_id)                   # not this seller's: "not found"
    _free(seller_queries.send(user_id, listing_id))
    return shop_laptops.one(user_id, None, listing_id)


def _step(step, code, listing_id, *more):
    user_id = _seller(code)
    shop_laptops.one(user_id, None, listing_id)
    _done(step(user_id, listing_id, *more))
    return shop_laptops.one(user_id, None, listing_id)


def take_off(code, listing_id, sold):
    return _step(seller_queries.take_off, code, listing_id, sold)


def ask_featured(code, listing_id):
    return _step(seller_queries.ask_featured, code, listing_id)


def cancel_featured(code, listing_id):
    return _step(seller_queries.cancel_featured, code, listing_id)


# ---- the admin
def overview():
    return {**seller_queries.rules(), "sellers": seller_queries.sellers(), "waiting": seller_queries.waiting(), "featured": seller_queries.featured()}


def set_featured(admin_id, price_iqd, days):
    seller_queries.set_featured(admin_id, price_iqd, days)


def phone_checked(admin_id, user_id):
    _done(seller_queries.phone_checked(admin_id, user_id))


def remove(admin_id, user_id):
    _done(seller_queries.remove(admin_id, user_id))


def block(admin_id, user_id, blocked):
    _done(seller_queries.block(admin_id, user_id, blocked))


def approve(admin_id, listing_id, changed_at):
    _free(seller_queries.approve(admin_id, listing_id, changed_at))


def refuse(admin_id, listing_id, reason):
    _done(seller_queries.refuse(admin_id, listing_id, reason))


def featured_paid(admin_id, featured_id, method, received_on, receipt_no):
    if received_on > date.today():
        raise Problem("bad_date")
    _done(seller_queries.featured_paid(admin_id, featured_id, method, received_on, receipt_no))

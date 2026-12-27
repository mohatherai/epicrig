"""Reservation codes. A sale counts when the shop and the buyer both confirm it, or when EpicRig decides (the shop agreement, point 5).

A reservation never locks the laptop, so a false one cannot keep a real buyer away. The shop needs the buyer's code to confirm a sale."""
import secrets
from datetime import date

from ..data import account_queries, money_queries, reservation_queries
from . import accounts, fees, passwords
from .problems import Problem

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"        # no I, O, 0 or 1
CODE_LENGTH = 7
WHY_NOT = {"repeated": "already_reserved", "limit": "too_many_reservations", "gone": "price_changed"}


class Visits(accounts.Tries):
    """How many codes one address made in an hour, whatever phone numbers it wrote."""
    WINDOW, PROBLEM, MOST = 60 * 60, "too_many_reservations", 10


visits = Visits()


# ---- the rules, without the database
def commission(price_iqd, plan, bands):
    """From the amounts the shop accepted. A subscription shop owes nothing for a sale."""
    if plan != "commission":
        return 0
    return next(b["commission_iqd"] for b in bands if b["min_price_iqd"] <= price_iqd and (b["max_price_iqd"] is None or price_iqd < b["max_price_iqd"]))


def outcome(shop_answer, buyer_answer, in_time):
    if shop_answer and buyer_answer:
        agree = (shop_answer == "sold") == (buyer_answer == "bought")
        return shop_answer if agree else "dispute"
    if shop_answer == "not_sold":
        return "not_sold"
    if buyer_answer == "not_bought":
        return "cancelled"
    return "open" if in_time else "dispute"          # one side says it was sold: wait for the other, or for EpicRig


def _shop_says(said):
    def decide(row):
        if row["shop_answer"] or row["settled_by"] or row["state"] not in ("open", "wait_shop", "dispute", "expired"):
            return None
        return {"shop_answer": said, "outcome": outcome(said, row["buyer_answer"], row["outcome"] == "open" and row["state"] != "expired")}
    return decide


def _buyer_says(said):
    """"I bought it" is heard even after the shop said no or the days are over: otherwise a shop could hide a sale."""
    def decide(row):
        states = ("open", "wait_buyer", "not_sold", "cancelled", "expired") if said == "bought" else ("open", "wait_buyer")
        if row["buyer_answer"] or row["settled_by"] or row["state"] not in states:
            return None
        return {"buyer_answer": said, "outcome": outcome(row["shop_answer"], said, row["outcome"] == "open" and row["state"] != "expired")
                if row["state"] != "cancelled" else "dispute"}
    return decide


def _admin_says(admin_id, sold):
    def decide(row):
        now = "sold" if sold else "not_sold"
        if row["outcome"] == now or not (row["shop_answer"] or row["buyer_answer"]):
            return None
        return {"outcome": now, "settled_by": admin_id}
    return decide


# ---- the buyer
def reserve(listing_id, phone, price_iqd, address):
    """The buyer's private link. Its code stands in no list: only the hash is stored."""
    phone = accounts.phone_number(phone)
    visits.check((address, visits.MOST))
    fees.write_down()
    offer = reservation_queries.offer(listing_id)
    if offer is None or offer["price_iqd"] != price_iqd:
        raise Problem("price_changed" if offer else "not_yours")
    if phone in offer["shop_phones"]:
        raise Problem("own_laptop")
    visits.failed(address)
    link, link_hash = passwords.new_code()
    code = "".join(secrets.choice(LETTERS) for _ in range(CODE_LENGTH))
    problem = reservation_queries.reserve(listing_id, phone, price_iqd, commission(price_iqd, offer["plan"], offer["commission_bands"]), code, link_hash)
    if problem:
        raise Problem(WHY_NOT[problem])
    return {"link": link}


def _by_link(link, address):
    accounts.tries.check((("reservation", address), 20))
    found = reservation_queries.by_link(passwords.code_hash(link))
    if found is None:
        accounts.tries.failed(("reservation", address))
        raise Problem("no_reservation")
    return {**found, "can_say_bought": _buyer_says("bought")({**found, "settled_by": found["settled"] or None, "outcome": found["state"]}) is not None}


def open_link(link, address):
    return _by_link(link, address)


def _answered(done):
    if not done:
        raise Problem("answered")


def buyer_answers(link, address, bought):
    row = _by_link(link, address)["reservation_id"]
    said = "bought" if bought else "not_bought"
    _answered(reservation_queries.answer(row, _buyer_says(said), None, f"buyer: {said}"))
    return _by_link(link, address)


# ---- the shop. It always comes from the sign-in; also a hidden or ended shop answers for the codes it already has.
def _my_shop(code):
    user = accounts.signed_in(code)
    shop = account_queries.shop_of(user["user_id"])
    if shop is None:
        raise Problem("not_allowed")
    return user["user_id"], shop


def shop_list(code):
    """Without the code itself: the buyer has to show it before the shop can confirm a sale."""
    _, shop = _my_shop(code)
    fees.write_down()
    return {"plan": shop["plan"], **money_queries.of_shop(shop["shop_id"]), "fees": money_queries.fees(shop["shop_id"]), "reservations": reservation_queries.of_shop(shop["shop_id"])}


def shop_sold(session, code):
    user_id, shop = _my_shop(session)
    key, code = ("reservation code", shop["shop_id"]), "".join(c for c in code.upper() if c.isalnum())
    accounts.tries.check((key, 20))
    found = reservation_queries.by_code(shop["shop_id"], code)
    if found is None:
        accounts.tries.failed(key)
        raise Problem("code_unknown")
    _answered(reservation_queries.answer(found["reservation_id"], _shop_says("sold"), user_id, "shop: sold"))
    return shop_list(session)


def shop_not_sold(session, row):
    user_id, shop = _my_shop(session)
    if reservation_queries.of_shop(shop["shop_id"], row) is None:
        raise Problem("no_reservation")
    _answered(reservation_queries.answer(row, _shop_says("not_sold"), user_id, "shop: not sold"))
    return shop_list(session)


def set_reward(session, text):
    """The shop itself says what it gives a buyer who confirms (the agreement, point 6). None = nothing is shown."""
    user_id, shop = _my_shop(session)
    if shop["status"] != "active" or shop["ended"]:
        raise Problem("shop_closed")
    account_queries.set_reward(user_id, shop["shop_id"], text)


def reward_given(session, row):
    user_id, shop = _my_shop(session)
    if reservation_queries.of_shop(shop["shop_id"], row) is None:
        raise Problem("no_reservation")
    if not reservation_queries.give_reward(shop["shop_id"], user_id, row):
        raise Problem("nothing_changed")
    return shop_list(session)


# ---- the admin
def overview():
    fees.write_down(again=True)
    shops = money_queries.by_shop()
    return {"shops": shops, "reservations": reservation_queries.newest(), "payments": money_queries.payments(), "fees": money_queries.fees(),
            "totals": {**{name: sum(shop[name] for shop in shops) for name in ("open", "sales")}, **money_queries.totals()}}


def settle(admin_id, row, sold):
    if reservation_queries.one(row) is None:
        raise Problem("no_reservation")
    _answered(reservation_queries.answer(row, _admin_says(admin_id, sold), admin_id, f"decided: {'sold' if sold else 'not sold'}"))


def record_payment(admin_id, shop_id, amount_iqd, method, received_on, receipt_no):
    if received_on > date.today():
        raise Problem("bad_date")
    if not money_queries.pay(admin_id, shop_id, amount_iqd, method, received_on, receipt_no):
        raise Problem("too_much")


def undo_payment(admin_id, payment_id):
    if not money_queries.undo(admin_id, payment_id):
        raise Problem("nothing_changed")

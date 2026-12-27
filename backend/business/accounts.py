"""Sign in and out, and who is asking. A shop comes with an invite, the admin with scripts/account.py; only private sellers sign up themselves."""
import re
import threading
import time

from ..data import account_queries, ending_queries, seller_queries
from ..data.database import Conflict
from . import passwords
from .problems import Problem

SESSION_HOURS = 12


class Tries:
    """Counts wrong tries. Kept in this process, like the limit on requests; a restart forgets them."""
    WINDOW = 15 * 60
    PROBLEM = "too_many_tries"
    MAX_KEYS = 10_000

    def __init__(self, clock=time.monotonic):
        self.clock, self.lock, self.wrong = clock, threading.Lock(), {}

    def check(self, *limits):
        """limits: (key, how many wrong tries it may have)"""
        now = self.clock()
        with self.lock:
            for key, limit in limits:
                times = [t for t in self.wrong.get(key, ()) if now - t < self.WINDOW]
                if len(times) >= limit:
                    raise Problem(self.PROBLEM)

    def failed(self, *keys):
        now = self.clock()
        with self.lock:
            if len(self.wrong) > self.MAX_KEYS:
                self.wrong = {k: v for k, v in self.wrong.items() if now - v[-1] < self.WINDOW}
            for key in keys:
                self.wrong[key] = [*self.wrong.get(key, ())[-99:], now]

    def forget(self, key):
        with self.lock:
            self.wrong.pop(key, None)


tries = Tries()


def phone_number(text):
    """'0770 123 4567' or '+964 770 123 4567' -> '9647701234567'. Anything unclear is refused, never guessed."""
    if not re.fullmatch(r"[\d\s+()\-]+", text):
        raise Problem("bad_phone")
    digits = "".join(str(int(c)) for c in text if c.isdigit()).removeprefix("00")
    if re.fullmatch(r"07\d{9}", digits):
        digits = "964" + digits[1:]
    if not (re.fullmatch(r"9647\d{9}", digits) or (re.fullmatch(r"[1-9]\d{10,14}", digits) and not digits.startswith("964"))):
        raise Problem("bad_phone")
    return digits


def new_session(user_id):
    code, code_hash = passwords.new_code()
    account_queries.start_session(user_id, code_hash, SESSION_HOURS)
    return code


def sign_in(phone, password, address):
    """The code for the browser's cookie."""
    phone = phone_number(phone)
    pair, every = ("sign in", phone, address), ("sign in", address)
    tries.check((pair, 5), (every, 20), (("sign in", phone), 50))
    user = account_queries.by_phone(phone)
    if not passwords.matches(password, user and user["password_hash"]):
        tries.failed(pair, every, ("sign in", phone))
        raise Problem("wrong_login")
    if user["status"] == "blocked":
        raise Problem("blocked")
    tries.forget(pair)
    return new_session(user["user_id"])


def sign_out(code):
    if code:
        account_queries.end_session(passwords.code_hash(code))


def signed_in(code):
    user = account_queries.by_session(passwords.code_hash(code)) if code else None
    if user is None:
        raise Problem("signed_out")
    return user


def admin(code):
    user = signed_in(code)
    if not user["is_admin"]:
        raise Problem("not_allowed")
    return user


def me(code):
    user = signed_in(code)
    shop = account_queries.shop_of(user["user_id"])
    seller = None if shop or user["is_admin"] else {**seller_queries.rules(), "city": user["city"], "status": user["status"], "phone_code": user["phone_code"]}
    return {"name": user["name"], "phone": user["phone"], "is_admin": user["is_admin"], "shop": shop, "seller": seller,
            "notice_days": ending_queries.notice_days()}


def change_password(code, current, new):
    user = signed_in(code)
    key = ("password", user["user_id"])
    tries.check((key, 5))
    if not passwords.matches(current, user["password_hash"]):
        tries.failed(key)
        raise Problem("wrong_login")
    account_queries.set_password(user["user_id"], passwords.hashed(new), keep_session=passwords.code_hash(code))


# ---- only for scripts/account.py, run on the server by its owner
def create_admin(name, phone, password):
    try:
        account_queries.add_admin(name, phone_number(phone), passwords.hashed(password))
    except Conflict:
        raise Problem("phone_used") from None


def reset_password(phone, password):
    user = account_queries.by_phone(phone_number(phone))
    if user is None:
        return False
    account_queries.set_password(user["user_id"], passwords.hashed(password))
    return True

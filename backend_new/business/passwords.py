"""Passwords and secret codes. A password is stored only as an argon2id hash, a code only as a SHA-256 hash."""
import hashlib
import secrets
import threading

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError

from .problems import Problem

MIN_LENGTH = 12
_hasher = PasswordHasher()                          # argon2id, 64 MB of memory for each password
_places = threading.BoundedSemaphore(4)             # many sign-ins at once must not fill the memory


def hashed(password):
    if len(password) < MIN_LENGTH:
        raise Problem("short_password")
    with _places:
        return _hasher.hash(password)


_NOBODY = _hasher.hash(secrets.token_hex())


def matches(password, password_hash):
    """Without a hash (no such account) it takes as long, so the time tells nobody which numbers have an account."""
    with _places:
        try:
            return _hasher.verify(password_hash or _NOBODY, password) and password_hash is not None
        except (Argon2Error, InvalidHashError):
            return False


def new_code():
    """(the code to give away, the hash to store)"""
    code = secrets.token_urlsafe(32)
    return code, code_hash(code)


def code_hash(code):
    return hashlib.sha256(code.encode()).hexdigest()

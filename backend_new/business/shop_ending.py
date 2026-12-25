"""Either side ends the agreement with some days' notice (shop.rules). After that date the shop is hidden; money owed stays owed."""
from ..data import account_queries, ending_queries
from . import accounts
from .problems import Problem


def _given(done):
    if not done:
        raise Problem("nothing_changed")


def by_shop(code):
    user = accounts.signed_in(code)
    shop = account_queries.shop_of(user["user_id"])
    if shop is None:
        raise Problem("not_allowed")
    _given(ending_queries.give_notice(shop["shop_id"], "shop", user["user_id"]))


def by_admin(admin_id, shop_id):
    _given(ending_queries.give_notice(shop_id, "epicrig", admin_id))

"""Monthly fees. A month is due on the day of the month the shop was activated; it is written down by itself, once.

No program has to run at night: the first visit of a day writes down what became due. Late shops are hidden by shop.visible_listings."""
from datetime import date

from ..data import money_queries
from .problems import Problem

_done_on = None


def write_down(again=False):
    """again: also when it already ran today, because a shop was just activated or the admin is looking."""
    global _done_on
    today = date.today()
    if again or _done_on != today:
        money_queries.charge_months()
        _done_on = today


def set_counts(admin_id, charge_id, counts):
    """counts False: the part that is still unpaid is taken off. True: the whole fee is due again."""
    if not money_queries.correct_fee(admin_id, charge_id, counts):
        raise Problem("nothing_changed")

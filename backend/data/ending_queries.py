"""Notice that a shop's agreement ends. The views of listing_schema.sql hide the shop when the date is reached; charges stay as they are."""
from .audit import log
from .database import changes, query


def notice_days():
    return query("SELECT ending_notice_days FROM shop.rules")[0]["ending_notice_days"]


def give_notice(shop_id, given_by, user_id):
    """The plan stops on the same day, so nothing new becomes due after it. False when there is nothing to end or notice was given before."""
    with changes() as run:
        found = run("""INSERT INTO shop.endings (shop_id, given_by, user_id, ends_at)
                       SELECT s.shop_id, %(side)s, %(user)s, now() + make_interval(days => r.ending_notice_days)
                       FROM shop.shops s CROSS JOIN shop.rules r WHERE s.shop_id = %(shop)s AND s.status <> 'waiting'
                       ON CONFLICT (shop_id) DO NOTHING RETURNING ends_at""", shop=shop_id, side=given_by, user=user_id)
        if not found:
            return False
        run("UPDATE shop.shop_plans SET ends_on = greatest(%(end)s::date, starts_on) WHERE shop_id = %(shop)s AND ends_on IS NULL",
            end=found[0]["ends_at"], shop=shop_id)
        log(run, user_id, "agreement ending", "shops", shop_id, {"given_by": given_by, "ends_at": found[0]["ends_at"].isoformat()})
        return True

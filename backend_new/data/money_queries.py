"""What shops and private sellers owe EpicRig and what they paid. Money moves outside the site; here it is only written down, and no row is ever changed."""
from .audit import log
from .database import changes, query


def by_shop():
    """Every shop with a commission plan, and every shop that was ever charged."""
    return query("""SELECT s.shop_id, s.name, s.whatsapp, a.plan, a.monthly_fee_iqd, coalesce(r.open, 0) AS open, coalesce(r.sales, 0) AS sales,
                           coalesce(b.charged, 0)::bigint AS charged_iqd, coalesce(b.paid, 0)::bigint AS paid_iqd, coalesce(b.owed, 0)::bigint AS owed_iqd
                    FROM shop.shops s
                    JOIN LATERAL (SELECT plan, monthly_fee_iqd FROM shop.agreements WHERE shop_id = s.shop_id ORDER BY agreement_id DESC LIMIT 1) a ON true
                    LEFT JOIN (SELECT shop_id, count(*) FILTER (WHERE state IN ('open', 'wait_buyer', 'wait_shop')) AS open, count(*) FILTER (WHERE state = 'sold') AS sales
                               FROM shop.reservation_states GROUP BY shop_id) r USING (shop_id)
                    LEFT JOIN (SELECT shop_id, sum(charged_iqd) AS charged, sum(received_iqd) AS paid, sum(owed_iqd) AS owed
                               FROM shop.charge_balances GROUP BY shop_id) b USING (shop_id)
                    WHERE a.plan = 'commission' OR r.shop_id IS NOT NULL OR b.shop_id IS NOT NULL
                    ORDER BY owed_iqd DESC, s.name""")


def of_shop(shop_id):
    return query("""SELECT coalesce(sum(charged_iqd), 0)::bigint AS charged_iqd, coalesce(sum(received_iqd), 0)::bigint AS paid_iqd,
                           coalesce(sum(owed_iqd), 0)::bigint AS owed_iqd FROM shop.charge_balances WHERE shop_id = %(shop)s""", shop=shop_id)[0]


def totals():
    """Everybody together, private sellers too."""
    return query("""SELECT coalesce(sum(charged_iqd), 0)::bigint AS charged_iqd, coalesce(sum(received_iqd), 0)::bigint AS paid_iqd,
                           coalesce(sum(owed_iqd), 0)::bigint AS owed_iqd FROM shop.charge_balances""")[0]


def payments():
    return query("""SELECT p.payment_id, coalesce(s.name, u.name) AS payer, c.kind, c.period_start, r.code, p.amount_iqd, p.method, p.received_on, p.receipt_no,
                           p.corrects_payment_id IS NOT NULL AS is_undo, EXISTS (SELECT 1 FROM shop.payments u WHERE u.corrects_payment_id = p.payment_id) AS undone
                    FROM shop.payments p JOIN shop.charges c USING (charge_id) LEFT JOIN shop.shops s ON s.shop_id = c.shop_id LEFT JOIN shop.users u ON u.user_id = c.user_id
                    LEFT JOIN shop.reservations r ON r.reservation_id = c.reservation_id ORDER BY p.payment_id DESC LIMIT 200""")


# ---- monthly fees
MISSING = """FROM shop.shop_plans p
    CROSS JOIN LATERAL generate_series(0, (extract(year FROM age(current_date, p.starts_on)) * 12 + extract(month FROM age(current_date, p.starts_on)))::integer + 1) n
    CROSS JOIN LATERAL (SELECT (p.starts_on + make_interval(months => n))::date AS day) d
    WHERE p.plan = 'subscription' AND d.day <= current_date AND (p.ends_on IS NULL OR d.day < p.ends_on OR d.day = p.starts_on)
      AND NOT EXISTS (SELECT 1 FROM shop.charges c WHERE c.plan_id = p.plan_id AND c.period_start = d.day AND c.kind = 'subscription' AND c.corrects_charge_id IS NULL)
      -- a shop that was blocked on that day pays nothing for the month
      AND NOT coalesce((SELECT a.action = 'shop blocked' FROM shop.audit_log a WHERE a.table_name = 'shops' AND a.row_id = p.shop_id
                          AND a.action IN ('shop blocked', 'shop activated') AND a.happened_at < d.day + 1 ORDER BY a.entry_id DESC LIMIT 1), false)"""


def charge_months():
    """Every month that has begun and is not written down yet. The table itself refuses a month twice."""
    if query(f"SELECT 1 {MISSING} LIMIT 1"):
        with changes() as run:
            run(f"""INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on, plan_id, period_start)
                    SELECT p.shop_id, 'subscription', p.monthly_fee_iqd, d.day, p.plan_id, d.day {MISSING} ON CONFLICT DO NOTHING""")


def fees(shop_id=None):
    """The monthly fees of one shop or of all, the unpaid ones first. last_day: after it the shop's laptops are hidden."""
    return query("""SELECT b.charge_id, s.name AS shop_name, s.whatsapp, b.due_on, b.due_on + r.late_grace_days AS last_day, b.charged_iqd::bigint AS charged_iqd,
                           b.received_iqd::bigint AS paid_iqd, b.owed_iqd::bigint AS owed_iqd,
                           CASE WHEN b.owed_iqd > 0 AND b.due_on + r.late_grace_days < current_date THEN 'late' WHEN b.owed_iqd > 0 THEN 'due'
                                WHEN b.charged_iqd < c.amount_iqd THEN 'cancelled' ELSE 'paid' END AS state
                    FROM shop.charge_balances b JOIN shop.charges c USING (charge_id) JOIN shop.shops s ON s.shop_id = b.shop_id CROSS JOIN shop.rules r
                    WHERE b.kind = 'subscription' AND (%(shop)s::integer IS NULL OR b.shop_id = %(shop)s)
                    ORDER BY b.owed_iqd > 0 DESC, CASE WHEN b.owed_iqd > 0 THEN b.due_on END, b.due_on DESC LIMIT 200""", shop=shop_id)


def correct_fee(admin_id, charge_id, counts):
    """A second row with the difference. False when there is nothing to change."""
    with changes() as run:
        run("SELECT 1 FROM shop.charges WHERE charge_id = %(id)s FOR UPDATE", id=charge_id)
        found = run("""SELECT c.shop_id, c.amount_iqd - b.charged_iqd AS less, b.owed_iqd FROM shop.charges c JOIN shop.charge_balances b USING (charge_id)
                       WHERE c.charge_id = %(id)s AND c.kind = 'subscription'""", id=charge_id)
        difference = int((found[0]["less"] if counts else -max(found[0]["owed_iqd"], 0)) if found else 0)
        if not difference:
            return False
        run("""INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on, corrects_charge_id, note)
               VALUES (%(shop)s, 'subscription', %(amount)s, current_date, %(id)s, %(note)s)""", shop=found[0]["shop_id"], amount=difference, id=charge_id,
            note="fee due again" if counts else "fee cancelled")
        log(run, admin_id, "fee due again" if counts else "fee cancelled", "charges", charge_id, {"amount_iqd": difference})
        return True


# ---- payments
def pay(admin_id, shop_id, amount_iqd, method, received_on, receipt_no):
    """Pays the oldest debts first, one row for each. False when it is more than the shop owes."""
    with changes() as run:
        run("SELECT 1 FROM shop.shops WHERE shop_id = %(shop)s FOR UPDATE", shop=shop_id)          # two payments at once wait for each other
        debts = run("SELECT charge_id, owed_iqd::bigint AS owed_iqd FROM shop.charge_balances WHERE shop_id = %(shop)s ORDER BY due_on, charge_id", shop=shop_id)
        if amount_iqd > sum(debt["owed_iqd"] for debt in debts):
            return False
        left = amount_iqd
        for debt in debts:
            part = min(left, debt["owed_iqd"])
            if part > 0:
                run("""INSERT INTO shop.payments (charge_id, amount_iqd, method, received_on, receipt_no, recorded_by)
                       VALUES (%(charge)s, %(amount)s, %(method)s, %(day)s, %(receipt)s, %(admin)s)""",
                    charge=debt["charge_id"], amount=part, method=method, day=received_on, receipt=receipt_no, admin=admin_id)
                left -= part
        log(run, admin_id, "payment recorded", "shops", shop_id, {"amount_iqd": amount_iqd})
        return True


def undo(admin_id, payment_id):
    """A second row with the opposite amount. False when there is nothing to undo."""
    with changes() as run:
        run("SELECT 1 FROM shop.charges WHERE charge_id = (SELECT charge_id FROM shop.payments WHERE payment_id = %(id)s) FOR UPDATE", id=payment_id)
        found = run("""INSERT INTO shop.payments (charge_id, amount_iqd, method, received_on, corrects_payment_id, note, recorded_by)
                       SELECT charge_id, -amount_iqd, method, current_date, payment_id, 'recorded by mistake', %(admin)s FROM shop.payments p
                       WHERE payment_id = %(id)s AND corrects_payment_id IS NULL
                             AND NOT EXISTS (SELECT 1 FROM shop.payments u WHERE u.corrects_payment_id = p.payment_id) RETURNING payment_id""",
                    id=payment_id, admin=admin_id)
        if found:
            # featured days are paid in advance: without the payment there is no debt and nothing is featured
            featured = run("""INSERT INTO shop.charges (user_id, kind, amount_iqd, due_on, corrects_charge_id, note)
                              SELECT c.user_id, 'featured', -c.amount_iqd, current_date, c.charge_id, 'payment taken back' FROM shop.charges c JOIN shop.payments p USING (charge_id)
                              WHERE p.payment_id = %(id)s AND c.kind = 'featured' RETURNING corrects_charge_id""", id=payment_id)
            if featured:
                run("""UPDATE shop.featured_periods SET cancelled_at = now()
                       WHERE featured_id = (SELECT featured_id FROM shop.charges WHERE charge_id = %(id)s)""", id=featured[0]["corrects_charge_id"])
            log(run, admin_id, "payment taken back", "payments", payment_id)
        return bool(found)

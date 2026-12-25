"""What the shops owe EpicRig and what they paid. Money moves outside the site; here it is only written down, and no row is ever changed."""
from .audit import log
from .database import changes, query


def by_shop():
    """Every shop with a commission plan, and every shop that was ever charged."""
    return query("""SELECT s.shop_id, s.name, s.whatsapp, a.plan, coalesce(r.open, 0) AS open, coalesce(r.sales, 0) AS sales,
                           coalesce(b.charged, 0)::bigint AS charged_iqd, coalesce(b.paid, 0)::bigint AS paid_iqd, coalesce(b.owed, 0)::bigint AS owed_iqd
                    FROM shop.shops s
                    JOIN LATERAL (SELECT plan FROM shop.agreements WHERE shop_id = s.shop_id ORDER BY agreement_id DESC LIMIT 1) a ON true
                    LEFT JOIN (SELECT shop_id, count(*) FILTER (WHERE state IN ('open', 'wait_buyer', 'wait_shop')) AS open, count(*) FILTER (WHERE state = 'sold') AS sales
                               FROM shop.reservation_states GROUP BY shop_id) r USING (shop_id)
                    LEFT JOIN (SELECT shop_id, sum(charged_iqd) AS charged, sum(received_iqd) AS paid, sum(owed_iqd) AS owed
                               FROM shop.charge_balances GROUP BY shop_id) b USING (shop_id)
                    WHERE a.plan = 'commission' OR r.shop_id IS NOT NULL OR b.shop_id IS NOT NULL
                    ORDER BY owed_iqd DESC, s.name""")


def of_shop(shop_id):
    return query("""SELECT coalesce(sum(charged_iqd), 0)::bigint AS charged_iqd, coalesce(sum(received_iqd), 0)::bigint AS paid_iqd,
                           coalesce(sum(owed_iqd), 0)::bigint AS owed_iqd FROM shop.charge_balances WHERE shop_id = %(shop)s""", shop=shop_id)[0]


def payments():
    return query("""SELECT p.payment_id, s.name AS shop_name, r.code, p.amount_iqd, p.method, p.received_on, p.receipt_no, p.corrects_payment_id IS NOT NULL AS is_undo,
                           EXISTS (SELECT 1 FROM shop.payments u WHERE u.corrects_payment_id = p.payment_id) AS undone
                    FROM shop.payments p JOIN shop.charges c USING (charge_id) JOIN shop.shops s ON s.shop_id = c.shop_id
                    LEFT JOIN shop.reservations r ON r.reservation_id = c.reservation_id ORDER BY p.payment_id DESC LIMIT 200""")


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
        run("""SELECT 1 FROM shop.shops WHERE shop_id = (SELECT shop_id FROM shop.payments JOIN shop.charges USING (charge_id) WHERE payment_id = %(id)s) FOR UPDATE""",
            id=payment_id)
        found = run("""INSERT INTO shop.payments (charge_id, amount_iqd, method, received_on, corrects_payment_id, note, recorded_by)
                       SELECT charge_id, -amount_iqd, method, current_date, payment_id, 'recorded by mistake', %(admin)s FROM shop.payments p
                       WHERE payment_id = %(id)s AND corrects_payment_id IS NULL
                             AND NOT EXISTS (SELECT 1 FROM shop.payments u WHERE u.corrects_payment_id = p.payment_id) RETURNING payment_id""",
                    id=payment_id, admin=admin_id)
        if found:
            log(run, admin_id, "payment taken back", "payments", payment_id)
        return bool(found)

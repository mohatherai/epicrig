"""Reservation codes, sales, commission and payments. Needs PostgreSQL and the FPS model.

Like test_accounts.py: one open transaction that is rolled back. Nothing stays in the database.
Run: python -I tests/test_reservations.py
"""
import re
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import psycopg  # noqa: E402
import test_accounts as base  # noqa: E402
import test_laptops as laptops  # noqa: E402

from backend_new.business import reservations as rules  # noqa: E402
from backend_new.presentation import routes_reservations, security  # noqa: E402

base.app.include_router(routes_reservations.router)
BUYER, BANDS = "07700000020", [(400_000, 111), (600_000, 222), (None, 333)]
MINE, SALES = "/account/reservations", "/admin/sales"


class Rules(unittest.TestCase):
    """No database."""
    def test_commission_follows_the_price_bands(self):
        bands = [{"min_price_iqd": a, "max_price_iqd": b, "commission_iqd": c} for a, b, c in ((0, 400, 1), (400, 600, 2), (600, None, 3))]
        self.assertEqual([rules.commission(p, "commission", bands) for p in (1, 399, 400, 599, 600, 10**9)], [1, 1, 2, 2, 3, 3])
        self.assertEqual(rules.commission(500, "subscription", None), 0)

    def test_every_pair_of_answers(self):
        table = {("sold", "bought"): "sold", ("not_sold", "not_bought"): "not_sold", ("sold", "not_bought"): "dispute", ("not_sold", "bought"): "dispute",
                 ("sold", None): "open", ("not_sold", None): "not_sold", (None, "bought"): "open", (None, "not_bought"): "cancelled"}
        for (shop, buyer), expected in table.items():
            self.assertEqual(rules.outcome(shop, buyer, True), expected, (shop, buyer))
            self.assertEqual(rules.outcome(shop, buyer, False), "dispute" if expected == "open" else expected, (shop, buyer))

    def test_code_fits_the_table(self):
        self.assertEqual((len(set(rules.LETTERS)), rules.CODE_LENGTH), (32, 7))
        self.assertFalse(set(rules.LETTERS) & set("IO01"))


class Sale(laptops.Shop):
    """The owner's shop pays a commission, the other one a subscription."""
    def setUp(self):
        super().setUp()
        rules.visits.wrong.clear()
        self.listing = self.add()["listing_id"]

    def invite(self, **changes):
        if changes.get("shop_name") == "Test Laptops":
            self.post(self.admin, "/admin/settings/commission", {"bands": [{"max_price_iqd": p, "commission_iqd": c} for p, c in BANDS]})
            changes |= {"plan": "commission", "monthly_fee_iqd": None}
        return super().invite(**changes)

    def reserve(self, listing=None, phone=BUYER, price=500_000, **more):
        return self.post(self.stranger, "/reservations", {"listing_id": listing or self.listing, "phone": phone, "price_iqd": price}, **more).get("link")

    def look(self, link):
        return self.post(self.stranger, "/reservations/open", {"link": link})

    def buyer(self, link, bought, **more):
        return self.post(self.stranger, "/reservations/answer", {"link": link, "bought": bought}, **more)

    def sold(self, link, client=None, **more):
        return self.post(client or self.owner, f"{MINE}/sold", {"code": self.look(link)["code"]}, **more)

    def row(self, link):
        code = self.look(link)["code"]
        return next(r for r in self.sales()["reservations"] if r["code"] == code)

    def sales(self):
        return self.admin.get(f"/api/v2{SALES}").json()

    def settle(self, link, sold, **more):
        return self.post(self.admin, f"/admin/reservations/{self.row(link)['reservation_id']}/settle", {"sold": sold}, **more)

    def balance(self):
        found = next(s for s in self.sales()["shops"] if s["shop_id"] == self.shop_id())
        return found["charged_iqd"], found["paid_iqd"], found["owed_iqd"]

    def later(self, days):
        self.db.execute("UPDATE shop.reservations SET created_at = created_at - make_interval(days => %s), expires_at = expires_at - make_interval(days => %s)", (days, days))

    def on_sale(self):
        return self.seen(f"/listings/{self.listing}").status_code == 200


class FromCodeToSale(Sale):
    def test_from_code_to_commission(self):
        link = self.reserve()
        shown = self.look(link)
        self.assertRegex(shown["code"], r"^[A-HJ-NP-Z2-9]{7}$")
        self.assertEqual((shown["state"], shown["price_iqd"], shown["shop_slug"]), ("open", 500_000, "test-laptops"))
        self.assertTrue(self.on_sale(), "a reservation does not lock the laptop")
        self.assertEqual(self.db.execute("SELECT expires_at - created_at = make_interval(days => reservation_days) AS same FROM shop.reservations, shop.rules "
                                         "ORDER BY reservation_id DESC LIMIT 1").fetchone()["same"], True)
        answer = self.sold(link)
        self.assertEqual((answer["reservations"][0]["state"], answer["owed_iqd"]), ("wait_buyer", 0), "nothing is owed before the buyer confirms")
        self.assertFalse(self.on_sale())
        self.assertEqual(self.buyer(link, True)["state"], "sold")
        self.assertEqual(self.balance(), (222, 0, 222))
        self.assertEqual(self.owner.get(f"/api/v2{MINE}").json()["owed_iqd"], 222)
        charge = self.db.execute("SELECT kind, amount_iqd, due_on = current_date AS today FROM shop.charges WHERE shop_id = %s", (self.shop_id(),)).fetchall()
        self.assertEqual(charge, [{"kind": "commission", "amount_iqd": 222, "today": True}])

    def test_the_buyer_may_answer_first(self):
        link = self.reserve()
        self.assertEqual(self.buyer(link, True)["state"], "wait_shop")
        self.assertEqual(self.balance()[0], 0)
        self.sold(link)
        self.assertEqual((self.look(link)["state"], self.balance()[2]), ("sold", 222))

    def test_old_amounts_and_prices_stay(self):
        link = self.reserve()
        self.post(self.admin, "/admin/settings/commission", {"bands": [{"max_price_iqd": None, "commission_iqd": 9999}]})
        self.post(self.owner, f"/account/laptops/{self.listing}", {**laptops.LAPTOP, "price_iqd": 900_000})
        self.sold(link)
        self.buyer(link, True)
        self.assertEqual((self.balance()[0], self.look(link)["price_iqd"]), (222, 500_000))

    def test_a_subscription_shop_owes_nothing_for_a_sale(self):
        listing = self.add(self.other)["listing_id"]
        link = self.reserve(listing)
        self.sold(link, self.other)
        self.assertEqual(self.buyer(link, True)["state"], "sold")
        self.assertEqual(self.count("charges", f"shop_id = {self.shop_id('Other Shop')} AND kind = 'commission'"), 0)

    def test_a_sold_laptop_closes_the_other_codes(self):
        first, second = self.reserve(), self.reserve(phone="07700000021")
        self.sold(first)
        self.assertEqual(self.look(second)["state"], "cancelled")
        self.sold(second, expect="answered")
        self.reserve(phone="07700000022", expect="not_yours")
        self.assertEqual(self.buyer(second, True)["state"], "dispute", "a buyer is heard even then")
        self.post(self.owner, f"/account/laptops/{self.listing}/show")
        self.assertTrue(self.on_sale(), "the shop has another one")

    def test_no_double_answers(self):
        link = self.reserve()
        self.sold(link)
        self.sold(link, expect="answered")
        self.buyer(link, True)
        for bought in (True, False):
            self.buyer(link, bought, expect="answered")
        self.assertEqual(self.balance()[0], 222, "one sale, one commission")

    def test_an_ended_shop_still_answers_for_its_codes(self):
        link = self.reserve()
        self.post(self.owner, "/account/end-agreement", {"sure": True})
        self.db.execute("UPDATE shop.endings SET given_at = given_at - interval '15 days', ends_at = ends_at - interval '15 days'")
        self.reserve(phone="07700000021", expect="not_yours")
        self.sold(link)
        self.buyer(link, True)
        self.assertEqual(self.balance()[2], 222)


class Decisions(Sale):
    def test_when_they_disagree_the_admin_decides(self):
        link = self.reserve()
        self.sold(link)
        self.assertEqual(self.buyer(link, False)["state"], "dispute")
        self.assertEqual((self.row(link)["needs_decision"], self.balance()[0]), (True, 0))
        self.settle(link, True)
        self.assertEqual((self.row(link)["state"], self.row(link)["settled"], self.balance()[0]), ("sold", True, 222))
        self.settle(link, True, expect="answered")
        self.settle(link, False)                                   # a mistake: a correcting row, the old one stays
        self.assertEqual((self.balance(), self.count("charges", f"shop_id = {self.shop_id()}")), ((0, 0, 0), 2))
        self.settle(link, True)
        self.assertEqual(self.balance(), (222, 0, 222))

    def test_a_shop_cannot_hide_a_sale(self):
        link = self.reserve()
        self.post(self.owner, f"{MINE}/{self.row(link)['reservation_id']}/not-sold")
        self.assertEqual((self.look(link)["state"], self.look(link)["can_say_bought"]), ("not_sold", True))
        self.assertEqual(self.buyer(link, True)["state"], "dispute")
        self.assertTrue(self.row(link)["needs_decision"])
        self.settle(link, False)
        self.assertTrue(self.on_sale())
        self.buyer(link, True, expect="answered")

    def test_silence_until_the_last_day(self):
        silent, told, late = self.reserve(), self.reserve(phone="07700000021"), self.reserve(phone="07700000022")
        self.buyer(told, True)
        self.later(8)
        self.assertEqual([self.look(x)["state"] for x in (silent, told, late)], ["expired", "wait_shop", "expired"])
        self.assertEqual([self.row(x)["needs_decision"] for x in (silent, told)], [False, True])
        self.settle(silent, True, expect="answered")               # nobody said anything: there is nothing to decide
        self.assertEqual(self.buyer(late, True)["state"], "dispute")
        self.sold(silent)
        self.assertEqual((self.row(silent)["state"], self.balance()[0]), ("dispute", 0))

    def test_a_cancelled_sale_gives_the_laptop_back(self):
        link = self.reserve()
        self.sold(link)
        self.settle(link, False)
        self.assertEqual(self.owner.get("/api/v2/account/laptops").json()[0]["status"], "hidden")


class Protection(Sale):
    def test_repeated_reservations(self):
        self.reserve()
        for same in (BUYER, "+964 770 000 0020"):
            self.reserve(phone=same, expect="already_reserved")
        others = [self.add(title=f"Test {n}")["listing_id"] for n in range(3)]
        self.reserve(others[0])
        link = self.reserve(others[1])
        self.reserve(others[2], expect="too_many_reservations")    # three open codes for one number
        for _ in range(2):                                         # cancelling gives a place back, but only five new codes a day
            self.buyer(link, False)
            link = self.reserve(others[1])
        self.buyer(link, False)
        self.reserve(others[1], expect="too_many_reservations")
        self.later(2)
        self.reserve(others[1])

    def test_one_address_with_many_numbers(self):
        for n in range(10):
            self.reserve(phone=f"077000001{n:02}")
        self.reserve(phone="07700000150", expect="too_many_reservations")
        with mock.patch.object(rules.visits, "clock", lambda: 1e12):
            self.reserve(phone="07700000150")

    def test_what_cannot_be_reserved(self):
        self.reserve(phone=base.OWNER_PHONE, expect="own_laptop")
        self.reserve(phone="123", expect="bad_phone")
        self.reserve(price=499_999, expect="price_changed")
        self.reserve(2**31 - 1, expect="not_yours")
        self.post(self.owner, f"/account/laptops/{self.listing}/hide")
        self.reserve(expect="not_yours")
        answer = self.stranger.post("/api/v2/reservations", json={"listing_id": self.listing, "phone": BUYER, "price_iqd": 500_000}, headers={"Origin": "https://evil.example"})
        self.assertEqual(answer.json()["error"]["code"], "not_allowed")
        self.post(self.stranger, "/reservations", {"listing_id": self.listing, "phone": BUYER, "price_iqd": 500_000, "commission_iqd": 0}, "validation_error")

    def test_another_shop_cannot_touch_it(self):
        link = self.reserve()
        row = self.row(link)["reservation_id"]
        self.sold(link, self.other, expect="code_unknown")
        self.post(self.other, f"{MINE}/{row}/not-sold", expect="no_reservation")
        self.assertEqual((self.other.get(f"/api/v2{MINE}").json()["reservations"], self.look(link)["state"]), ([], "open"))
        for client, code in ((self.stranger, "signed_out"), (self.admin, "not_allowed")):
            self.assertEqual(client.get(f"/api/v2{MINE}").json()["error"]["code"], code)
            self.post(client, f"{MINE}/{row}/not-sold", expect=code)

    def test_only_the_admin_sees_and_changes_money(self):
        bodies = {"settle": {"sold": True}, "payments": {"amount_iqd": 1, "method": "cash", "received_on": "2026-01-01"}}
        paths = [(m, r.path.replace("{row}", "1")) for r in routes_reservations.router.routes if "/admin/" in r.path for m in r.methods]
        self.assertGreaterEqual(len(paths), 4)
        for method, path in paths:
            for client, code in ((self.stranger, "signed_out"), (self.owner, "not_allowed")):
                answer = client.request(method, path, **({"json": bodies.get(path.split("/")[-1], {})} if method == "POST" else {}))
                self.assertEqual(answer.json()["error"]["code"], code, path)

    def test_codes_cannot_be_guessed(self):
        for _ in range(20):
            self.post(self.owner, f"{MINE}/sold", {"code": "AAA-AAAA"}, "code_unknown")
        self.post(self.owner, f"{MINE}/sold", {"code": "AAA-AAAA"}, "too_many_tries")
        for _ in range(20):
            self.post(self.stranger, "/reservations/open", {"link": "x" * 43}, "no_reservation")
        self.post(self.stranger, "/reservations/open", {"link": "x" * 43}, "too_many_tries")

    def test_who_sees_what(self):
        link = self.reserve()
        code = self.look(link)["code"]
        self.assertNotIn(code, self.owner.get(f"/api/v2{MINE}").text, "the shop needs the buyer's code")
        self.assertNotRegex(str(self.look(link)), r"commission|9647700000020")
        everything = str(self.db.execute("SELECT * FROM shop.reservations").fetchall()) + str(self.db.execute("SELECT * FROM shop.audit_log").fetchall())
        self.assertNotIn(link, everything, "only the hash of the link is stored")
        self.assertTrue("/api/v2/reservations".startswith(security.PERSONAL))
        lower = f" {code[:3].lower()}-{code[3:].lower()} "
        self.post(self.owner, f"{MINE}/sold", {"code": lower})

    def test_phone_numbers_are_removed(self):
        done, waiting = self.reserve(), self.reserve(phone="07700000021")
        self.buyer(done, False)
        self.buyer(waiting, True)
        self.later(91)
        self.reserve(phone="07700000022")
        self.assertEqual([self.row(x)["buyer_phone"] for x in (done, waiting)], [None, "9647700000021"])


class Money(Sale):
    def setUp(self):
        super().setUp()
        for n, listing in enumerate((self.listing, self.add(price_iqd=700_000)["listing_id"])):
            link = self.reserve(listing, price=(500_000, 700_000)[n])
            self.sold(link)
            self.buyer(link, True)

    def pay(self, amount, expect=None, **changes):
        return self.post(self.admin, f"/admin/shops/{self.shop_id()}/payments", {"amount_iqd": amount, "method": "cash", "received_on": str(date.today()), **changes}, expect)

    def own(self):
        return [p for p in self.sales()["payments"] if p["payer"] == "Test Laptops"]

    def test_payments(self):
        self.assertEqual(self.balance(), (555, 0, 555))
        self.pay(556, "too_much")
        self.pay(1, "bad_date", received_on=str(date.today() + timedelta(days=1)))
        self.pay(0, "validation_error")
        before, after = self.sales()["totals"], self.pay(300, receipt_no="T-1")["totals"]
        self.assertEqual((after["paid_iqd"] - before["paid_iqd"], after["owed_iqd"] - before["owed_iqd"]), (300, -300))
        self.assertEqual(([p["amount_iqd"] for p in self.own()], self.balance()), ([78, 222], (555, 300, 255)), "the oldest sale is paid first")
        self.pay(255)
        self.assertEqual(self.balance(), (555, 555, 0))
        self.pay(1, "too_much")

    def test_a_wrong_payment_is_taken_back(self):
        self.pay(100)
        row = self.own()[0]["payment_id"]
        self.post(self.admin, f"/admin/payments/{row}/undo")
        self.assertEqual(self.balance(), (555, 0, 555))
        undo = self.own()[0]
        self.assertEqual((undo["is_undo"], undo["amount_iqd"], self.own()[1]["undone"]), (True, -100, True))
        for again in (row, undo["payment_id"], 2**31 - 1):
            self.post(self.admin, f"/admin/payments/{again}/undo", expect="nothing_changed")

    def test_money_rows_never_change(self):
        self.pay(100)
        for sql in ("UPDATE shop.payments SET amount_iqd = 1", "DELETE FROM shop.payments", "UPDATE shop.charges SET amount_iqd = 1", "DELETE FROM shop.charges"):
            with self.assertRaises(psycopg.DatabaseError), self.db.transaction():
                self.db.execute(sql)


class Words(unittest.TestCase):
    def test_every_state_has_words(self):
        text = (ROOT / "frontend_v2" / "src" / "market" / "text.ts").read_text(encoding="utf-8")
        states = re.findall(r'"(\w+)"', re.search(r"ReservationState = Literal\[(.*?)\]", (ROOT / "backend_new" / "presentation" / "schemas.py").read_text(encoding="utf-8")).group(1))
        self.assertEqual(len(states), 8)
        for state in states:
            self.assertIn(f'"rv.{state}": [', text)
            self.assertIn(f'"rv.b.{state}": [', text)


if __name__ == "__main__":
    unittest.main()

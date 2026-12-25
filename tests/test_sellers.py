"""Monthly fees, the buyer reward, private sellers and featured listings. Needs PostgreSQL and the FPS model.

Like test_accounts.py: one open transaction that is rolled back, and a temporary folder for the photos. Nothing stays.
Run: python -I tests/test_sellers.py
"""
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import test_accounts as base  # noqa: E402
import test_laptops as laptops  # noqa: E402
import test_reservations as sales  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend_new.business import fees, private_sellers  # noqa: E402
from backend_new.presentation import routes_sellers, security  # noqa: E402

LAPTOP, picture = laptops.LAPTOP, laptops.picture
SELLER_PHONE, TODAY = "07700000030", date.today()
FORM = {"name": "Test Seller", "city": "Test City", "phone": SELLER_PHONE, "password": "test seller password", "agreed": True}
PAID = {"method": "cash", "received_on": str(TODAY)}


class Fees(sales.Sale):
    """The other shop pays 1000 a month from today; the owner's shop pays a commission."""
    def setUp(self):
        super().setUp()
        self.fee_shop = self.shop_id("Other Shop")
        self.theirs = self.add(self.other)["listing_id"]

    def mine(self):
        return self.other.get("/api/v2/account/reservations").json()

    def older(self, start):
        """As if the shop was activated on that day. Charges cannot be changed, so the plan is a new one."""
        self.db.execute("UPDATE shop.shop_plans SET ends_on = starts_on WHERE shop_id = %s", (self.fee_shop,))
        self.db.execute("INSERT INTO shop.shop_plans (shop_id, plan, monthly_fee_iqd, starts_on) VALUES (%s, 'subscription', 1000, %s)", (self.fee_shop, start))
        fees._done_on = None

    def visible(self):
        return self.seen(f"/listings/{self.theirs}").status_code == 200

    def pay(self, amount, expect=None):
        return self.post(self.admin, f"/admin/shops/{self.fee_shop}/payments", {**PAID, "amount_iqd": amount}, expect)

    def test_the_first_month_is_due_on_activation(self):
        shown = self.mine()
        self.assertEqual([(f["due_on"], f["last_day"], f["owed_iqd"], f["state"]) for f in shown["fees"]], [(str(TODAY), str(TODAY + timedelta(days=7)), 1000, "due")])
        self.assertEqual((shown["owed_iqd"], self.owner.get("/api/v2/account/reservations").json()["fees"]), (1000, []), "a commission shop has no monthly fee")
        for _ in range(3):
            fees.write_down(again=True)
        self.assertEqual(self.count("charges", f"shop_id = {self.fee_shop}"), 1, "a month is written down once")

    def test_every_month_that_has_begun(self):
        self.older(TODAY - timedelta(days=70))
        self.assertIn(len(self.mine()["fees"]), (4, 3))              # today's from the first plan, and three (or two) begun months of 70 days
        start = date(2025, 1, 31)
        self.older(start)
        days = [str(r["period_start"]) for r in (self.mine(), self.db.execute("""SELECT period_start FROM shop.charges WHERE shop_id = %s AND period_start < '2025-05-01'
                                                                                 ORDER BY period_start""", (self.fee_shop,)).fetchall())[1]]
        self.assertEqual(days, ["2025-01-31", "2025-02-28", "2025-03-31", "2025-04-30"])

    def test_late_after_the_grace_days_then_paid(self):
        for days, state, visible in ((7, "due", True), (8, "late", False)):
            with self.subTest(days=days), self.db.transaction(force_rollback=True):
                self.older(TODAY - timedelta(days=days))
                self.assertEqual((self.visible(), self.mine()["fees"][0]["state"]), (visible, state))
        self.older(TODAY - timedelta(days=8))
        self.assertFalse(self.visible(), "a visitor's request alone writes the fee down")
        self.assertEqual(self.other.get("/api/v2/account/laptops").json()[0]["status"], "active", "hidden, not changed")
        self.reserve(self.theirs, expect="not_yours")
        self.pay(999)
        self.assertFalse(self.visible())
        self.pay(1)
        self.assertTrue(self.visible(), "back after the payment")
        self.pay(1001, "too_much")
        self.assertEqual({f["state"] for f in self.pay(1000)["fees"] if f["shop_name"] == "Other Shop"}, {"paid"})

    def test_a_fee_can_be_cancelled_and_come_back(self):
        fee = self.mine()["fees"][0]["charge_id"]
        self.pay(400)
        self.post(self.admin, f"/admin/fees/{fee}", {"counts": False})
        found = self.mine()["fees"][0]
        self.assertEqual((found["charged_iqd"], found["paid_iqd"], found["owed_iqd"], found["state"]), (400, 400, 0, "cancelled"), "what was paid stays")
        self.post(self.admin, f"/admin/fees/{fee}", {"counts": False}, "nothing_changed")
        self.post(self.admin, f"/admin/fees/{fee}", {"counts": True})
        self.assertEqual(self.mine()["owed_iqd"], 600)
        self.post(self.admin, f"/admin/fees/{2**31 - 1}", {"counts": False}, "nothing_changed")

    def test_no_fee_after_the_end_or_while_blocked(self):
        with self.db.transaction(force_rollback=True):
            self.older(TODAY - timedelta(days=45))
            self.db.execute("UPDATE shop.shop_plans SET ends_on = %s WHERE shop_id = %s AND ends_on IS NULL", (TODAY - timedelta(days=30), self.fee_shop))
            self.assertEqual(len(self.mine()["fees"]), 2)            # today's of the first plan and the month before the end
        self.db.execute("INSERT INTO shop.audit_log (action, table_name, row_id, happened_at) VALUES ('shop blocked', 'shops', %s, now() - interval '50 days')", (self.fee_shop,))
        self.older(TODAY - timedelta(days=45))
        self.assertEqual(len(self.mine()["fees"]), 1)

    def test_only_the_admin_changes_fees(self):
        fee = self.mine()["fees"][0]["charge_id"]
        self.post(self.stranger, f"/admin/fees/{fee}", {"counts": False}, "signed_out")
        self.post(self.other, f"/admin/fees/{fee}", {"counts": False}, "not_allowed")


class Rewards(sales.Sale):
    def reward(self, text, client=None, expect=None):
        return self.post(client or self.owner, "/account/reward", {"reward": text}, expect)

    def test_from_the_promise_to_the_gift(self):
        self.assertIsNone(self.seen("/shops/test-laptops").json()["buyer_reward"], "nothing is invented")
        self.reward("Test mouse")
        self.assertEqual(self.seen("/shops/test-laptops").json()["buyer_reward"], "Test mouse")
        link = self.reserve()
        self.reward("Another gift")
        self.assertEqual(self.look(link)["buyer_reward"], "Test mouse", "a later change does not touch the code")
        row = self.row(link)["reservation_id"]
        give = f"/account/reservations/{row}/reward"
        self.sold(link)
        self.post(self.owner, give, expect="nothing_changed")         # the buyer has not confirmed
        self.buyer(link, True)
        self.post(self.other, give, expect="no_reservation")
        self.assertFalse(self.look(link)["reward_given"])
        self.post(self.owner, give)
        self.assertEqual((self.look(link)["reward_given"], self.row(link)["reward_given"]), (True, True))
        self.post(self.owner, give, expect="nothing_changed")
        self.reward(None)
        self.assertIsNone(self.owner.get("/api/v2/account/me").json()["shop"]["buyer_reward"])

    def test_no_reward_without_a_promise(self):
        link = self.reserve()
        self.sold(link)
        self.buyer(link, True)
        self.post(self.owner, f"/account/reservations/{self.row(link)['reservation_id']}/reward", expect="nothing_changed")

    def test_who_may_set_it(self):
        self.reward("x", self.stranger, "signed_out")
        self.reward("x", self.admin, "not_allowed")
        self.reward(" ", expect="validation_error")
        self.reward("x" * 201, expect="validation_error")
        self.post(self.admin, f"/admin/shops/{self.shop_id()}/block")
        self.reward("x", expect="shop_closed")


class Private(sales.Sale):
    """A seller whose phone was checked, with helpers for the way of a laptop to the site."""
    def setUp(self):
        super().setUp()
        private_sellers.arrivals.wrong.clear()
        self.db.execute("UPDATE shop.rules SET featured_price_iqd = NULL, featured_days = NULL")
        self.seller = self.new_seller()

    def new_client(self):
        return TestClient(base.app, base_url=base.SITE, headers={"Origin": base.SITE})

    def new_seller(self, phone=SELLER_PHONE, checked=True, **changes):
        client = self.new_client()
        self.post(client, "/sellers", {**FORM, "phone": phone, **changes})
        if checked:
            self.post(self.admin, f"/admin/sellers/{self.seller_id(phone)}/checked")
        return client

    def page(self):
        return self.admin.get("/api/v2/admin/sellers").json()

    def seller_id(self, phone=SELLER_PHONE):
        return next(s["user_id"] for s in self.page()["sellers"] if s["phone"] == "964" + phone[1:])

    def draft(self, client=None, **changes):
        return self.post(client or self.seller, laptops.MINE, {**LAPTOP, **changes})["listing_id"]

    def step(self, listing, what, body=None, expect=None, client=None):
        return self.post(client or self.seller, f"/account/private/{listing}/{what}", body, expect)

    def approve(self, listing, expect=None):
        seen = next(w["changed_at"] for w in self.page()["waiting"] if w["listing_id"] == listing)
        return self.post(self.admin, f"/admin/listings/{listing}/approve", {"changed_at": seen}, expect)

    def online(self, client=None, **changes):
        listing = self.draft(client, **changes)
        self.step(listing, "send", client=client)
        self.approve(listing)
        return listing

    def status(self, listing):
        return next(row for row in self.seller.get("/api/v2/account/laptops").json() if row["listing_id"] == listing)

    def public(self, listing):
        return self.seen(f"/listings/{listing}").status_code == 200

    def listed(self):
        """Only the test's own, in the order of the page."""
        return [row["listing_id"] for row in self.seen("/listings").json() if row["seller"]["name"].startswith("Test")]


class Joining(Private):
    def test_register_check_and_sell(self):
        new = self.new_seller("07700000031", checked=False)
        who = new.get("/api/v2/account/me").json()
        code = who["seller"]["phone_code"]
        self.assertEqual((who["shop"], who["is_admin"], who["seller"]["status"], len(code)), (None, False, "waiting", 5))
        self.assertEqual(next(s for s in self.page()["sellers"] if s["phone"].endswith("31"))["phone_code"], code, "the admin compares it on WhatsApp")
        self.post(new, laptops.MINE, LAPTOP, "phone_unchecked")
        self.post(self.admin, f"/admin/sellers/{self.seller_id('07700000031')}/checked")
        self.assertEqual((new.get("/api/v2/account/me").json()["seller"]["status"], new.get("/api/v2/account/me").json()["seller"]["phone_code"]), ("active", None))
        self.post(new, laptops.MINE, LAPTOP)
        self.post(self.admin, f"/admin/sellers/{self.seller_id('07700000031')}/checked", expect="nothing_changed")

    def test_registration_is_guarded(self):
        new = self.new_client()
        self.post(new, "/sellers", {**FORM}, "phone_used")
        self.post(new, "/sellers", {**FORM, "phone": base.OWNER_PHONE}, "phone_used")
        self.post(new, "/sellers", {**FORM, "phone": "12"}, "bad_phone")
        self.post(new, "/sellers", {**FORM, "phone": "07700000033", "password": "short"}, "short_password")
        for bad in ({"agreed": False}, {"is_admin": True}, {"status": "active"}, {"city": " "}):
            self.post(new, "/sellers", {**FORM, "phone": "07700000033", **bad}, "validation_error")
        private_sellers.arrivals.wrong.clear()
        for n in range(5):
            self.new_seller(f"0770000005{n}", checked=False)
        self.post(new, "/sellers", {**FORM, "phone": "07700000056"}, "too_many_accounts")
        self.assertTrue("/api/v2/sellers".startswith(security.PERSONAL))

    def test_an_unchecked_account_can_be_removed_and_the_number_is_free(self):
        new = self.new_seller("07700000031", checked=False)
        self.post(new, "/account/password", {"current": FORM["password"], "new": "another test password"})
        row = self.seller_id("07700000031")
        self.post(self.admin, f"/admin/sellers/{row}/remove")
        self.assertEqual((new.get("/api/v2/account/me").status_code, self.count("users", f"user_id = {row}")), (401, 0))
        self.new_seller("07700000031", checked=False)
        self.post(self.admin, f"/admin/sellers/{self.seller_id()}/remove", expect="nothing_changed")          # a checked one stays

    def test_shops_and_the_admin_are_not_sellers(self):
        users = self.db.execute("SELECT u.user_id FROM shop.users u WHERE is_admin OR user_id IN (SELECT user_id FROM shop.shop_members)").fetchall()
        for row in users:
            for what in ("checked", "remove", "block", "unblock"):
                self.post(self.admin, f"/admin/sellers/{row['user_id']}/{what}", expect="nothing_changed")
        self.post(self.admin, laptops.MINE, LAPTOP, "not_allowed")
        self.assertIsNone(self.owner.get("/api/v2/account/me").json()["seller"])

    def test_only_the_admin_uses_the_admin_addresses(self):
        paths = [(m, r.path.replace("{row}", "1")) for r in routes_sellers.router.routes if "/admin/" in r.path for m in r.methods]
        self.assertGreaterEqual(len(paths), 9)
        bodies = {"approve": {"changed_at": "2026-01-01T00:00:00Z"}, "refuse": {"reason": "x"}, "paid": PAID, "featured": {"price_iqd": 1, "days": 1}}
        for method, path in paths:
            for client, code in ((self.new_client(), "signed_out"), (self.seller, "not_allowed"), (self.owner, "not_allowed")):
                answer = client.request(method, path, **({"json": bodies.get(path.split("/")[-1], {})} if method == "POST" else {}))
                self.assertEqual(answer.json()["error"]["code"], code, path)


class Listings(Private):
    def test_nothing_is_public_without_approval(self):
        listing = self.draft()
        self.assertEqual((self.status(listing)["status"], self.public(listing)), ("draft", False))
        self.post(self.seller, f"{laptops.MINE}/{listing}/show", expect="not_allowed")
        self.assertEqual(self.step(listing, "send")["status"], "waiting")
        self.assertFalse(self.public(listing))
        self.approve(listing)
        found = self.status(listing)
        self.assertEqual((found["status"], found["expires_on"]), ("active", str(TODAY + timedelta(days=30))))
        page = self.seen(f"/listings/{listing}").json()
        self.assertEqual((page["shop_slug"], page["seller"]), (None, {"name": "Test Seller", "city": "Test City", "whatsapp": "9647700000030"}))
        self.assertGreater(page["games_at_30"], 0)
        self.assertEqual((self.listed(), "9647700000030" in self.seen("/listings").text), ([listing], False), "no number in the list")
        self.reserve(listing, expect="not_yours")                    # reservation codes are only for shops

    def test_refused_with_a_reason_then_repaired(self):
        listing = self.draft()
        self.step(listing, "send")
        self.post(self.admin, f"/admin/listings/{listing}/refuse", {"reason": "Test reason"})
        self.assertEqual((self.status(listing)["status"], self.status(listing)["reject_reason"]), ("rejected", "Test reason"))
        self.assertIsNone(self.step(listing, "send")["reject_reason"])
        self.approve(listing)
        self.post(self.admin, f"/admin/listings/{listing}/refuse", {"reason": "x"}, "nothing_changed")

    def test_a_change_needs_a_new_approval_but_a_price_does_not(self):
        listing = self.online(screen_inches=15.6, storage_type="ssd")
        same = {**LAPTOP, "screen_inches": 15.6, "storage_type": "ssd"}
        self.post(self.seller, f"{laptops.MINE}/{listing}", {**same, "price_iqd": 450_000})
        self.assertTrue(self.public(listing))
        self.assertEqual(self.post(self.seller, f"{laptops.MINE}/{listing}", {**same, "title": "Something else"})["status"], "waiting")
        self.assertFalse(self.public(listing))
        self.approve(listing)
        self.send(listing, picture(), self.seller)
        self.assertEqual((self.status(listing)["status"], self.public(listing)), ("waiting", False), "a new photo too")

    def test_the_admin_approves_only_what_was_seen(self):
        listing = self.draft()
        self.step(listing, "send")
        seen = next(w["changed_at"] for w in self.page()["waiting"] if w["listing_id"] == listing)
        self.post(self.seller, f"{laptops.MINE}/{listing}", {**LAPTOP, "title": "Swapped"})
        self.post(self.admin, f"/admin/listings/{listing}/approve", {"changed_at": seen}, "nothing_changed")
        self.assertFalse(self.public(listing))

    def test_three_at_a_time_for_thirty_days(self):
        first, *_ = [self.online(title=f"Test {n}") for n in range(3)]
        fourth = self.draft()
        self.step(fourth, "send", expect="private_limit")
        self.db.execute("UPDATE shop.listings SET status = 'waiting' WHERE listing_id = %s", (fourth,))
        self.approve(fourth, "private_limit")
        self.db.execute("UPDATE shop.listings SET status = 'draft' WHERE listing_id = %s", (fourth,))
        self.db.execute("UPDATE shop.listings SET expires_on = current_date WHERE listing_id = %s", (first,))
        self.assertTrue(self.public(first), "the last day counts")
        self.db.execute("UPDATE shop.listings SET expires_on = current_date - 1 WHERE listing_id = %s", (first,))
        self.assertEqual((self.public(first), self.status(first)["status"]), (False, "expired"))
        self.assertEqual(self.post(self.seller, f"{laptops.MINE}/{first}", {**LAPTOP, "title": "New name"})["status"], "draft", "a change does not jump the queue")
        self.step(fourth, "send")
        self.approve(fourth)
        self.step(first, "send", expect="private_limit")
        self.step(fourth, "off", {"sold": True})
        self.step(first, "send")
        self.assertEqual((self.status(fourth)["status"], self.public(fourth)), ("sold", False))

    def test_somebody_elses_laptop_is_not_found(self):
        """Every address with a laptop in it, tried by another seller and by a shop."""
        listing = self.online()
        photo = self.send(listing, picture(), self.seller).json()["photos"][0]
        other = self.new_seller("07700000031")
        for what, body in (("send", None), ("off", {"sold": True}), ("featured", None), ("featured/cancel", None)):
            self.step(listing, what, body, "not_yours", other)
            self.step(listing, what, body, "not_allowed", self.owner)
            self.step(listing, what, body, "signed_out", self.new_client())
        for client in (other, self.owner):
            for path, body in ((f"{listing}", LAPTOP), (f"{listing}/photos/{photo['photo_id']}/remove", None), (f"{listing}/photos/{photo['photo_id']}/first", None)):
                self.post(client, f"{laptops.MINE}/{path}", body, "not_yours")
            self.assertEqual(self.send(listing, picture(), client).status_code, 404)
            self.assertNotIn(listing, [row["listing_id"] for row in client.get("/api/v2/account/laptops").json()])
        self.post(self.seller, f"{laptops.MINE}/{self.listing}", LAPTOP, "not_yours")                     # and a seller cannot touch a shop's
        file = f"/media/{photo['file_path']}"
        self.assertEqual([self.seen(file, c).status_code for c in (self.new_client(), other, self.owner, self.seller, self.admin)], [404, 404, 404, 200, 200],
                         "a photo that waits for approval is seen by its seller and the admin")

    def test_a_blocked_seller_disappears(self):
        listing, row = self.online(), self.seller_id()
        self.post(self.admin, f"/admin/sellers/{row}/block")
        self.assertEqual((self.public(listing), self.seller.get("/api/v2/account/me").status_code), (False, 401))
        self.post(self.new_client(), "/account/sign-in", {"phone": SELLER_PHONE, "password": FORM["password"]}, "blocked")
        self.post(self.admin, f"/admin/sellers/{row}/unblock")
        self.assertTrue(self.public(listing))

    def test_not_more_than_ten_new_ones_a_day(self):
        for _ in range(10):
            self.draft()
        self.post(self.seller, laptops.MINE, LAPTOP, "too_many_laptops")


class FeaturedListings(Private):
    def prices(self, price=700, days=10):
        return self.post(self.admin, "/admin/settings/featured", {"price_iqd": price, "days": days})

    def ask(self, listing):
        self.step(listing, "featured")
        return next(f["featured_id"] for f in self.page()["featured"] if f["listing_id"] == listing)

    def paid(self, row, expect=None, **changes):
        return self.post(self.admin, f"/admin/featured/{row}/paid", {**PAID, **changes}, expect)

    def money(self):
        return self.sales()["totals"]

    def test_closed_until_a_price_is_set(self):
        self.assertIsNone(self.page()["featured_price_iqd"], "no price is invented")
        listing = self.online()
        self.step(listing, "featured", expect="nothing_changed")
        for bad in ({"price_iqd": 0, "days": 5}, {"price_iqd": 5, "days": 0}, {"price_iqd": 5}):
            self.post(self.admin, "/admin/settings/featured", bad, "validation_error")
        self.prices()
        self.assertEqual(self.step(listing, "featured")["featured"], {"price_iqd": 700, "days": 10, "ends_on": None})

    def test_featured_from_the_payment_on(self):
        self.prices()
        old = self.online()
        self.db.execute("UPDATE shop.listings SET approved_at = approved_at - interval '1 hour', expires_on = current_date + 3 WHERE listing_id = %s", (old,))
        new = self.online(title="Newer")
        self.assertEqual(self.listed(), [new, old])
        row, before = self.ask(old), self.money()
        self.step(old, "featured", expect="nothing_changed")
        self.assertEqual((self.listed(), self.money()), ([new, old], before), "asking costs nothing and changes nothing")
        self.prices(9999, 1)
        self.paid(row, "bad_date", received_on=str(TODAY + timedelta(days=1)))
        self.paid(row)
        self.assertEqual((self.listed(), self.seen(f"/listings/{old}").json()["featured"]), ([old, new], True))
        end = str(TODAY + timedelta(days=9))
        self.assertEqual((self.status(old)["featured"], self.status(old)["expires_on"]), ({"price_iqd": 700, "days": 10, "ends_on": end}, end), "the old price; the paid days are kept in full")
        self.assertEqual((self.money()["paid_iqd"] - before["paid_iqd"], self.money()["owed_iqd"] - before["owed_iqd"]), (700, 0))
        self.paid(row, "nothing_changed")
        self.step(old, "featured", expect="nothing_changed")
        self.db.execute("UPDATE shop.featured_periods SET starts_on = starts_on - 10, ends_on = ends_on - 10 WHERE featured_id = %s", (row,))
        self.assertEqual((self.listed(), self.status(old)["featured"]), ([new, old], None), "over")

    def test_a_payment_taken_back_ends_it(self):
        self.prices()
        listing, before = self.online(), self.money()
        self.paid(self.ask(listing))
        payment = next(p for p in self.sales()["payments"] if p["kind"] == "featured")
        self.assertEqual((payment["payer"], payment["amount_iqd"]), ("Test Seller", 700))
        self.post(self.admin, f"/admin/payments/{payment['payment_id']}/undo")
        self.assertEqual((self.seen(f"/listings/{listing}").json()["featured"], self.money()), (False, before))
        self.paid(self.ask(listing))                                 # asked and paid again
        self.assertEqual(self.money()["paid_iqd"] - before["paid_iqd"], 700)

    def test_a_request_can_be_cancelled(self):
        self.prices()
        listing = self.online()
        row = self.ask(listing)
        self.step(listing, "featured/cancel")
        self.paid(row, "nothing_changed")
        row = self.ask(listing)
        self.step(listing, "off", {"sold": True})
        self.paid(row, "nothing_changed")
        self.step(self.draft(), "featured", expect="nothing_changed")


if __name__ == "__main__":
    unittest.main()

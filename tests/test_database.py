"""Tests of the PostgreSQL database. It must exist and be loaded (docs/DATABASE.md). Nothing is saved: every test is rolled back.

Run: python -I tests/test_database.py
"""
import re
import sys
import unittest
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "database"))
from connection import connect  # noqa: E402
from load_data import add_extra_names, manifest, run_checks  # noqa: E402

SHOP_TABLES = {"rules", "users", "shops", "shop_members", "shop_plans", "commission_bands", "listings", "listing_photos", "featured_periods",
               "reservations", "consignments", "charges", "payments", "reports", "audit_log", "sessions", "invites", "terms", "agreements", "endings"}


class DatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = connect()

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()

    def setUp(self):
        self.db = self.connection.cursor()

    def tearDown(self):
        self.connection.rollback()

    def one(self, sql, *values):
        return self.db.execute(sql, values).fetchone()[0]

    def refused(self, sql, *values):
        """The database refuses this statement; the test goes on afterwards."""
        with self.assertRaises(psycopg.DatabaseError):
            with self.connection.transaction():
                self.db.execute(sql, values)


class Catalog(DatabaseTest):
    def test_every_row_arrived(self):
        added = {"sources": 1, "gpu_aliases": 4}                 # by extra_names.sql
        for table, rows in manifest().items():
            self.assertEqual(self.one(f"SELECT count(*) FROM {table}"), rows + added.get(table, 0), table)
        self.assertEqual(self.one("SELECT count(*) FROM fps_results"), 83325)

    def test_rules_hold(self):
        for name, broken in run_checks(self.db):
            self.assertEqual(broken, 0, name)

    def test_extra_names_can_be_added_again(self):
        names = "SELECT string_agg(alias || ' = ' || name, '; ' ORDER BY alias) FROM gpu_aliases a JOIN gpus USING (gpu_id) WHERE a.source_id = 10"
        before = self.one(names)
        add_extra_names(self.db)
        self.assertEqual(self.one(names), before)
        self.assertEqual(before.count(" = "), 4)

    def test_no_sql_server(self):
        for path in (ROOT / "database").glob("*.*"):
            self.assertIsNone(re.search(r"pyodbc|sql ?server|\bdbo\.|EPICRIG_DB\b", path.read_text(encoding="utf-8"), re.I), path.name)

    def test_search_ignores_capitals(self):
        found = self.one("SELECT name FROM gpus JOIN gpu_aliases USING (gpu_id) WHERE lower(alias) = lower('nvidia geforce gtx 1650 MOBILE')")
        self.assertIn("1650", found)


class Shops(DatabaseTest):
    def setUp(self):
        super().setUp()
        self.admin = self.user("1", admin=True)
        self.owner, self.seller = self.user("2"), self.user("3")
        self.shop = self.one("INSERT INTO shop.shops (slug, name, owner_name, city, whatsapp, is_partner, status) "
                             "VALUES ('test-shop', 'Test', 'Test', 'Test', '9640000000000', true, 'active') RETURNING shop_id")

    def user(self, digit, admin=False):
        return self.one("INSERT INTO shop.users (name, phone, password_hash, is_admin, status, phone_verified_at) "
                        "VALUES ('Test', %s, 'x', %s, 'active', now()) RETURNING user_id", digit * 12, admin)

    def listing(self, shop, user, status="active", price=500000):
        private = shop is None and status == "active"
        return self.one("INSERT INTO shop.listings (shop_id, user_id, device_type, condition, title, gpu_name, cpu_name, ram_gb, price_iqd, "
                        "status, approved_by, approved_at, expires_on) VALUES (%s, %s, 'laptop', 'used', 'Test', 'x', 'x', 8, %s, %s, %s, "
                        "CASE WHEN %s THEN now() END, CASE WHEN %s THEN current_date + 30 END) RETURNING listing_id",
                        shop, user, price, status, self.admin if private else None, private, private)

    def reserve(self, listing, code="K7M4QXP", phone="4" * 12):
        return self.one("INSERT INTO shop.reservations (code, buyer_link_hash, listing_id, shop_id, buyer_phone, price_iqd, commission_iqd, "
                        "expires_at) VALUES (%s, %s, %s, %s, %s, 500000, 1000, now() + interval '7 days') RETURNING reservation_id",
                        code, code, listing, self.shop, phone)

    def visible(self, listing):
        return self.one("SELECT count(*) FROM shop.visible_listings WHERE listing_id = %s", listing) == 1

    def test_tables_exist(self):
        names = {r[0] for r in self.db.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'shop'")}
        self.assertEqual(names, SHOP_TABLES)
        self.assertEqual(self.db.execute("SELECT late_grace_days, private_listing_limit, private_listing_days FROM shop.rules").fetchall(), [(7, 3, 30)])

    def test_accounts_need_a_checked_phone(self):
        self.refused("INSERT INTO shop.users (name, phone, password_hash, status) VALUES ('Test', '999999999999', 'x', 'active')")

    def test_private_listing_needs_approval_and_stops_at_three(self):
        waiting = self.listing(None, self.seller, "waiting")
        self.refused("UPDATE shop.listings SET status = 'active' WHERE listing_id = %s", waiting)
        first = [self.listing(None, self.seller) for _ in range(3)][0]
        with self.assertRaises(psycopg.DatabaseError), self.connection.transaction():
            self.listing(None, self.seller)
        self.db.execute("UPDATE shop.listings SET status = 'sold' WHERE listing_id = %s", (first,))
        self.assertTrue(self.visible(self.listing(None, self.seller)))
        for _ in range(5):                                      # the limit is not for shops
            self.listing(self.shop, self.owner)

    def test_commission_bands_do_not_overlap(self):
        add = "INSERT INTO shop.commission_bands (min_price_iqd, max_price_iqd, commission_iqd) VALUES (%s, %s, 1)"
        self.db.execute("UPDATE shop.commission_bands SET is_active = false")        # the owner's own amounts, only inside this test
        self.db.execute(add, (0, 100))
        self.db.execute(add, (100, None))
        self.refused(add, 50, 150)

    def test_late_subscription_hides_after_the_grace_days(self):
        listing = self.listing(self.shop, self.owner)
        plan = self.one("INSERT INTO shop.shop_plans (shop_id, plan, monthly_fee_iqd, starts_on) VALUES (%s, 'subscription', 1000, "
                        "current_date - 60) RETURNING plan_id", self.shop)
        charge = "INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on, plan_id, period_start) VALUES (%s, 'subscription', 1000, " \
                 "current_date - %s::int, %s, current_date - %s::int) RETURNING charge_id"
        self.one(charge, self.shop, 7, plan, 7)
        self.assertTrue(self.visible(listing), "still inside the 7 days")
        late = self.one(charge, self.shop, 8, plan, 8)
        self.assertFalse(self.visible(listing), "8 days late")
        self.assertEqual(self.one("SELECT status FROM shop.listings WHERE listing_id = %s", listing), "active", "hidden, not changed")
        self.db.execute("INSERT INTO shop.payments (charge_id, amount_iqd, method, received_on, recorded_by) VALUES (%s, 1000, 'cash', "
                        "current_date, %s)", (late, self.admin))
        self.assertTrue(self.visible(listing), "back after payment")

    def test_sale_needs_both_answers_or_the_admin(self):
        listing = self.listing(self.shop, self.owner)
        deal = self.reserve(listing)
        self.refused("INSERT INTO shop.reservations SELECT * FROM shop.reservations")
        with self.assertRaises(psycopg.DatabaseError), self.connection.transaction():
            self.reserve(listing, "AAAAAAA")                    # one open code per buyer and device
        self.db.execute("UPDATE shop.reservations SET shop_answer = 'sold', shop_answered_at = now() WHERE reservation_id = %s", (deal,))
        self.refused("UPDATE shop.reservations SET outcome = 'sold' WHERE reservation_id = %s", deal)
        self.refused("UPDATE shop.reservations SET reward_given_at = now() WHERE reservation_id = %s", deal)
        self.db.execute("UPDATE shop.reservations SET buyer_answer = 'bought', buyer_answered_at = now(), outcome = 'sold', "
                        "reward_given_at = now() WHERE reservation_id = %s", (deal,))

    def test_nobody_is_charged_twice_and_money_rows_never_change(self):
        deal = self.reserve(self.listing(self.shop, self.owner))
        add = "INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on, reservation_id) VALUES (%s, 'commission', 1000, current_date, %s) RETURNING charge_id"
        charge = self.one(add, self.shop, deal)
        self.refused(add, self.shop, deal)
        self.refused("INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on) VALUES (%s, 'commission', 5, current_date)", self.shop)
        for table in ("charges", "payments", "audit_log"):
            self.refused(f"DELETE FROM shop.{table}")
        self.refused("UPDATE shop.charges SET amount_iqd = 1")
        self.db.execute("INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on, corrects_charge_id, note) VALUES (%s, 'commission', -400, "
                        "current_date, %s, 'wrong band')", (self.shop, charge))
        self.db.execute("INSERT INTO shop.payments (charge_id, amount_iqd, method, received_on, recorded_by) VALUES (%s, 500, 'cash', "
                        "current_date, %s)", (charge, self.admin))
        self.assertEqual(self.db.execute("SELECT charged_iqd, received_iqd, owed_iqd FROM shop.charge_balances").fetchall(), [(600, 500, 100)])

    def test_consignment_respects_the_sellers_price(self):
        add = "INSERT INTO shop.consignments (listing_id, partner_shop_id, minimum_price_iqd, my_share_iqd, shop_share_iqd) VALUES (%s, %s, 1000, %s, 50) RETURNING consignment_id"
        listing = self.listing(None, self.seller)
        self.refused(add, listing, self.shop, 950)
        left = self.one(add, listing, self.shop, 50)
        sell = "UPDATE shop.consignments SET status = 'sold', check_result = 'ok', sold_at = now(), sold_price_iqd = %s WHERE consignment_id = %s"
        self.refused(sell, 999, left)
        self.db.execute(sell, (1000, left))


del DatabaseTest                                                # only a base: it has no tests of its own
if __name__ == "__main__":
    unittest.main()

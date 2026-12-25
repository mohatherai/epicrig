"""Sign-in, shop invites, the agreement and activation. Needs PostgreSQL and the built pages, not the model.

Everything happens in one open transaction that the test and the server share, and it is rolled back: nothing stays in the database.
Run: python -I tests/test_accounts.py
"""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "database")]
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend_new.business import accounts, passwords, problems, shop_joining, terms_draft  # noqa: E402
from backend_new.config import database_settings  # noqa: E402
from backend_new.data import database, invite_queries  # noqa: E402
from backend_new.presentation import errors, routes_accounts, routes_laptops, routes_sellers, routes_shops  # noqa: E402

SITE = "http://127.0.0.1"
PASSWORD, OWNER_PASSWORD = "test admin password", "test owner password"
ADMIN_PHONE, OWNER_PHONE = "07700000001", "07700000002"
FORM = {"shop_name": "Test Laptops", "owner_name": "Test Owner", "city": "Test City", "password": OWNER_PASSWORD, "language": "ar", "accepted": True}

app = FastAPI()                                      # only these addresses: the FPS model is not needed
errors.install(app)
for router in (routes_accounts.router, routes_laptops.router, routes_laptops.pictures, routes_shops.router, routes_sellers.router):
    app.include_router(router)


class Kept:
    """The shared connection, for code that closes its connection when it is done."""
    def __init__(self, connection):
        self.execute, self.connection = connection.execute, connection

    def transaction(self):
        # Without an open transaction this one would really be saved. Inside the test's own it is only a step that is rolled back with it.
        assert self.connection.info.transaction_status == psycopg.pq.TransactionStatus.INTRANS
        return self.connection.transaction()

    def close(self):
        pass


class Shared(unittest.TestCase):
    """One admin, signed in; an owner and a stranger. Also used by test_laptops.py."""
    def setUp(self):
        self.db = psycopg.connect(**database_settings(), row_factory=dict_row)
        self.addCleanup(self.db.close)
        self.addCleanup(self.db.rollback)
        for name, stand_in in (("_connection", lambda fresh=False: self.db), ("_write_connection", lambda: Kept(self.db))):
            patch = mock.patch.object(database, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)
        accounts.tries.wrong.clear()
        self.db.execute("SELECT pg_advisory_xact_lock(20261225)")      # test files run side by side take turns
        self.db.execute("UPDATE shop.commission_bands SET is_active = false")
        accounts.create_admin("Test Admin", ADMIN_PHONE, PASSWORD)
        self.admin, self.owner, self.stranger = (TestClient(app, base_url=SITE, headers={"Origin": SITE}) for _ in range(3))
        self.post(self.admin, "/account/sign-in", {"phone": ADMIN_PHONE, "password": PASSWORD})

    def post(self, client, path, body=None, expect=None):
        """expect: the code of a problem; without it the answer must be good."""
        answer = client.post(f"/api/v2{path}", json=body or {})
        if expect:
            self.assertEqual(answer.json()["error"]["code"], expect, answer.text)
            self.assertGreaterEqual(answer.status_code, 400)
        else:
            self.assertLess(answer.status_code, 300, answer.text)
        return answer.json() if answer.content else None

    def count(self, table, where="true"):
        return self.db.execute(f"SELECT count(*) AS n FROM shop.{table} WHERE {where}").fetchone()["n"]

    def publish(self):
        return self.post(self.admin, "/admin/settings/terms", {"text_en": "Test terms", "text_ar": "نص للاختبار"})["terms"]

    def invite(self, **changes):
        return self.post(self.admin, "/admin/invites", {"shop_name": "Test Shop", "whatsapp": OWNER_PHONE, "plan": "subscription",
                                                        "monthly_fee_iqd": 1000, **changes})

    def join(self, **changes):
        terms, made = self.publish(), self.invite()
        return self.post(self.owner, "/invites/accept", {**FORM, "code": made["code"], "terms_version": terms["version"], **changes})

    def shop_row(self):
        return next(s for s in self.admin.get("/api/v2/admin/overview").json()["shops"] if s["whatsapp"] == "9647700000002")


class Accounts(Shared):
    # ---- passwords and sign-in
    def test_password_and_codes_are_stored_only_as_hashes(self):
        self.join()
        rows = self.db.execute("SELECT password_hash FROM shop.users").fetchall()
        self.assertTrue(all(r["password_hash"].startswith("$argon2id$") for r in rows))
        made = self.invite(whatsapp="07700000003")
        cookies = [c.cookies[routes_accounts.COOKIE] for c in (self.admin, self.owner)]
        everything = json.dumps([self.db.execute(f"SELECT * FROM shop.{t}").fetchall()
                                 for t in ("users", "sessions", "invites", "agreements", "audit_log")], default=str)
        for secret in (PASSWORD, OWNER_PASSWORD, made["code"], *cookies):
            self.assertNotIn(secret, everything)

    def test_sign_in_and_out(self):
        for phone in ("+964 770 000 0001", "009647700000001", "0770-000-0001", "٠٧٧٠٠٠٠٠٠٠١"):
            who = self.post(self.stranger, "/account/sign-in", {"phone": phone, "password": PASSWORD})
        self.assertEqual((who["name"], who["is_admin"], who["shop"]), ("Test Admin", True, None))
        self.assertEqual(self.count("sessions", "user_id = (SELECT user_id FROM shop.users WHERE phone = '9647700000001')"), 2, "a new sign-in ends the browser's old one")
        old = self.stranger.cookies[routes_accounts.COOKIE]
        self.post(self.stranger, "/account/sign-out")
        self.assertEqual(self.stranger.get("/api/v2/account/me").status_code, 401)
        self.stranger.cookies.set(routes_accounts.COOKIE, old)
        self.assertEqual(self.stranger.get("/api/v2/account/me").status_code, 401, "a copied cookie is useless after signing out")

    def test_cookie_is_protected(self):
        answer = self.stranger.post("/api/v2/account/sign-in", json={"phone": ADMIN_PHONE, "password": PASSWORD})
        self.assertIn("HttpOnly", answer.headers["set-cookie"])
        self.assertIn("SameSite=lax", answer.headers["set-cookie"])
        with mock.patch.object(routes_accounts, "PRODUCTION", True):
            answer = self.stranger.post("/api/v2/account/sign-in", json={"phone": ADMIN_PHONE, "password": PASSWORD})
        self.assertIn("Secure", answer.headers["set-cookie"])

    def test_session_ends_after_its_hours(self):
        self.db.execute("UPDATE shop.sessions SET created_at = now() - interval '13 hours', expires_at = now() - interval '1 hour'")
        self.assertEqual(self.admin.get("/api/v2/admin/overview").json()["error"]["code"], "signed_out")

    def test_wrong_sign_in(self):
        wrong = [self.post(self.stranger, "/account/sign-in", {"phone": phone, "password": "wrong password"}, "wrong_login")
                 for phone in (ADMIN_PHONE, "07700000009")]
        self.assertEqual(wrong[0], wrong[1], "nobody learns which numbers have an account")
        for _ in range(4):
            self.post(self.stranger, "/account/sign-in", {"phone": ADMIN_PHONE, "password": "wrong password"}, "wrong_login")
        self.post(self.stranger, "/account/sign-in", {"phone": ADMIN_PHONE, "password": PASSWORD}, "too_many_tries")
        with mock.patch.object(accounts.tries, "clock", lambda: 1e12):
            self.post(self.stranger, "/account/sign-in", {"phone": ADMIN_PHONE, "password": PASSWORD})

    def test_unclear_phone_numbers_are_refused(self):
        for phone in ("7700000001", "0770000", "abc", "96477000", "0662123456", "+"):
            with self.assertRaises(problems.Problem, msg=phone):
                accounts.phone_number(phone)

    def test_change_password_signs_other_devices_out(self):
        self.post(self.stranger, "/account/sign-in", {"phone": ADMIN_PHONE, "password": PASSWORD})
        self.post(self.admin, "/account/password", {"current": "wrong password", "new": "a new test password"}, "wrong_login")
        self.post(self.admin, "/account/password", {"current": PASSWORD, "new": "short"}, "short_password")
        self.post(self.admin, "/account/password", {"current": PASSWORD, "new": "a new test password"})
        self.assertEqual(self.admin.get("/api/v2/account/me").status_code, 200)
        self.assertEqual(self.stranger.get("/api/v2/account/me").status_code, 401)

    # ---- who may do what
    def test_every_admin_address_refuses_others(self):
        self.join()
        paths = [(m, r.path.replace("{row}", "1")) for r in routes_accounts.router.routes if "/admin/" in r.path for m in r.methods]
        self.assertGreaterEqual(len(paths), 8)
        bodies = {"invites": {"shop_name": "x", "whatsapp": "07700000004", "plan": "subscription", "monthly_fee_iqd": 1},
                  "commission": {"bands": [{"max_price_iqd": None, "commission_iqd": 1}]}, "terms": {"text_en": "x", "text_ar": "x"}, "end-agreement": {"sure": True}}
        for method, path in paths:
            for client, code in ((self.stranger, "signed_out"), (self.owner, "not_allowed")):
                answer = client.request(method, path, **({"json": bodies.get(path.split("/")[-1], {})} if method == "POST" else {}))
                self.assertEqual(answer.json()["error"]["code"], code, path)

    def test_another_site_cannot_press_buttons(self):
        for origin in ("https://evil.example", "http://127.0.0.1:9999", "null", ""):
            answer = self.admin.post("/api/v2/admin/settings/terms", json={"text_en": "x", "text_ar": "x"}, headers={"Origin": origin})
            self.assertEqual((answer.status_code, answer.json()["error"]["code"]), (403, "not_allowed"), origin)

    # ---- settings
    def test_nothing_is_decided_for_the_owner(self):
        with mock.patch.object(invite_queries, "current_terms", lambda: None):
            found = self.admin.get("/api/v2/admin/settings").json()
            self.assertEqual((found["commission_bands"], found["terms"]), ([], None))
            self.post(self.admin, "/admin/invites", {"shop_name": "x", "whatsapp": OWNER_PHONE, "plan": "commission"}, "no_terms")
        self.publish()
        self.post(self.admin, "/admin/invites", {"shop_name": "x", "whatsapp": OWNER_PHONE, "plan": "commission"}, "no_commission")
        self.post(self.admin, "/admin/invites", {"shop_name": "x", "whatsapp": OWNER_PHONE, "plan": "subscription"}, "fee_needed")
        for english, arabic in (("[[ open ]]", terms_draft.ARABIC), (terms_draft.ENGLISH, "[[ open ]]")):
            self.post(self.admin, "/admin/settings/terms", {"text_en": english, "text_ar": arabic}, "open_points")

    def test_commission_amounts_cover_every_price_once(self):
        def save(*bands, expect=None):
            return self.post(self.admin, "/admin/settings/commission", {"bands": [{"max_price_iqd": p, "commission_iqd": c} for p, c in bands]}, expect)
        saved = save((100, 1), (200, 2), (None, 3))["commission_bands"]
        self.assertEqual([(b["min_price_iqd"], b["max_price_iqd"], b["commission_iqd"]) for b in saved], [(0, 100, 1), (100, 200, 2), (200, None, 3)])
        for bad in (((200, 1), (100, 2), (None, 3)), ((100, 1),), ((None, 1), (None, 2)), ((100, 1), (100, 2), (None, 3))):
            save(*bad, expect="bad_bands")
        self.assertEqual(self.admin.get("/api/v2/admin/settings").json()["commission_bands"], saved)
        self.publish()
        made = self.invite(plan="commission", monthly_fee_iqd=None)
        save((None, 9))
        shown = self.post(self.owner, "/invites/open", {"code": made["code"]})
        self.assertEqual(shown["commission_bands"], saved, "an invite keeps the amounts it was made with")

    # ---- the link
    def test_link_works_once(self):
        terms, made = self.publish(), self.invite()
        for _ in range(3):                                       # opening it, as WhatsApp does for a preview, does not use it up
            shown = self.post(self.stranger, "/invites/open", {"code": made["code"]})
        self.assertEqual((shown["shop_name"], shown["monthly_fee_iqd"], shown["terms"]["version"]), ("Test Shop", 1000, terms["version"]))
        form = {**FORM, "code": made["code"], "terms_version": terms["version"]}
        self.post(self.owner, "/invites/accept", form)
        self.post(self.stranger, "/invites/accept", form, "link_invalid")
        self.post(self.stranger, "/invites/open", {"code": made["code"]}, "link_invalid")
        self.assertEqual(self.count("shops", "name = 'Test Laptops'"), 1)

    def test_every_bad_link_gets_the_same_answer(self):
        self.publish()
        cancelled = self.invite()
        replaced = self.invite()
        self.post(self.admin, f"/admin/invites/{cancelled['invite_id']}/cancel", expect="nothing_changed")   # the second one did that already
        expired = self.invite()
        self.db.execute("UPDATE shop.invites SET created_at = now() - interval '9 days', expires_at = now() - interval '2 days' WHERE invite_id = %s",
                        (expired["invite_id"],))
        answers = [self.post(self.stranger, "/invites/open", {"code": code}, "link_invalid")
                   for code in (cancelled["code"], replaced["code"], expired["code"], "x" * 43)]
        self.assertTrue(all(a == answers[0] for a in answers))
        for _ in range(16):
            self.post(self.stranger, "/invites/open", {"code": "y" * 43}, "link_invalid")
        self.post(self.stranger, "/invites/open", {"code": "y" * 43}, "too_many_tries")

    def test_link_expires_after_the_days_in_the_rules(self):
        self.publish()
        made = self.invite()
        days = self.db.execute("SELECT (expires_at - created_at) = make_interval(days => invite_days) AS same FROM shop.invites, shop.rules "
                               "WHERE invite_id = %s", (made["invite_id"],)).fetchone()["same"]
        self.assertTrue(days)

    def test_form_cannot_change_the_plan_or_skip_the_box(self):
        terms, made = self.publish(), self.invite()
        good = {**FORM, "code": made["code"], "terms_version": terms["version"]}
        for bad in ({"accepted": False}, {"monthly_fee_iqd": 1}, {"plan": "commission"}, {"whatsapp": "07700000005"}, {"city": " "}):
            self.post(self.owner, "/invites/accept", {**good, **bad}, "validation_error")
        self.post(self.owner, "/invites/accept", {**good, "password": "short"}, "short_password")
        self.publish()
        self.post(self.owner, "/invites/accept", good, "terms_changed")
        self.assertEqual((self.count("shops", "name = 'Test Laptops'"), self.count("invites", f"used_at IS NULL AND invite_id = {made['invite_id']}")), (0, 1))

    def test_a_used_number_cannot_join_twice(self):
        self.join()
        self.post(self.admin, "/admin/invites", {"shop_name": "x", "whatsapp": OWNER_PHONE, "plan": "subscription", "monthly_fee_iqd": 1}, "phone_used")

    def test_shop_addresses(self):
        first = lambda name: next(shop_joining._slugs(name))  # noqa: E731
        self.assertEqual([first("Test  Laptops!"), first("متجر"), first("a--b c")], ["test-laptops", "shop-1", "a-b-c"])
        self.db.execute("INSERT INTO shop.shops (slug, name, owner_name, city, whatsapp) VALUES ('test-laptops', 'x', 'x', 'x', '9647700000009')")
        self.assertEqual(self.join()["shop"]["slug"], "test-laptops-1")

    # ---- the agreement and activation
    def test_agreement_is_saved_and_never_changes(self):
        shop = self.join()["shop"]
        self.assertEqual((shop["status"], shop["plan"], shop["monthly_fee_iqd"], shop["text_en"]), ("waiting", "subscription", 1000, "Test terms"))
        self.assertTrue(shop["accepted_at"])
        saved = self.db.execute("SELECT language, user_id FROM shop.agreements ORDER BY agreement_id DESC LIMIT 1").fetchone()
        self.assertEqual(saved["language"], "ar")
        for sql in ("UPDATE shop.agreements SET monthly_fee_iqd = 1", "DELETE FROM shop.agreements", "UPDATE shop.terms SET text_en = 'x'", "DELETE FROM shop.terms"):
            with self.assertRaises(psycopg.DatabaseError), self.db.transaction():
                self.db.execute(sql)
        self.publish()
        self.assertEqual(self.owner.get("/api/v2/account/me").json()["shop"]["terms_version"], shop["terms_version"], "a new text does not touch it")

    def test_only_the_admin_makes_a_shop_visible(self):
        self.join()
        row = self.shop_row()
        visible = f"shop_id = {row['shop_id']} AND status = 'active'"
        self.assertEqual((row["status"], row["invited_name"], self.count("shops", visible), self.count("shop_plans")), ("waiting", "Test Shop", 0, self.count("shop_plans")))
        self.post(self.admin, f"/admin/shops/{row['shop_id']}/activate")
        self.assertEqual((self.count("shops", visible), self.count("shop_plans", f"shop_id = {row['shop_id']} AND monthly_fee_iqd = 1000")), (1, 1))
        self.assertEqual(self.count("users", "phone = '9647700000002' AND status = 'active' AND phone_verified_by IS NOT NULL"), 1)
        self.post(self.admin, f"/admin/shops/{row['shop_id']}/activate", expect="nothing_changed")
        self.post(self.admin, f"/admin/shops/{row['shop_id']}/block")
        self.assertEqual(self.count("shops", visible), 0)
        self.assertEqual(self.owner.get("/api/v2/account/me").json()["shop"]["status"], "blocked")
        self.post(self.admin, f"/admin/shops/{row['shop_id']}/activate")
        self.assertEqual(self.count("shop_plans", f"shop_id = {row['shop_id']}"), 1, "no second plan")
        actions = [r["action"] for r in self.db.execute("SELECT action FROM shop.audit_log ORDER BY entry_id").fetchall()]
        for action in ("agreement published", "invite made", "shop registered", "shop activated", "shop blocked"):
            self.assertIn(action, actions)

    def test_no_answer_holds_a_hash(self):
        self.join()
        for client, path in ((self.owner, "/account/me"), (self.admin, "/admin/overview"), (self.admin, "/admin/settings")):
            self.assertNotRegex(client.get(f"/api/v2{path}").text, r"hash|argon2")


class Words(unittest.TestCase):
    def test_every_problem_has_arabic_words(self):
        words = (ROOT / "frontend_v2" / "src" / "account" / "text.ts").read_text(encoding="utf-8")
        for sentence in problems.SENTENCES.values():
            self.assertRegex(words, re.escape(f'["{sentence}", "') + r"[^\"]*[\u0600-\u06ff]")

    def test_first_admin_script_shows_no_password(self):
        text = (ROOT / "scripts" / "account.py").read_text(encoding="utf-8")
        self.assertEqual(text.count("getpass.getpass("), 2)
        self.assertGreaterEqual(passwords.MIN_LENGTH, 12)


if __name__ == "__main__":
    unittest.main()

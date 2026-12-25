"""A shop's own laptops, their photos, the public pages and the end of an agreement. Needs PostgreSQL and the FPS model.

Like test_accounts.py: one open transaction that is rolled back, and a temporary folder for the photos. Nothing stays.
Run: python -I tests/test_laptops.py
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import test_accounts as base  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from backend_new import config  # noqa: E402
from backend_new.business import photos  # noqa: E402
from backend_new.presentation import routes_laptops  # noqa: E402
from backend_new.presentation.security import BodyLimit  # noqa: E402

LAPTOP = {"title": "Test laptop", "condition": "used", "gpu_name": "NVIDIA GeForce GTX 1650 Mobile", "cpu_name": "Intel Core i7-9750H", "ram_gb": 8, "price_iqd": 500000}
MINE = "/account/laptops"


def picture(kind="JPEG", size=(640, 480), **more):
    out = io.BytesIO()
    Image.new("RGB", size, (200, 40, 120)).save(out, kind, **more)
    return out.getvalue()


class Shop(base.Shared):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.media = Path(folder.name)
        patch = mock.patch.object(config, "MEDIA_FOLDER", self.media)
        patch.start()
        self.addCleanup(patch.stop)
        self.terms = self.publish()
        self.other = self.open_shop("07700000008", "Other Shop")
        self.owner = self.open_shop(base.OWNER_PHONE, "Test Laptops")

    def open_shop(self, phone, name):
        client = TestClient(base.app, base_url=base.SITE, headers={"Origin": base.SITE})
        made = self.invite(whatsapp=phone, shop_name=name)
        self.post(client, "/invites/accept", {**base.FORM, "shop_name": name, "code": made["code"], "terms_version": self.terms["version"]})
        self.post(self.admin, f"/admin/shops/{self.shop_id(name)}/activate")
        return client

    def shop_id(self, name="Test Laptops"):
        return next(s["shop_id"] for s in self.admin.get("/api/v2/admin/overview").json()["shops"] if s["name"] == name)

    def add(self, client=None, visible=True, **changes):
        client = client or self.owner
        made = self.post(client, MINE, {**LAPTOP, **changes})
        return self.post(client, f"{MINE}/{made['listing_id']}/show") if visible else made

    def send(self, listing_id, content, client=None):
        return (client or self.owner).post(f"/api/v2{MINE}/{listing_id}/photos", content=content, headers={"Content-Type": "application/octet-stream"})

    def seen(self, path, client=None):
        return (client or self.stranger).get(path if path.startswith("/media") else f"/api/v2{path}")

    def files(self):
        return [f for f in self.media.rglob("*") if f.is_file()]


class Laptops(Shop):
    def test_add_edit_show_and_hide(self):
        made = self.add(visible=False)
        page = f"/listings/{made['listing_id']}"
        self.assertEqual((made["status"], made["has_estimate"], self.seen(page).status_code), ("hidden", True, 404))
        self.post(self.owner, f"{MINE}/{made['listing_id']}/show")
        public = self.seen(page).json()
        self.assertEqual((public["title"], public["price_iqd"], public["condition"], public["shop_slug"]), ("Test laptop", 500000, "used", "test-laptops"))
        full = {**LAPTOP, "title": "Better name", "condition": "new", "price_iqd": 450000, "storage_gb": 512, "storage_type": "ssd", "screen_inches": 15.6,
                "screen_resolution": "1920x1080", "refresh_hz": 144, "warranty_months": 6, "description": "Clean."}
        self.post(self.owner, f"{MINE}/{made['listing_id']}", full)
        public = self.seen(page).json()
        self.assertEqual({k: public[k] for k in full}, full)
        self.assertEqual([laptop["title"] for laptop in self.seen("/shops/test-laptops").json()["listings"]], ["Better name"])
        self.post(self.owner, f"{MINE}/{made['listing_id']}/hide")
        self.assertEqual((self.seen(page).status_code, self.seen("/shops/test-laptops").json()["listings"]), (404, []))
        self.assertEqual(len(self.owner.get(f"/api/v2{MINE}").json()), 1, "hidden, not deleted")

    def test_impossible_values_are_refused(self):
        for bad in ({"price_iqd": 0}, {"price_iqd": -5}, {"ram_gb": 0}, {"condition": "broken"}, {"title": " "}, {"screen_resolution": "big"},
                    {"shop_id": 1}, {"status": "active"}, {"user_id": 1}, {"gpu_id": 1}, {"refresh_hz": 5000}):
            self.post(self.owner, MINE, {**LAPTOP, **bad}, "validation_error")

    def test_strength_and_fps(self):
        known = self.add()
        public, fps = (self.seen(f"/listings/{known['listing_id']}{end}").json() for end in ("", "/fps?resolution=720&setting=low"))
        self.assertGreater(public["games_at_30"], 0)
        self.assertEqual((public["games_at_30"], public["games_estimated"]), (fps["games_at_30"], fps["games_estimated"]))
        self.assertEqual(fps["games_at_30"], sum((r["fps_low"] or 0) >= 30 for r in fps["results"]))
        unknown = self.add(gpu_name="Some other card")                    # kept as written, never matched to a similar name
        public = self.seen(f"/listings/{unknown['listing_id']}").json()
        self.assertEqual((unknown["has_estimate"], public["gpu_name"], public["games_at_30"]), (False, "Some other card", None))

    def test_a_shop_never_touches_another_shops_laptop(self):
        """Every address with a laptop in it, tried by the other shop. A new address is covered without changing this test."""
        mine = self.add()["listing_id"]
        photo = self.send(mine, picture()).json()["photos"][0]["photo_id"]
        theirs = self.add(self.other)["listing_id"]
        before = self.owner.get(f"/api/v2{MINE}").json()
        paths = [r.path for r in routes_laptops.router.routes if "{row}" in r.path]
        self.assertGreaterEqual(len(paths), 6)
        for path in paths:
            for row in (mine, 2**31 - 1):
                url = path.replace("{row}", str(row)).replace("{photo}", str(photo))
                answer = self.other.post(url, content=picture()) if path.endswith("/photos") else self.other.post(url, json=LAPTOP if path.endswith("{row}") else {})
                self.assertEqual((answer.status_code, answer.json()["error"]["code"]), (404, "not_yours"), url)
        # my own laptop, but a photo of the other shop
        for what in ("remove", "first"):
            self.post(self.other, f"{MINE}/{theirs}/photos/{photo}/{what}", expect="not_yours")
        self.assertEqual(self.owner.get(f"/api/v2{MINE}").json(), before)
        self.assertEqual([laptop["listing_id"] for laptop in self.other.get(f"/api/v2{MINE}").json()], [theirs])
        self.assertEqual(len(self.files()), 1)

    def test_who_may_change_laptops(self):
        made = self.add()["listing_id"]
        self.post(self.stranger, MINE, LAPTOP, "signed_out")
        self.post(self.admin, MINE, LAPTOP, "not_allowed")
        answer = self.owner.post(f"/api/v2{MINE}/{made}/hide", headers={"Origin": "https://evil.example"})
        self.assertEqual(answer.json()["error"]["code"], "not_allowed")
        self.post(self.admin, f"/admin/shops/{self.shop_id()}/block")
        for path in (MINE, f"{MINE}/{made}", f"{MINE}/{made}/show"):
            self.post(self.owner, path, LAPTOP if not path.endswith("show") else {}, "shop_closed")
        self.assertEqual(self.send(made, picture()).json()["error"]["code"], "shop_closed")
        waiting = TestClient(base.app, base_url=base.SITE, headers={"Origin": base.SITE})
        code = self.invite(whatsapp="07700000007")["code"]
        self.post(waiting, "/invites/accept", {**base.FORM, "code": code, "terms_version": self.terms["version"]})
        self.post(waiting, MINE, LAPTOP, "shop_closed")


class Photos(Shop):
    def test_photo_is_drawn_again(self):
        listing = self.add()["listing_id"]
        exif = Image.Exif()
        exif[0x010E] = "SECRET-PLACE"
        saved = self.send(listing, picture(size=(4000, 1000), exif=exif) + b"<script>alert(1)</script>").json()["photos"][0]["file_path"]
        self.assertRegex(saved, rf"^listings/{listing}/[0-9a-f]{{32}}\.webp$")
        content = (self.media / saved).read_bytes()
        for hidden in (b"SECRET-PLACE", b"script", b"Exif"):
            self.assertNotIn(hidden, content)
        with Image.open(io.BytesIO(content)) as image:
            self.assertEqual((image.format, image.size), ("WEBP", (1600, 400)))
        shown = self.seen(f"/media/{saved}")
        self.assertEqual((shown.status_code, shown.headers["content-type"], shown.content), (200, "image/webp", content))
        self.assertEqual(self.seen(f"/listings/{listing}").json()["photos"], [saved])

    def test_only_real_photos(self):
        listing = self.add()["listing_id"]
        whole = picture()
        bad = {"text": b"hello", "page": b"<html><script>1</script></html>", "drawing": b'<svg xmlns="http://www.w3.org/2000/svg"/>', "program": b"MZ" + b"\0" * 500,
               "gif": picture("GIF"), "bmp": picture("BMP"), "tiff": picture("TIFF"), "cut": whole[:len(whole) // 3], "false start": whole[:4] + b"\0" * 3000}
        for name, content in bad.items():
            self.assertEqual(self.send(listing, content).json()["error"]["code"], "photo_kind", name)
        for kind in ("JPEG", "PNG", "WEBP"):
            self.assertEqual(self.send(listing, picture(kind)).status_code, 200, kind)
        self.assertEqual(len(self.files()), 3, "a refused file leaves nothing behind")

    def test_size_limits(self):
        listing = self.add()["listing_id"]
        self.assertEqual(self.send(listing, picture("PNG", (6000, 5000))).json()["error"]["code"], "photo_size")       # small file, 30 megapixels
        for content in (b"", b"a" * (config.MAX_PHOTO_BYTES + 1)):
            self.assertEqual(self.send(listing, content).json()["error"]["code"], "photo_size")
        limited = TestClient(BodyLimit(base.app, 100, 1000), base_url=base.SITE)
        self.assertEqual(limited.post(f"/api/v2{MINE}/1/photos", content=b"a" * 1001).status_code, 413)
        self.assertEqual(limited.post(f"/api/v2{MINE}/1/photos", content=b"a" * 900).status_code, 403)                  # small enough, but no sign-in
        for path in (f"{MINE}/1/photos/2/first", MINE, f"{MINE}/1/photos/", "/account/sign-in"):
            self.assertEqual(limited.post(f"/api/v2{path}", content=b"a" * 101).status_code, 413, path)

    def test_order_number_and_removal(self):
        listing = self.add()["listing_id"]
        for _ in range(8):
            mine = self.send(listing, picture(size=(40, 30))).json()["photos"]
        self.assertEqual(self.send(listing, picture()).json()["error"]["code"], "photo_count")
        ids = [p["photo_id"] for p in mine]
        moved = self.post(self.owner, f"{MINE}/{listing}/photos/{ids[5]}/first")["photos"]
        self.assertEqual([p["photo_id"] for p in moved], [ids[5], *ids[:5], *ids[6:]])
        left = self.post(self.owner, f"{MINE}/{listing}/photos/{ids[5]}/remove")["photos"]
        self.assertEqual(([p["photo_id"] for p in left], len(self.files())), ([*ids[:5], *ids[6:]], 7))

    def test_photos_of_a_hidden_laptop_are_private(self):
        listing = self.add(visible=False)["listing_id"]
        path = "/media/" + self.send(listing, picture()).json()["photos"][0]["file_path"]
        self.assertEqual([self.seen(path, c).status_code for c in (self.stranger, self.other, self.admin, self.owner)], [404, 404, 404, 200])
        self.post(self.owner, f"{MINE}/{listing}/show")
        self.assertEqual(self.seen(path).status_code, 200)
        for wrong in ("/media/listings/1/..%2f..%2f.env", "/media/listings/1/x.webp", "/media/.env", "/media/listings/1/a.html"):
            self.assertIn(self.seen(wrong).status_code, (404, 422), wrong)

    def test_nothing_is_kept_when_the_database_refuses(self):
        listing = self.add()["listing_id"]
        with mock.patch.object(routes_laptops.shop_laptops.laptop_queries, "add_photo", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.send(listing, picture())
        self.assertEqual(self.files(), [])
        self.assertEqual((photos.MAX_PIXELS, config.MAX_PHOTO_BYTES), (25_000_000, 5 * 1024 * 1024))


class Ending(Shop):
    def end(self, client, path, **more):
        return self.post(client, path, {"sure": True}, **more)

    def after(self, days):
        """As if the notice had been given that long ago."""
        self.db.execute("UPDATE shop.endings SET given_at = given_at - make_interval(days => %s), ends_at = ends_at - make_interval(days => %s)", (days, days))

    def test_fifteen_days_by_the_shop(self):
        listing = self.add()["listing_id"]
        self.post(self.owner, "/account/end-agreement", {}, "validation_error")
        self.end(self.owner, "/account/end-agreement")
        row = self.db.execute("SELECT given_by, ends_at - given_at = interval '15 days' AS days FROM shop.endings WHERE shop_id = %s", (self.shop_id(),)).fetchall()
        self.assertEqual(row, [{"given_by": "shop", "days": True}])
        self.end(self.owner, "/account/end-agreement", expect="nothing_changed")
        self.after(14)
        self.assertEqual(self.seen(f"/listings/{listing}").status_code, 200, "nothing changes before the day")
        self.add()
        self.after(1)
        for path in (f"/listings/{listing}", f"/listings/{listing}/fps", "/shops/test-laptops"):
            self.assertEqual(self.seen(path).status_code, 404, path)
        slugs = [shop["slug"] for shop in self.seen("/shops").json()]
        self.assertNotIn("test-laptops", slugs)
        self.assertIn("other-shop", slugs, "the other shop is not touched")
        self.post(self.owner, MINE, LAPTOP, "shop_closed")
        shop = self.owner.get("/api/v2/account/me").json()["shop"]
        self.assertEqual((shop["ended"], shop["ended_by"], shop["status"]), (True, "shop", "active"))
        self.assertEqual(len(self.owner.get(f"/api/v2{MINE}").json()), 2, "hidden, not deleted")

    def test_by_the_admin_and_money_stays_owed(self):
        shop = self.shop_id()
        plan = self.db.execute("SELECT plan_id FROM shop.shop_plans WHERE shop_id = %s", (shop,)).fetchone()["plan_id"]
        self.db.execute("INSERT INTO shop.charges (shop_id, kind, amount_iqd, due_on, plan_id, period_start) VALUES (%s, 'subscription', 1000, current_date, %s, current_date)", (shop, plan))
        self.end(self.admin, f"/admin/shops/{shop}/end-agreement")
        self.end(self.owner, "/account/end-agreement", expect="nothing_changed")
        same_day = self.db.execute("SELECT p.ends_on = e.ends_at::date AS same FROM shop.shop_plans p JOIN shop.endings e USING (shop_id) WHERE shop_id = %s", (shop,)).fetchone()
        self.assertTrue(same_day["same"], "nothing new becomes due after the end")
        self.after(15)
        mine = self.owner.get("/api/v2/account/me").json()["shop"]
        self.assertEqual((mine["ended"], mine["ended_by"], mine["owed_iqd"]), (True, "epicrig", 1000))

    def test_blocking_still_works_at_once(self):
        listing, shop = self.add()["listing_id"], self.shop_id()
        self.end(self.admin, f"/admin/shops/{shop}/end-agreement")
        self.post(self.admin, f"/admin/shops/{shop}/block")
        self.assertEqual(self.seen(f"/listings/{listing}").status_code, 404)
        self.post(self.admin, f"/admin/shops/{shop}/activate")
        self.assertEqual(self.count("shop_plans", f"shop_id = {shop}"), 1, "no new plan during the notice")
        self.after(15)
        self.assertEqual(self.seen(f"/listings/{listing}").status_code, 404)


if __name__ == "__main__":
    unittest.main()

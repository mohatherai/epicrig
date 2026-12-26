"""The backend, asked as a page would ask it. Needs the loaded PostgreSQL database and models/full/. Nothing is saved.
Run: python -I tests/test_backend.py
"""
import base64
import hashlib
import json
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "database")]
os.environ["EPICRIG_RATE_LIMIT"] = "0"
from fastapi.testclient import TestClient  # noqa: E402
from psycopg.rows import dict_row  # noqa: E402

from backend.business import fps_check, fps_estimator, hardware_search  # noqa: E402
from backend.data import database  # noqa: E402
from backend.main import app  # noqa: E402
from connection import connect  # noqa: E402

PC = {"gpu": "NVIDIA GeForce GTX 1650 Mobile", "cpu": "Intel Core i7-9750H", "resolution": 1080, "setting": "med"}
OLD_GAMES = {"overwatch", "worldOfTanks", "callOfDutyBlackOps4"}
LINKED_CARDS = {"AMD Radeon 550": "Radeon 550", "NVIDIA GeForce GTX 680 Mac Edition": "GeForce GTX 680",
                **{f"NVIDIA Quadro {n}": f"Quadro {n}" for n in ("P1000", "P2000", "P4000", "P600", "P620")}}
SAME_CARDS = {"NVIDIA GeForce GTX 650 Ti OEM": "GeForce GTX 650 Ti", "ATI FirePro V4800": "FirePro 3D V4800",
              "ATI Mobility Radeon HD 5470": "Mobility Radeon HD 5470", "NVIDIA GeForce GT 635 OEM": "GeForce GT 635"}
LINKED_CPUS = ["i3-530", "i3-540", "i3-550", "i3-560", "i5-460M", "i5-480M", "i5-560M", "i5-650", "i5-750", "i5-760", "i7-860", "i7-870",
               "i7-920", "i7-930", "i7-950", "i7-960", "i7-970", "i7-980", "i7-980X", "i7-990X"]
client = TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False)


class Api(unittest.TestCase):
    def get(self, path, expect=200, **values):
        answer = client.get(f"/api/v2{path}", params=values)
        self.assertEqual(answer.status_code, expect, answer.text)
        return answer.json()

    def fps(self, status=200, **changes):
        answer = client.post("/api/v2/fps", json={**PC, **changes})
        self.assertEqual(answer.status_code, status, answer.text)
        return answer.json()


class Fps(Api):
    def test_every_answer_is_a_range_with_a_confidence(self):
        for setup in ({}, {"gpu": "Intel UHD Graphics 620", "resolution": 720, "setting": "low"}, {"gpu": "NVIDIA GeForce GT 330M"}):
            answer = self.fps(**setup)
            self.assertEqual(answer["label"], "Estimate, not measured")
            self.assertEqual(answer["count"], self.get("/games")["count"])
            for r in answer["results"]:
                self.assertEqual(r["fps_likely"] is not None, r["confidence"] == "high", r)
                self.assertEqual([r["fps_low"] is None, r["fps_high"] is None, r["verdict"] is None], [r["confidence"] == "none"] * 3, r)
                if r["confidence"] == "none":
                    self.assertTrue(r["details"], r)
                else:
                    self.assertLess(r["fps_low"], r["fps_high"], r)

    def test_uhd_620_gets_estimates(self):
        results = self.fps(gpu="Intel UHD Graphics 620", resolution=720, setting="low")["results"]
        self.assertGreater(sum(r["fps_low"] is not None for r in results), 100)

    def test_one_game_gives_the_same_answer_as_all(self):
        every = {r["game_key"]: r for r in self.fps()["results"]}
        for key in ("grandTheftAuto5", "overwatch"):
            self.assertEqual(self.fps(game=key)["results"], [every[key]])

    def test_the_27_linked_names(self):
        model, cards, cpus = fps_estimator.model(), hardware_search.graphics_cards(), hardware_search.processors()
        for name, target in LINKED_CARDS.items():
            self.assertEqual(model["cards"].name[cards[name].key], target)
        self.assertEqual(len(LINKED_CARDS) + len(LINKED_CPUS), 27)
        for short in LINKED_CPUS:
            words = short.replace("i5-", "i5 ").replace("i7-", "i7 ").replace("i3-", "i3 ").split()
            number = words[1].rstrip("MX")
            self.assertIn(number, model["cpus"].name[cpus[f"Intel Core {short}"].key].split(), short)
        for changes in [{"gpu": n} for n in LINKED_CARDS] + [{"cpu": f"Intel Core {n}"} for n in LINKED_CPUS]:
            self.assertIsNotNone(self.fps(game="grandTheftAuto5", **changes)["results"][0]["confidence"], changes)

    def test_four_extra_names_stand_beside_the_normal_card(self):
        for name, normal in SAME_CARDS.items():
            self.assertEqual(self.get("/gpus", q=name)["items"][0], name)
            self.assertEqual(self.fps(gpu=name)["results"], self.fps(gpu=normal)["results"], name)
        self.assertNotIn("NVIDIA GeForce GTX 750 Ti OEM", hardware_search.graphics_cards())      # a different chip

    def test_every_common_laptop_has_estimates(self):
        """The buttons of the Check page."""
        text = (ROOT / "frontend" / "src" / "components" / "presets.ts").read_text(encoding="utf-8")
        laptops = re.findall(r'gpu: "([^"]+)", cpu: "([^"]+)"', text)
        self.assertEqual(len(laptops), 6)
        for gpu, cpu in laptops:
            given = [r for r in self.fps(gpu=gpu, cpu=cpu, resolution=720, setting="low")["results"] if r["confidence"] != "none"]
            self.assertGreater(len(given), 150, gpu)

    def test_the_three_older_games_are_always_low(self):
        for changes in ({}, {"gpu": "GeForce RTX 5090"}, {"gpu": "AMD Radeon RX 580"}, {"gpu": "Intel UHD Graphics 620", "resolution": 720}):
            for key in OLD_GAMES:
                r = self.fps(game=key, **changes)["results"][0]
                self.assertEqual((r["confidence"], r["fps_likely"]), ("low", None), changes)
                self.assertLess(r["fps_low"], r["fps_high"])
                self.assertIn("results from 2020", r["details"][0])

    def test_wrong_requests(self):
        for changes, code in (({"gpu": "x"}, "unknown_value"), ({"game": "x"}, "unknown_value"), ({"resolution": 900}, "validation_error"),
                              ({"ram_gb": 0}, "validation_error"), ({"extra": 1}, "validation_error"), ({"gpu": "a" * 101}, "validation_error")):
            self.assertEqual(self.fps(422, **changes)["error"]["code"], code, changes)


class Requirements(Api):
    def test_filters_and_pages(self):
        found = self.get("/requirements", gpu=PC["gpu"], cpu=PC["cpu"], ram_gb=8, status="minimum", page_size=5)
        self.assertEqual({g["status"] for g in found["items"]}, {"minimum"})
        self.assertEqual(found["pages"], -(-found["total"] // 5))
        self.assertTrue(all("euro" in g["name"].lower() and "truck" in g["name"].lower() for g in self.get("/requirements", q="euro TRUCK")["items"]))
        self.assertEqual(self.get("/requirements", q="no such game at all")["items"], [])

    def test_measured_games_are_the_fps_games(self):
        on_steam = {g["key"] for g in self.get("/games")["games"] if g["steam_appid"]}
        found = [g for page in range(1, 6) for g in self.get("/requirements", measured=True, page_size=50, page=page)["items"]]
        self.assertLessEqual({g["fps_game_key"] for g in found}, on_steam)
        self.assertGreater(len(found), 100)

    def test_wrong_requests(self):
        self.get("/requirements", 422, gpu=PC["gpu"])
        self.get("/requirements", 422, status="below")
        self.assertEqual(self.get("/requirements", 422, gpu="x", cpu=PC["cpu"])["error"]["code"], "unknown_value")


class Shops(Api):
    """Test rows live in one open transaction that both the test and the server use, and are rolled back."""
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)
        self.addCleanup(self.db.rollback)
        rows = self.db.cursor(row_factory=dict_row)
        patch = mock.patch.object(database, "_connection", lambda fresh=False: rows)
        patch.start()
        self.addCleanup(patch.stop)
        user = self.one("INSERT INTO shop.users (name, phone, password_hash, status, phone_verified_at) "
                        "VALUES ('Test', '222222222222', 'x', 'active', now()) RETURNING user_id")
        self.shop = self.one("INSERT INTO shop.shops (slug, name, owner_name, city, whatsapp, status) "
                             "VALUES ('test-shop', 'Test', 'Test', 'Test', '9640000000000', 'active') RETURNING shop_id")
        card, cpu = hardware_search.graphics_cards()[PC["gpu"]].id, hardware_search.processors()[PC["cpu"]].id
        self.listing = self.one("INSERT INTO shop.listings (shop_id, user_id, device_type, condition, title, gpu_id, gpu_name, cpu_id, cpu_name, "
                                "ram_gb, price_iqd, serial_number, status) VALUES (%s, %s, 'laptop', 'used', 'Test', %s, 'a', %s, 'b', 8, 500000, "
                                "'SECRET-SERIAL', 'active') RETURNING listing_id", self.shop, user, card, cpu)

    def one(self, sql, *values):
        return self.db.execute(sql, values).fetchone()[0]

    def test_shop_and_listing_page(self):
        self.assertIn("test-shop", [s["slug"] for s in self.get("/shops")])
        page, device = self.get("/shops/test-shop"), self.get(f"/listings/{self.listing}")
        self.assertEqual(page["listings"], [device])
        self.assertEqual((device["price_iqd"], device["photos"]), (500000, []))
        for text in (json.dumps(page), json.dumps(device)):
            for private in ("SECRET-SERIAL", "serial", "user_id", "gpu_id", "222222222222", "password"):
                self.assertNotIn(private, text)

    def test_listing_fps_is_the_same_as_the_check_page(self):
        shown = self.get(f"/listings/{self.listing}/fps", resolution=1080, setting="med")
        self.assertEqual(shown["results"], self.fps(ram_gb=8)["results"])
        self.assertEqual(shown["games_at_30"], sum((r["fps_low"] or 0) >= 30 for r in shown["results"]))
        self.db.execute("UPDATE shop.listings SET gpu_id = NULL WHERE listing_id = %s", (self.listing,))
        unknown = self.get(f"/listings/{self.listing}/fps")
        self.assertEqual((unknown["results"], unknown["note"]), ([], "No estimate for this device."))

    def test_hidden_things_stay_hidden(self):
        self.db.execute("UPDATE shop.listings SET status = 'sold' WHERE listing_id = %s", (self.listing,))
        self.get(f"/listings/{self.listing}", 404)
        self.get(f"/listings/{self.listing}/fps", 404)
        self.assertEqual(self.get("/shops/test-shop")["listings"], [])
        self.db.execute("UPDATE shop.shops SET status = 'blocked' WHERE shop_id = %s", (self.shop,))
        self.get("/shops/test-shop", 404)


class Protection(Api):
    def test_no_benchmark_score_in_any_answer(self):
        def keys(value):
            if isinstance(value, dict):
                return set(value).union(*map(keys, value.values()))
            return set().union(*map(keys, value)) if isinstance(value, list) else set()
        answers = [self.fps(), self.get("/gpus", limit=5000), self.get("/cpus", limit=5000), self.get("/games"),
                   self.get("/requirements", gpu=PC["gpu"], cpu=PC["cpu"])]
        for answer in answers:
            self.assertFalse([k for k in keys(answer) if "score" in k or "g3d" in k or "mark" in k])

    def test_database_connection_only_reads(self):
        with self.assertRaises(database.DatabaseUnavailable):
            database.query("CREATE TEMP TABLE t AS SELECT 1; UPDATE games SET name = name WHERE false")

    def test_database_down(self):
        with mock.patch.object(database, "_connection", side_effect=RuntimeError("secret host")):
            self.assertEqual(self.get("/health"), {"status": "unavailable", "database": "unavailable"})
            answer = client.get("/api/v2/shops")
        self.assertEqual((answer.status_code, answer.json()["error"]["code"]), (503, "unavailable"))
        self.assertNotIn("secret", answer.text)

    def test_headers_limits_and_errors(self):
        answer = client.get("/api/v2/options")
        self.assertIn("default-src 'self'", answer.headers["content-security-policy"])
        self.assertEqual(answer.headers["x-content-type-options"], "nosniff")
        self.assertEqual(client.get("/api/v2/account/me").headers["cache-control"], "no-store")
        self.assertEqual(client.post("/api/v2/fps", content=b"a" * 20000).status_code, 413)
        self.assertEqual(client.get("/api/v2/none").json()["error"]["code"], "not_found")
        self.assertEqual(client.post("/api/v2/fps", content=b"{", headers={"Content-Type": "application/json"}).status_code, 422)


class Pages(unittest.TestCase):
    """The built pages (npm run build in frontend)."""
    def test_pages_and_their_files_arrive(self):
        for name in ("", "compare.html", "games.html", "about.html", "login.html", "join.html", "dashboard.html", "admin.html", "shops.html", "shop.html", "laptop.html", "reservation.html", "sales.html", "sell.html", "seller.html", "sellers.html"):
            page = client.get(f"/{name}")
            self.assertEqual(page.status_code, 200, name)
            for path in re.findall(r'(?:src|href)="((?:js|assets)/[^"]+)"', page.text):
                self.assertEqual(client.get(f"/{path}").status_code, 200, path)
            script = re.search(r"<script>(.*?)</script>", page.text, re.S).group(1).replace("\r\n", "\n")
            digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
            self.assertIn(f"'sha256-{digest}'", page.headers["content-security-policy"], name)
        self.assertIn("immutable", client.get("/" + re.search(r"js/home-\w+\.js", client.get("/").text).group()).headers["cache-control"])

    def test_only_built_files_are_public(self):
        for path in ("/package.json", "/src/api.ts", "/../.env", "/..%2f.env", "/%2e%2e/%2e%2e/.env", "/style.css", "/old_games.json"):
            self.assertEqual(client.get(path).status_code, 404, path)

    def test_a_wrong_address_shows_a_page_to_people_only(self):
        page = client.get("/old/address", headers={"Accept": "text/html"})
        self.assertEqual((page.status_code, page.headers["content-type"].split(";")[0]), (404, "text/html"))
        self.assertIn('<base href="/">', page.text)
        self.assertEqual(client.get("/old/address").json()["error"]["code"], "not_found")
        self.assertEqual(client.get("/api/v2/nothing", headers={"Accept": "text/html"}).json()["error"]["code"], "not_found")

    def test_every_server_sentence_has_arabic_words(self):
        """A new sentence in the backend must also be added to frontend/src/text.server.ts."""
        words = (ROOT / "frontend" / "src" / "text.server.ts").read_text(encoding="utf-8")
        for sentence in [*fps_estimator.REASONS.values(), fps_estimator.OFTEN_WRONG, fps_estimator.SHARED_MEMORY, fps_check.APPROXIMATE]:
            self.assertIn(f'"{sentence}"', words)
        self.assertIn(fps_estimator.OLD_GAME.split("{")[0], words)

    def test_the_example_on_the_check_page_is_true(self):
        r = client.post("/api/v2/fps", json={**PC, "resolution": 720, "setting": "low", "game": "grandTheftAuto5"}).json()["results"][0]
        self.assertEqual((r["fps_low"], r["fps_high"], r["confidence"], r["verdict"], r["tests_of_card_in_game"]), (43, 96, "medium", "playable", 12))


del Api
if __name__ == "__main__":
    unittest.main()

"""Tests of the full-coverage model and its routes. No database needed. Skipped when models/full/model.joblib is missing.
Run: python -I tests/test_full_model.py
"""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["EPICRIG_FULL_MODEL"] = ""            # the app is imported with the default: off

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend import config, errors, main  # noqa: E402

MODEL = ROOT / "models" / "full" / "model.joblib"
PC = {"gpu": "GeForce RTX 4060", "cpu": "12th Gen Intel Core i5-12400F", "resolution": 1080, "setting": "high"}


class Off(unittest.TestCase):
    def test_no_routes_by_default(self):
        self.assertFalse(config.FULL_MODEL)
        self.assertNotIn("backend.api_full", sys.modules)
        client = TestClient(main.app)            # without "with": no warm-up
        self.assertEqual(client.get("/api/v1/full/games").status_code, 404)
        self.assertEqual(client.post("/api/v1/full/predict", json=PC).status_code, 404)


@unittest.skipUnless(MODEL.exists(), "models/full/model.joblib is missing: run scripts/train_full.py save")
class On(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend import api_full
        app = FastAPI()
        errors.install(app, routers=[api_full.router])
        app.include_router(api_full.router)
        cls.client, cls.model = TestClient(app), api_full._model

    def ask(self, **changes):
        answer = self.client.post("/api/v1/full/predict", json={**PC, **changes})
        self.assertEqual(answer.status_code, 200, answer.text)
        return answer.json()["results"]

    def check(self, results):
        for r in results:
            level = r["confidence"]
            self.assertTrue(r["confidence_label"] and r["reason"])
            self.assertEqual(r["fps_likely"] is not None, level == "high", r)       # one number only for high
            self.assertEqual(r["fps_low"] is None, level == "none", r)
            self.assertEqual(r["fps_high"] is None, level == "none", r)
            if level != "none":
                self.assertLessEqual(1, r["fps_low"])
                self.assertLess(r["fps_low"], r["fps_high"])
            if level == "high":
                self.assertTrue(r["fps_low"] <= r["fps_likely"] <= r["fps_high"])
                self.assertGreaterEqual(r["tests_of_card_in_game"], 3)

    def test_every_game_has_a_confidence(self):
        results = self.ask()
        self.assertEqual(len(results), len(self.model.games))
        self.assertEqual({r["confidence"] for r in results}, {"high", "medium", "low", "none"})
        self.check(results)

    def test_many_cards_and_settings(self):
        for i, gpu in enumerate(sorted(self.model.card_by_name)[::100]):
            self.check(self.ask(gpu=gpu, resolution=(720, 1080, 1440, 2160)[i % 4], setting=("low", "med", "high", "max")[i % 4]))

    def test_unmeasured_card_is_low(self):
        self.assertEqual({r["confidence"] for r in self.ask(gpu="Intel UHD Graphics 620")}, {"low", "none"})

    def test_too_weak_card_gets_no_estimate(self):
        results = self.ask(gpu="GeForce GT 710")
        self.assertEqual({r["confidence"] for r in results}, {"none"})
        self.check(results)

    def test_built_in_graphics_never_high(self):
        self.assertNotIn("high", {r["confidence"] for r in self.ask(gpu="AMD Radeon Vega 7 (built-in)")})

    def test_steam_game(self):
        found = self.client.get("/api/v1/full/steam-games?q=silksong").json()["items"][0]
        results = self.ask(steam_appid=found["steam_appid"])
        self.assertEqual([r["confidence"] for r in results], ["low"])
        self.check(results)

    def test_names_are_unique(self):
        self.assertEqual(len(self.model.card_by_name), len(self.model.cards))
        self.assertEqual(len(self.model.cpu_by_name), len(self.model.cpus))

    def test_wrong_input(self):
        for changes in ({"gpu": "x"}, {"cpu": "x"}, {"game": "x"}, {"steam_appid": 1}, {"resolution": 900}, {"setting": "ultra"},
                        {"game": "Fortnite", "steam_appid": 730}, {"extra": 1}):
            answer = self.client.post("/api/v1/full/predict", json={**PC, **changes})
            self.assertEqual(answer.status_code, 422, changes)
            self.assertIn("error", answer.json())
        self.assertEqual(self.client.get("/api/v1/full/predict").status_code, 405)

    def test_no_benchmark_scores_in_answers(self):
        self.assertNotRegex(self.client.get("/openapi.json").text.lower(), "g3d|passmark|score")


if __name__ == "__main__":
    unittest.main()

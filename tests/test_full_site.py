"""Tests of what the site's pages get when EPICRIG_FULL_MODEL=on. Works without the database.
Skipped when models/full/ is missing. Run: python -I tests/test_full_site.py
"""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
MODEL = ROOT / "models" / "full"
READY = (MODEL / "model.joblib").exists() and (MODEL / "site_names.json").exists()
PC = {"gpu": "NVIDIA GeForce GTX 1650 Mobile", "cpu": "Intel Core i7-9750H", "resolution": 1080, "setting": "med"}


@unittest.skipUnless(READY, "models/full/ is missing: run scripts/train_full.py save, then scripts/link_site_names.py")
class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["EPICRIG_FULL_MODEL"] = "on"
        os.environ["EPICRIG_RATE_LIMIT"] = "0"
        from fastapi.testclient import TestClient

        from backend import api_full_site, main, services
        cls.client, cls.site, cls.services = TestClient(main.app), api_full_site, services
        cls.lists = cls.client.get("/api/v1/full/site/options").json()

    def ask(self, status=200, **changes):
        answer = self.client.post("/api/v1/full/site/predict", json={**PC, **changes})
        self.assertEqual(answer.status_code, status, answer.text)
        return answer.json()["results"] if status == 200 else answer.json()

    def check(self, results):
        for r in results:
            level = r["confidence"]
            self.assertEqual(r["fps_likely"] is not None, level == "high", r)      # one number only for high
            self.assertEqual([r["fps_low"] is None, r["fps_high"] is None, r["verdict"] is None], [level == "none"] * 3, r)
            if level == "none":
                self.assertTrue(r["details"], r)                                   # it says why
            else:
                self.assertLess(r["fps_low"], r["fps_high"])

    def test_the_pages_can_tell(self):
        self.assertIs(self.client.get("/api/v1/options").json()["full_model"], True)

    def test_every_site_name_is_still_there(self):
        self.assertLessEqual(set(self.services.GPU_SPECS), set(self.lists["gpus"]))
        self.assertLessEqual(set(self.services.CPU_SPECS), set(self.lists["cpus"]))
        self.assertLessEqual(set(self.services.GAMES), {g["game_key"] for g in self.lists["games"]})
        for names in (self.lists["gpus"], self.lists["cpus"], [g["game_key"] for g in self.lists["games"]]):
            self.assertEqual(len(names), len(set(names)))

    def test_same_numbers_as_the_full_model(self):
        from backend.api_full import _model
        link = self.site.LINKS
        own = {r["game"]: r for r in _model.predict(link["gpus"][PC["gpu"]]["name"], link["cpus"][PC["cpu"]], 1080, "med")}
        results = self.ask()
        self.check(results)
        self.assertEqual(len(results), len(self.lists["games"]))
        full = [r for r in results if r["source"] == "full" and r["fps_low"] is not None]
        self.assertGreater(len(full), 150)
        for r in full:
            same = own[link["games"].get(r["game_key"], r["game_key"])]
            self.assertEqual([r[k] for k in ("fps_low", "fps_high", "fps_likely", "confidence")],
                             [same[k] for k in ("fps_low", "fps_high", "fps_likely", "confidence")])
        one = next(r for r in results if r["game_key"] == "grandTheftAuto5")
        self.assertEqual(self.ask(game="grandTheftAuto5"), [one])

    def test_games_only_the_current_model_knows(self):
        r = self.ask(game="overwatch")[0]
        now = self.client.post("/api/v1/predict", json={**PC, "game": "overwatch"}).json()["results"][0]
        self.assertEqual((r["source"], r["fps_low"], r["fps_high"], r["confidence"]), ("current", now["fps_low"], now["fps_high"], now["confidence"]))
        self.assertIn(self.site.CURRENT, r["details"])

    def test_card_without_a_certain_match(self):
        gpu = next(n for n in self.services.GPU_SPECS if n not in self.site.LINKS["gpus"])
        results = self.ask(gpu=gpu)
        self.check(results)
        self.assertNotIn("full", {r["source"] for r in results if r["fps_low"] is not None})
        self.assertEqual({r["confidence"] for r in self.ask(gpu=gpu, cpu="12th Gen Intel Core i5-12400F")}, {"none"})

    def test_approximate_score_is_said(self):
        gpu = next(n for n, g in self.site.LINKS["gpus"].items() if g["approximate"])
        self.assertTrue(any(self.site.APPROXIMATE in r["details"] for r in self.ask(gpu=gpu)))

    def test_new_names_and_4k(self):
        results = self.ask(gpu="GeForce RTX 4060", cpu="12th Gen Intel Core i5-12400F", resolution=2160, setting="high")
        self.check(results)
        self.assertGreater(sum(r["source"] == "full" and r["fps_low"] is not None for r in results), 150)

    def test_many_names(self):
        gpus, cpus = self.lists["gpus"][::120], self.lists["cpus"][::90]
        for i, (gpu, cpu) in enumerate(zip(gpus, cpus)):
            self.check(self.ask(gpu=gpu, cpu=cpu, resolution=(720, 1080, 1440, 2160)[i % 4], ram_gb=4))

    def test_ram_note(self):
        self.assertIsNotNone(self.ask(game="rust", ram_gb=2)[0]["ram_note"])
        self.assertIsNone(self.ask(game="rust", ram_gb=32)[0]["ram_note"])

    def test_wrong_input(self):
        for changes in ({"gpu": "x"}, {"cpu": "x"}, {"game": "x"}, {"resolution": 900}, {"setting": "ultra"}, {"extra": 1}):
            self.assertIn("error", self.ask(422, **changes))

    def test_no_benchmark_scores_in_answers(self):
        text = self.client.post("/api/v1/full/site/predict", json=PC).text.lower()
        self.assertNotRegex(text, "g3d|passmark|score_")


if __name__ == "__main__":
    unittest.main()

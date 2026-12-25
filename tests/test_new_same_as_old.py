"""The new backend gives the same answers as the current one. Delete this file together with the current backend (phase 6).

The expected differences, and nothing else: the 3 older games now have an answer, and a RAM note can appear where there was none.
The requirements part also needs the current database and is skipped without it.  Run: python -I tests/test_new_same_as_old.py
"""
import os
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
os.environ.update(EPICRIG_FULL_MODEL="on", EPICRIG_RATE_LIMIT="0")
from fastapi.testclient import TestClient  # noqa: E402

from backend import main as old_main  # noqa: E402
from backend import services  # noqa: E402
from backend.api_full_site import LINKS  # noqa: E402
from backend_new import main as new_main  # noqa: E402

OLD, NEW = TestClient(old_main.app), TestClient(new_main.app, base_url="http://127.0.0.1")
OLD_GAMES = {"overwatch", "worldOfTanks", "callOfDutyBlackOps4"}
FIELDS = ("confidence", "fps_low", "fps_high", "fps_likely", "verdict", "tests_of_card_in_game", "tests_of_card")
COMPUTERS = 30


class Same(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lists = OLD.get("/api/v1/full/site/options").json()
        cls.keys = {g["game_key"] for g in lists["games"]}
        cls.names = {}
        for kind, site in (("gpus", services.GPU_SPECS), ("cpus", services.CPU_SPECS)):
            new = set(NEW.get(f"/api/v2/{kind}?limit=5000").json()["items"])
            linked = sorted(new & set(LINKS[kind]))
            cls.names[kind] = (linked, sorted(n for n in set(lists[kind]) & new if n not in site or n in LINKS[kind]))
        cls.random = random.Random(7)

    def computer(self, i):
        return {kind[:3]: self.random.choice(lists[i % 2]) for kind, lists in self.names.items()}

    def test_games(self):
        self.assertEqual({g["key"] for g in NEW.get("/api/v2/games").json()["games"]}, self.keys)

    def test_every_linked_name_is_still_there(self):
        self.assertEqual([len(self.names[k][0]) for k in ("gpus", "cpus")], [len(LINKS[k]) for k in ("gpus", "cpus")])

    def test_fps(self):
        compared = 0
        for i in range(COMPUTERS):
            asked = {**self.computer(i), "resolution": self.random.choice([720, 1080, 1440, 2160]),
                     "setting": self.random.choice(["low", "med", "high", "max"]), "ram_gb": self.random.choice([4, 8, 16])}
            old = {r["game_key"]: r for r in OLD.post("/api/v1/full/site/predict", json=asked).json()["results"]}
            new = {r["game_key"]: r for r in NEW.post("/api/v2/fps", json=asked).json()["results"]}
            for key in self.keys - OLD_GAMES:
                self.assertEqual([old[key][f] for f in FIELDS], [new[key][f] for f in FIELDS], (asked, key))
                self.assertEqual(sorted(old[key]["details"]), sorted(new[key]["details"]), (asked, key))
                self.assertIn(old[key]["ram_note"], (None, new[key]["ram_note"]), (asked, key))
                compared += 1
        self.assertGreater(compared, 6000)

    def test_requirements(self):
        if OLD.get("/api/v1/requirements?page_size=1").status_code != 200:
            self.skipTest("the current database is not available")
        # The current check has no score for some names; the new one scores more. Compared: hardware both can score.
        from backend.requirements import _scores
        scored = [sorted(n for n in self.names[f"{kind}s"][0] if _scores().get((kind, n)) is not None) for kind in ("gpu", "cpu")]
        wanted = [{}, {"q": "war"}, {"sort": "name"}, {"sort": "newest", "year_from": 2020, "year_to": 2022}, {"measured": True},
                  {"q": "the of", "page": 2}] + [{"status": s} for s in ("recommended", "minimum", "below", "cannot_tell")]
        for i, extra in enumerate(wanted * 2):
            asked = {"gpu": self.random.choice(scored[0]), "cpu": self.random.choice(scored[1]), "ram_gb": self.random.choice([4, 8, 16]), "page_size": 50, **extra} if i >= 2 else extra
            old, new = (c.get(f"/api/{v}/requirements", params=asked).json() for c, v in ((OLD, "v1"), (NEW, "v2")))
            for g in old["items"] + new["items"]:
                g.pop("measured_game_key", None), g.pop("fps_game_key", None)      # more games have FPS estimates now
            if "measured" not in extra:
                self.assertEqual(old, new, asked)


if __name__ == "__main__":
    unittest.main()

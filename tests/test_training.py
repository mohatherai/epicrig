"""Tests of the training data and of loading our own measurements. PostgreSQL and data/clean/ are needed. Nothing is saved.

Run: python -I tests/test_training.py
"""
import contextlib
import csv
import io
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "training"), str(ROOT / "scripts")]
import import_measurements as own  # noqa: E402
import pandas as pd  # noqa: E402
import train_model as training  # noqa: E402
from names import connect, training_data  # noqa: E402
from psycopg.errors import CheckViolation  # noqa: E402

from database.load_data import add_measurement_table  # noqa: E402

LINE = {"laptop_model": "Test laptop", "cpu": "Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz", "gpu": "NVIDIA GeForce GTX 1650 Mobile", "ram_gb": "8",
        "ram_channels": "2", "game": "Minecraft", "resolution": "1080p", "setting": "Medium", "avg_fps": "71.5", "low_1pct_fps": "", "tool": "Test",
        "date": "2026-12-20", "notes": ""}


class Measurements(unittest.TestCase):
    def setUp(self):
        self.connection = connect()
        self.db = self.connection.cursor()
        add_measurement_table(self.db)
        self.known = own.lists(self.db)

    def tearDown(self):
        self.connection.rollback()
        self.connection.close()

    def read(self, *changes):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as said:
            path = Path(folder) / "test.csv"
            with open(path, "w", encoding="utf-8", newline="") as f:
                out = csv.DictWriter(f, own.COLUMNS)
                out.writeheader()
                out.writerows({**LINE, **change} for change in changes)
            return *own.read_file(path, self.known), said.getvalue()

    def test_good_lines_are_saved_once(self):
        before = training_data.count_measurements(self.db)
        good, refused, _ = self.read({}, {}, {"avg_fps": "80", "low_1pct_fps": "50"})
        self.assertEqual((len(good), refused), (3, 0))
        self.assertEqual(training_data.save_measurements(self.db, good), 3)
        self.assertEqual(training_data.save_measurements(self.db, good), 0)
        self.assertEqual(training_data.count_measurements(self.db), before + 3)
        columns, rows = training_data.own_setups(self.db)
        setup = next(r for r in (dict(zip(columns, row)) for row in rows) if r["laptop_model"] == "Test laptop")
        self.assertEqual((setup["avg_fps"], setup["runs"], setup["game"], setup["cpu"]), (71.5, 3, "Minecraft", "i5-8250u"))
        self.assertIn("1650", setup["gpu"])

    def test_wrong_lines_are_refused_with_the_reason(self):
        wrong = [({"gpu": "GeForce GTX 1650 Mobil"}, "not in our database"), ({"cpu": ""}, "cpu is empty"), ({"game": "No Such Game"}, "not in our database"),
                 ({"gpu": "A40"}, "two different cards"), ({"resolution": "900"}, "not 720, 1080 or 1440"), ({"setting": "epic"}, "not low"),
                 ({"avg_fps": "nan"}, "avg_fps must be"), ({"low_1pct_fps": "90"}, "higher than avg_fps"), ({"ram_channels": "3"}, "1, 2 or 4"),
                 ({"date": "2099-01-01"}, "future"), ({"date": "20.12.2026"}, "must look like")]
        for change, reason in wrong:
            good, refused, said = self.read(change)
            self.assertEqual((good, refused), ([], 1), change)
            self.assertIn(reason, said)
        self.assertIn("frame limit", self.read({"avg_fps": "60"})[2])

    def test_every_site_game_is_known(self):
        for name in ("Minecraft", "dota2", "grand theft auto v", "PUBG: Battlegrounds"):
            self.assertIsNotNone(self.known["game"].get(name.lower()), name)

    def test_the_table_refuses_nonsense(self):
        good = self.read({})[0]
        with self.assertRaises(CheckViolation):
            training_data.save_measurements(self.db, [{**good[0], "resolution": 900, "measured_on": date.today()}])


class TrainingData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = training.rows()
        columns = ["laptop_model", "gpu", "cpu", "game", "resolution", "setting", "g3d", "vram_mb", "score_median", "score_low", "score_high",
                   "is_laptop", "is_builtin", "is_laptop_cpu", "avg_fps", "runs"]
        cls.own = pd.DataFrame([["Test laptop", "gtx 1650 laptop", "i5-8250u", "Minecraft", 1080, "med", 7000.0, 4096.0, 50.0, 49.0, 51.0,
                                 True, False, True, 71.5, 3]], columns=columns)
        cls.none = training.training_rows(cls.all, cls.own[:0])

    def test_no_test_video_is_used(self):
        tests = set(self.all.link[self.all.for_test])
        self.assertGreater(len(tests), 500)
        self.assertFalse(tests & set(self.none.link))
        self.assertFalse(training.copies_of(self.all, self.all.for_test)[self.all.id.isin(self.none.id)].any())
        with connect() as connection:
            locked = {r[0] for r in connection.execute("SELECT video_id FROM videos WHERE is_test_only").fetchall()}
        self.assertEqual(locked, set(self.all.video[self.all.locked]))

    def test_own_measurements_are_added_with_their_weight(self):
        d = training.training_rows(self.all, self.own)
        self.assertEqual(len(d), len(self.none) + 1)
        last = d.iloc[-1]
        self.assertEqual((last.w, last.setting, last.laptop, last.complete), (training.WEIGHTS["own measurement"], 1, True, True))
        self.assertEqual(d.w[:-1].tolist(), self.none.w.tolist())

    def test_the_live_model_is_never_the_target(self):
        self.assertNotEqual(training.CANDIDATE, training.LIVE)
        code = (ROOT / "training" / "train_model.py").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"dump\(.*", code), ["dump(model, CANDIDATE, compress=3)"])


if __name__ == "__main__":
    unittest.main()

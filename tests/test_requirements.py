"""The rule that turns three comparisons into one answer. No database needed. Run: python -I tests/test_requirements.py"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.business.requirements_check import name_order, statuses  # noqa: E402

NONE = np.nan


def status(minimum, recommended, have=(100, 100, 16)):
    needs = {f"{level}_{part}": np.array([value], dtype=float) for level, values in (("min", minimum), ("rec", recommended))
             for part, value in zip(("gpu", "cpu", "ram"), values)}
    return str(statuses(needs, dict(zip(("gpu", "cpu", "ram"), have)))[0])


class Rule(unittest.TestCase):
    def test_answers(self):
        self.assertEqual(status((50, 50, 8), (90, 90, 16)), "recommended")
        self.assertEqual(status((50, 50, 8), (200, 90, 16)), "minimum")
        self.assertEqual(status((50, 50, 8), (90, NONE, 16)), "minimum")
        self.assertEqual(status((200, 50, 8), (NONE, NONE, NONE)), "below")

    def test_missing_part_is_never_a_yes(self):
        self.assertEqual(status((50, NONE, 8), (90, 90, 16)), "cannot_tell")
        self.assertEqual(status((50, 50, 8), (90, 90, 16), have=(100, 100, None)), "cannot_tell")
        self.assertEqual(status((200, NONE, 8), (90, 90, 16)), "below")          # one known "no" is enough

    def test_five_percent_counts_as_equal(self):
        self.assertEqual(status((105, 50, 8), (NONE, NONE, NONE)), "minimum")
        self.assertEqual(status((106, 50, 8), (NONE, NONE, NONE)), "below")

    def test_names_sort_as_people_expect(self):
        self.assertEqual(sorted(["zoo", "élan", "7 days", "[x]", "dark"], key=name_order), ["[x]", "7 days", "dark", "élan", "zoo"])


if __name__ == "__main__":
    unittest.main()

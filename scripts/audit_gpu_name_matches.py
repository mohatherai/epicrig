"""Flag FPS -> PassMark fuzzy matches that point at a different card. Names only: no scores are written.

Reads scratch/merge_check/gpu_match_report.csv, writes scratch/quality/.  Run: python -I scripts/audit_gpu_name_matches.py
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DROP = {"nvidia", "geforce", "amd", "ati", "intel", "graphics", "radeon"}
SIZE = {"gb", "mb", "ddr3", "gddr5", "gddr5x"}


def parts(name):
    """(model numbers, everything else) of a GPU name; '6730M' gives number 6730 and variant 'm'."""
    words = re.sub(r"[^a-z0-9]+", " ", str(name).lower().replace("max-q", "maxq")).split()
    numbers, variants = set(), set()
    for w in words:
        if w in DROP or w in SIZE:
            continue
        m = re.fullmatch(r"([a-z]*)(\d+)([a-z]*)", w)
        if m:
            numbers.add(m[2])
            variants |= {x for x in (m[1], m[3]) if x and x not in SIZE}   # "3GB" = "3 GB"
        else:
            variants.add(w)
    return numbers, variants


def verdict(fps, passmark):
    a, best = parts(fps), "MODEL NUMBER DIFFERS"
    for option in str(passmark).split(" | "):
        b = parts(option)
        if a == b:
            return "same card, different spelling"
        if a[0] == b[0]:
            best = "SAME NUMBER, DIFFERENT VARIANT"
    return best


r = pd.read_csv(ROOT / "scratch/merge_check/gpu_match_report.csv")
print("methods", r.method.value_counts().to_dict())
r["verdict"] = [verdict(a, b) if m != "none" else "no match" for a, b, m in zip(r.fps_name, r.passmark_name, r.method)]
print(pd.crosstab(r.method, r.verdict).to_string())
f = r[(r.method == "fuzzy")][["fps_name", "passmark_name", "score", "verdict"]].sort_values(["verdict", "fps_name"])
f.to_csv(ROOT / "scratch/quality/fuzzy_match_flags.csv", index=False)
print(f.to_string(index=False))
print("exact but several PassMark candidates:", r[(r.method == "exact") & (r.n_candidates > 1)].fps_name.tolist())

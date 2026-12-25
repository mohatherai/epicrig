"""Link the site's names to the full-coverage model's names -> models/full/site_names.json (read by backend/api_full_site.py).

Run: python -I scripts/link_site_names.py        (after train_full.py save)

Graphics cards: only the matches in scratch/merge_check/gpu_match_strict.csv (exact, rule, and the seven approved approximate
ones). Ambiguous and unmatched cards are left out. Processors: only when both models use the same benchmark score.
"""
import json
import sys
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from clean_new_data import cpu_key, gpu_key  # noqa: E402
from src.features_full import CPU_COLS  # noqa: E402
from train_full import CURRENT_GAMES  # noqa: E402

full = joblib.load(ROOT / "models" / "full" / "model.joblib")
site = joblib.load(ROOT / "models" / "v2" / "model.joblib")
cards, cpus = full["cards"], full["cpus"]

strict = pd.read_csv(ROOT / "scratch" / "merge_check" / "gpu_match_strict.csv", keep_default_na=False)
gpus = {}
for row in strict[strict.passmark_name != ""].itertuples():
    key = gpu_key(row.passmark_name)
    if key not in cards.index:
        print("left out (not in the full model):", row.fps_name)
    else:
        gpus[row.fps_name] = {"name": cards.name[key], "approximate": str(row.approximate) == "True"}

processors = {}
for name, scores in site["cpus"].items():
    key = cpu_key(name)
    if key in cpus.index and all(abs(a - b) < 1e-6 for a, b in zip(cpus.loc[key, CPU_COLS], scores)):
        processors[name] = cpus.name[key]

games = {key: name for name, key in CURRENT_GAMES.items() if name in full["game_weight"].index}
out = ROOT / "models" / "full" / "site_names.json"
out.write_text(json.dumps({"gpus": gpus, "cpus": processors, "games": games}, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"{len(gpus)} graphics cards ({sum(g['approximate'] for g in gpus.values())} approximate), {len(processors)} processors, {len(games)} games -> {out.relative_to(ROOT)}")

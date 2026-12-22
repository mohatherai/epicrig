"""The retrained model (scripts/train_v2.py): the default. EPICRIG_MODEL=old turns it off.

It needs benchmark scores for the graphics card and processor. When it has none, the
caller falls back to the old model. models/v2/ holds PassMark scores and is git-ignored.
"""
import logging
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from dotenv import load_dotenv

from src.features_v2 import features

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

MODE = os.environ.get("EPICRIG_MODEL", "").strip().lower()          # "" (default), "v2" or "old"
PATH = ROOT / "models" / "v2" / "model.joblib"
if MODE != "old" and not PATH.exists():
    if MODE == "v2":                      # asked for by name: silently serving the old model would mislead
        raise FileNotFoundError("EPICRIG_MODEL=v2 but models/v2/model.joblib is missing")
    logging.getLogger("uvicorn.error").warning("models/v2/model.joblib is missing: using the old model")
ENABLED = MODE != "old" and PATH.exists()
BUNDLE = joblib.load(PATH) if ENABLED else None


def usable(gpu, cpu):
    return (BUNDLE is not None and BUNDLE["gpus"].get(gpu, (None, None))[0] is not None
            and cpu in BUNDLE["cpus"])


def predict(gpu, cpu, combos, integrated):
    """For each (game, resolution, setting): (low, middle, high) in log1p(FPS), before any extra widening."""
    score, vram = BUNDLE["gpus"][gpu]
    median, low, high = BUNDLE["cpus"][cpu]
    rows = pd.DataFrame([{"game_key": game, "gpu_name": gpu, "cpu_name": cpu, "resolution": resolution,
                          "setting": setting, "g3d_mark": score, "vram_mb": vram, "score_median": median,
                          "score_low": low, "score_high": high, "gpu_is_integrated": integrated}
                         for game, resolution, setting in combos])
    x = features(rows, BUNDLE["requirements"], BUNDLE["games"])[BUNDLE["features"]]
    out = [model.predict(x) for model in BUNDLE["models"]]
    lo, mid, hi = (out * 3)[:3] if len(out) == 1 else out[:3]
    offsets = BUNDLE["offsets"]["integrated" if integrated else "dedicated"]
    lo, hi = lo + offsets["lo"], hi + offsets["hi"]
    lo, hi = np.minimum(lo, mid), np.maximum(hi, mid)
    if "inner_offsets" not in BUNDLE:                   # a model saved before the inner band existed
        return np.column_stack([lo, mid, hi, np.full((len(mid), 2), np.nan)])
    inner = BUNDLE["inner_offsets"]["integrated" if integrated else "dedicated"]
    wide = np.array([BUNDLE["game_extra"].get(game, 0.0) for game, _, _ in combos])          # noisy games
    wide_in = np.array([BUNDLE["inner_game_extra"].get(game, 0.0) for game, _, _ in combos])
    lo, hi = lo - wide, hi + wide
    in_lo = np.clip(out[3] + inner["lo"] - wide_in, lo, mid)          # always inside the range, around the middle
    in_hi = np.clip(out[4] + inner["hi"] + wide_in, mid, hi)
    return np.column_stack([lo, mid, hi, in_lo, in_hi])

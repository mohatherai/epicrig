"""Inputs of the full-coverage model, shared by training (scripts/train_full.py) and serving (backend/full_model.py)."""
import re

import numpy as np
import pandas as pd

SETTINGS = {"low": 0, "med": 1, "high": 2, "max": 3}
CPU_COLS = ["score_median", "score_low", "score_high"]
STORE = ["min_gpu", "min_cpu", "min_ram", "rec_gpu", "rec_cpu", "rec_ram", "release_year"]     # from the store page
LAPTOP_GPU = re.compile(r"laptop|6500m|6600m|6700m|6800m|7600s")
LAPTOP_CPU = re.compile(r"\d(?:hx|hs|h|u)$")
BUILT_IN = re.compile(r"^vega (?:3|7|8|11)$|uhd|iris|intel hd|(?<!gtx )(?:680m|780m|660m|880m)")


def is_laptop_gpu(key):
    return bool(LAPTOP_GPU.search(key))


def is_laptop_cpu(key):
    return bool(LAPTOP_CPU.search(key))


def is_built_in(key):
    return bool(BUILT_IN.search(key))


def base_features(rows, store):
    """rows: g3d, vram_mb, the CPU_COLS, resolution, setting, laptop, built_in, game. store: STORE columns by game."""
    f = pd.DataFrame(index=rows.index)
    f["gpu_score"] = np.log(rows.g3d.astype(float))
    f["vram_gb"] = rows.vram_mb.astype(float) / 1024
    for name, col in zip(("cpu_score", "cpu_low", "cpu_high"), CPU_COLS):
        f[name] = np.log(rows[col].astype(float))
    for col in ("resolution", "setting", "laptop", "built_in"):
        f[col] = rows[col].astype(float)
    page = store.reindex(rows.game)[STORE].astype(float).set_axis(rows.index)
    for col in ("min_gpu", "min_cpu", "rec_gpu", "rec_cpu"):
        f[col] = np.log(page[col])
    for col in ("min_ram", "rec_ram", "release_year"):
        f[col] = page[col]
    f["over_min"] = f.gpu_score - f.min_gpu
    f["over_rec"] = f.gpu_score - f.rec_gpu
    f["cpu_over_min"] = f.cpu_score - f.min_cpu
    return f


def known_features(base, rows, weight, game_codes, gpu_codes):
    """Extra inputs for games (and cards) that were in training. weight: how heavy each game is, learned in training."""
    f = base.copy()
    f["game_weight"] = rows.game.map(weight).astype(float)
    f["game"] = rows.game.map(game_codes).astype(float)
    f["gpu"] = rows.gpu.map(gpu_codes).astype(float)
    return f

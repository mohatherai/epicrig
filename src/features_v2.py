"""Features of model v2, shared by training (scripts/train_v2.py) and serving (backend/model_v2.py)."""
import re

import numpy as np
import pandas as pd

SETTING = {"low": 0, "med": 1, "high": 2, "max": 3}
MOBILE_GPU = re.compile(r"Mobile|Max-Q|\d{3,4}M[X]?\b|\bM\d{3,4}\b|\bGo\b|\bMX\d{3}\b")
MOBILE_CPU = re.compile(r"\d{4}(U|H|HQ|HK|MQ|QM|M|Y)\b|\d{3,4}G[147]\b")


def log_score(values):
    return np.log(pd.to_numeric(values, errors="coerce").astype(float))


def features(rows, reqs, games):
    f = pd.DataFrame(index=rows.index)
    f["gpu_score"] = log_score(rows.g3d_mark)
    f["vram_gb"] = pd.to_numeric(rows.vram_mb, errors="coerce").astype(float) / 1024
    for name, col in [("cpu_score", "score_median"), ("cpu_score_low", "score_low"), ("cpu_score_high", "score_high")]:
        f[name] = log_score(rows[col])
    f["resolution"] = rows.resolution.astype(float)
    f["setting"] = rows.setting.map(SETTING).astype(float)
    f["is_laptop"] = [float(bool(MOBILE_GPU.search(g)) or bool(MOBILE_CPU.search(c)))
                      for g, c in zip(rows.gpu_name, rows.cpu_name)]
    f["is_integrated"] = rows.gpu_is_integrated.astype(float)
    for col in ["min_gpu", "min_cpu", "min_ram", "rec_gpu", "rec_ram"]:
        f[col] = rows.game_key.map(lambda k: reqs.get(k, {}).get(col, np.nan)).astype(float)
    f["gpu_over_min"] = f.gpu_score - f.min_gpu
    f["cpu_over_min"] = f.cpu_score - f.min_cpu
    f["game"] = rows.game_key.map({g: i for i, g in enumerate(games)}).astype(float)
    return f

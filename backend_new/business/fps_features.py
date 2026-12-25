"""The numbers the FPS model looks at. They must be made exactly as in training."""
import numpy as np
import pandas as pd

SETTINGS = {"low": 0, "med": 1, "high": 2, "max": 3}
CPU_SCORES = ["score_median", "score_low", "score_high"]
STORE_PAGE = ["min_gpu", "min_cpu", "min_ram", "rec_gpu", "rec_cpu", "rec_ram", "release_year"]
SEEN_BEFORE = ["game_error", "card_error", "game_videos", "card_videos", "pair_videos", "gpu_score", "laptop", "built_in",
               "resolution", "setting", "middle"]


def basic_inputs(rows, pages):
    """rows: g3d, vram_mb, the CPU_SCORES, resolution, setting, laptop, built_in, game. pages: STORE_PAGE columns by game."""
    f = pd.DataFrame(index=rows.index)
    f["gpu_score"] = np.log(rows.g3d.astype(float))
    f["vram_gb"] = rows.vram_mb.astype(float) / 1024
    for name, column in zip(("cpu_score", "cpu_low", "cpu_high"), CPU_SCORES):
        f[name] = np.log(rows[column].astype(float))
    for column in ("resolution", "setting", "laptop", "built_in"):
        f[column] = rows[column].astype(float)
    page = pages.reindex(rows.game)[STORE_PAGE].astype(float).set_axis(rows.index)
    for column in ("min_gpu", "min_cpu", "rec_gpu", "rec_cpu"):
        f[column] = np.log(page[column])
    for column in ("min_ram", "rec_ram", "release_year"):
        f[column] = page[column]
    f["over_min"] = f.gpu_score - f.min_gpu
    f["over_rec"] = f.gpu_score - f.rec_gpu
    f["cpu_over_min"] = f.cpu_score - f.min_cpu
    return f


def inputs_of_known(basic, rows, model):
    """Extra inputs for games and cards that were in training."""
    f = basic.copy()
    f["game_weight"] = rows.game.map(model["game_weight"]).astype(float)
    f["game"] = rows.game.map(model["game_codes"]).astype(float)
    f["gpu"] = rows.gpu.map(model["gpu_codes"]).astype(float)
    return f


def inputs_of_error(rows, basic, middle, model):
    """How well this game and card were predicted before, and how many videos show them."""
    videos, pairs = model["videos"], pd.MultiIndex.from_arrays([rows.gpu, rows.game])
    f = pd.DataFrame({"game_error": rows.game.map(model["game_error"]), "card_error": rows.gpu.map(model["card_error"]),
                      "game_videos": rows.game.map(videos["game"]), "card_videos": rows.gpu.map(videos["gpu"]),
                      "pair_videos": videos["pair"].reindex(pairs).to_numpy()}, index=rows.index).astype(float)
    for column in ("game_videos", "card_videos", "pair_videos"):
        f[column] = np.log1p(f[column].fillna(0))
    for column in ("gpu_score", "laptop", "built_in", "resolution", "setting"):
        f[column] = basic[column]
    f["middle"] = middle
    return f[SEEN_BEFORE]

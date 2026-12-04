"""Model loading, lookup tables and the prediction logic.

The model needs a full row of specs, but the user only picks names. So at start-up
we build lookup tables (GPU name -> specs, CPU name -> specs) from the cleaned data
and assemble the row ourselves before calling the saved pipeline.
"""
import json
import re
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))                       # so `src` can be imported
from src.features import add_structural_flags       # noqa: E402

MODELS = ROOT / "models"
PROCESSED = ROOT / "data" / "processed"

# ---- saved artifacts (loaded once, when the server starts) -------------------
preprocessor = joblib.load(MODELS / "preprocessor.joblib")
model = joblib.load(MODELS / "model.joblib")
OFFSETS = json.loads((MODELS / "range_offsets.json").read_text())
COLS = json.loads((PROCESSED / "input_columns.json").read_text())
INPUT_COLS = COLS["num_cols"] + COLS["cat_cols"]

# ---- lookup tables built from the cleaned data --------------------------------
_agg = pd.read_csv(PROCESSED / "fps_42737_agg.csv")


def _spec_table(df, name_col, prefix):
    """name -> {spec column: value}. Specs are constant per hardware name."""
    cols = [c for c in df.columns if c.startswith(prefix) and c != name_col]
    return df.drop_duplicates(name_col).set_index(name_col)[cols].to_dict("index")


GPU_SPECS = _spec_table(_agg, "GpuName", "Gpu")
CPU_SPECS = _spec_table(_agg, "CpuName", "Cpu")
GPU_MEASUREMENTS = _agg.groupby("GpuName")["n"].sum().to_dict()   # how much data backs each GPU

GAMES = sorted(_agg["GameName"].dropna().unique().tolist())
RESOLUTIONS = sorted(int(r) for r in _agg["GameResolution"].dropna().unique())
SETTINGS = [s for s in ["low", "med", "high", "max"] if s in set(_agg["GameSetting"])]

IGPU_PATTERN = "Intel HD|Intel UHD|Intel Iris|Vega"
SHARED_MEMORY_NOTE = ("Integrated graphics share the computer's memory; real FPS depends on "
                      "RAM size and channels, which our data does not contain.")
FEW_MEASUREMENTS = 20     # our choice: fewer measurements than this -> warn


# ---- optional calibration files ----
# Made by _archive/experiments_2026-11-27/notebooks/reliability_fix.ipynb.
# If a file is missing, the old behaviour is used for that part.
def _optional(name):
    path = MODELS / name
    return json.loads(path.read_text()) if path.exists() else None


IGPU_LIST = _optional("igpu_names.json")
GROUP_OFFSETS = _optional("range_offsets_by_group.json")
BIAS = _optional("bias_corrections.json")
RELIABILITY = _optional("game_reliability.json")


def _is_integrated(gpu):
    if IGPU_LIST is None:
        return re.search(IGPU_PATTERN, gpu) is not None
    return gpu in IGPU_LIST["names"]


def _range_offsets(game, integrated):
    """(low, high) added to the prediction in log space. Integrated: the wider of two ranges."""
    if GROUP_OFFSETS is None:
        return OFFSETS["lo"], OFFSETS["hi"]
    kind = GROUP_OFFSETS["integrated" if integrated else "dedicated"]
    picks = [GROUP_OFFSETS["games"].get(game, kind)] + ([kind] if integrated else [])
    # Never narrower than the old range: saying "it runs" when it does not is the worse error.
    return (min([OFFSETS["lo"]] + [p["lo"] for p in picks]),
            max([OFFSETS["hi"]] + [p["hi"] for p in picks]))


def _bias(game, integrated, resolution):
    """Correction for the point estimate only: the first matching group wins."""
    table = BIAS["corrections"] if BIAS else {}
    kind = "integrated" if integrated else "dedicated"
    return next((table[k] for k in (f"{kind}@{resolution}", kind, f"game:{game}")
                 if k in table), 0.0)


def get_options():
    """The names and values the user can choose from."""
    return {
        "gpus": sorted(GPU_SPECS),
        "cpus": sorted(CPU_SPECS),
        "games": GAMES,
        "resolutions": RESOLUTIONS,
        "settings": SETTINGS,
    }


def _verdict(low, mid):
    """Our rule (not validated): judge by the LOWER end of the range, to be cautious."""
    if low >= 60:
        return "smooth", "Smooth (60+ FPS expected)"
    if low >= 30:
        return "playable", "Playable (30+ FPS expected)"
    if mid >= 30:
        return "borderline", "Borderline (may drop below 30 FPS)"
    return "poor", "Likely poor (under 30 FPS)"


def predict(gpu, cpu, game, resolution, setting):
    """Return an estimated FPS range for one device + game + resolution + setting."""
    if gpu not in GPU_SPECS:
        raise ValueError(f"Unknown GPU: {gpu!r}")
    if cpu not in CPU_SPECS:
        raise ValueError(f"Unknown CPU: {cpu!r}")
    if game not in GAMES:
        raise ValueError(f"Unknown game: {game!r}")
    if resolution not in RESOLUTIONS:
        raise ValueError(f"Unsupported resolution: {resolution!r}")
    if setting not in SETTINGS:
        raise ValueError(f"Unsupported setting: {setting!r}")

    row = {**GPU_SPECS[gpu], **CPU_SPECS[cpu],
           "GameName": game, "GameSetting": setting, "GameResolution": resolution}
    d = add_structural_flags(pd.DataFrame([row]))                 # same step as training
    d[COLS["cat_cols"]] = d[COLS["cat_cols"]].astype(object)      # same as notebook 03
    pred = float(model.predict(preprocessor.transform(d[INPUT_COLS]))[0])   # log1p(FPS)

    integrated = _is_integrated(gpu)
    lo_off, hi_off = _range_offsets(game, integrated)
    # the correction stays inside the range
    shift = min(max(_bias(game, integrated, resolution), lo_off), hi_off)
    low = max(float(np.expm1(pred + lo_off)), 0.0)
    mid = max(float(np.expm1(pred + shift)), 0.0)
    high = max(float(np.expm1(pred + hi_off)), 0.0)
    code, label = _verdict(low, mid)

    warnings = ["This is an estimate from similar devices, not a measurement."]
    n = int(GPU_MEASUREMENTS.get(gpu, 0))
    if n < FEW_MEASUREMENTS:
        warnings.append(f"Only {n} measurements for this graphics card in our data: "
                        "treat the range with extra caution.")
    if integrated:
        warnings.append("Integrated graphics are underrepresented in our data, "
                        "so the estimate is less certain.")
        warnings.append(SHARED_MEMORY_NOTE)
    flagged = RELIABILITY["flagged"] if RELIABILITY else {}
    if game in flagged:
        warnings.append(f"Estimates for {flagged[game]} are less reliable in our data.")
    if game == "minecraft":
        warnings.append("Estimates for Minecraft are less reliable.")

    return {
        "fps_low": int(round(low)), "fps_mid": int(round(mid)), "fps_high": int(round(high)),
        "verdict": code, "verdict_label": label, "warnings": warnings,
    }


def predict_many(gpu, cpu, combos):
    """Same answer as predict(), for one GPU + CPU and many (game, resolution, setting) at once.

    The slow part of predict() is a fixed cost per call (pandas + sklearn), so the rows go through
    the preprocessor and the model together, once. Returns a list of the same dicts predict() returns,
    in the same order. predict() stays as it is; tests compare the two for equal results.
    Raises ValueError for the first bad name, with the same messages as predict().
    """
    combos = list(combos)
    if not combos:
        return []
    if gpu not in GPU_SPECS:
        raise ValueError(f"Unknown GPU: {gpu!r}")
    if cpu not in CPU_SPECS:
        raise ValueError(f"Unknown CPU: {cpu!r}")
    for game, resolution, setting in combos:
        if game not in GAMES:
            raise ValueError(f"Unknown game: {game!r}")
        if resolution not in RESOLUTIONS:
            raise ValueError(f"Unsupported resolution: {resolution!r}")
        if setting not in SETTINGS:
            raise ValueError(f"Unsupported setting: {setting!r}")

    hardware = {**GPU_SPECS[gpu], **CPU_SPECS[cpu]}
    rows = [{**hardware, "GameName": game, "GameSetting": setting, "GameResolution": resolution}
            for game, resolution, setting in combos]
    d = add_structural_flags(pd.DataFrame(rows))
    d[COLS["cat_cols"]] = d[COLS["cat_cols"]].astype(object)
    preds = model.predict(preprocessor.transform(d[INPUT_COLS]))             # log1p(FPS), one per row

    integrated = _is_integrated(gpu)
    results = []
    for (game, resolution, _setting), pred in zip(combos, preds):
        pred = float(pred)
        lo_off, hi_off = _range_offsets(game, integrated)
        shift = min(max(_bias(game, integrated, resolution), lo_off), hi_off)
        low = max(float(np.expm1(pred + lo_off)), 0.0)
        mid = max(float(np.expm1(pred + shift)), 0.0)
        high = max(float(np.expm1(pred + hi_off)), 0.0)
        code, label = _verdict(low, mid)

        warnings = ["This is an estimate from similar devices, not a measurement."]
        n = int(GPU_MEASUREMENTS.get(gpu, 0))
        if n < FEW_MEASUREMENTS:
            warnings.append(f"Only {n} measurements for this graphics card in our data: "
                            "treat the range with extra caution.")
        if integrated:
            warnings.append("Integrated graphics are underrepresented in our data, "
                            "so the estimate is less certain.")
            warnings.append(SHARED_MEMORY_NOTE)
        flagged = RELIABILITY["flagged"] if RELIABILITY else {}
        if game in flagged:
            warnings.append(f"Estimates for {flagged[game]} are less reliable in our data.")
        if game == "minecraft":
            warnings.append("Estimates for Minecraft are less reliable.")

        results.append({
            "fps_low": int(round(low)), "fps_mid": int(round(mid)), "fps_high": int(round(high)),
            "verdict": code, "verdict_label": label, "warnings": warnings,
        })
    return results

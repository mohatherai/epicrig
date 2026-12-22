"""Model loading, lookup tables and the prediction logic.

The model needs a full row of specs, but the user only picks names. So at start-up
we build lookup tables (GPU name -> specs, CPU name -> specs) from the cleaned data
and assemble the row ourselves before calling the saved pipeline.
"""
import json
import math
import re
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))                       # so `src` can be imported
from src.features import add_structural_flags       # noqa: E402
from backend import evidence, model_v2                # noqa: E402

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
# Laptop CPUs that are not in the FPS data, described by their published specs (see the file's note).
_LAPTOP = json.loads((MODELS / "laptop_cpus.json").read_text()) if (MODELS / "laptop_cpus.json").exists() \
    else {"cpus": {}, "widen_factor": 1.0}
UNSEEN_CPUS = {name for name in _LAPTOP["cpus"] if name not in CPU_SPECS}
CPU_SPECS.update({name: {k: (np.nan if v is None else v) for k, v in _LAPTOP["cpus"][name]["specs"].items()}
                  for name in UNSEEN_CPUS})
# Cards we measured ourselves that the public FPS data does not have (scripts/import_measurements.py + retraining).
OWN_GPUS = (model_v2.BUNDLE or {}).get("own_gpus", {})                       # {name: integrated}
_EMPTY = {column: np.nan for column in next(iter(GPU_SPECS.values()))}
GPU_SPECS.update({name: dict(_EMPTY) for name in OWN_GPUS if name not in GPU_SPECS})
GPU_MEASUREMENTS = _agg.groupby("GpuName")["n"].sum().to_dict()   # how much data backs each GPU

GAMES = sorted(_agg["GameName"].dropna().unique().tolist())
RESOLUTIONS = sorted(int(r) for r in _agg["GameResolution"].dropna().unique())
SETTINGS = [s for s in ["low", "med", "high", "max"] if s in set(_agg["GameSetting"])]

IGPU_PATTERN = "Intel HD|Intel UHD|Intel Iris|Vega"
SHARED_MEMORY_NOTE = ("Integrated graphics share the computer's memory; real FPS depends on "
                      "RAM size and channels, which our data does not contain.")
FEW_MEASUREMENTS = 20     # our choice: fewer measurements than this -> warn
ENOUGH_SAMPLES = 5        # our choice: fewer trusted measurements of this exact setup -> "low"
PLAYABLE_FPS, BORDERLINE_FPS = 30, 20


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
# GPUs whose identity is not exact (memory type or clock differs): made by scripts/apply_gpu_decisions.py.
_LOW = _optional("low_confidence_gpus.json") or {"names": [], "widen_factor": 1.0}
LOW_CONFIDENCE = set(_LOW["names"])
WIDEN = math.log(_LOW["widen_factor"])              # added to both ends of the range, in log space
LOW_CONFIDENCE_NOTE = ("This graphics card was sold in versions with different memory or clocks: "
                       "the range is widened.")
UNSEEN_CPU_WIDEN = math.log(_LAPTOP["widen_factor"])
NO_DATA_WIDEN = math.log(1.25)                      # no trusted rows for the GPU
NOISY_NOTE = {"minecraft": "Minecraft results differ a lot even on the same hardware, and our data does not say which version or "
                           "mods were used: the range is wide for that reason."}
INNER_NOTE = "The most likely band is not confirmed for built-in graphics: we could test it on only 5 chips."
UNSEEN_CPU_NOTE = ("Our data has no measurements with this laptop processor; it is described by its "
                   "published specs and the range is widened.")
UNSEEN_CPU_NOTE_V2 = ("Our data has no measurements with this laptop processor; it is rated by a processor "
                      "benchmark score and the range is widened.")


def min_ram(game):
    """The game's minimum RAM from its store page, or None."""
    return _RAM["games"].get(game, {}).get("minimum")


def is_integrated(gpu):
    if gpu in OWN_GPUS:
        return OWN_GPUS[gpu]
    if IGPU_LIST is None:
        return re.search(IGPU_PATTERN, gpu) is not None
    return gpu in IGPU_LIST["names"]


def extra_widening(gpu, cpu):
    """Extra log-space width for weak evidence. The two kinds of reason add up once each.

    Sizes are judgement calls, not measured errors.
    """
    identity = WIDEN if gpu in LOW_CONFIDENCE else 0.0
    unseen = max(UNSEEN_CPU_WIDEN if cpu in UNSEEN_CPUS else 0.0,
                 NO_DATA_WIDEN if evidence.gpu_count(gpu) == 0 else 0.0)
    return identity + unseen


def _range_offsets(game, integrated, extra=0.0):
    """(low, high) added to the prediction in log space. Integrated: the wider of two ranges."""
    if GROUP_OFFSETS is None:
        return OFFSETS["lo"] - extra, OFFSETS["hi"] + extra
    kind = GROUP_OFFSETS["integrated" if integrated else "dedicated"]
    picks = [GROUP_OFFSETS["games"].get(game, kind)] + ([kind] if integrated else [])
    # Never narrower than the old range: saying "it runs" when it does not is the worse error.
    return (min([OFFSETS["lo"]] + [p["lo"] for p in picks]) - extra,
            max([OFFSETS["hi"]] + [p["hi"] for p in picks]) + extra)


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


def _verdict(low, high, weak=False):
    """Our rule (not validated): judged by the lower end of the range, to be cautious.

    weak = integrated graphics or no trusted measurements of the card: "not playable" is then
    said only when the whole range is below BORDERLINE_FPS; otherwise the answer is "unknown".
    """
    if low >= 60:
        return "smooth", "Smooth (60+ FPS expected)"
    if low >= PLAYABLE_FPS:
        return "playable", "Playable (30+ FPS expected)"
    if low >= BORDERLINE_FPS:
        return "borderline", "Borderline (may drop below 30 FPS)"
    if weak and high >= BORDERLINE_FPS:
        return "unknown", "Unknown - not enough data"
    return "poor", "Likely not playable (low end under 20 FPS)"


def _evidence_fields(gpu, cpu, game, resolution, setting, integrated):
    """Sample counts, confidence and label. Confidence never goes above "medium":
    nothing here has been checked on a real laptop."""
    exact = evidence.exact_count(gpu, game, resolution, setting)
    total = evidence.gpu_count(gpu)
    weak = integrated or gpu in LOW_CONFIDENCE or cpu in UNSEEN_CPUS or total == 0
    confidence = "medium" if not weak and exact is not None and exact >= ENOUGH_SAMPLES else "low"
    return {"sample_count": exact, "gpu_sample_count": total, "game_sample_count": evidence.game_count(gpu, game), "confidence": confidence,
            "estimate_label": "Estimate, not measured" if weak else "Estimate"}


_RAM = _optional("game_ram.json") or {"games": {}}


def _ram_warning(game, ram_gb):
    """A rule from the store page, not a measured effect: the model knows nothing about RAM."""
    minimum = _RAM["games"].get(game, {}).get("minimum")
    if ram_gb is None or not minimum or ram_gb >= minimum:
        return None
    return (f"Below the game's minimum RAM ({minimum:g} GB). This is a rule from its store page, "
            "not a measured effect; the FPS range does not account for it.")


def _check_names(gpu, cpu):
    if gpu not in GPU_SPECS:
        raise ValueError(f"Unknown GPU: {gpu!r}")
    if cpu not in CPU_SPECS:
        raise ValueError(f"Unknown CPU: {cpu!r}")


def predict(gpu, cpu, game, resolution, setting, ram_gb=None):
    """Return an estimated FPS range for one device + game + resolution + setting."""
    return predict_many(gpu, cpu, [(game, resolution, setting)], ram_gb)[0]


def predict_many(gpu, cpu, combos, ram_gb=None):
    """One GPU + CPU and many (game, resolution, setting) at once, in the same order.

    The slow part is a fixed cost per call (pandas + sklearn), so the rows go through
    the preprocessor and the model together, once.
    Raises ValueError for the first bad name or choice.
    """
    combos = list(combos)
    if not combos:
        return []
    _check_names(gpu, cpu)
    for game, resolution, setting in combos:
        if game not in GAMES:
            raise ValueError(f"Unknown game: {game!r}")
        if resolution not in RESOLUTIONS:
            raise ValueError(f"Unsupported resolution: {resolution!r}")
        if setting not in SETTINGS:
            raise ValueError(f"Unsupported setting: {setting!r}")

    integrated = is_integrated(gpu)
    if gpu in OWN_GPUS and not model_v2.usable(gpu, cpu):         # the old model knows nothing about these cards
        raise ValueError("No benchmark score for this processor, so we cannot estimate this graphics card with it.")
    use_v2 = model_v2.ENABLED and model_v2.usable(gpu, cpu)
    if use_v2:
        preds = model_v2.predict(gpu, cpu, combos, integrated)              # (low, middle, high)
    else:
        hardware = {**GPU_SPECS[gpu], **CPU_SPECS[cpu]}
        rows = [{**hardware, "GameName": game, "GameSetting": setting, "GameResolution": resolution}
                for game, resolution, setting in combos]
        d = add_structural_flags(pd.DataFrame(rows))                          # same step as training
        d[COLS["cat_cols"]] = d[COLS["cat_cols"]].astype(object)              # same as notebook 03
        preds = model.predict(preprocessor.transform(d[INPUT_COLS]))         # log1p(FPS), one per row

    extra = extra_widening(gpu, cpu)
    total = evidence.gpu_count(gpu)
    results = []
    for (game, resolution, setting), pred in zip(combos, preds):
        if use_v2:
            low_log, mid_log, high_log, in_low, in_high = (float(v) for v in pred)
            low_log, high_log = low_log - extra, high_log + extra
            likely = None if math.isnan(in_low) else (in_low - extra, in_high + extra)
        else:
            pred = float(pred)
            lo_off, hi_off = _range_offsets(game, integrated, extra)
            # the correction stays inside the range
            shift = min(max(_bias(game, integrated, resolution), lo_off), hi_off)
            likely = None                                   # the old model has no tested inner band
            low_log, mid_log, high_log = pred + lo_off, pred + shift, pred + hi_off
        low = max(float(np.expm1(low_log)), 0.0)
        mid = max(float(np.expm1(mid_log)), 0.0)
        high = max(float(np.expm1(high_log)), 0.0)
        code, label = _verdict(int(round(low)), int(round(high)), integrated or total == 0)

        warnings = ["This is an estimate from similar devices, not a measurement."]
        if total is None:
            warnings.append("Sample counts are unavailable right now: treat the range with extra caution.")
        elif total == 0:
            warnings.append("We have no trusted measurements for this graphics card: the range is widened.")
        elif total < FEW_MEASUREMENTS:
            warnings.append(f"Only {total} trusted measurements for this graphics card in our data: "
                            "treat the range with extra caution.")
        if gpu in LOW_CONFIDENCE:
            warnings.append(LOW_CONFIDENCE_NOTE)
        if cpu in UNSEEN_CPUS:
            warnings.append(UNSEEN_CPU_NOTE_V2 if use_v2 else UNSEEN_CPU_NOTE)
        if model_v2.ENABLED and not use_v2:
            warnings.append("No benchmark score for this hardware: the older model was used.")
        if integrated:
            warnings.append("Integrated graphics are underrepresented in our data, "
                            "so the estimate is less certain.")
            warnings.append(SHARED_MEMORY_NOTE)
        flagged = RELIABILITY["flagged"] if RELIABILITY and not use_v2 else {}
        if game in flagged:
            warnings.append(f"Estimates for {flagged[game]} are less reliable in our data.")
        if game in NOISY_NOTE:
            warnings.append(NOISY_NOTE[game])
        if integrated and likely:
            warnings.append(INNER_NOTE)

        results.append({
            "fps_low": int(round(low)), "fps_mid": int(round(mid)), "fps_high": int(round(high)),
            "likely_low": likely and int(round(max(float(np.expm1(likely[0])), 0.0))),
            "likely_high": likely and int(round(max(float(np.expm1(likely[1])), 0.0))),
            "verdict": code, "verdict_label": label, "warnings": warnings,
            "model": "v2" if use_v2 else "old", "ram_warning": _ram_warning(game, ram_gb),
            **_evidence_fields(gpu, cpu, game, resolution, setting, integrated),
        })
    return results

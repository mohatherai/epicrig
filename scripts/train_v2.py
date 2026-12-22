"""Train and evaluate the FPS model v2 on EpicRigData's trusted rows. Never touches the old model files.

    python -I scripts/train_v2.py compare   # training sets, models, calibration, unseen games -> data/clean/v2_eval.json
    python -I scripts/train_v2.py resume LOG 10   # finish a stopped run on 10 GPU groups + integrated singly
    python -I scripts/train_v2.py save      # fit the chosen recipe -> models/v2/ (git-ignored: holds PassMark scores)

Ranges are calibrated on GPUs the model did not see, against the individual raw measurements
(one machine each), not against setup medians. data/raw is only read.
"""
import json
import os
import re
import sys
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = "1"

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from db_run import connect  # noqa: E402
sys.path.insert(0, str(ROOT))
from src.features_v2 import MOBILE_GPU, SETTING, features, log_score  # noqa: E402,F401

CLEAN, OUT = ROOT / "data" / "clean", ROOT / "models" / "v2"
KEY = ["CpuName", "GpuName", "GameName", "GameSetting", "GameResolution"]
HARDWARE = ["gpu_score", "vram_gb", "cpu_score", "cpu_score_low", "cpu_score_high", "resolution", "setting",
            "is_laptop", "is_integrated"]
REQ = ["min_gpu", "min_cpu", "min_ram", "rec_gpu", "rec_ram", "gpu_over_min", "cpu_over_min"]
FEATURES = HARDWARE + REQ + ["game"]
# FPS can only rise with a better GPU or CPU and only fall with more pixels or higher settings.
MONOTONE = {"gpu_score": 1, "cpu_score": 1, "resolution": -1, "setting": -1}
TARGET_COVERAGE = 0.80


# ---------------------------------------------------------------- data
def query(cursor, sql):
    cursor.execute(sql)
    names = [c[0] for c in cursor.description]
    return pd.DataFrame.from_records([tuple(r) for r in cursor.fetchall()], columns=names)


def normalise(text):
    """One spelling for both sides: 'HD2600' -> 'hd 2600', 'i5 6600K' -> 'i5-6600k', 'FX 4350' -> 'fx-4350'."""
    text = re.sub(r"[®™�]|\(r\)|\(tm\)", "", str(text or "").lower())
    text = re.sub(r"\b(rtx|gtx|gts|gt|rx|hd|r9|r7|r5)[\s-]*(?=\d{3,4})", r"\1 ", text)
    text = re.sub(r"\b(i[3579])[\s-]+(?=\d{4})", r"\1-", text)
    return re.sub(r"\bfx[\s-]*(?=\d{4})", "fx-", text)


def hardware_matches(text, names):
    """Scores of every known card or processor named in a requirement line. names: {pattern: score}."""
    text = normalise(text)
    found = []
    for token, score in names.items():
        if re.search(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])(?!\s*(ti|xt|x|super|k)\b)", text):
            found.append(score)
    return found


def short_names(frame, score_col):
    """{'gtx 960': score, 'i5-6600k': score, ...} from full names; the first (most common) spelling wins."""
    out = {}
    for name, score in zip(frame["name"], frame[score_col]):
        if pd.isna(score):
            continue
        low = normalise(name)
        match = re.search(r"((?:rtx|gtx|gts|gt|rx|hd|r9|r7|r5)\s?\d{3,4}(?:\s?(?:ti|xt|x|super))?|arc [ab]\d{3}|"
                          r"i[3579]-\d{4,5}[a-z]{0,2}|fx[ -]\d{4}|ryzen [3579] \d{4}x?)", low)
        if match:
            key = match.group(1)
            out.setdefault(key, float(score))
    return out


def requirements(cursor, gpus, cpus):
    rows = query(cursor, "SELECT g.game_key, r.level, r.parsed_gpu, r.parsed_cpu, r.parsed_ram_gb "
                         "FROM dbo.game_links l JOIN dbo.games g ON g.game_id = l.fps_game_id "
                         "JOIN dbo.game_requirements r ON r.game_id = l.steam_game_id")
    out = {}
    for r in rows.itertuples():
        entry = out.setdefault(r.game_key, {})
        pre = {"minimum": "min", "recommended": "rec"}.get(str(r.level).lower())
        if not pre:
            continue
        g, c = hardware_matches(r.parsed_gpu, gpus), hardware_matches(r.parsed_cpu, cpus)
        entry[pre + "_gpu"] = float(np.median(np.log(g))) if g else np.nan
        entry[pre + "_cpu"] = float(np.median(np.log(c))) if c else np.nan
        entry[pre + "_ram"] = float(r.parsed_ram_gb) if pd.notna(r.parsed_ram_gb) else np.nan
    return out


def load():
    cursor = connect().cursor()
    rows = query(cursor, "SELECT v.game_key, v.gpu_name, v.cpu_name, v.resolution, v.setting, v.fps, v.low_confidence, "
                         "v.gpu_is_integrated, v.g3d_mark, g.vram_mb, c.score_median, c.score_low, c.score_high "
                         "FROM dbo.v_training_rows v LEFT JOIN dbo.gpus g ON g.gpu_id = v.gpu_id "
                         "LEFT JOIN dbo.cpus c ON c.cpu_id = v.cpu_id ORDER BY v.measurement_id")
    gpus = query(cursor, "SELECT name, g3d_mark FROM dbo.gpus WHERE g3d_mark IS NOT NULL ORDER BY g3d_mark DESC")
    cpus = query(cursor, "SELECT name, score_median FROM dbo.cpus ORDER BY run_count DESC")
    reqs = requirements(cursor, short_names(gpus, "g3d_mark"), short_names(cpus, "score_median"))
    games = sorted(rows.game_key.unique())
    frame = features(rows, reqs, games)
    frame["y"] = np.log1p(rows.fps.astype(float))
    frame["game_key"], frame["GpuName"], frame["CpuName"] = rows.game_key, rows.gpu_name, rows.cpu_name
    frame["low_confidence"] = rows.low_confidence.astype(bool)
    return frame, reqs, games


def individual_measurements(train):
    """Each raw FPS value behind a trusted setup: (row number in train, log1p FPS)."""
    raw = pd.read_csv(ROOT / "data/raw/fps_benchmark_42737.csv", usecols=KEY + ["FPS"])
    keys = train[["CpuName", "GpuName", "game_key"]].rename(columns={"game_key": "GameName"}).copy()
    inverse = {v: k for k, v in SETTING.items()}
    keys["GameSetting"] = train.setting.astype(int).map(inverse)
    keys["GameResolution"] = train.resolution.astype(int)
    keys["row"] = np.arange(len(train))
    merged = raw.merge(keys, on=KEY, how="inner")
    assert merged.row.nunique() == len(train), "a trusted setup has no raw measurement"
    return merged.row.to_numpy(), np.log1p(merged.FPS.to_numpy(float))


# ---------------------------------------------------------------- models
def make(kind, features_used, quantile=None):
    if kind == "forest":
        return RandomForestRegressor(n_estimators=150, min_samples_leaf=5, max_features=0.6, random_state=42, n_jobs=1)
    extra = {}
    if kind in ("boost_monotone", "quantile"):
        extra["monotonic_cst"] = [MONOTONE.get(f, 0) for f in features_used]
    if kind == "quantile":
        extra.update(loss="quantile", quantile=quantile)
    return HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, random_state=42, early_stopping=False,
                                         categorical_features=[f == "game" for f in features_used], **extra)


def fit_predict(kind, train, test, cols, weight):
    """(n, 3): low guess, middle, high guess. For point models all three are the point estimate."""
    keep = weight > 0
    x, y, w = train.loc[keep, cols], train.y[keep], weight[keep]
    if kind == "quantile":
        out = [make(kind, cols, q).fit(x, y, sample_weight=w).predict(test[cols]) for q in (0.1, 0.5, 0.9)]
        return np.column_stack(out)
    p = make(kind, cols).fit(x, y, sample_weight=w).predict(test[cols])
    return np.column_stack([p, p, p])


def gpu_groups(frame, n=0):
    """Held-out groups. n = 0: one GPU at a time. Otherwise each integrated GPU alone and the rest in n groups."""
    names = np.array(sorted(frame.GpuName.unique()), dtype=object)
    if not n:
        return [[g] for g in names]
    integrated = set(frame.GpuName[frame.is_integrated == 1])
    others = np.random.default_rng(0).permutation([g for g in names if g not in integrated])
    return [[g] for g in names if g in integrated] + [list(part) for part in np.array_split(others, n)]


def logo(frame, kind, cols, weight, groups=None):
    """Out-of-GPU predictions for every trusted row."""
    def one(group):
        held = frame.GpuName.isin(group).to_numpy()
        return np.flatnonzero(held), fit_predict(kind, frame[~held], frame[held], cols, weight[~held])

    out = np.full((len(frame), 3), np.nan)
    for index, pred in joblib.Parallel(n_jobs=4)(joblib.delayed(one)(g) for g in groups or gpu_groups(frame)):
        out[index] = pred
    assert not np.isnan(out).any()
    return out


def kinds(frame):
    return np.where(frame.is_integrated == 1, "integrated",
                    np.where(frame.GpuName.map(lambda g: bool(MOBILE_GPU.search(g))), "laptop dedicated", "desktop"))


def errors(frame, pred):
    err = pd.Series(np.abs(pred[:, 1] - frame.y.to_numpy()))
    kind, gpu = kinds(frame), frame.GpuName.to_numpy()
    out = {}
    for name in ["all", "integrated", "laptop dedicated", "desktop"]:
        m = np.ones(len(frame), bool) if name == "all" else kind == name
        out[name] = {"rows": int(m.sum()), "gpus": int(pd.Series(gpu[m]).nunique()),
                     "mae": round(float(err[m].mean()), 3),
                     "per_gpu_mae": round(float(err[m].groupby(gpu[m]).mean().mean()), 3)}
    return out


# ---------------------------------------------------------------- calibration
def weighted_quantile(values, weights, q):
    order = np.argsort(values)
    cum = np.cumsum(weights[order]) - 0.5 * weights[order]
    return float(np.interp(q, cum / weights.sum(), values[order]))


def calibrate(frame, pred, rows, truth, tail):
    """Offsets for the group of each GPU, learned from the OTHER GPUs (cross-fitted), and their coverage.

    offsets: add to the low guess / high guess. Each GPU has equal weight. tail: share left outside on each side.
    """
    gpu = frame.GpuName.to_numpy()[rows]
    code = pd.factorize(gpu)[0]
    integrated = frame.is_integrated.to_numpy()[rows] == 1
    weight = 1.0 / np.bincount(code)[code]
    low, high = np.zeros(len(rows)), np.zeros(len(rows))
    for flag in (False, True):
        group = np.flatnonzero(integrated == flag)
        if not len(group):
            continue
        for column, q, out in [(0, tail[int(flag)], low), (2, 1 - tail[int(flag)], high)]:
            residual = truth[group] - pred[rows[group], column]
            order = np.argsort(residual, kind="stable")                # sorted once per group
            value, w, who = residual[order], weight[group][order], code[group][order]
            for name in np.unique(who):
                other = who != name
                cum = np.cumsum(w[other]) - 0.5 * w[other]
                out[code == name] = np.interp(q, cum / w[other].sum(), value[other])
    lo, hi = pred[rows, 0] + low, pred[rows, 2] + high
    inside = (truth >= lo) & (truth <= hi)
    report = {}
    for label, m in [("all", np.ones(len(rows), bool)), ("integrated", integrated), ("dedicated", ~integrated)]:
        per = pd.Series(inside[m]).groupby(gpu[m]).mean()
        report[label] = {"inside": round(float(inside[m].mean()), 3), "inside_per_gpu": round(float(per.mean()), 3),
                         "worst_gpu": round(float(per.min()), 3),
                         "below_low": round(float((truth < lo)[m].mean()), 3),
                         "median_high_over_low": round(float(np.median((np.expm1(hi[m]) + 1) / (np.expm1(lo[m]) + 1))), 2)}
    return report


def widen_until_honest(frame, pred, rows, truth):
    """Shrink the tails (widen the range) until cross-fitted coverage reaches the target, per group."""
    tail = {0: 0.10, 1: 0.10}
    for _ in range(40):
        report = calibrate(frame, pred, rows, truth, tail)
        short = [i for i, name in [(0, "dedicated"), (1, "integrated")]
                 if min(report[name]["inside"], report[name]["inside_per_gpu"]) < TARGET_COVERAGE and tail[i] > 0.004]
        if not short:
            break
        for i in short:
            tail[i] = round(tail[i] - 0.0025, 4)
    return tail, report


def final_offsets(frame, pred, rows, truth, tail):
    gpu = frame.GpuName.to_numpy()[rows]
    integrated = frame.is_integrated.to_numpy()[rows] == 1
    weight = 1.0 / pd.Series(gpu).map(pd.Series(gpu).value_counts()).to_numpy()
    out = {}
    for i, name in [(0, "dedicated"), (1, "integrated")]:
        m = integrated == bool(i)
        out[name] = {"lo": weighted_quantile((truth - pred[rows, 0])[m], weight[m], tail[i]),
                     "hi": weighted_quantile((truth - pred[rows, 2])[m], weight[m], 1 - tail[i])}
    return out


# ---------------------------------------------------------------- unseen games
def unseen_games(frame, rows, truth):
    """Leave one game out: can requirements replace the game's name?"""
    linked = sorted(frame.game_key[frame.min_gpu.notna() | frame.min_ram.notna()].unique())
    cols_req = HARDWARE + REQ
    weight = np.ones(len(frame))
    preds = {"requirements": np.zeros(len(frame)), "ignore game": np.zeros(len(frame))}
    for game in linked:
        held = (frame.game_key == game).to_numpy()
        preds["requirements"][held] = fit_predict("boost", frame[~held & frame.game_key.isin(linked)], frame[held],
                                                  cols_req, weight[~held & frame.game_key.isin(linked)])[:, 1]
        preds["ignore game"][held] = fit_predict("boost", frame[~held], frame[held], HARDWARE, weight[~held])[:, 1]
    games = {}
    for game in linked:
        m = (frame.game_key == game).to_numpy()
        games[game] = {name: round(float(np.abs(p[m] - frame.y[m]).mean()), 3) for name, p in preds.items()}
        games[game]["bias_requirements"] = round(float((preds["requirements"][m] - frame.y[m]).mean()), 3)
    mean = {name: round(float(np.mean([games[g][name] for g in linked])), 3) for name in preds}
    # range: offsets from the OTHER games' errors, checked on the held-out game
    p = preds["requirements"]
    game_of = frame.game_key.to_numpy()[rows]
    in_linked = np.isin(game_of, linked)
    cover, ratio = {}, []
    for game in linked:
        other, own = in_linked & (game_of != game), game_of == game
        lo, hi = np.quantile(truth[other] - p[rows][other], [0.1, 0.9])
        r = truth[own] - p[rows][own]
        cover[game] = round(float(((r >= lo) & (r <= hi)).mean()), 3)
        ratio.append(float(np.exp(hi - lo)))
    good = sum(games[g]["requirements"] <= 0.30 for g in linked)
    gain = 1 - mean["requirements"] / mean["ignore game"]
    return {"linked_games": linked, "per_game": games, "mean_mae": mean, "coverage_per_game": cover,
            "median_high_over_low": round(float(np.median(ratio)), 2), "games_at_or_below_0.30": int(good),
            "gain_over_ignoring_game": round(float(gain), 3),
            "passes": bool(gain >= 0.15 and good > len(linked) / 2)}


# ---------------------------------------------------------------- runs
def old_recipe_frames():
    """The old model's inputs for the same trusted setups (and every other setup, as it was trained)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_leakage
    return eval_leakage


def compare():
    frame, reqs, games = load()
    rows, truth = individual_measurements(frame)
    low_conf = frame.low_confidence.to_numpy()
    print(f"{len(frame)} trusted rows, {len(rows)} individual measurements, games with requirements: {sorted(reqs)}")
    result = {"rows": len(frame), "measurements": len(rows), "requirements": reqs, "training_sets": {}, "models": {}}

    for name, w in [("trusted without low_confidence", 0.0), ("low_confidence x0.25", 0.25),
                    ("low_confidence x0.5", 0.5), ("low_confidence x1", 1.0)]:
        pred = logo(frame, "boost_monotone", FEATURES, np.where(low_conf, w, 1.0))
        result["training_sets"][name] = errors(frame, pred)
        print(name, json.dumps(result["training_sets"][name]), flush=True)
    best_set = min(result["training_sets"], key=lambda k: (result["training_sets"][k]["integrated"]["per_gpu_mae"]
                                                           + result["training_sets"][k]["all"]["per_gpu_mae"]))
    w = {"trusted without low_confidence": 0.0, "low_confidence x0.25": 0.25,
         "low_confidence x0.5": 0.5, "low_confidence x1": 1.0}[best_set]
    result["chosen_training_set"], result["low_confidence_weight"] = best_set, w
    weight = np.where(low_conf, w, 1.0)

    for kind in ["boost", "boost_monotone", "forest", "quantile"]:
        pred = logo(frame, kind, FEATURES, weight)
        tail, report = widen_until_honest(frame, pred, rows, truth)
        result["models"][kind] = {"errors": errors(frame, pred), "tail": tail, "coverage": report,
                                  "coverage_before_widening": calibrate(frame, pred, rows, truth, {0: .1, 1: .1})}
        np.save(CLEAN / f"v2_pred_{kind}.npy", pred)
        print(kind, json.dumps(result["models"][kind]), flush=True)

    old_and_unseen(result, frame, rows, truth, gpu_groups(frame))


def old_and_unseen(result, frame, rows, truth, groups):
    finish_old(result, frame, rows, truth, groups)
    result["unseen_games"] = unseen_games(frame, rows, truth)
    print("unseen", json.dumps(result["unseen_games"]))
    (CLEAN / "v2_eval.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


def resume(log_path, folds):
    """Finish a stopped run: reuse the one-GPU-out results in its log, test the rest on fewer GPU groups."""
    frame, reqs, games = load()
    rows, truth = individual_measurements(frame)
    result = {"rows": len(frame), "measurements": len(rows), "requirements": reqs, "training_sets": {}, "models": {}}
    weights = {"trusted without low_confidence": 0.0, "low_confidence x0.25": 0.25,
               "low_confidence x0.5": 0.5, "low_confidence x1": 1.0}
    for line in Path(log_path).read_text(encoding="utf-8", errors="replace").splitlines():
        name, _, body = line.partition(" {")
        if name in weights:
            result["training_sets"][name] = json.loads("{" + body)
    for line in Path(log_path).read_text(encoding="utf-8", errors="replace").splitlines():
        name, _, body = line.partition(" {")
        if name in ("boost", "boost_monotone", "forest"):
            result["models"][name] = {**json.loads("{" + body), "tested_on": "one GPU at a time"}
    assert len(result["training_sets"]) == 4 and len(result["models"]) == 3
    best = min(result["training_sets"], key=lambda k: (result["training_sets"][k]["integrated"]["per_gpu_mae"]
                                                       + result["training_sets"][k]["all"]["per_gpu_mae"]))
    w = weights[best]
    result["chosen_training_set"], result["low_confidence_weight"] = best, w
    weight = np.where(frame.low_confidence.to_numpy(), w, 1.0)
    groups = gpu_groups(frame, folds)
    result["groups"] = len(groups)
    # quantile (not run yet), and the three finished models again, so all share one test
    for kind in ["quantile", "boost", "boost_monotone", "forest"]:
        pred = logo(frame, kind, FEATURES, weight, groups)
        tail, report = widen_until_honest(frame, pred, rows, truth)
        entry = {"errors": errors(frame, pred), "tail": tail, "coverage": report,
                 "coverage_before_widening": calibrate(frame, pred, rows, truth, {0: .1, 1: .1})}
        if kind == "quantile":
            result["models"][kind] = {**entry, "tested_on": f"{len(groups)} GPU groups"}
            np.save(CLEAN / "v2_pred_quantile.npy", pred)
        else:
            result["models"][kind]["same_groups"] = entry
        print(kind, json.dumps(entry), flush=True)
    old_and_unseen(result, frame, rows, truth, groups)


def finish_old(result, frame, rows, truth, groups):
    # "before": the old recipe (old spec features, trained on every row), same held-out trusted rows
    old = old_recipe_frames()
    df, cols = old.load()
    index = pd.MultiIndex.from_arrays([frame.CpuName, frame.GpuName, frame.game_key,
                                       frame.setting.astype(int).map({v: k for k, v in SETTING.items()}),
                                       frame.resolution.astype(int)])

    def one(group):
        held = df.GpuName.isin(group)
        test = df[held & (df.label == "TRUSTED")]
        return pd.Series(old.fit_predict(df[~held], test, cols), index=pd.MultiIndex.from_frame(test[KEY]))

    series = pd.concat(joblib.Parallel(n_jobs=4)(joblib.delayed(one)(g) for g in groups))
    point = series.reindex(index).to_numpy()
    assert not np.isnan(point).any()
    pred = np.column_stack([point, point, point])
    offsets = json.loads((ROOT / "models/range_offsets_by_group.json").read_text())
    fixed = json.loads((ROOT / "models/range_offsets.json").read_text())
    integ = frame.is_integrated.to_numpy()[rows] == 1
    lo = np.where(integ, min(fixed["lo"], offsets["integrated"]["lo"]), min(fixed["lo"], offsets["dedicated"]["lo"]))
    hi = np.where(integ, max(fixed["hi"], offsets["integrated"]["hi"]), max(fixed["hi"], offsets["dedicated"]["hi"]))
    inside = (truth >= point[rows] + lo) & (truth <= point[rows] + hi)
    gpu = frame.GpuName.to_numpy()[rows]
    result["old"] = {"errors": errors(frame, pred), "coverage": {
        n: {"inside": round(float(inside[m].mean()), 3),
            "inside_per_gpu": round(float(pd.Series(inside[m]).groupby(gpu[m]).mean().mean()), 3),
            "worst_gpu": round(float(pd.Series(inside[m]).groupby(gpu[m]).mean().min()), 3)}
        for n, m in [("all", np.ones(len(rows), bool)), ("integrated", integ), ("dedicated", ~integ)]}}
    print("old", json.dumps(result["old"]))



def save(kind):
    frame, reqs, games = load()
    rows, truth = individual_measurements(frame)
    result = json.loads((CLEAN / "v2_eval.json").read_text(encoding="utf-8"))
    w = result["low_confidence_weight"]
    weight = np.where(frame.low_confidence, w, 1.0)
    keep = weight > 0
    x, y = frame.loc[keep, FEATURES], frame.y[keep]
    if kind == "quantile":
        models = [make(kind, FEATURES, q).fit(x, y, sample_weight=weight[keep]) for q in (0.1, 0.5, 0.9)]
    else:
        models = [make(kind, FEATURES).fit(x, y, sample_weight=weight[keep])]
    pred = np.load(CLEAN / f"v2_pred_{kind}.npy")
    offsets = final_offsets(frame, pred, rows, truth, {int(k): v for k, v in result["models"][kind]["tail"].items()})

    cursor = connect().cursor()
    # the aliases, not the FPS rows: a card whose rows were all rejected (HD 520) still has a score
    gpu = query(cursor, "SELECT DISTINCT a.alias_name AS gpu_name, g.g3d_mark, g.vram_mb FROM dbo.gpu_aliases a "
                        "JOIN dbo.gpus g ON g.gpu_id = a.gpu_id")
    cpu = query(cursor, "SELECT DISTINCT m.cpu_name, c.score_median, c.score_low, c.score_high "
                        "FROM dbo.fps_measurements m JOIN dbo.cpus c ON c.cpu_id = m.cpu_id")
    extra = json.loads((ROOT / "models/laptop_cpus.json").read_text())["cpus"]
    more = []
    for name in extra:
        found = cursor.execute("SELECT TOP 1 score_median, score_low, score_high FROM dbo.cpus WHERE name_key = ? "
                               "ORDER BY run_count DESC", name.lower()).fetchone()
        if found:
            more.append((name, *found))
    cpu = pd.concat([cpu, pd.DataFrame(more, columns=cpu.columns)]).drop_duplicates("cpu_name")
    OUT.mkdir(parents=True, exist_ok=True)
    joblib.dump({"kind": kind, "models": models, "offsets": offsets, "features": FEATURES, "games": games,
                 "requirements": reqs, "low_confidence_weight": w,
                 "gpus": {r.gpu_name: (float(r.g3d_mark) if pd.notna(r.g3d_mark) else None,
                                       float(r.vram_mb) if pd.notna(r.vram_mb) else None) for r in gpu.itertuples()},
                 "cpus": {r.cpu_name: (float(r.score_median), float(r.score_low), float(r.score_high))
                          for r in cpu.itertuples()}}, OUT / "model.joblib", compress=3)
    ram = {k: {"minimum": v.get("min_ram"), "recommended": v.get("rec_ram")} for k, v in reqs.items()}
    ram = {k: {a: (None if b is None or b != b else b) for a, b in v.items()} for k, v in ram.items()}
    (ROOT / "models/game_ram.json").write_text(json.dumps(
        {"note": "RAM from each game's Steam store requirements. Used only as a warning rule, never by the model.",
         "games": ram}, indent=2) + "\n", encoding="utf-8")
    print(f"saved {kind}: {len(x)} rows, offsets {offsets}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["save"]:
        save(sys.argv[2])
    elif sys.argv[1:2] == ["resume"]:
        resume(sys.argv[2], int(sys.argv[3]))
    else:
        compare()

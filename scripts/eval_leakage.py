"""Leakage checks on the saved split, and leave-one-GPU-out (LOGO) error. Reads only; writes data/clean/.

The model recipe is the production one (notebooks 03/04): median impute + one-hot, HistGradientBoostingRegressor
(100 trees, lr 0.1) on log1p(FPS). Preprocessing is fitted inside every fold. Two training sets are compared:
  all      every setup, as the live model was trained
  trusted  TRUSTED setups only (the training rule of EpicRigData)
Each held-out GPU is scored on its own rows; "trusted rows" means only its TRUSTED rows are scored.
Run: python -I scripts/eval_leakage.py            (full LOGO, several minutes)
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
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from src.features import add_structural_flags  # noqa: E402

CLEAN = ROOT / "data" / "clean"
KEY = ["CpuName", "GpuName", "GameName", "GameSetting", "GameResolution"]
MOBILE = re.compile(r"Mobile|Max-Q|\d{3,4}M[X]?\b|\bM\d{3,4}\b|\bGo\b|\bMX\d{3}\b")


def load():
    df = pd.read_csv(ROOT / "data/processed/fps_42737_agg.csv")
    labels = pd.read_csv(ROOT / "scratch/quality/fps_row_labels.csv", usecols=KEY + ["label"])
    n = len(df)
    df = df.merge(labels, on=KEY, how="left", validate="one_to_one")
    assert len(df) == n and df["label"].notna().all()
    df = add_structural_flags(df)
    cols = json.loads((ROOT / "data/processed/input_columns.json").read_text())
    for c in cols["cat_cols"]:
        df[c] = df[c].astype(object)
    df["y"] = np.log1p(df["FPS"])
    integrated = set(json.loads((ROOT / "models/igpu_names.json").read_text())["names"])
    df["kind"] = np.where(df.GpuName.isin(integrated), "integrated",
                          np.where(df.GpuName.str.contains(MOBILE), "laptop dedicated", "desktop"))
    return df, cols


def fit_predict(train, test, cols):
    pre = ColumnTransformer([
        ("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)), ("scale", StandardScaler())]),
         cols["num_cols"]),
        ("cat", Pipeline([("impute", SimpleImputer(strategy="constant", fill_value="unknown")),
                          ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), cols["cat_cols"])],
        sparse_threshold=0)
    inputs = cols["num_cols"] + cols["cat_cols"]
    model = HistGradientBoostingRegressor(random_state=42, early_stopping=False, max_iter=100, learning_rate=0.1)
    model.fit(pre.fit_transform(train[inputs]), train["y"])
    return model.predict(pre.transform(test[inputs]))


def one_gpu(df, cols, gpu):
    held = df.GpuName == gpu
    rest, test = df[~held], df[held]
    out = test[["GpuName", "GameName", "kind", "label", "y"]].copy()
    out["pred_all"] = fit_predict(rest, test, cols)
    trusted = rest[rest.label == "TRUSTED"]
    out["pred_trusted"] = fit_predict(trusted, test, cols)
    group = ["GameName", "GameSetting", "GameResolution"]     # baseline: ignore the hardware
    base = trusted.groupby(group)["y"].mean().rename("base")
    out["pred_base"] = test[group].join(base, on=group)["base"].fillna(trusted["y"].mean()).to_numpy()
    return out


def summarise(res, rows_name, mask):
    table = []
    for kind in ["integrated", "laptop dedicated", "desktop"]:
        r = res[mask & (res.kind == kind)]
        if not len(r):
            continue
        row = {"scored": rows_name, "kind": kind, "gpus": r.GpuName.nunique(), "rows": len(r)}
        for name in ["all", "trusted", "base"]:
            err = (r[f"pred_{name}"] - r.y).abs()
            row[f"mae_{name}"] = round(err.mean(), 3)
            row[f"per_gpu_{name}"] = round(err.groupby(r.GpuName).mean().mean(), 3)
        row["median_abs_fps_err_all"] = round((np.expm1(r.pred_all) - np.expm1(r.y)).abs().median(), 1)
        row["over_estimate_all"] = round((r.pred_all - r.y).mean(), 3)
        table.append(row)
    return table


def split_checks(df, cols):
    splits = json.loads((ROOT / "data/processed/gpu_splits.json").read_text())
    part = {g: s for s, names in splits.items() for g in names}
    df = df.assign(split=df.GpuName.map(part))
    out = {"gpu_names_in_train_and_test": len(set(splits["train"]) & set(splits["test"])),
           "gpu_names_in_train_and_cv": len(set(splits["train"]) & set(splits["cv"])),
           "games_in_train": df[df.split == "train"].GameName.nunique(),
           "games_in_test": df[df.split == "test"].GameName.nunique(),
           "setups_duplicated_across_splits": int(df.groupby(KEY).split.nunique().gt(1).sum())}
    spec = [c for c in df.columns if c.startswith("Gpu") and c != "GpuName"]
    sig = df.drop_duplicates("GpuName").set_index("GpuName")[spec].astype(object).fillna("?").astype(str).agg("|".join, axis=1)
    train_sigs = set(sig.loc[splits["train"] + splits["cv"]])
    twins = [g for g in splits["test"] if sig.loc[g] in train_sigs]
    test = df[df.split == "test"].copy()
    saved = joblib.load(ROOT / "models/model.joblib")
    pre = joblib.load(ROOT / "models/preprocessor.joblib")
    test["err"] = np.abs(saved.predict(pre.transform(test[cols["num_cols"] + cols["cat_cols"]])) - test.y)
    out.update({"test_gpus_with_identical_specs_in_train_or_cv": twins,
                "test_rows_of_those_gpus": int(test.GpuName.isin(twins).sum()),
                "saved_model_test_mae": round(test.err.mean(), 4),
                "saved_model_test_mae_without_twins": round(test[~test.GpuName.isin(twins)].err.mean(), 4),
                "saved_model_test_mae_trusted_rows": round(test[test.label == "TRUSTED"].err.mean(), 4),
                "saved_model_test_mae_by_kind": test.groupby("kind").err.mean().round(3).to_dict(),
                "test_rows_by_kind": test.kind.value_counts().to_dict(),
                "test_integrated_gpus": sorted(test[test.kind == "integrated"].GpuName.unique())})
    # a game the model has never seen: leave one game out, scored on the saved test GPUs only
    errs = {}
    for game in sorted(df.GameName.unique()):
        train = df[(df.split == "train") & (df.GameName != game)]
        held = df[(df.split == "test") & (df.GameName == game)]
        errs[game] = float(np.abs(fit_predict(train, held, cols) - held.y).mean())
    seen = df[df.split == "train"]
    out["unseen_game_and_unseen_gpu_mae"] = round(float(np.mean(list(errs.values()))), 3)
    out["seen_game_unseen_gpu_mae"] = round(float(np.abs(fit_predict(seen, test, cols) - test.y).mean()), 3)
    return out


def main():
    df, cols = load()
    checks = split_checks(df, cols)
    print(json.dumps(checks, indent=1))
    (CLEAN / "leakage_checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    gpus = sorted(df.GpuName.unique())
    print(f"LOGO over {len(gpus)} GPUs ...", flush=True)
    res = pd.concat(joblib.Parallel(n_jobs=4)(joblib.delayed(one_gpu)(df, cols, g) for g in gpus))
    table = pd.DataFrame(summarise(res, "all rows", res.y.notna()) + summarise(res, "trusted rows", res.label == "TRUSTED"))
    table.to_csv(CLEAN / "logo_summary.csv", index=False)
    print(table.to_string(index=False))
    ig = res[res.kind == "integrated"]
    per = ig.assign(err=(ig.pred_all - ig.y).abs(), signed=ig.pred_all - ig.y).groupby("GpuName").agg(
        rows=("err", "size"), trusted=("label", lambda s: int((s == "TRUSTED").sum())), mae=("err", "mean"), signed=("signed", "mean"))
    per.round(3).sort_values("rows", ascending=False).to_csv(CLEAN / "logo_integrated_by_gpu.csv")
    print(per.round(2).sort_values("rows", ascending=False).to_string())


if __name__ == "__main__":
    main()

"""Can requirements replace measurements? Leave one GAME out on the 15 measured games. Bars: docs/EVALUATION_PLAN.md.

Main model: log FPS = hardware part (boosting, learned without the held-out game) + game part (ridge on requirement scores).
Everything that is chosen (inputs, strength, range) is chosen inside the other 14 games.
Run: python -I scripts/eval_steam_estimate.py       -> data/clean/steam_estimate_eval.json      (about 2 minutes)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_v2 as t  # noqa: E402  (first: it limits the number of threads)
import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from build_requirement_index import cpu_keys, finder, gpu_keys, table  # noqa: E402

HARD = t.HARDWARE
CHOICES = [(), ("min_gpu",), ("min_gpu", "rec_gpu"), ("min_gpu", "min_ram"), ("min_gpu", "year"),
           ("min_gpu", "rec_gpu", "min_ram", "year"), ("min_gpu", "rec_gpu", "min_cpu", "min_ram", "rec_ram", "year")]
STRENGTHS = (0.3, 1.0, 3.0, 10.0)
REFERENCE = {"gpu": "NVIDIA GeForce GTX 1060 6 GB 9Gbps", "cpu": "Intel Core i5-7600K", "resolution": 1080, "setting": "high"}


def requirement_table():
    """One row per measured game: log scores and RAM. From the site's requirement index, or the hand-made file."""
    cursor = t.connect().cursor()
    games = t.query(cursor, "SELECT game_key, release_year AS year, min_gpu, min_cpu, min_ram, rec_gpu, rec_cpu, rec_ram "
                            "FROM dbo.requirement_index WHERE game_key IS NOT NULL").astype({"game_key": str})
    gpu_of = finder(table(cursor.execute("SELECT name, g3d_mark FROM dbo.gpus WHERE g3d_mark IS NOT NULL AND "
                                         "ISNULL(is_phone_soc, 0) = 0 ORDER BY LEN(name), g3d_mark DESC").fetchall(), gpu_keys))
    cpu_of = finder(table(cursor.execute("SELECT name, score_median FROM dbo.cpus ORDER BY run_count DESC").fetchall(), cpu_keys))
    manual = pd.read_csv(t.ROOT / "data/game_requirements_manual.csv", keep_default_na=False)
    rows = []
    for r in manual.itertuples():
        if r.game_key in set(games.game_key):
            continue
        number = lambda v: float(v) if v != "" else np.nan  # noqa: E731
        rows.append({"game_key": r.game_key, "year": r.year, "min_gpu": gpu_of(r.min_gpu)[1], "min_cpu": cpu_of(r.min_cpu)[1],
                     "min_ram": number(r.min_ram_gb), "rec_gpu": gpu_of(r.rec_gpu)[1], "rec_cpu": cpu_of(r.rec_cpu)[1],
                     "rec_ram": number(r.rec_ram_gb)})
    games = pd.concat([games, pd.DataFrame(rows)], ignore_index=True).set_index("game_key").astype(float)
    games[[c for c in games if c != "year"]] = np.log(games[[c for c in games if c != "year"]])
    return games.sort_index()


def ridge(train, effect, new, columns, strength):
    """Game effect predicted from standardised requirements; a missing value counts as average."""
    if not columns:
        return np.full(len(new), effect.mean())
    a, b = train[list(columns)].to_numpy(float), new[list(columns)].to_numpy(float)
    mean = np.nanmean(a, axis=0)
    spread = np.nanstd(a, axis=0)
    spread[spread == 0] = 1.0
    a, b = np.nan_to_num((a - mean) / spread), np.nan_to_num((b - mean) / spread)
    weights = np.linalg.solve(a.T @ a + strength * np.eye(a.shape[1]), a.T @ (effect - effect.mean()))
    return effect.mean() + b @ weights


def hardware_part(frame, weight):
    """(model, effect per game). Two rounds: fit the hardware on y minus the game's effect, then the effects again."""
    effect = frame.y.groupby(frame.game_key).mean()
    for _ in range(2):
        model = t.make("boost_monotone", HARD).fit(frame[HARD], frame.y - frame.game_key.map(effect), sample_weight=weight)
        effect = (frame.y - model.predict(frame[HARD])).groupby(frame.game_key).mean()
    return model, effect


def choose(games, effect):
    """Inputs and strength with the smallest left-one-out error on these games, and those left-out predictions."""
    best = None
    for columns in CHOICES:
        for strength in STRENGTHS if columns else (1.0,):
            guess = np.array([ridge(games.drop(g), effect.drop(g), games.loc[[g]], columns, strength)[0] for g in games.index])
            error = float(np.abs(guess - effect.to_numpy()).mean())
            if best is None or error < best[0] - 1e-9:
                best = (error, columns, strength, pd.Series(guess, games.index))
    return best


def equal_weight_quantiles(residual, game, levels):
    order = np.argsort(residual)
    weight = (1.0 / pd.Series(game).map(pd.Series(game).value_counts()).to_numpy())[order]
    cum = np.cumsum(weight) - 0.5 * weight
    return np.interp(levels, cum / weight.sum(), residual[order])


def one_game(held, frame, games, rows, truth, reference):
    """Everything for one held-out game, using only the other 14."""
    keep = (frame.game_key != held).to_numpy()
    weight = np.where(frame.low_confidence, 0.5, 1.0)
    model, effect = hardware_part(frame[keep], weight[keep])
    others = games.drop(held)
    effect = effect.reindex(others.index)
    _, columns, strength, left_out = choose(others, effect)
    guess = ridge(others, effect, games.loc[[held]], columns, strength)[0]
    base = model.predict(frame[HARD])
    learn, own = keep[rows], ~keep[rows]
    key = frame.game_key.to_numpy()[rows]
    residual = truth[learn] - base[rows][learn] - left_out.reindex(key[learn]).to_numpy()
    low, high = equal_weight_quantiles(residual, key[learn], [0.1, 0.9])
    error = truth[own] - base[rows][own] - guess
    integrated = frame.is_integrated.to_numpy()[rows][own] == 1
    inside = (error >= low) & (error <= high)
    # for comparison: the earlier model (boosting with requirement inputs), and no game information
    with_req = frame.join(games, on="game_key", rsuffix="_new")
    names = HARD + ["g_" + c for c in games]
    for c in games:
        with_req["g_" + c] = frame.game_key.map(games[c])
    earlier = t.make("boost", names).fit(with_req.loc[keep, names], frame.y[keep], sample_weight=weight[keep])
    y = frame.y.to_numpy()[~keep]
    return {"game": held, "inputs": list(columns), "strength": strength, "bias": float(np.mean(base[~keep] + guess - y)),
            "error": float(np.abs(base[~keep] + guess - y).mean()),
            "error_ignoring_game": float(np.abs(base[~keep] + effect.mean() - y).mean()),
            "error_earlier_model": float(np.abs(earlier.predict(with_req.loc[~keep, names]) - y).mean()),
            "coverage": float(inside.mean()), "width": float(np.exp(high - low)),
            "coverage_integrated": float(inside[integrated].mean()) if integrated.any() else None,
            "results_integrated": int(integrated.sum()),
            "reference_fps": float(np.expm1(model.predict(reference)[0] + guess))}


def save_tier_model(games, effect, reference):
    """The same recipe on all 15 games, for scripts/build_requirement_index.py. Private: built from benchmark scores."""
    _, columns, strength, _ = choose(games, effect)
    columns = list(columns)
    probe = games[columns].mean().to_frame().T
    middle = float(ridge(games, effect, probe, columns, strength)[0])
    slope = {}
    for c in columns:
        step = probe.copy()
        step[c] += 1.0
        slope[c] = float(ridge(games, effect, step, columns, strength)[0]) - middle
    (t.OUT / "tier.json").write_text(json.dumps({
        "note": "log1p FPS on the reference PC = middle + sum(slope * (log requirement - mean)). Light >= 120, Medium >= 70.",
        "middle": middle + float(reference), "mean": {c: float(probe[c].iloc[0]) for c in columns}, "slope": slope,
        "tested_range": {c: [float(games[c].min()), float(games[c].max())] for c in columns}}, indent=2), encoding="utf-8")
    print("tier model:", columns, strength, slope)


def tier(fps):
    return "Light" if fps >= 120 else "Medium" if fps >= 70 else "Heavy"


def main():
    frame, _, _ = t.load()
    rows, truth = t.individual_measurements(frame)
    games = requirement_table()
    assert len(games) == 15 and set(games.index) == set(frame.game_key), sorted(games.index)
    same = frame[(frame.GpuName == REFERENCE["gpu"]) & (frame.CpuName == REFERENCE["cpu"])]
    assert len(same), "the reference PC is not in the data"
    reference = same.iloc[[0]][HARD].copy()
    reference["resolution"], reference["setting"] = 1080, t.SETTING["high"]
    results = joblib.Parallel(n_jobs=4)(joblib.delayed(one_game)(g, frame, games, rows, truth, reference) for g in games.index)

    d = pd.DataFrame(results).set_index("game")
    model, effect = hardware_part(frame, np.where(frame.low_confidence, 0.5, 1.0))
    d["true_reference_fps"] = np.expm1(model.predict(reference)[0] + effect.reindex(d.index))
    d["tier"], d["true_tier"] = d.reference_fps.map(tier), d.true_reference_fps.map(tier)
    right = int((d.tier == d.true_tier).sum())
    common = int(d.true_tier.value_counts().max())
    opposite = int(((d.tier + d.true_tier) == "LightHeavy").sum() + ((d.tier + d.true_tier) == "HeavyLight").sum())
    integrated = d.coverage_integrated.dropna()
    checks = {"1 mean coverage >= 75%": bool(d.coverage.mean() >= .75), "2 worst game >= 50%": bool(d.coverage.min() >= .5),
              "3 median width < 4": bool(d.width.median() < 4), "4 integrated coverage >= 75%": bool(integrated.mean() >= .75)}
    tier_checks = {"right >= 11 of 15": right >= 11, "no Light/Heavy mix-up": opposite == 0,
                   "3 better than the most common tier": right >= common + 3}
    summary = {"mean_error": d.error.mean(), "mean_error_ignoring_game": d.error_ignoring_game.mean(),
               "mean_error_earlier_model": d.error_earlier_model.mean(), "mean_coverage": d.coverage.mean(),
               "worst_coverage": d.coverage.min(), "median_width": d.width.median(), "integrated_mean_coverage": integrated.mean(),
               "integrated_games": len(integrated), "tier_right": right, "tier_most_common": common, "tier_opposite": opposite}
    if all(tier_checks.values()):
        save_tier_model(games, effect.reindex(games.index), model.predict(reference)[0])
    summary = {k: round(float(v), 3) for k, v in summary.items()}
    print(np.exp(games.drop(columns="year")).round(0).assign(year=games.year).to_string())
    print(d.drop(columns=["inputs"]).round(2).to_string())
    print(d.inputs.map(lambda x: "+".join(x) or "none").to_string())
    print(json.dumps({"summary": summary, "estimate": checks, "tier": tier_checks}, indent=1))
    (t.CLEAN / "steam_estimate_eval.json").write_text(json.dumps(
        {"summary": summary, "estimate_checks": checks, "estimate_passes": all(checks.values()), "tier_checks": tier_checks,
         "tier_passes": all(tier_checks.values()), "games": d.reset_index().to_dict("records")}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

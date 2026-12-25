"""Train and test a candidate full-coverage model on the second cleaning. The live model (models/full/) is never touched.

    python -X utf8 -I scripts/clean_new_data_v2.py     # first
    python -X utf8 -I scripts/train_full_v2.py cv      # old and new data, same held-out videos, inside the training part
    python -X utf8 -I scripts/train_full_v2.py save    # the candidate -> data/clean/full_v2/candidate.joblib
    python -X utf8 -I scripts/train_full_v2.py test    # live model and candidate on the locked videos

Weights are chosen with "cv" only. The locked videos were opened once before, for the live model.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import train_full as v1  # noqa: E402  (sets the number of threads first)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy.sparse as sp  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402

from src.features_full import CPU_COLS, base_features, known_features  # noqa: E402

DATA = ROOT / "data" / "clean" / "full_v2"
CANDIDATE = DATA / "candidate.joblib"
KINDS = ["clean", "repaired", "unknown value", "two results", "unconfirmed card"]


def rows():
    d = pd.read_csv(DATA / "measurements.csv", low_memory=False)
    d["y"] = np.log1p(d.avg_fps.astype(float))
    d["laptop"], d["built_in"] = d.laptop.astype(bool), d.built_in.astype(bool)
    d["kind"] = np.select([d.quality == "unusable", d.quality == "clean", d.quality == "repaired", d.gpu_unsure | (d.why == "no video as proof"),
                           d.two_results], ["unusable", "clean", "repaired", "unconfirmed card", "two results"], "unknown value")
    d["old"] = d.was_trusted.astype(bool)
    # Never used by either model, with every value known: a small extra test nobody has looked at.
    g = d.groupby("link").agg(old=("old", "any"), locked=("locked", "any"))
    unseen = d.link.map(~g.old & ~g.locked)
    d["fresh"] = d.link.isin(d.link[unseen & (d.quality == "repaired")])
    return d


def copies_of(d, test):
    """Rows that show a result of the test part again: never in training. The same card, game, resolution and FPS, and either the
    same 1% low or the same processor (one FPS value alone is often the same by chance)."""
    out = pd.Series(False, index=d.index)
    for card in ("gpu", "gpu_in_data"):
        key = d[card].fillna("") + "|" + d.game + "|" + d.resolution_in_data + "|" + d.avg_fps.astype(str) + "|"
        low = key + d.fps_1_low.astype(str)
        out |= low.isin(low[test & d.fps_1_low.notna()]) | (key + d.cpu_in_data.fillna("")).isin((key + d.cpu_in_data.fillna(""))[test])
    return out


def game_weights(d, base, w):
    h = base[["gpu_score", "cpu_score", "resolution", "setting", "laptop", "built_in"]]
    h = (((h - h.mean()) / h.std()).fillna(0) * 30).to_numpy()              # an unknown value counts as the average
    codes, names = pd.factorize(d.game, sort=True)
    onehot = sp.csr_matrix((np.ones(len(d)), (np.arange(len(d)), codes)))
    model = Ridge(alpha=8.0, solver="sparse_cg").fit(sp.hstack([sp.csr_matrix(h), onehot]).tocsr(), d.y, sample_weight=w)
    return pd.Series(model.coef_[h.shape[1]:], index=names)


def fit(x, y, w):
    model = HistGradientBoostingRegressor(
        loss="absolute_error", max_iter=160, learning_rate=0.1, max_leaf_nodes=40, min_samples_leaf=15, l2_regularization=1.0,
        categorical_features=[c for c in ("game", "gpu") if c in x], monotonic_cst=[v1.RISES.get(c, 0) for c in x], random_state=0)
    return model.fit(x, y, sample_weight=w)


def weights(d, table, copies=0.0):
    return d.kind.map(table).fillna(0.0).to_numpy() / d.copies.to_numpy() ** copies


def predict_held_out(d, base, w, case, seed=1, folds=4):
    """Middle estimates for the held-out rows of every fold. w: weight per row, 0 = not used."""
    group = {"known": d.link, "new card": d.gpu.fillna(""), "new game": d.game}[case]
    where, out = v1.folds(group, folds, seed), np.full(len(d), np.nan)

    def one(k):
        test = (where == k) & d.old.to_numpy()
        train = (where != k) & (w > 0) & ~copies_of(d, test).to_numpy()
        # a video on both sides would give the answer away
        a, b, t = base[train], base[test], d[train]
        if case != "new game":
            weight, (g, c) = game_weights(t, a, w[train]), v1.codes(t)
            a, b = known_features(a, t, weight, g, c), known_features(b, d[test], weight, g, c)
            if case == "new card":
                a, b = a.drop(columns="gpu"), b.drop(columns="gpu")
        out[test] = fit(a, t.y, w[train]).predict(b)

    list(v1.SIDE_BY_SIDE.map(one, range(folds)))
    return out


def score(d, middle):
    e = v1.percent(middle, d.y)
    return f"median error {np.median(e):5.2f}%  within 20% {np.mean(e <= 20):5.1%}  mean log error {np.abs(middle - d.y).mean():.4f}"


def difference(d, a, b, n=1000):
    """b minus a, median % error, with a 95% interval from drawing whole videos again."""
    ea, eb = v1.percent(a, d.y).to_numpy(), v1.percent(b, d.y).to_numpy()
    places = list(d.reset_index(drop=True).groupby("link").indices.values())
    rng, out = np.random.default_rng(0), []
    for _ in range(n):
        i = np.concatenate([places[k] for k in rng.integers(0, len(places), len(places))])
        out.append(np.median(eb[i]) - np.median(ea[i]))
    return np.median(eb) - np.median(ea), *np.percentile(out, [2.5, 97.5])


# variants tried by "cv": weight per kind of row, power of 1/copies
OLD = "old"
VARIANTS = {
    "clean + repaired": ((1, 1, 0, 0, 0), 0), "+ unknown value 1": ((1, 1, 1, 0, 0), 0), "+ unknown value .5": ((1, 1, .5, 0, 0), 0),
    "+ unknown value .25": ((1, 1, .25, 0, 0), 0), "+ .5 .5 0": ((1, 1, .5, .5, 0), 0), "all .5 .5 .2": ((1, 1, .5, .5, .2), 0),
    "all 1 1 1": ((1, 1, 1, 1, 1), 0), "all .5 .5 .2, copies": ((1, 1, .5, .5, .2), .5),
    "clean + repaired, copies": ((1, 1, 0, 0, 0), .5), "all .2 .3 .1, copies": ((1, 1, .2, .3, .1), .5)}


def cv(names, case="known", seed=1):
    d = rows()
    d = d[~d.locked & ~d.fresh].reset_index(drop=True)
    d = d[~d.quality.eq("unusable")].reset_index(drop=True)
    pages, _ = v1.store_pages(sorted(d.game.unique()))
    base, t = base_features(d, pages), d.old.to_numpy()
    before = predict_held_out(d, base, d.old.astype(float).to_numpy(), case, seed)
    print(f"[{case}, folds {seed}] test rows {t.sum()}, videos {d.video[t].nunique()}")
    print(f"  {'old data':24} {int(t.sum()):6} rows  {score(d[t], before[t])}", flush=True)
    for name in names:
        table, copies = VARIANTS[name]
        w = weights(d, dict(zip(KINDS, table)), copies)
        after = predict_held_out(d, base, w, case, seed)
        print(f"  {name:24} {int((w > 0).sum()):6} rows  {score(d[t], after[t])}  change {'%+.2f (%+.2f to %+.2f)' % difference(d[t], before[t], after[t])}", flush=True)


CHOSEN = "all .5 .5 .2, copies"


# ---------------------------------------------------------------- the candidate
def training():
    """Rows the candidate may learn from: not locked, not in the small extra test, and no copy of a result in either."""
    d = rows()
    aside = d.locked | d.fresh
    d = d[~aside & ~copies_of(d, aside) & (d.quality != "unusable")].reset_index(drop=True)
    table, copies = VARIANTS[CHOSEN]
    d["w"] = weights(d, dict(zip(KINDS, table)), copies)
    d["counts"] = d.kind.isin(["clean", "repaired", "unknown value"])     # videos whose card we are sure of
    d["old"] = d.quality.isin(["clean", "repaired"])                      # errors are measured on complete rows only
    return d


def calibrate(d, base, middle):
    """As in train_full.py: every complete row is judged with errors and counts learned on other videos."""
    from backend import full_model
    error, parts, full = (d.y - middle).abs(), v1.folds(d.link, 4, 7), d.old.to_numpy()
    looks, counts = [], []
    for k in range(4):
        here, rest = (parts == k) & full, (parts != k) & full
        videos = v1.count_videos(d[(parts != k) & d.counts])
        looks.append(full_model.error_inputs(d[here], base[here], middle[here], v1.typical_error(error[rest], d.game[rest]),
                                             v1.typical_error(error[rest], d.gpu[rest]), videos))
        pair = videos["pair"].reindex(pd.MultiIndex.from_arrays([d.gpu[here], d.game[here]])).fillna(0).to_numpy()
        counts.append(pd.DataFrame({"game": d.game[here].map(videos["game"]).fillna(0), "card": d.gpu[here].map(videos["gpu"]).fillna(0),
                                    "pair": pair}, index=d.index[here]))
    t = d.index[full]
    looks, counts, part = pd.concat(looks).loc[t], pd.concat(counts).loc[t], pd.Series(parts, index=d.index)[t]
    expected = pd.Series(0.0, index=t)
    for k in range(4):
        expected[part == k] = v1.fit_error(looks[part != k], error[t][part != k]).predict(looks[part == k])
    expected = expected.clip(lower=0.03)
    limits = v1.set_limits(expected.to_numpy(), v1.percent(middle[t], d.y[t]).to_numpy(), {k: counts[k].to_numpy() for k in counts})
    return v1.fit_error(looks, error[t]), limits, expected, full_model.levels(expected, counts.game, counts.card, counts.pair, limits)


def save():
    import joblib

    from backend import full_model
    from clean_new_data import score_tables
    from src.features_full import is_built_in, is_laptop_cpu, is_laptop_gpu
    d = training()
    w, t = d.w.to_numpy(), d.old.to_numpy()
    pages, steam = v1.store_pages(sorted(d.game.unique()))
    base = base_features(d, pages)
    print(f"{len(d)} training rows: {d.kind.value_counts().to_dict()}, {d.video.nunique()} videos, {d.game.nunique()} games, {d.gpu.nunique()} cards")
    held = {case: pd.Series(predict_held_out(d, base, w, case, seed), index=d.index) for case, seed in (("known", 1), ("new card", 2), ("new game", 3))}
    middle = held["known"]
    error_model, limits, expected, level = calibrate(d, base, middle)
    c = d[t]
    offsets = v1.known_ranges(c, middle[t], expected, level)
    for name in full_model.LEVELS:
        print(f"  {name:7} {(level == name).sum():6} rows  error {v1.percent(middle[t], c.y)[level == name].median():.1f}%")
    for case, key in (("new card", "gpu"), ("new game", "game")):
        r = (c.y - held[case][t])[base.min_gpu[t].notna() if case == "new game" else slice(None)]
        k, b = c.loc[r.index, key], c.loc[r.index, "built_in"]
        share = 1 / np.sqrt(k.map(k.value_counts()))
        x, y = v1.spread(r[~b], 1.0, share[~b]), v1.spread(r[b], 1.0, share[b])
        offsets |= {(case, "low", 0.0): x, (case, "low", 1.0): (min(x[0], y[0]), max(x[1], y[1]))}
    c = c.assign(same=c.gpu + "|" + c.cpu + "|" + c.game + "|" + c.resolution.astype(str) + "|" + c.avg_fps.astype(str))
    v1_both = v1.new_ranges(c.reset_index(drop=True), base[t].reset_index(drop=True), "new both")
    offsets |= v1_both

    error = (c.y - middle[t]).abs()
    game_error, weight, (g, k) = v1.typical_error(error, c.game), game_weights(d, base, w), v1.codes(d)
    full = known_features(base, d, weight, g, k)
    final = dict(zip(("known", "new_card", "new_game"), v1.SIDE_BY_SIDE.map(lambda x: fit(x, d.y, w), (full, full.drop(columns="gpu"), base))))
    # A card or game counts as measured only with at least one complete row. Incomplete rows alone (GT 710: one video without
    # its processor) must not switch off the "too weak" and "new card" rules.
    weight = weight[weight.index.isin(c.game)]
    videos = v1.count_videos(d[d.counts])
    videos["gpu"] = videos["gpu"][videos["gpu"].index.isin(c.gpu)]
    cards, cpus = score_tables()
    cards = cards[~cards.is_phone_soc.astype(bool)]
    known = cards.index.isin(d.gpu)
    cards = pd.DataFrame({"name": cards.name, "g3d": cards.g3d_mark.astype(float), "vram_mb": cards.vram_mb.astype(float),
                          "laptop": np.where(known, cards.index.map(is_laptop_gpu), cards.is_mobile.astype(bool) | cards.index.map(is_laptop_gpu)),
                          "built_in": np.where(known, cards.index.map(is_built_in), cards.igpu_guess.astype(bool) | cards.index.map(is_built_in))})
    vega = d[(d.gpu == full_model.VEGA_7) & d.g3d.notna()].drop_duplicates("cpu").set_index("cpu").g3d
    cards.loc[full_model.VEGA_7] = {"name": "AMD Radeon Vega 7 (built-in)", "g3d": float(vega.median()), "vram_mb": np.nan, "laptop": False, "built_in": True}
    cpus = cpus.dropna(subset=CPU_COLS)
    measured = c.groupby("gpu").g3d.agg(["median", "size"])
    bundle = {"kind": "full", "models": {**final, "error": error_model}, "weakest_score": float(c.g3d.min()),
              "solid_score": float(measured["median"][measured["size"] >= 100].min()), "limits": limits, "offsets": offsets, "game_weight": weight,
              "game_codes": g, "gpu_codes": k, "game_error": game_error, "card_error": v1.typical_error(error, c.gpu), "videos": videos,
              "store": pages, "steam": steam, "unstable": sorted(game_error[game_error > v1.UNSTABLE].index), "vega_7_scores": vega.to_dict(),
              "cards": cards, "cpus": cpus[["name", *CPU_COLS]].assign(laptop=cpus.index.map(is_laptop_cpu))}
    joblib.dump(bundle, CANDIDATE, compress=3)
    print("No number for:", bundle["unstable"], "\nSaved", CANDIDATE.relative_to(ROOT))


# ---------------------------------------------------------------- live model against candidate, on videos neither has seen
def test():
    import json

    from backend import full_model
    live, new = full_model.load(v1.MODEL), full_model.load(CANDIDATE)
    result = {}

    def compare(title, d):
        a, b = full_model.estimate(live, d), full_model.estimate(new, d)
        both = (a.confidence != "none") & (b.confidence != "none")
        print(f"== {title}: {len(d)} rows, {d.video.nunique()} videos; no estimate: live {(a.confidence == 'none').sum()}, candidate {(b.confidence == 'none').sum()}")

        def show(name, here):
            here = here & both
            if here.sum() < 20:
                return
            r, x, y = d[here], a[here], b[here]
            old, cand = v1.line(r, x.low, x.middle, x.high), v1.line(r, y.low, y.middle, y.high)
            gap = difference(r, x.middle, y.middle)
            result[f"{title}, {name}"] = {"live": old, "candidate": cand, "change": [round(float(v), 2) for v in gap]}
            print(f"  {name:22} {old['rows']:5} rows {old['videos']:4} videos | error {old['error']:5.1f}% -> {cand['error']:5.1f}%  ({gap[1]:+.1f} to {gap[2]:+.1f}) | "
                  f"within 20% {old['within_20']}% -> {cand['within_20']}% | range holds {old['range_holds']}% -> {cand['range_holds']}% | top/bottom {old['range_top_over_bottom']} -> {cand['range_top_over_bottom']}")

        from src.features_full import is_laptop_gpu
        laptop = d.gpu.map(is_laptop_gpu)
        few = pd.Series(a.pair_videos.to_numpy() < 3, index=d.index)
        show("all", pd.Series(True, index=d.index))
        for name, here in (("desktop", ~laptop & ~d.built_in), ("laptop", laptop), ("built-in", d.built_in), ("budget cards", d.g3d < 13000),
                           ("under 3 videos before", few), ("3 or more before", ~few)):
            show(name, here)
        for level in full_model.LEVELS:
            x, y = a.confidence == level, b.confidence == level
            if x.sum() and y.sum():
                print(f"  {level:7} live {x.sum():5} rows {np.median(v1.percent(a.middle, d.y)[x]):5.1f}% | candidate {y.sum():5} rows {np.median(v1.percent(b.middle, d.y)[y]):5.1f}%")

    compare("Locked videos", v1.measurements(locked=True))
    d = rows()
    extra = d[(d.locked | d.fresh) & ~d.old & (d.quality == "repaired")].reset_index(drop=True)
    compare("Repaired rows neither model has seen", extra)
    (DATA / "test_result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["cv"]:
        cv(sys.argv[4:] or list(VARIANTS), *([sys.argv[2], int(sys.argv[3])] if len(sys.argv) > 3 else []))
    elif sys.argv[1:] in (["save"], ["test"]):
        save() if sys.argv[1] == "save" else test()
    else:
        sys.exit(__doc__)

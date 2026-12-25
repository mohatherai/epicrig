"""Train and test the full-coverage model. The current models (models/model.joblib, models/v2/) are never touched.

    python -I scripts/clean_new_data.py         # first: the clean copy and the locked videos
    python -I scripts/train_full.py save        # train, set confidence and ranges -> models/full/model.joblib (about 1 minute)
    python -I scripts/train_full.py test        # before/after on the locked videos -> data/clean/full/test_result.json

"save" never sees a locked video. Confidence and ranges come from videos, cards and games held out inside the training part.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"           # independent fits run side by side instead

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy.sparse as sp  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from backend import full_model  # noqa: E402
from src.features_full import CPU_COLS, SETTINGS, STORE, base_features, is_built_in, is_laptop_cpu, is_laptop_gpu, known_features  # noqa: E402

DATA, MODEL = ROOT / "data" / "clean" / "full", ROOT / "models" / "full" / "model.joblib"
# FPS can only rise with better hardware and fall with more pixels or higher settings.
RISES = {"gpu_score": 1, "cpu_score": 1, "resolution": -1, "setting": -1}
RANGE_HOLDS = 0.82                 # aim a little above the 78% we ask for
HIGH_ERROR, MEDIUM_ERROR = 11.5, 17.5     # median % error the levels are cut at, below the accepted 13 and 19
SIDE_BY_SIDE = ThreadPoolExecutor(3)
UNSTABLE = 0.45                    # a game whose typical error (log) is above this gets no number
# Steam's name for a game when it differs from ours.
STEAM_NAMES = {"Rainbow Six Siege": "Tom Clancy's Rainbow Six Siege X", "Hitman 3": "HITMAN World of Assassination",
               "Civilization VI": "Sid Meier's Civilization VI", "Uncharted: Legacy of Thieves": "UNCHARTED: Legacy of Thieves Collection",
               "Clair Obscur Expedition 33": "Clair Obscur: Expedition 33", "Kingdom Come Deliverance 2": "Kingdom Come: Deliverance II",
               "Resident Evil 4 Remake": "Resident Evil 4"}


# ---------------------------------------------------------------- data
def measurements(locked):
    """Trusted rows. Results that also appear in a locked video are removed from the training part."""
    d = pd.read_csv(DATA / "measurements.csv", low_memory=False)
    d = d[d.trusted].copy()
    d["built_in"] = d.gpu.map(is_built_in)
    d["same"] = pd.factorize(d.gpu + "|" + d.cpu + "|" + d.game + "|" + d.resolution.astype(str) + "|" + d.preset + "|" + d.avg_fps.astype(str))[0]
    d["y"] = np.log1p(d.avg_fps.astype(float))
    part = d[d.locked == locked]
    return part.reset_index(drop=True) if locked else part[~part.same.isin(d.same[d.locked])].reset_index(drop=True)


def plain(name):
    text = re.sub(r"[®™]|\(r\)|director.?s cut|complete edition|game of the year.*|goty.*|enhanced edition|remastered$", "", str(name).lower())
    return re.sub(r"[^a-z0-9]", "", text)


def store_pages(games):
    """(requirements by our game name, every other Steam game with requirements), from the database (only read)."""
    from db_run import connect
    cursor = connect().cursor()
    cursor.execute("SELECT steam_appid, name, release_year, reviews, min_gpu, min_cpu, min_ram, rec_gpu, rec_cpu, rec_ram FROM dbo.requirement_index")
    steam = pd.DataFrame.from_records([tuple(r) for r in cursor.fetchall()], columns=[c[0] for c in cursor.description])
    steam[[*STORE, "reviews"]] = steam[[*STORE, "reviews"]].apply(pd.to_numeric, errors="coerce").astype(float)
    steam = steam.sort_values(["reviews", "steam_appid"], ascending=[False, True])
    first = steam.assign(key=steam.name.map(plain)).drop_duplicates("key").set_index("key")
    mine = {g: plain(STEAM_NAMES.get(g, g)) for g in games}
    mine = {g: k for g, k in mine.items() if k in first.index}
    pages = first.loc[list(mine.values()), STORE].set_axis(list(mine))
    other = steam[~steam.steam_appid.isin(first.steam_appid.loc[list(mine.values())]) & steam.min_gpu.notna()]
    return pages, other.set_index("steam_appid")[["name", *STORE]]


# ---------------------------------------------------------------- fitting
def fit(x, y):
    return HistGradientBoostingRegressor(
        loss="absolute_error", max_iter=160, learning_rate=0.1, max_leaf_nodes=40, min_samples_leaf=15, l2_regularization=1.0,
        categorical_features=[c for c in ("game", "gpu") if c in x], monotonic_cst=[RISES.get(c, 0) for c in x], random_state=0).fit(x, y)


def fit_error(x, error):
    return HistGradientBoostingRegressor(loss="absolute_error", max_iter=120, learning_rate=0.06, max_leaf_nodes=8, min_samples_leaf=150,
                                         l2_regularization=5.0, random_state=0).fit(x, error)


def game_weights(d, base):
    """How heavy each game is on the same hardware; games with few rows are pulled towards the average."""
    h = base[["gpu_score", "cpu_score", "resolution", "setting", "laptop", "built_in"]]
    h = ((h - h.mean()) / h.std()).to_numpy() * 30             # x30: the pull is meant for the games, not for the hardware
    codes, names = pd.factorize(d.game, sort=True)
    onehot = sp.csr_matrix((np.ones(len(d)), (np.arange(len(d)), codes)))
    model = Ridge(alpha=8.0, solver="sparse_cg").fit(sp.hstack([sp.csr_matrix(h), onehot]).tocsr(), d.y)
    return pd.Series(model.coef_[h.shape[1]:], index=names)


def codes(d):
    cards = d.gpu.value_counts()
    return {g: i for i, g in enumerate(sorted(d.game.unique())[:250])}, {g: i for i, g in enumerate(cards[cards >= 15].index[:200])}


def folds(keys, n, seed):
    size = keys.value_counts().sort_index().sample(frac=1, random_state=seed).sort_values(ascending=False, kind="stable")
    load, where = np.zeros(n), {}
    for key, count in size.items():
        where[key] = int(load.argmin())
        load[where[key]] += count
    return keys.map(where).to_numpy()


def held_out(d, base, case):
    """Predictions for rows whose video, card, game, or card and game were not in training. NaN = not tested."""
    out = np.full(len(d), np.nan)
    by = {"known": [folds(d.link, 4, 1)], "new card": [folds(d.gpu, 4, 2)], "new game": [folds(d.game, 4, 3)],
          "new both": [folds(d.gpu, 3, 4), folds(d.game, 3, 5)]}[case]

    def one(k):
        test = np.logical_and.reduce([f == k for f in by])
        train = np.logical_and.reduce([f != k for f in by]) & ~d.same.isin(d.same[test]).to_numpy()
        a, b = base[train], base[test]
        if case in ("known", "new card"):
            weight, (g, c) = game_weights(d[train], a), codes(d[train])
            a, b = (known_features(x, d[m], weight, g, c) for x, m in ((a, train), (b, test)))
            if case == "new card":
                a, b = a.drop(columns="gpu"), b.drop(columns="gpu")
        out[test] = fit(a, d.y[train]).predict(b)

    list(SIDE_BY_SIDE.map(one, range(by[0].max() + 1)))
    return out


# ---------------------------------------------------------------- confidence and ranges
def typical_error(error, keys):
    """Median error per game or card, pulled towards the overall median when there are few rows."""
    g = error.groupby(keys).agg(["median", "size"])
    return (g["median"] * g["size"] + error.median() * 30) / (g["size"] + 30)


def count_videos(d):
    return {"game": d.groupby("game").link.nunique(), "gpu": d.groupby("gpu").link.nunique(),
            "pair": d.groupby(["gpu", "game"]).link.nunique()}


def percent(middle, y):
    return np.abs(np.expm1(middle) / np.expm1(y) - 1) * 100


def cut(expected, error, wanted):
    """The largest expected error at which the group's median % error is still the wanted one."""
    order = np.argsort(expected)
    values, sorted_error = np.asarray(expected)[order], np.asarray(error)[order]
    best = 0.0
    for n in range(300, len(values) + 1, max(len(values) // 200, 1)):
        if np.median(sorted_error[:n]) <= wanted:
            best = values[n - 1]
    return float(best)


def set_limits(expected, error, v):
    enough = (v["game"] >= 10) & (v["card"] >= 8) & (v["pair"] >= 3)
    high = cut(expected[enough], error[enough], HIGH_ERROR)
    rest = (v["game"] >= 10) & (v["card"] >= 5) & ~(enough & (expected <= high))
    return {"high": high, "medium": cut(expected[rest], error[rest], MEDIUM_ERROR)}


def spread(residual, width, weight=None):
    """(down, up): multiples of the width that hold RANGE_HOLDS of the results."""
    r = np.asarray(residual / width)
    w = np.ones(len(r)) if weight is None else np.asarray(weight)
    order = np.argsort(r)
    share = (np.cumsum(w[order]) - w[order] / 2) / w.sum()
    tail = (1 - RANGE_HOLDS) / 2
    return min(float(np.interp(tail, share, r[order])), 0.0), max(float(np.interp(1 - tail, share, r[order])), 0.0)


def calibrate(d, base, middle):
    """The error model, the limits between the levels, and the ranges, from predictions on held-out videos.

    Every row is judged with game and card errors learned on other videos, as in real use."""
    error, parts = (d.y - middle).abs(), folds(d.link, 4, 7)
    looks, counts = [], []
    for k in range(4):
        here, rest = parts == k, parts != k
        videos = count_videos(d[rest])
        looks.append(full_model.error_inputs(d[here], base[here], middle[here], typical_error(error[rest], d.game[rest]),
                                             typical_error(error[rest], d.gpu[rest]), videos))
        pairs = videos["pair"].reindex(pd.MultiIndex.from_arrays([d.gpu[here], d.game[here]])).fillna(0).to_numpy()
        counts.append(pd.DataFrame({"game": d.game[here].map(videos["game"]).fillna(0), "card": d.gpu[here].map(videos["gpu"]).fillna(0),
                                    "pair": pairs}, index=d.index[here]))
    looks, counts = pd.concat(looks).loc[d.index], pd.concat(counts).loc[d.index]
    expected = pd.Series(0.0, index=d.index)
    for k in range(4):
        expected[parts == k] = fit_error(looks[parts != k], error[parts != k]).predict(looks[parts == k])
    expected = expected.clip(lower=0.03)
    limits = set_limits(expected.to_numpy(), percent(middle, d.y).to_numpy(), {k: counts[k].to_numpy() for k in counts})
    level = full_model.levels(expected, counts.game, counts.card, counts.pair, limits)
    return fit_error(looks, error), limits, expected, level


def known_ranges(d, middle, expected, level):
    offsets, residual = {}, d.y - middle
    for name in full_model.LEVELS:
        here = level == name
        offsets["known", name, 0.0] = spread(residual[here & ~d.built_in], expected[here & ~d.built_in])
        chips = here & d.built_in if (here & d.built_in).sum() >= 150 else d.built_in
        # Built-in graphics never get a narrower range than other cards: few chips were tested.
        a, b = offsets["known", name, 0.0], spread(residual[chips], expected[chips])
        offsets["known", name, 1.0] = (min(a[0], b[0]), max(a[1], b[1]))
    return offsets


def new_ranges(d, base, case):
    """For a card or game we never saw. Each card (or game) counts by the root of its rows, so one card cannot decide."""
    middle = held_out(d, base, case)
    tested = ~np.isnan(middle) & (base.min_gpu.notna() if "card" not in case else True)
    r, t = (d.y - middle)[tested], d[tested]
    key = t.gpu if case == "new card" else t.game
    weight = 1 / np.sqrt(key.map(key.value_counts()))
    print(f"  {case:9} {tested.sum():6} rows  error {np.median(percent(middle[tested], t.y)):.1f}%")
    a = spread(r[~t.built_in], 1.0, weight[~t.built_in])
    b = spread(r[t.built_in], 1.0, weight[t.built_in])
    return {(case, "low", 0.0): a, (case, "low", 1.0): (min(a[0], b[0]), max(a[1], b[1]))}


# ---------------------------------------------------------------- save
def save():
    from clean_new_data import score_tables
    d = measurements(locked=False)
    pages, steam = store_pages(sorted(d.game.unique()))
    base = base_features(d, pages)
    print(f"{len(d)} training rows, {d.video.nunique()} videos, {d.game.nunique()} games, {d.gpu.nunique()} cards; "
          f"{len(pages)} games with a store page, {len(steam)} other Steam games")
    middle = pd.Series(held_out(d, base, "known"), index=d.index)
    error_model, limits, expected, level = calibrate(d, base, middle)
    offsets = known_ranges(d, middle, expected, level)
    print("Held out inside training:")
    for name in full_model.LEVELS:
        here = level == name
        down, up = np.array([offsets["known", name, float(b)] for b in d.built_in[here]]).T * expected[here].to_numpy()
        inside = (d.y[here] >= middle[here] + down) & (d.y[here] <= middle[here] + up)
        print(f"  {name:9} {here.sum():6} rows  error {percent(middle, d.y)[here].median():.1f}%  range holds {inside.mean():.0%}")
    for case in ("new card", "new game", "new both"):
        offsets |= new_ranges(d, base, case)

    error = (d.y - middle).abs()
    game_error = typical_error(error, d.game)
    weight, (g, c) = game_weights(d, base), codes(d)
    full = known_features(base, d, weight, g, c)
    cards, cpus = score_tables()
    cards = cards[~cards.is_phone_soc.astype(bool)]
    known = cards.index.isin(d.gpu)
    cards = pd.DataFrame({"name": cards.name, "g3d": cards.g3d_mark.astype(float), "vram_mb": cards.vram_mb.astype(float),
                          "laptop": np.where(known, cards.index.map(is_laptop_gpu), cards.is_mobile.astype(bool) | cards.index.map(is_laptop_gpu)),
                          "built_in": np.where(known, cards.index.map(is_built_in), cards.igpu_guess.astype(bool) | cards.index.map(is_built_in))})
    vega = d[d.gpu == full_model.VEGA_7].drop_duplicates("cpu").set_index("cpu").g3d
    cards.loc[full_model.VEGA_7] = {"name": "AMD Radeon Vega 7 (built-in)", "g3d": float(vega.median()), "vram_mb": np.nan, "laptop": False,
                                    "built_in": True}
    cpus = cpus.dropna(subset=CPU_COLS)
    final = dict(zip(("known", "new_card", "new_game"), SIDE_BY_SIDE.map(lambda x: fit(x, d.y), (full, full.drop(columns="gpu"), base))))
    measured = d.groupby("gpu").g3d.agg(["median", "size"])
    bundle = {"kind": "full", "models": {**final, "error": error_model},
              "weakest_score": float(d.g3d.min()), "solid_score": float(measured["median"][measured["size"] >= 100].min()),
              "limits": limits, "offsets": offsets, "game_weight": weight, "game_codes": g, "gpu_codes": c, "game_error": game_error,
              "card_error": typical_error(error, d.gpu), "videos": count_videos(d), "store": pages, "steam": steam,
              "unstable": sorted(game_error[(game_error > UNSTABLE)].index), "vega_7_scores": vega.to_dict(),
              "cards": cards, "cpus": cpus[["name", *CPU_COLS]].assign(laptop=cpus.index.map(is_laptop_cpu))}
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL, compress=3)
    print("Limits between the levels (expected log error):", {k: round(v, 3) for k, v in limits.items()}, "| no number for:", bundle["unstable"])
    print(f"Saved {MODEL.relative_to(ROOT)} ({MODEL.stat().st_size / 1e6:.1f} MB): {len(cards)} cards, {len(cpus)} processors")


# ---------------------------------------------------------------- the final test
CURRENT_GAMES = {"Apex Legends": "apexLegends", "ARK: Survival Evolved": "arkSurvivalEvolved", "Battlefield 1": "battlefield1",
                 "Call of Duty: Black Ops 4": "callOfDutyBlackOps4", "Counter-Strike: Global Offensive": "counterStrikeGlobalOffensive",
                 "Dota 2": "dota2", "Fortnite": "fortnite", "Grand Theft Auto V": "grandTheftAuto5", "League of Legends": "leagueOfLegends",
                 "Minecraft": "minecraft", "PUBG: Battlegrounds": "playerUnknownsBattlegrounds", "Rocket League": "rocketLeague", "Rust": "rust"}


def current_model(d):
    """(low, middle, high) of the model the site uses now, given the same scores. It also answers for cards the site does not list."""
    from src.features_v2 import features
    b = joblib.load(ROOT / "models" / "v2" / "model.joblib")
    names = {v: k for k, v in SETTINGS.items()}
    rows = pd.DataFrame({"game_key": d.game.map(CURRENT_GAMES), "gpu_name": d.gpu, "cpu_name": d.cpu, "resolution": d.resolution,
                         "setting": d.setting.map(names), "g3d_mark": d.g3d, "vram_mb": d.vram_mb, **{c: d[c] for c in CPU_COLS},
                         "gpu_is_integrated": d.built_in})
    x = features(rows, b["requirements"], b["games"])[b["features"]].assign(is_laptop=d.laptop.astype(float))
    low, mid, high = (m.predict(x) for m in b["models"][:3])
    kind = np.where(d.built_in, "integrated", "dedicated")
    wide = rows.game_key.map(b["game_extra"]).to_numpy()
    return (np.minimum(low + [b["offsets"][k]["lo"] for k in kind], mid) - wide, mid,
            np.maximum(high + [b["offsets"][k]["hi"] for k in kind], mid) + wide)


def line(rows, low, middle, high):
    error = percent(middle, rows.y)
    return {"rows": len(rows), "videos": int(rows.video.nunique()), "error": round(float(np.median(error)), 1),
            "within_20": round(float((error <= 20).mean() * 100)),
            "range_holds": round(float(((rows.y >= low) & (rows.y <= high)).mean() * 100)),
            "range_top_over_bottom": round(float(np.median(np.exp(high - low))), 2)}


def test():
    d = measurements(locked=True)
    bundle = full_model.load(MODEL)
    got = full_model.estimate(bundle, d)
    result = {}

    def show(name, here, old=None):
        if not here.any():
            return
        rows, g = d[here], got[here]
        result[name] = line(rows, g.low, g.middle, g.high) if old is None else line(rows, *(o[here] for o in old))
        r = result[name]
        print(f"{name:46} {r['rows']:6} rows {r['videos']:4} videos  error {r['error']:5.1f}%  within 20%: {r['within_20']:3}%  "
              f"range holds {r['range_holds']:3}%  top/bottom {r['range_top_over_bottom']}")

    given = got.confidence != "none"
    print(f"{len(d)} locked rows; no estimate for {(~given).sum()}")
    show("all", given)
    for level in full_model.LEVELS:
        show(level, got.confidence == level)
    kind = np.where(d.built_in, "built-in", np.where(d.gpu.map(is_laptop_gpu), "laptop", "desktop"))
    price = np.where(d.g3d < 13000, "budget", np.where(d.g3d < 23000, "mid-range", "high-end"))
    for p in ("budget", "mid-range", "high-end"):
        for k in ("desktop", "laptop", "built-in"):
            show(f"{p} {k}", given & (kind == k) & (price == p))
            for level in full_model.LEVELS:
                show(f"{p} {k}, {level}", (got.confidence == level) & (kind == k) & (price == p))
    shared = d.game.isin(CURRENT_GAMES) & d.resolution.isin([720, 1080, 1440])
    old = [pd.Series(np.nan, index=d.index) for _ in range(3)]
    for series, values in zip(old, current_model(d[shared])):
        series[shared] = values
    site = pd.Series(d.gpu.isin(site_cards()), index=d.index)
    for name, here in (("current site's games", shared), ("current site's games and cards", shared & site)):
        show(f"BEFORE {name}", here, old)
        show(f"BEFORE {name}, where the new one answers", here & given, old)
        show(f"AFTER  {name}", here & given)
    for game in CURRENT_GAMES:
        here = shared & (d.game == game)
        if here.sum() >= 20:
            show(f"BEFORE {game}", here, old)
            show(f"AFTER  {game}", here & given)
    (DATA / "test_result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


def site_cards():
    from clean_new_data import SAME_GPU, gpu_key
    b = joblib.load(ROOT / "models" / "v2" / "model.joblib")
    extra = {"gtx 1060 6gb 9gbps": "gtx 1060", "gtx 1070 gddr5x": "gtx 1070", "gtx 1080 11gbps": "gtx 1080"}
    keys = {gpu_key(name) for name, (score, _) in b["gpus"].items() if score is not None}
    return {extra.get(k, SAME_GPU.get(k, k)) for k in keys}


if __name__ == "__main__":
    if sys.argv[1:] not in (["save"], ["test"]):
        sys.exit(__doc__)
    save() if sys.argv[1] == "save" else test()

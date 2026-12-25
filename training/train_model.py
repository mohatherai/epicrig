"""Train the FPS model on the cleaned results and our own measurements. The model in use is never touched.

    python -X utf8 -I training/clean_results.py      # only when new_data/ changed
    python -X utf8 -I training/train_model.py save   # -> models/full/candidate.joblib (about 2 minutes)
    python -X utf8 -I training/train_model.py test   # the model in use and the candidate on the locked videos

"save" never sees a locked video. Confidence and ranges come from videos, cards and games held out inside the training part.
Never choose settings by looking at "test". How to use the candidate: training/README.md.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
from backend.config import MODEL_FOLDER  # noqa: E402  (sets one thread per fit before scikit-learn is loaded)
from backend.business import fps_estimator as fps  # noqa: E402
from backend.business.fps_features import CPU_SCORES, SETTINGS, STORE_PAGE, basic_inputs, inputs_of_error, inputs_of_known  # noqa: E402

import re  # noqa: E402

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy.sparse as sp  # noqa: E402
from names import is_built_in, is_laptop_cpu, is_laptop_gpu, read, score_tables, training_data  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402

DATA = ROOT / "data" / "clean" / "full_v2" / "measurements.csv"
LIVE, CANDIDATE = MODEL_FOLDER / "model.joblib", MODEL_FOLDER / "candidate.joblib"
LEVELS = ("high", "medium", "low")
# FPS can only rise with better hardware and fall with more pixels or higher settings.
RISES = {"gpu_score": 1, "cpu_score": 1, "resolution": -1, "setting": -1}
# How much a row counts, by what we know about it. Chosen on videos held out inside the training part, never on the locked ones.
# Our own measurement: ASSUMED, one careful setup counts like 20 results from videos. We have none yet to check this with.
WEIGHTS = {"clean": 1, "repaired": 1, "unknown value": .5, "two results": .5, "unconfirmed card": .2, "own measurement": 20}
RANGE_HOLDS = 0.82                 # aim a little above the 78% we ask for
HIGH_ERROR, MEDIUM_ERROR = 11.5, 17.5     # median % error the levels are cut at, below the accepted 13 and 19
UNSTABLE = 0.45                    # a game whose typical error (log) is above this gets no number
SIDE_BY_SIDE = ThreadPoolExecutor(3)
# Steam's name for a game when it differs from ours.
STEAM_NAMES = {"Rainbow Six Siege": "Tom Clancy's Rainbow Six Siege X", "Hitman 3": "HITMAN World of Assassination",
               "Civilization VI": "Sid Meier's Civilization VI", "Uncharted: Legacy of Thieves": "UNCHARTED: Legacy of Thieves Collection",
               "Clair Obscur Expedition 33": "Clair Obscur: Expedition 33", "Kingdom Come Deliverance 2": "Kingdom Come: Deliverance II",
               "Resident Evil 4 Remake": "Resident Evil 4"}


# ---------------------------------------------------------------- data
def rows():
    """Every cleaned result with its kind. complete: all its values are known. for_test: locked, or in the small extra test."""
    d = pd.read_csv(DATA, low_memory=False)
    d["y"] = np.log1p(d.avg_fps.astype(float))
    d["laptop"], d["built_in"] = d.laptop.astype(bool), d.built_in.astype(bool)
    d["kind"] = np.select([d.quality == "unusable", d.quality == "clean", d.quality == "repaired", d.gpu_unsure | (d.why == "no video as proof"),
                           d.two_results], ["unusable", "clean", "repaired", "unconfirmed card", "two results"], "unknown value")
    d["complete"] = d.quality.isin(["clean", "repaired"])
    # The extra test: videos the first cleaning left out completely, which no model has ever learned from.
    left_out = d.was_trusted.eq(False).groupby(d.link).transform("all") & ~d.locked.groupby(d.link).transform("any")
    d["for_test"] = d.locked | d.link.isin(d.link[left_out & (d.quality == "repaired")])
    return d


def own_rows(setups):
    """Our own measurements in the shape of the other rows. A laptop counts as one video."""
    d = setups.rename(columns={"is_builtin": "built_in"})
    d["link"] = d["video"] = "own: " + d.laptop_model
    d["laptop"], d["built_in"] = d.is_laptop | d.is_laptop_cpu, d.built_in | d.gpu.map(is_built_in)
    d["setting"], d["y"] = d.setting.map(SETTINGS).astype(float), np.log1p(d.avg_fps.astype(float))
    return d.assign(kind="own measurement", complete=True, copies=1)


def copies_of(d, test):
    """Rows that show a result of the test part again: never in training. The same card, game, resolution and FPS, and either the
    same 1% low or the same processor (one FPS value alone is often the same by chance)."""
    out = pd.Series(False, index=d.index)
    for card in ("gpu", "gpu_in_data"):
        key = d[card].fillna("") + "|" + d.game + "|" + d.resolution_in_data + "|" + d.avg_fps.astype(str) + "|"
        low, cpu = key + d.fps_1_low.astype(str), key + d.cpu_in_data.fillna("")
        out |= low.isin(low[test & d.fps_1_low.notna()]) | cpu.isin(cpu[test])
    return out


def training_rows(d, own):
    """What the model may learn from: nothing for a test, and no copy of a result in a test."""
    d = d[~d.for_test & ~copies_of(d, d.for_test) & (d.quality != "unusable")]
    if len(own):
        d = pd.concat([d, own_rows(own)])
        text = ["gpu_in_data", "cpu_in_data", "resolution_in_data"]
        d[text] = d[text].fillna("own measurement")
    d = d.reset_index(drop=True)
    d["w"] = d.kind.map(WEIGHTS).to_numpy() / d.copies.to_numpy() ** .5
    # Videos whose card we are sure of: only these count as "tests" of a card or game.
    d["counts"] = d.kind.isin(["clean", "repaired", "unknown value", "own measurement"])
    return d


def plain(name):
    text = re.sub(r"[®™]|\(r\)|director.?s cut|complete edition|game of the year.*|goty.*|enhanced edition|remastered$", "", str(name).lower())
    return re.sub(r"[^a-z0-9]", "", text)


def store_pages(games):
    """(requirements by our game name, every other Steam game with requirements)"""
    steam = read(training_data.store_pages)
    steam[[*STORE_PAGE, "reviews"]] = steam[[*STORE_PAGE, "reviews"]].astype(float)
    steam = steam.sort_values(["reviews", "steam_appid"], ascending=[False, True])
    first = steam.assign(key=steam.name.map(plain)).drop_duplicates("key").set_index("key")
    mine = {g: plain(STEAM_NAMES.get(g, g)) for g in games}
    mine = {g: k for g, k in mine.items() if k in first.index}
    pages = first.loc[list(mine.values()), STORE_PAGE].set_axis(list(mine))
    other = steam[~steam.steam_appid.isin(first.steam_appid.loc[list(mine.values())]) & steam.min_gpu.notna()]
    return pages, other.set_index("steam_appid")[["name", *STORE_PAGE]]


# ---------------------------------------------------------------- fitting
def fit(x, y, w=None):
    model = HistGradientBoostingRegressor(
        loss="absolute_error", max_iter=160, learning_rate=0.1, max_leaf_nodes=40, min_samples_leaf=15, l2_regularization=1.0,
        categorical_features=[c for c in ("game", "gpu") if c in x], monotonic_cst=[RISES.get(c, 0) for c in x], random_state=0)
    return model.fit(x, y, sample_weight=w)


def fit_error(x, error):
    return HistGradientBoostingRegressor(loss="absolute_error", max_iter=120, learning_rate=0.06, max_leaf_nodes=8, min_samples_leaf=150,
                                         l2_regularization=5.0, random_state=0).fit(x, error)


def what_is_known(d, basic, w):
    """How heavy each game is on the same hardware (games with few rows are pulled towards the average), and the codes of games and cards."""
    h = basic[["gpu_score", "cpu_score", "resolution", "setting", "laptop", "built_in"]]
    h = (((h - h.mean()) / h.std()).fillna(0) * 30).to_numpy()              # an unknown value counts as the average; x30: the pull is for games only
    codes, names = pd.factorize(d.game, sort=True)
    onehot = sp.csr_matrix((np.ones(len(d)), (np.arange(len(d)), codes)))
    model = Ridge(alpha=8.0, solver="sparse_cg").fit(sp.hstack([sp.csr_matrix(h), onehot]).tocsr(), d.y, sample_weight=w)
    cards = d.gpu.value_counts()
    return {"game_weight": pd.Series(model.coef_[h.shape[1]:], index=names),
            "game_codes": {g: i for i, g in enumerate(sorted(d.game.unique())[:250])},
            "gpu_codes": {g: i for i, g in enumerate(cards[cards >= 15].index[:200])}}


def folds(keys, n, seed):
    size = keys.value_counts().sort_index().sample(frac=1, random_state=seed).sort_values(ascending=False, kind="stable")
    load, where = np.zeros(n), {}
    for key, count in size.items():
        where[key] = int(load.argmin())
        load[where[key]] += count
    return keys.map(where).to_numpy()


def held_out(d, basic, case):
    """Middle estimates for complete rows whose video, card or game was not in training."""
    group, seed = {"known": (d.link, 1), "new card": (d.gpu.fillna(""), 2), "new game": (d.game, 3)}[case]
    where, w, out = folds(group, 4, seed), d.w.to_numpy(), np.full(len(d), np.nan)

    def one(k):
        test = (where == k) & d.complete.to_numpy()
        train = (where != k) & ~copies_of(d, test).to_numpy()
        a, b, t = basic[train], basic[test], d[train]
        if case != "new game":
            known = what_is_known(t, a, w[train])
            a, b = inputs_of_known(a, t, known), inputs_of_known(b, d[test], known)
            if case == "new card":
                a, b = a.drop(columns="gpu"), b.drop(columns="gpu")
        out[test] = fit(a, t.y, w[train]).predict(b)

    list(SIDE_BY_SIDE.map(one, range(4)))
    return pd.Series(out, index=d.index)


def held_out_both(d, basic):
    """The same for rows whose card and game were both not in training. d: complete rows only."""
    d, basic = d.reset_index(drop=True), basic.reset_index(drop=True)
    same = d.gpu + "|" + d.cpu + "|" + d.game + "|" + d.resolution.astype(str) + "|" + d.avg_fps.astype(str)
    card, game, out = folds(d.gpu, 3, 4), folds(d.game, 3, 5), np.full(len(d), np.nan)

    def one(k):
        test = (card == k) & (game == k)
        train = (card != k) & (game != k) & ~same.isin(same[test]).to_numpy()
        out[test] = fit(basic[train], d.y[train]).predict(basic[test])

    list(SIDE_BY_SIDE.map(one, range(3)))
    return d, basic, out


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


def wider(a, b):
    """Built-in graphics never get a narrower range than other cards: few chips were tested."""
    return min(a[0], b[0]), max(a[1], b[1])


def calibrate(d, basic, middle):
    """The error model, the limits between the levels, the expected errors and the levels.

    Every complete row is judged with errors and counts learned on other videos, as in real use."""
    error, parts, full = (d.y - middle).abs(), folds(d.link, 4, 7), d.complete.to_numpy()
    looks, counts = [], []
    for k in range(4):
        here, rest = (parts == k) & full, (parts != k) & full
        videos = count_videos(d[(parts != k) & d.counts])
        looks.append(inputs_of_error(d[here], basic[here], middle[here], {
            "videos": videos, "game_error": typical_error(error[rest], d.game[rest]), "card_error": typical_error(error[rest], d.gpu[rest])}))
        pair = videos["pair"].reindex(pd.MultiIndex.from_arrays([d.gpu[here], d.game[here]])).fillna(0).to_numpy()
        counts.append(pd.DataFrame({"game": d.game[here].map(videos["game"]).fillna(0), "card": d.gpu[here].map(videos["gpu"]).fillna(0),
                                    "pair": pair}, index=d.index[here]))
    t = d.index[full]
    looks, counts, part = pd.concat(looks).loc[t], pd.concat(counts).loc[t], pd.Series(parts, index=d.index)[t]
    expected = pd.Series(0.0, index=t)
    for k in range(4):
        expected[part == k] = fit_error(looks[part != k], error[t][part != k]).predict(looks[part == k])
    expected = expected.clip(lower=0.03)
    limits = set_limits(expected.to_numpy(), percent(middle[t], d.y[t]).to_numpy(), {k: counts[k].to_numpy() for k in counts})
    return fit_error(looks, error[t]), limits, expected, fps._confidence(expected, counts.game, counts.card, counts.pair, limits)


def ranges(d, basic, middle, expected, level):
    """{(case, level, built-in): (down, up)}. middle: by case. For new cards and games each one counts by the root of its rows."""
    c = d[d.complete]
    offsets, residual = {}, c.y - middle["known"][c.index]
    for name in LEVELS:
        here = level == name
        a = offsets["known", name, 0.0] = spread(residual[here & ~c.built_in], expected[here & ~c.built_in])
        chips = here & c.built_in if (here & c.built_in).sum() >= 150 else c.built_in
        offsets["known", name, 1.0] = wider(a, spread(residual[chips], expected[chips]))

    def add(case, residual, keys, built_in):
        share = 1 / np.sqrt(keys.map(keys.value_counts()))
        a = offsets[case, "low", 0.0] = spread(residual[~built_in], 1.0, share[~built_in])
        offsets[case, "low", 1.0] = wider(a, spread(residual[built_in], 1.0, share[built_in]))
    add("new card", c.y - middle["new card"][c.index], c.gpu, c.built_in)
    page = c[basic.min_gpu[c.index].notna()]
    add("new game", page.y - middle["new game"][page.index], page.game, page.built_in)
    b, inputs, both = held_out_both(c, basic.loc[c.index])
    tested = ~np.isnan(both) & inputs.min_gpu.notna()           # as in real use: a new game needs its store page
    add("new both", (b.y - both)[tested], b.game[tested], b.built_in[tested])
    return offsets


# ---------------------------------------------------------------- the candidate
def hardware(d):
    """The cards and processors the model can be asked about, and the score of "Vega 7" by processor."""
    cards, cpus = score_tables()
    cards = cards[~cards.is_phone_soc.astype(bool)]
    known = cards.index.isin(d.gpu)
    cards = pd.DataFrame({"name": cards.name, "g3d": cards.g3d_mark, "vram_mb": cards.vram_mb,
                          "laptop": np.where(known, cards.index.map(is_laptop_gpu), cards.is_mobile | cards.index.map(is_laptop_gpu)),
                          "built_in": np.where(known, cards.index.map(is_built_in), cards.igpu_guess | cards.index.map(is_built_in))})
    vega = d[(d.gpu == fps.VEGA_7) & d.g3d.notna()].drop_duplicates("cpu").set_index("cpu").g3d
    cards.loc[fps.VEGA_7] = {"name": "AMD Radeon Vega 7 (built-in)", "g3d": float(vega.median()), "vram_mb": np.nan, "laptop": False, "built_in": True}
    return cards, cpus[["name", *CPU_SCORES]].assign(laptop=cpus.index.map(is_laptop_cpu)), vega.to_dict()


def train(d):
    pages, steam = store_pages(sorted(d.game.unique()))
    basic, w = basic_inputs(d, pages), d.w.to_numpy()
    print(f"{len(d)} training rows: {d.kind.value_counts().to_dict()}, {d.video.nunique()} videos, {d.game.nunique()} games, {d.gpu.nunique()} cards")
    middle = {case: held_out(d, basic, case) for case in ("known", "new card", "new game")}
    error_model, limits, expected, level = calibrate(d, basic, middle["known"])
    c = d[d.complete]
    for name in LEVELS:
        print(f"  {name:7} {(level == name).sum():6} rows  error {percent(middle['known'][c.index], c.y)[level == name].median():.1f}%")
    offsets = ranges(d, basic, middle, expected, level)
    error, known = (c.y - middle["known"][c.index]).abs(), what_is_known(d, basic, w)
    full = inputs_of_known(basic, d, known)
    final = dict(zip(("known", "new_card", "new_game"), SIDE_BY_SIDE.map(lambda x: fit(x, d.y, w), (full, full.drop(columns="gpu"), basic))))
    # A card or game counts as measured only with at least one complete row. Incomplete rows alone (GT 710: one video without
    # its processor) must not switch off the "too weak" and "new card" rules.
    weight = known["game_weight"][known["game_weight"].index.isin(c.game)]
    videos = count_videos(d[d.counts])
    videos["gpu"] = videos["gpu"][videos["gpu"].index.isin(c.gpu)]
    cards, cpus, vega = hardware(d)
    measured, game_error = c.groupby("gpu").g3d.agg(["median", "size"]), typical_error(error, c.game)
    return {"kind": "full", "models": {**final, "error": error_model}, "weakest_score": float(c.g3d.min()),
            "solid_score": float(measured["median"][measured["size"] >= 100].min()), "limits": limits, "offsets": offsets, "game_weight": weight,
            "game_codes": known["game_codes"], "gpu_codes": known["gpu_codes"], "game_error": game_error, "card_error": typical_error(error, c.gpu),
            "videos": videos, "store": pages, "steam": steam, "unstable": sorted(game_error[game_error > UNSTABLE].index), "vega_7_scores": vega,
            "cards": cards, "cpus": cpus}


def save():
    model = train(training_rows(rows(), read(training_data.own_setups)))
    joblib.dump(model, CANDIDATE, compress=3)
    print("No number for:", model["unstable"], "\nSaved", CANDIDATE.relative_to(ROOT), "- the site still uses the old model")


# ---------------------------------------------------------------- the model in use against the candidate
def difference(d, a, b, n=1000):
    """b minus a, median % error, with a 95% interval from drawing whole videos again."""
    ea, eb = percent(a, d.y).to_numpy(), percent(b, d.y).to_numpy()
    places = list(d.reset_index(drop=True).groupby("link").indices.values())
    rng, out = np.random.default_rng(0), []
    for _ in range(n):
        i = np.concatenate([places[k] for k in rng.integers(0, len(places), len(places))])
        out.append(np.median(eb[i]) - np.median(ea[i]))
    return np.median(eb) - np.median(ea), *np.percentile(out, [2.5, 97.5])


def compare(title, d, live, new):
    a, b = (fps.estimate(m, d).set_axis(d.index) for m in (live, new))
    both = (a.confidence != "none") & (b.confidence != "none")
    print(f"== {title}: {len(d)} rows, {d.video.nunique()} videos; no estimate: in use {(a.confidence == 'none').sum()}, "
          f"candidate {(b.confidence == 'none').sum()}")
    laptop = d.gpu.map(is_laptop_gpu)
    for name, here in (("all", both), ("desktop", ~laptop & ~d.built_in), ("laptop", laptop), ("built-in", d.built_in), ("budget cards", d.g3d < 13000)):
        here = here & both
        if here.sum() < 20:
            continue
        r, x, y = d[here], a[here], b[here]
        shown = [f"{np.median(percent(e.middle, r.y)):5.1f}% (range holds {((r.y >= e.low) & (r.y <= e.high)).mean():.0%})" for e in (x, y)]
        change = "%+.1f (%+.1f to %+.1f)" % difference(r, x.middle, y.middle)
        print(f"  {name:13} {len(r):6} rows | error {shown[0]} -> {shown[1]} | change {change}")


def test():
    if not CANDIDATE.exists():
        sys.exit('There is no candidate. Run "save" first.')
    live, new, d = joblib.load(LIVE), joblib.load(CANDIDATE), rows()
    for title, here in (("Locked videos", d.locked), ("Extra test: videos no model has learned from", d.for_test & ~d.locked)):
        compare(title, d[here & d.complete].reset_index(drop=True), live, new)
    own = read(training_data.own_setups)
    if len(own):
        d = own_rows(own)
        a, b = (np.expm1(fps.estimate(m, d)[["low", "middle", "high"]]) for m in (live, new))
        print("== Our own measurements (the candidate has learned from them, so only the model in use is a fair test)")
        for i, r in enumerate(d.itertuples()):
            print(f"  {r.laptop_model} | {r.game} {r.resolution}p: measured {r.avg_fps:.0f} | in use {a.middle[i]:.0f} ({a.low[i]:.0f} to {a.high[i]:.0f}) "
                  f"| candidate {b.middle[i]:.0f}")


if __name__ == "__main__":
    if sys.argv[1:] not in (["save"], ["test"]):
        sys.exit(__doc__)
    save() if sys.argv[1] == "save" else test()

"""The full-coverage model: an FPS range with a confidence level for every game and graphics card we can say anything about.

Off by default. EPICRIG_FULL_MODEL=on adds the /api/v1/full routes (backend/api_full.py) and connects the pages
(backend/api_full_site.py).
Trained by scripts/train_full.py. models/full/ holds PassMark scores and is git-ignored.
"""
import re

import joblib
import numpy as np
import pandas as pd

from src.features_full import CPU_COLS, SETTINGS, base_features, known_features

LEVELS = ("high", "medium", "low")
RESOLUTIONS = (720, 1080, 1440, 2160)
ERROR_INPUTS = ["game_error", "card_error", "game_videos", "card_videos", "pair_videos", "gpu_score", "laptop", "built_in",
                "resolution", "setting", "middle"]
VEGA_7 = "vega 7"                      # the graphics part of a processor: its score depends on the processor


def load(path):
    return joblib.load(path)


# ---------------------------------------------------------------- the calculation
def error_inputs(rows, base, middle, game_error, card_error, videos):
    """What the error model looks at: how well this game and card were predicted before, and how many videos show them."""
    pairs = pd.MultiIndex.from_arrays([rows.gpu, rows.game])
    f = pd.DataFrame({"game_error": rows.game.map(game_error), "card_error": rows.gpu.map(card_error),
                      "game_videos": rows.game.map(videos["game"]), "card_videos": rows.gpu.map(videos["gpu"]),
                      "pair_videos": videos["pair"].reindex(pairs).to_numpy()}, index=rows.index).astype(float)
    for col in ("game_videos", "card_videos", "pair_videos"):
        f[col] = np.log1p(f[col].fillna(0))
    for col in ("gpu_score", "laptop", "built_in", "resolution", "setting"):
        f[col] = base[col]
    f["middle"] = middle
    return f[ERROR_INPUTS]


def levels(expected, videos_game, videos_card, videos_pair, limits):
    """high / medium / low from the expected error, and never high or medium on a handful of videos."""
    high = (expected <= limits["high"]) & (videos_game >= 10) & (videos_card >= 8) & (videos_pair >= 3)
    medium = (expected <= limits["medium"]) & (videos_game >= 10) & (videos_card >= 5)
    return np.where(high, "high", np.where(medium, "medium", "low"))


def estimate(bundle, rows):
    """rows: gpu, cpu, game, resolution, setting, g3d, vram_mb, the CPU_COLS, laptop, built_in.

    Returns low, middle, high (log1p FPS), confidence, case and the video counts. confidence "none" = no estimate."""
    rows = rows.reset_index(drop=True)
    base = base_features(rows, bundle["store"])
    known_game, known_card = rows.game.isin(bundle["game_weight"].index), rows.gpu.isin(bundle["videos"]["gpu"].index)
    has_page = base.min_gpu.notna()
    case = np.select([known_game & known_card, known_game, has_page & known_card, has_page],
                     ["known", "new card", "new game", "new both"], "no data")
    out = pd.DataFrame({"case": case, "confidence": "low", "low": np.nan, "middle": np.nan, "high": np.nan}, index=rows.index)
    videos = bundle["videos"]
    out["game_videos"] = rows.game.map(videos["game"]).fillna(0).astype(int)
    out["card_videos"] = rows.gpu.map(videos["gpu"]).fillna(0).astype(int)
    out["pair_videos"] = videos["pair"].reindex(pd.MultiIndex.from_arrays([rows.gpu, rows.game])).fillna(0).astype(int).to_numpy()

    extra = known_features(base, rows, bundle["game_weight"], bundle["game_codes"], bundle["gpu_codes"])
    for name, model, inputs in (("known", "known", extra), ("new card", "new_card", extra.drop(columns="gpu")),
                                ("new game", "new_game", base), ("new both", "new_game", base)):
        here = out["case"] == name
        if here.any():
            out.loc[here, "middle"] = bundle["models"][model].predict(inputs[here])
    width = pd.Series(1.0, index=rows.index)
    here = out["case"] == "known"
    if here.any():
        looks = error_inputs(rows[here], base[here], out.middle[here], bundle["game_error"], bundle["card_error"], videos)
        width[here] = np.clip(bundle["models"]["error"].predict(looks), 0.03, None)
        out.loc[here, "confidence"] = levels(width[here], out.game_videos[here], out.card_videos[here], out.pair_videos[here],
                                             bundle["limits"])
        # Built-in graphics: too few videos to stand behind a single number (18 in training, and the locked ones disagreed).
        out.loc[here & (out.confidence == "high") & (base.built_in == 1), "confidence"] = "medium"
    for (name, level, built_in), (down, up) in bundle["offsets"].items():
        here = (out["case"] == name) & (out.confidence == level) & (base.built_in == built_in)
        out.loc[here, "low"], out.loc[here, "high"] = out.middle + down * width, out.middle + up * width
    # Below the weakest well-measured card the model goes flat. FPS falls at most as fast as the score, so the low end does too.
    # Weaker than every measured card: we have nothing to say.
    new_card = out["case"].isin(["new card", "new both"])
    out.loc[new_card, "low"] -= (np.log(bundle["solid_score"]) - base.gpu_score[new_card]).clip(lower=0)
    out.loc[new_card & (rows.g3d < bundle["weakest_score"]), "case"] = "too weak"
    unstable = known_game & rows.game.isin(bundle["unstable"])
    out.loc[unstable, "case"] = "unstable"
    out.loc[out["case"].isin(["unstable", "too weak", "no data"]), "confidence"] = "none"
    out.loc[out.confidence == "none", ["low", "middle", "high"]] = np.nan
    return out


# ---------------------------------------------------------------- names -> answers, for the API
class FullModel:
    def __init__(self, path):
        self.b = load(path)
        self.cards, self.cpus, self.steam = self.b["cards"], self.b["cpus"], self.b["steam"]
        self.card_by_name = {name: key for key, name in self.cards.name.items()}
        self.cpu_by_name = {name: key for key, name in self.cpus.name.items()}
        self.games = sorted(self.b["game_weight"].index)
        self._steam_search = self.steam.name.str.lower()

    def find(self, names, q, limit):
        """Names containing every word; the ones starting with the text first."""
        words, start = q.lower().split(), q.lower().strip()
        found = [n for n in names if all(w in n.lower() for w in words)]
        found.sort(key=lambda n: (not n.lower().startswith(start), len(n), n))
        return len(found), found[:limit]

    def find_steam(self, q, limit):
        """Steam games outside our measurements, most reviewed first. They can only get a low-confidence estimate."""
        keep = pd.Series(True, index=self.steam.index)
        for word in q.lower().split():
            keep &= self._steam_search.str.contains(re.escape(word), regex=True)
        found = self.steam[keep]
        return len(found), found.head(limit)

    def _rows(self, gpu, cpu, games, resolution, setting):
        if gpu not in self.card_by_name:
            raise ValueError(f"Unknown GPU: {gpu!r}")
        if cpu not in self.cpu_by_name:
            raise ValueError(f"Unknown CPU: {cpu!r}")
        if resolution not in RESOLUTIONS or setting not in SETTINGS:
            raise ValueError("Unsupported resolution or setting")
        card, processor = self.card_by_name[gpu], self.cpu_by_name[cpu]
        score, vram = self.cards.loc[card, ["g3d", "vram_mb"]]
        if card == VEGA_7:
            score = self.b["vega_7_scores"].get(processor, score)
        row = {"gpu": card, "cpu": processor, "resolution": resolution, "setting": SETTINGS[setting], "g3d": score,
               "vram_mb": vram, **self.cpus.loc[processor, CPU_COLS],
               "laptop": bool(self.cards.laptop[card] or self.cpus.laptop[processor]), "built_in": bool(self.cards.built_in[card])}
        return pd.DataFrame([{**row, "game": game} for game in games])

    def predict(self, gpu, cpu, resolution, setting, game=None, steam_appid=None):
        """One answer per game, always with its confidence. All measured games when no game is named."""
        bundle = self.b
        if steam_appid is not None:
            if steam_appid not in self.steam.index:
                raise ValueError(f"No store requirements for Steam game {steam_appid}")
            page = self.steam.loc[steam_appid]
            games, bundle = [page["name"]], {**bundle, "store": self.steam.loc[[steam_appid]].set_index("name")}
            bundle["game_weight"] = bundle["game_weight"].iloc[:0]       # same name as a measured game is not the same game
        elif game is not None:
            if game not in bundle["game_weight"].index:
                raise ValueError(f"Unknown game: {game!r}")
            games = [game]
        else:
            games = self.games
        rows = self._rows(gpu, cpu, games, resolution, setting)
        found = estimate(bundle, rows)
        return [_answer(name, r) for name, r in zip(games, found.itertuples())]


REASONS = {"new card": "No measurement of this graphics card: estimated from its benchmark score.",
           "new game": "No measurement of this game: estimated from its store page requirements.",
           "new both": "No measurement of this game or this graphics card: estimated from the store page and a benchmark score.",
           "unstable": "Our results for this game disagree too much for a useful number.",
           "too weak": "This graphics card is weaker than every card we have measurements of.",
           "no data": "We have no measurements and no store page requirements for this game."}
LABELS = {"high": "High confidence", "medium": "Medium confidence: an estimate",
          "low": "Low confidence: a rough guess, little data", "none": "No estimate"}


def _answer(game, r):
    def fps(value):
        return max(int(round(float(np.expm1(value)))), 1)

    given = r.confidence != "none"
    if r.case == "known":
        reason = (f"{r.pair_videos} independent tests of this card in this game, {r.card_videos} of the card, "
                  f"{r.game_videos} of the game.")
        if r.confidence == "low" and r.pair_videos >= 3:
            reason += " Our estimates for setups like this one have been far off."
    else:
        reason = REASONS[r.case]
    return {"game": game, "confidence": r.confidence, "confidence_label": LABELS[r.confidence], "reason": reason,
            "fps_low": fps(r.low) if given else None, "fps_high": fps(r.high) if given else None,
            "fps_likely": fps(r.middle) if r.confidence == "high" else None,        # one number only when it is good enough
            "tests_of_card_in_game": int(r.pair_videos), "tests_of_card": int(r.card_videos), "tests_of_game": int(r.game_videos)}

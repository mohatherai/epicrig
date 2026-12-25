"""The FPS estimate: a range with a confidence level for a computer and any of our games.

One single number is given only for high confidence. No answer is ever a measurement of the visitor's computer.
"""
from functools import lru_cache

import numpy as np
import pandas as pd

from ..data import model_file
from .fps_features import CPU_SCORES, SETTINGS, basic_inputs, inputs_of_error, inputs_of_known

RESOLUTIONS = (720, 1080, 1440, 2160)
VEGA_7 = "vega 7"                      # the graphics part of a processor: its score depends on the processor


@lru_cache(maxsize=1)
def model():
    return model_file.load_model()


@lru_cache(maxsize=1)
def old_games():
    """{game key: correction} for games without recent tests (training/fit_old_games.py)."""
    return model_file.load_old_games()


# ---------------------------------------------------------------- the calculation
def _confidence(expected, videos_game, videos_card, videos_pair, limits):
    """high / medium / low from the expected error, and never high or medium on a handful of videos."""
    high = (expected <= limits["high"]) & (videos_game >= 10) & (videos_card >= 8) & (videos_pair >= 3)
    medium = (expected <= limits["medium"]) & (videos_game >= 10) & (videos_card >= 5)
    return np.where(high, "high", np.where(medium, "medium", "low"))


def estimate(m, rows):
    """rows: gpu, cpu, game, resolution, setting, g3d, vram_mb, the CPU_SCORES, laptop, built_in. m: the model.

    Returns low, middle and high (as log1p of FPS), confidence, case and the video counts. confidence "none" = no estimate."""
    rows = rows.reset_index(drop=True)
    basic, videos = basic_inputs(rows, m["store"]), m["videos"]
    known_game, known_card = rows.game.isin(m["game_weight"].index), rows.gpu.isin(videos["gpu"].index)
    has_page = basic.min_gpu.notna()
    case = np.select([known_game & known_card, known_game, has_page & known_card, has_page],
                     ["known", "new card", "new game", "new both"], "no data")
    out = pd.DataFrame({"case": case, "confidence": "low", "low": np.nan, "middle": np.nan, "high": np.nan}, index=rows.index)
    out["game_videos"] = rows.game.map(videos["game"]).fillna(0).astype(int)
    out["card_videos"] = rows.gpu.map(videos["gpu"]).fillna(0).astype(int)
    out["pair_videos"] = videos["pair"].reindex(pd.MultiIndex.from_arrays([rows.gpu, rows.game])).fillna(0).astype(int).to_numpy()

    extra = inputs_of_known(basic, rows, m)
    for name, part, inputs in (("known", "known", extra), ("new card", "new_card", extra.drop(columns="gpu")),
                               ("new game", "new_game", basic), ("new both", "new_game", basic)):
        here = out["case"] == name
        if here.any():
            out.loc[here, "middle"] = m["models"][part].predict(inputs[here])

    width = pd.Series(1.0, index=rows.index)
    here = out["case"] == "known"
    if here.any():
        seen = inputs_of_error(rows[here], basic[here], out.middle[here], m)
        width[here] = np.clip(m["models"]["error"].predict(seen), 0.03, None)
        out.loc[here, "confidence"] = _confidence(width[here], out.game_videos[here], out.card_videos[here], out.pair_videos[here], m["limits"])
        # Built-in graphics: too few videos to stand behind a single number.
        out.loc[here & (out.confidence == "high") & (basic.built_in == 1), "confidence"] = "medium"
    for (name, level, built_in), (down, up) in m["offsets"].items():
        here = (out["case"] == name) & (out.confidence == level) & (basic.built_in == built_in)
        out.loc[here, "low"], out.loc[here, "high"] = out.middle + down * width, out.middle + up * width

    # Below the weakest well-measured card the model goes flat. FPS falls at most as fast as the score, so the low end does too.
    # Weaker than every measured card: we have nothing to say.
    new_card = out["case"].isin(["new card", "new both"])
    out.loc[new_card, "low"] -= (np.log(m["solid_score"]) - basic.gpu_score[new_card]).clip(lower=0)
    out.loc[new_card & (rows.g3d < m["weakest_score"]), "case"] = "too weak"
    out.loc[known_game & rows.game.isin(m["unstable"]), "case"] = "unstable"
    out.loc[out["case"].isin(["unstable", "too weak", "no data"]), "confidence"] = "none"
    out.loc[out.confidence == "none", ["low", "middle", "high"]] = np.nan
    return out


def estimate_old_game(m, rows, key, correction):
    """A game without recent tests: the estimate from its stated requirements, moved by one number learned from results of 2020."""
    page = pd.DataFrame([correction["page"]], index=[key], dtype=float)
    out = estimate({**m, "store": page, "game_weight": m["game_weight"].iloc[:0]}, rows.assign(game=key))
    out[["low", "middle", "high"]] += correction["shift"]
    low, high = out.middle + correction["low"], out.middle + correction["high"]
    # Built-in graphics and cards without any test keep the wider of the two ranges.
    unsure = (out["case"] == "new both") | rows.built_in.reset_index(drop=True).astype(bool)
    out["low"] = low.where(~unsure, np.minimum(low, out.low))
    out["high"] = high.where(~unsure, np.maximum(high, out.high))
    return out


# ---------------------------------------------------------------- a computer and games -> answers
def computer(card, processor, resolution, setting):
    """One input row without its game. card and processor are keys of the model's own tables."""
    m = model()
    score, vram = m["cards"].loc[card, ["g3d", "vram_mb"]]
    if card == VEGA_7:
        score = m["vega_7_scores"].get(processor, score)
    return {"gpu": card, "cpu": processor, "resolution": resolution, "setting": SETTINGS[setting], "g3d": score, "vram_mb": vram,
            **m["cpus"].loc[processor, CPU_SCORES], "laptop": bool(m["cards"].laptop[card] or m["cpus"].laptop[processor]),
            "built_in": bool(m["cards"].built_in[card])}


REASONS = {"new card": "No measurement of this graphics card: estimated from its benchmark score.",
           "unstable": "Our results for this game disagree too much for a useful number.",
           "too weak": "This graphics card is weaker than every card we have measurements of.",
           "no data": "We have no measurements and no store page requirements for this game."}
OFTEN_WRONG = "Our estimates for setups like this one have been far off."
OLD_GAME = "No recent tests of this game: estimated from its stated requirements and {results} older results from 2020."
SHARED_MEMORY = ("Integrated graphics share the computer's memory; real FPS depends on "
                 "RAM size and channels, which our data does not contain.")


def verdict(low, high, weak):
    """Judged by the lower end of the range, to be cautious. weak = built-in graphics or a card without tests."""
    if low >= 60:
        return "smooth"
    if low >= 30:
        return "playable"
    if low >= 20:
        return "borderline"
    return "unknown" if weak and high >= 20 else "poor"


def _answer(r, built_in, results=None):
    """results: how many older results stand behind an old game; None for every other game."""
    def fps(value):
        return max(int(round(float(np.expm1(value)))), 1)

    given, details = r.confidence != "none", []
    if results is not None and given:
        details.append(OLD_GAME.format(results=results))
    if r.case == "new both":
        details.append(REASONS["new card"])
    elif r.case in REASONS:
        details.append(REASONS[r.case])
    elif r.case == "known" and r.confidence == "low" and r.pair_videos >= 3:
        details.append(OFTEN_WRONG)
    if given and built_in:
        details.append(SHARED_MEMORY)
    low, high = (fps(r.low), fps(r.high)) if given else (None, None)
    return {"confidence": r.confidence, "fps_low": low, "fps_high": high, "fps_likely": fps(r.middle) if r.confidence == "high" else None,
            "verdict": verdict(low, high, built_in or r.card_videos == 0) if given else None,
            "tests_of_card_in_game": int(r.pair_videos), "tests_of_card": int(r.card_videos), "details": details}


def answers(card, processor, resolution, setting, games):
    """{game key: answer}. games: {key: the model's name for the game}."""
    m, row = model(), computer(card, processor, resolution, setting)
    old = [key for key in games if key in old_games()]
    usual = [key for key in games if key not in old]
    found = {}
    if usual:
        rows = pd.DataFrame([{**row, "game": games[key]} for key in usual])
        found = {key: _answer(r, row["built_in"]) for key, r in zip(usual, estimate(m, rows).itertuples())}
    for key in old:
        correction = old_games()[key]
        r = next(estimate_old_game(m, pd.DataFrame([row]), key, correction).itertuples())
        found[key] = _answer(r, row["built_in"], correction["results"])
    return found

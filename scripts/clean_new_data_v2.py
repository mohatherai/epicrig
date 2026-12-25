"""Second cleaning of new_data/EpicRig.csv: every row is kept, repaired from evidence or marked with a quality level.

Run: python -I scripts/clean_new_data_v2.py       (needs the database for the benchmark scores; new_data/ is only read)
Writes data/clean/full_v2/ (git-ignored). The first cleaning (data/clean/full/) and the live model are not touched.

quality   clean      nothing to repair, and the title does not speak against the hardware
          repaired   a value was corrected or filled in from evidence (repairs says which)
          low        kept with less weight: a value is unknown (left empty, never guessed) or a label is unconfirmed
          unusable   the FPS, the graphics card or the game cannot be known from anything we have (why says it)
Evidence is: the video's title, the other rows of the same video, and spelling. A rule that fills in a value from the
other rows is used only if it was right at least 95% of the time on rows whose value we know (checked on every run).
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import clean_new_data as v1  # noqa: E402
from src.features_full import CPU_COLS, is_built_in, is_laptop_cpu, is_laptop_gpu  # noqa: E402

OLD, OUT = ROOT / "data" / "clean" / "full", ROOT / "data" / "clean" / "full_v2"
MUST_BE_RIGHT = 0.95
# Where no title confirms it, "GTX 970" is not a GTX 970: those rows run 2.6 times as fast as confirmed ones (checked on 231 videos).
# It is what a wrong reading of 9700X, 5700X or 4070 looks like.
PROVEN_WRONG = {"gtx 970"}
CUT_OFF = {"Immortals", "The Witcher", "Star Wars Jedi"}            # more than one game starts like this
SPELLING = {"Immortals Of Avieum": "Immortals of Aveum"}
PRESETS = {**v1.PRESETS, "medi": 1, "max graphics": 3}
RESOLUTIONS = {**v1.RESOLUTIONS, "480p": 480, "600p": 600, "1024x768": 768}
TITLE_RES = re.compile(r"\b(720|900|1080|1440|2160)\s*p\b|\b(4k)\b|\b(qhd|2k)\b|\b(fhd|1k)\b|\b(8k)\b", re.I)
TITLE_SET = re.compile(r"\b(very high|ultra|max(?:ed out|imum)?|high|medium|low|epic)\s*-?\s*(?:settings?|presets?|graphics)\b", re.I)
SET_WORDS = {"very high": 3, "ultra": 3, "max": 3, "maxed out": 3, "maximum": 3, "epic": 3, "high": 2, "medium": 1, "low": 0}
OLD_CARD = re.compile(r"^(r[579]|hd|fury|radeon vii)\b")


def title_resolutions(text):
    out = set()
    for p, k4, k2, k1, k8 in TITLE_RES.findall(text):
        out.add(int(p) if p else 2160 if k4 else 1440 if k2 else 1080 if k1 else 4320)
    return out


def title_settings(text):
    return {SET_WORDS[w.lower()] for w in TITLE_SET.findall(text)}


def laptop_name(card, cards):
    """The laptop version of a card named in a laptop video. Some cards exist only in laptops and are listed plainly."""
    if card + " laptop" in cards.index:
        return card + " laptop"
    return card if card in cards.index and (bool(cards.is_mobile[card]) or is_laptop_gpu(card)) else None


def decide(part, title, labels, cards, cpus, laptop, several):
    """{label: (state, new label)} for one video. States: agrees, not named, title (only one part named), elimination
    (every other named part has its own label), conflict (cannot be resolved)."""
    first = {k: (title.check_cpu(k, labels, cpus) if part == "cpu" else title.check_gpu(k, labels, cards, laptop)) for k in labels}
    out = {k: (("agrees" if s == "agrees" else "not named"), None) for k, (s, _) in first.items() if s in ("agrees", "not named")}
    wrong = [k for k in labels if k not in out]
    if not wrong:
        return out
    if part == "cpu":
        named = {key: key for key in title.cpus.values()}
        same = lambda label, name: v1.squeeze(label).rstrip("fk") == v1.squeeze(name).rstrip("fk")  # noqa: E731
        bare = {n for n in title.cpu_numbers if not any(n.rstrip("fk") in s for s in title.cpus)}
        find = lambda k: k if k in cpus.index else None  # noqa: E731
    else:
        named = dict(title.gpus)
        same = lambda label, name: v1.base(label) == name  # noqa: E731
        bare = title.gpu_numbers - {v1.number(k) for k in named}
        find = lambda k: (laptop_name(k, cards) if title.laptop or laptop else None if title.laptop_brand else  # noqa: E731
                          title.gpus[k] if title.gpus[k] in cards.index else None)
    free = [n for n in named if not any(same(k, n) for k in out)]
    new, state = None, "conflict"
    if not bare and len(named) == 1:
        new = find(next(iter(named)))
        # The title names one part only. Two labels with results for the same settings: right part, but doubtful result.
        state = "title" if not several else "title, two results"
    elif not bare and len(wrong) == 1 and len(free) == 1 and len(named) == len(out) + 1 and all(s == "agrees" for s, _ in out.values()):
        new, state = find(free[0]), "elimination"
    out.update({k: (state, new) if new else ("conflict", None) for k in wrong})
    return out


def check_titles(d, cards, cpus, titles):
    known = {v1.number(k) for k in d.gpu.unique()} - {""}
    special = {k: k.replace("intel ", "") for k in d.gpu.unique() if re.search(r"^vega|iris|uhd|titan|[678]\d0m$", k) or OLD_CARD.match(k)}
    found = {"gpu": {}, "cpu": {}}
    for video, rows in d[d.video.isin(titles)].groupby("video"):
        title = v1.Title(titles[video], cards, known, special)
        laptop = False
        for part in ("cpu", "gpu"):
            labels = sorted(rows[part].unique())
            setups = rows.drop_duplicates(["game", "resolution_in_data", "preset", part])
            several = setups.duplicated(["game", "resolution_in_data", "preset"]).any()
            for label, answer in decide(part, title, labels, cards, cpus, laptop, several).items():
                found[part][video, label] = answer
            if part == "cpu":
                laptop = any(is_laptop_cpu(found["cpu"][video, k][1] or k) for k in labels)
    for part in ("gpu", "cpu"):
        answers = [found[part].get(p, ("no title", None)) for p in zip(d.video, d[part])]
        d[part + "_in_data"], d[part + "_check"] = d[part], [a for a, _ in answers]
        d[part] = [new or old for (_, new), old in zip(answers, d[part])]
    return d


def fill_from_video(d, column, keys):
    """The value every other row of the same group has, for rows without one. Returns (values, accuracy, rows checked).

    Accuracy: hide each known value and see whether the rule would have given it back (rows of one video count together)."""
    known = d[d[column].notna()]
    g = known.groupby(keys)[column]
    n, distinct = g.transform("size"), g.transform("nunique")
    # Hiding one row: the rest agree if the group has one value, or if this row is the only different one.
    count = known.groupby([*keys, column])[column].transform("size")
    rest_agree = (n >= 4) & ((distinct == 1) | ((distinct == 2) & (count == 1)))
    right = (distinct == 1)[rest_agree]
    accuracy = float(right.groupby(known.video[rest_agree]).mean().mean())
    one = g.agg(["nunique", "size", "first"])
    one = one[(one["nunique"] == 1) & (one["size"] >= 3)]["first"]
    fill = d[keys].merge(one.rename("fill").reset_index(), on=keys, how="left").fill.set_axis(d.index)
    return fill.where(d[column].isna()), accuracy, int(rest_agree.sum())


def same_results(d, part, sure):
    """The part of another video that shows the very same results, for labels we cannot trust.

    A channel often reuses its own recordings. Two videos with at least 4 identical results (game, resolution, settings, average
    AND 1% low) in at least 3 games show the same recordings, so also the same computer. Returns (values, accuracy, checked):
    the accuracy is measured on labels their own title confirms, which are hidden first."""
    key = ["game", "resolution_in_data", "preset", "avg_fps", "fps_1_low"]
    rows = d[(d.fps_1_low > 0) & (d.avg_fps > d.fps_1_low)][["video", part, part + "_in_data", *key]].assign(sure=sure)
    pairs = rows.merge(rows[rows.sure], on=key, suffixes=("", "_other"))
    pairs = pairs[pairs.video != pairs.video_other]
    g = pairs.groupby(["video", part + "_in_data", "video_other", part + "_other"]).agg(rows=("game", "size"), games=("game", "nunique"),
                                                                                  mine=(part, "first"), sure=("sure", "first"))
    g = g[(g.rows >= 4) & (g.games >= 3)].reset_index()
    said = g.groupby(["video", part + "_in_data"]).agg(n=(part + "_other", "nunique"), value=(part + "_other", "first"),
                                                       mine=("mine", "first"), sure=("sure", "first"))
    said = said[said.n == 1]
    known = said[said.sure]
    places = pd.MultiIndex.from_arrays([d.video, d[part + "_in_data"]])
    return pd.Series(said.value.reindex(places).to_numpy(), index=d.index), float((known.value == known.mine).mean()), len(known)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cards, cpus = v1.score_tables()
    d = pd.read_csv(v1.SOURCE, encoding="utf-8-sig")
    titles = {}
    for line in (OLD / "video_titles.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        titles[row["vid"]] = row["title"]
    found = d.video_id.str.extract(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})")[0]
    d["video"] = found.fillna(d.video_id)
    d["title"] = d.video.map(titles)
    d["game"] = v1.game_names(d.game_name).replace(SPELLING)
    d["gpu"] = d.gpu_name.map(v1.gpu_key).map(lambda k: v1.SAME_GPU.get(k, k))
    d["gpu"] = d.gpu.map(lambda k: "intel " + k if k not in cards.index and "intel " + k in cards.index else k)
    d["cpu"] = d.cpu_name.map(v1.cpu_key).replace(v1.SAME_CPU)
    d["preset"], d["resolution_in_data"] = d.preset.str.lower(), d.resolution
    repairs = pd.DataFrame(False, index=d.index, columns=["graphics card", "processor", "resolution", "settings", "game"])
    d = check_titles(d, cards, cpus, titles)
    repairs["graphics card"], repairs["processor"] = d.gpu != d.gpu_in_data, d.cpu != d.cpu_in_data

    # ---- game: a line of the video taken for a game. Repaired only when the title names exactly one game we know.
    not_games = v1.NOT_GAMES | CUT_OFF
    wrong_game = d.game.isin(not_games)
    names = sorted(set(d.game[~wrong_game]), key=len, reverse=True)
    for i in d.index[wrong_game]:
        text, hits = str(d.title[i]).lower(), []
        for name in names:
            if len(name) > 5 and re.search(rf"\b{re.escape(name.lower())}\b", text):
                hits.append(name)
                text = text.replace(name.lower(), " ")
        if len(hits) == 1:
            d.loc[i, "game"], repairs.loc[i, "game"] = hits[0], True
    no_game = d.game.isin(not_games)

    # ---- resolution and settings: the title, then the other rows of the video
    d["resolution"], d["setting"] = d.resolution_in_data.map(RESOLUTIONS).astype(float), d.preset.map(PRESETS).astype(float)
    text = d.title.fillna("")
    d["res_source"], d["set_source"] = np.where(d.resolution.notna(), "data", ""), np.where(d.setting.notna(), "data", "")
    rules = {}
    for column, source, read, keys in (("resolution", "res_source", title_resolutions, ["video"]),
                                       ("setting", "set_source", title_settings, ["video", "game"])):
        by_title = {t: read(t) for t in text.unique()}
        alone = text.map(lambda t: next(iter(by_title[t])) if len(by_title[t]) == 1 else np.nan).astype(float)  # noqa: B023
        seen = d[column].notna() & alone.notna()
        right = float((d[column] == alone)[seen].groupby(d.video[seen]).mean().mean())
        rules[column + " from the title"] = (right, int(seen.sum()))
        if right >= MUST_BE_RIGHT:
            here = d[column].isna() & alone.notna()
            d.loc[here, column], d.loc[here, source] = alone[here], "title"
        fill, right, checked = fill_from_video(d, column, keys)
        rules[f"{column} from the other rows of the {' + '.join(keys)}"] = (right, checked)
        if right >= MUST_BE_RIGHT:
            # only when the word in the data is simply missing: "optimized" or "custom" says it is NOT one of the four
            here = fill.notna() & (d.preset.isin(["unknown"]) if column == "setting" else True)
            if column == "resolution":            # and the title does not name another one
                here &= [not by_title[t] or v in by_title[t] for t, v in zip(text, fill)]
            d.loc[here, column], d.loc[here, source] = fill[here], "video"
        elif column == "resolution":              # both together: the title names one resolution and every other row has it
            seen = d[column].notna()
            n, distinct = (d[seen].groupby("video")[column].transform(f) for f in ("size", "nunique"))
            count = d[seen].groupby(["video", column]).id.transform("size")
            mine = d[column][seen] == alone[seen]
            test = alone[seen].notna() & (n >= 4) & ((mine & (distinct == 1)) | (~mine & (distinct == 2) & (count == 1)))
            right = float(mine[test].groupby(d.video[seen][test]).mean().mean())
            rules["resolution from title and other rows together"] = (right, int(test.sum()))
            if right >= MUST_BE_RIGHT:
                here = fill.notna() & (fill == alone)
                d.loc[here, column], d.loc[here, source] = fill[here], "video"
    repairs["resolution"], repairs["settings"] = d.res_source.isin(["title", "video"]), d.set_source.isin(["title", "video"])

    # ---- labels that titles usually contradict: not trusted where no title confirms them
    unsure = {}
    for part in ("gpu", "cpu"):
        seen = d[~d[part + "_check"].isin(["not named", "no title"])].drop_duplicates(["video", part + "_in_data"])
        rate = seen.groupby(part + "_in_data")[part + "_check"].agg(["size", lambda s: (s == "agrees").mean()])
        bad = set(rate[(rate["size"] >= 5) & (rate.iloc[:, 1] < 0.5)].index) | (v1.NEVER_RIGHT if part == "cpu" else set())
        unsure[part] = d[part + "_in_data"].isin(bad) & d[part + "_check"].isin(["not named", "no title"])
        print(f"Usually wrong {part} labels:", sorted(bad))
    # ---- the same recordings in another video, whose title does confirm the part
    recorded = {}
    for part in ("gpu", "cpu"):
        sure = d[part + "_check"].isin(["agrees", "title", "elimination"])
        value, right, n = same_results(d, part, sure)
        recorded[f"{part} from the same recordings in another video"] = (right, n)
        lost = unsure[part] | (d[part + "_check"] == "conflict")
        if right >= MUST_BE_RIGHT:
            here = lost & value.notna()
            d.loc[here, part], d.loc[here, part + "_check"] = value[here], "same recordings"
            unsure[part] &= ~here
            repairs.loc[here & (d[part] != d[part + "_in_data"]), {"gpu": "graphics card", "cpu": "processor"}[part]] = True
    rules |= recorded
    # A processor we cannot know stays empty; the row still says what the graphics card does.
    d["cpu_known"] = ~(unsure["cpu"] | d.cpu_check.isin(["conflict", "title, two results"]))
    d.loc[~d.cpu_known, "cpu"] = "unknown"
    repairs.loc[~d.cpu_known, "processor"] = False

    built_in = {re.sub(r" with.*", "", k): k for k in cards.index if " with" in k}
    listed = d.gpu.where(d.gpu != "vega 7", d.cpu.map(built_in))
    d["g3d"], d["vram_mb"] = listed.map(cards.g3d_mark).astype(float), listed.map(cards.vram_mb).astype(float)
    d[CPU_COLS] = cpus[CPU_COLS].reindex(d.cpu).to_numpy()
    d["laptop"] = d.gpu.map(is_laptop_gpu) | d.cpu.map(is_laptop_cpu) | d.cpu_in_data.map(is_laptop_cpu) & d.cpu_known
    d["built_in"] = d.gpu.map(is_built_in)

    # ---- quality
    source = d.video_id.str.extract(r"^(scraped_howmanyfps|sh_)")[0]
    unusable = [("the FPS value is impossible (under 5)", d.avg_fps < 5),
                ("wrong graphics card: the title names others and does not say which one", d.gpu_check == "conflict"),
                ("wrong graphics card: this label is proven wrong and nothing names the right one", unsure["gpu"] & d.gpu_in_data.isin(PROVEN_WRONG)),
                ("the game is unknown", no_game),
                ("no benchmark score for this graphics card", d.g3d.isna() & (d.gpu != "vega 7")),
                ("from howmanyfps: waits for your permission", source == "scraped_howmanyfps")]
    low = [("graphics card label is usually wrong and not confirmed here", unsure["gpu"]),
           ("two different results for one setup", (d.gpu_check == "title, two results") | (d.cpu_check == "title, two results")),
           ("no video as proof", source == "sh_"),
           ("exact graphics score unknown", d.g3d.isna()),
           ("processor unknown", ~d.cpu_known | d[CPU_COLS[0]].isna()),
           ("resolution and settings unknown", d.resolution.isna() & d.setting.isna()),
           ("resolution unknown", d.resolution.isna()), ("settings unknown", d.setting.isna())]
    d["repairs"] = ["; ".join(repairs.columns[r]) for r in repairs.to_numpy()]
    d["quality"], d["why"] = np.where(d.repairs != "", "repaired", "clean"), ""
    for name, rules_ in (("unusable", unusable), ("low", low)):
        for why, here in rules_:
            here = here.fillna(False).astype(bool) & (d.why == "")
            d.loc[here, "quality"], d.loc[here, "why"] = name, why
    d["cpu_missing"], d["gpu_unsure"] = d[CPU_COLS[0]].isna(), unsure["gpu"]
    d["two_results"] = (d.gpu_check == "title, two results") | (d.cpu_check == "title, two results")

    # ---- the test videos stay as they were drawn; the old cleaning's groups of copies too
    old = pd.read_csv(OLD / "measurements.csv", low_memory=False).set_index("id")
    d["locked"] = d.video.isin((OLD / "locked_videos.txt").read_text(encoding="utf-8").split())
    d["link"], d["was_trusted"] = d.id.map(old.link), d.id.map(old.trusted)
    d["was_left_out"] = d.id.map(old.left_out).fillna("")
    copies = ["gpu_in_data", "cpu_in_data", "game", "resolution_in_data", "preset", "avg_fps", "fps_1_low"]
    d["copies"] = d.groupby(copies).id.transform("size")
    d["fps_1_low"] = d.fps_1_low.where(d.fps_1_low > 0)           # 0 means it was not shown
    keep = ["id", "video", "link", "locked", "quality", "why", "repairs", "game", "gpu", "cpu", "resolution", "setting", "avg_fps",
            "fps_1_low", "g3d", "vram_mb", *CPU_COLS, "laptop", "built_in", "gpu_check", "cpu_check", "gpu_in_data", "cpu_in_data",
            "resolution_in_data", "preset", "res_source", "set_source", "cpu_missing", "gpu_unsure", "two_results", "copies",
            "was_trusted", "was_left_out", "title"]
    assert len(d) == len(pd.read_csv(v1.SOURCE, usecols=["id"], encoding="utf-8-sig")) and d.id.is_unique
    d[keep].to_csv(OUT / "measurements.csv", index=False, encoding="utf-8")
    print("Rules (share right on rows whose value we know):")
    for name, (right, n) in rules.items():
        print(f"  {name:55} {right:.1%} of {n} rows -> {'used' if right >= MUST_BE_RIGHT else 'NOT used'}")
    print(d.quality.value_counts().to_string())
    print(d[d.why != ""].groupby(["quality", "why"]).size().to_string())
    print(d[d.repairs != ""].groupby(["quality", "repairs"]).size().to_string())
    print(pd.crosstab(d.was_left_out.replace("", "used before"), d.quality).to_string())
    print(d.gpu_check.value_counts().to_string(), d.cpu_check.value_counts().to_string(), sep="\n")


if __name__ == "__main__":
    main()

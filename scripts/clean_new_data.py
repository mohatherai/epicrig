"""Make the clean copy of new_data/EpicRig.csv that the full-coverage model learns from. new_data/ is only read.

Run: python -I scripts/clean_new_data.py        (about 20 seconds; needs the database for the benchmark scores)

What it does, always in the same way:
1. One spelling per game (data/game_name_aliases.txt), graphics card and processor.
2. Compares each row's hardware with the title of its video (data/clean/full/video_titles.jsonl). A part is corrected only
   when the title clearly shows ONE part; every other contradiction is kept out of training and listed.
3. Leaves out rows without a video as proof, labels that are usually wrong, unknown settings and impossible values.
4. Locks 20% of the videos for the final test. The list is drawn once and never drawn again.

Writes to data/clean/full/ (git-ignored: it holds PassMark scores).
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
from db_run import connect  # noqa: E402
from src.features_full import CPU_COLS, SETTINGS, is_laptop_cpu, is_laptop_gpu  # noqa: E402

SOURCE, OUT = ROOT / "new_data" / "EpicRig.csv", ROOT / "data" / "clean" / "full"
LOCKED_SHARE, SEED = 0.20, 2026
NOT_GAMES = {"Shadows Off", "Shadows On", "Nightmare", "Overkill", "RT Maximum", "30 Games Tested in", "Releas Day",
             "Batllemage B580 Limited Edition"}
# Labels that no title ever confirmed: an i7-970/870 is what a wrong reading of "970" or "870" looks like.
NEVER_RIGHT = {"i7-970", "i7-870"}
# The data's short names -> the name the benchmark list uses.
SAME_GPU = {"gtx 1060 6gb": "gtx 1060", "rtx 3050": "rtx 3050 8gb", "rx 580 8gb": "rx 580", "rx 580 4gb": "rx 580",
            "rtx 5060 ti": "rtx 5060 ti 16gb", "rx 9060 xt": "rx 9060 xt 16gb", "rx 570": "rx 470/570",
            "rx 570 4gb": "rx 470/570", "rx 570 8gb": "rx 470/570", "rx 470": "rx 470/570",
            "hd 7970": "hd 7970 / r9 280x", "rtx 3060 12gb": "rtx 3060"}
SAME_CPU = {"i5-750": "i5 750", "i5-760": "i5 760", "i7-860": "i7 860", "i7-920": "i7 920"}
PRESETS = {"low": 0, "very low": 0, "v.low": 0, "lowest": 0, "minimum": 0, "medium": 1, "mediyum": 1, "high": 2,
           "very high": 3, "v.high": 3, "epic": 3, "ultra": 3, "ultrahigh": 3, "ultra high": 3, "extreme": 3, "max": 3,
           "maximum": 3}
RESOLUTIONS = {"720p": 720, "900p": 900, "1080p": 1080, "1440p": 1440, "2160p": 2160, "4k": 2160, "4k max": 2160}


# ---------------------------------------------------------------- names
def gpu_key(name):
    text = name.lower().replace("(mobile)", "laptop")
    text = re.sub(r"nvidia|geforce|amd|radeon|graphics|gpu|\btm\b|\(r\)|\(tm\)", "", text)
    return re.sub(r"\s+", " ", re.sub(r"(\d)\s+gb", r"\1gb", text)).strip().replace("rx vega", "vega")


def cpu_key(name):
    text = re.sub(r"\d+th gen|intel|amd|coret?|\(r\)|\(tm\)|cpu|@.*|processor|\d+-core|"
                  r"(?:dual|quad|six|eight|twelve|sixteen)-core|with .*|w/ .*|\btm\b", "", name.lower())
    text = re.sub(r"\s+", " ", text).strip().lstrip("-").strip()
    return text.replace("ryzen threadripper", "threadripper")


def score_tables():
    """(cards, processors): benchmark scores by our short key, from the database (only read)."""
    cursor = connect().cursor()

    def read(sql):
        cursor.execute(sql)
        return pd.DataFrame.from_records([tuple(r) for r in cursor.fetchall()], columns=[c[0] for c in cursor.description])

    cards = read("SELECT name, g3d_mark, vram_mb, is_mobile, igpu_guess, is_phone_soc FROM dbo.gpus "
                 "WHERE g3d_mark IS NOT NULL ORDER BY gpu_id")
    cards = cards.assign(key=cards.name.map(gpu_key)).drop_duplicates("key").set_index("key")
    cpus = read("SELECT name, score_median, score_low, score_high, run_count FROM dbo.cpus ORDER BY cpu_id")
    cpus = cpus.assign(key=cpus.name.map(cpu_key)).sort_values("run_count", ascending=False, kind="stable")
    cpus = cpus.drop_duplicates("key").set_index("key")
    cpus[CPU_COLS] = cpus[CPU_COLS].astype(float)
    return cards, cpus


def game_names(names):
    alias = {}
    for line in (ROOT / "data" / "game_name_aliases.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            forms = line.split("|")
            alias.update(dict.fromkeys(forms, forms[0]))
    plain = names.map(lambda s: re.sub(r"[^\x20-\x7e]+", "?", s))
    return plain.map(lambda s: alias.get(s, s))


# ---------------------------------------------------------------- what a title shows
GPU_IN_TITLE = re.compile(r"\b(?:(rtx|gtx|rx|gt|arc)\s*-?\s*)([ab]?\d{3,4})\s*(ti\s*super|ti|super|xtx|xt|gre|m)?"
                          r"(?![0-9a-z])\s*(\d{1,2}\s*gb)?", re.I)
CPU_IN_TITLE = re.compile(r"\b(?:core\s*)?(i[3579])[\s-]*(\d{3,5}[a-z]{0,2}\d?d?)\b|\b(?:ryzen\s*|r)([3579])[\s-]*"
                          r"(\d{4}[a-z]{0,2}\d?d?)\b|\bultra\s*([579])[\s-]*(\d{3}[a-z]{0,2})\b", re.I)
BARE_GPU = re.compile(r"(?<![\d.a-z-])([ab]?\d{3,4})\s*(ti\s*super|ti|super|s|xtx|xt)?(?![0-9a-z])", re.I)
BARE_CPU = re.compile(r"\b(\d{4,5}(?:x3d|xt|kf|ks|hx|hs|[xfkgthu]))\b", re.I)
NOT_A_CARD = re.compile(r"\b(720|900|1080|1440|2160)\s*p\b|\b20(19|2\d)\b(?!\s*super)", re.I)
COMPARES = re.compile(r"\bvs\b|\bversus\b|\d+\s*(?:budget\s*)?(?:gpus?|cpus?|graphics cards)\b", re.I)
SAYS_LAPTOP = re.compile(r"laptop|notebook", re.I)
LAPTOP_BRAND = re.compile(r"\bnitro\b|\btuf\b|\brog\b|\bstrix\b|legion|predator|victus|omen|katana|\bloq\b|ideapad|vivobook|"
                          r"zenbook|zephyrus|helios|raider|swift|thinkpad|galaxy book|\bmsi\b|\bgf63", re.I)


def base(key):
    """The card without memory size or 'laptop': what a title normally names."""
    return "rx 570" if key == "rx 470/570" else re.sub(r"\s*\d+gb$", "", key.replace(" laptop", "")).strip()


def number(key):
    found = re.search(r"[ab]?\d{3,4}", base(key))
    return (found.group() if found else "") + "".join(
        short for pattern, short in ((r"\bti\b", "ti"), ("super", "s"), (r"\bxt\b", "xt"), ("xtx", "xtx"))
        if re.search(pattern, key))


def squeeze(key):
    return re.sub(r"[^a-z0-9]", "", key)


class Title:
    def __init__(self, text, cards, known_numbers, special):
        self.gpus = {}
        for brand, digits, suffix, memory in GPU_IN_TITLE.findall(text):
            suffix = re.sub(r"\s+", " ", suffix.lower())
            key = f"{brand.lower()} {digits.lower()}" + ("m" if suffix == "m" else f" {suffix}" if suffix else "")
            key = "intel " + key if brand.lower() == "arc" else key
            sized = f"{key} {re.sub(r'\s', '', memory.lower())}"
            key = sized if memory and sized in cards.index else key
            key = SAME_GPU.get(key, key)
            self.gpus[base(key)] = max(self.gpus.get(base(key), ""), key, key=len)
        low = text.lower()
        self.gpus.update({base(k): k for k, words in special.items() if re.search(rf"\b{re.escape(words)}\b", low)})
        self.cpus = {}
        for intel, a, ryzen, b, ultra, c in CPU_IN_TITLE.findall(text):
            key = (f"{intel}-{a}" if intel else f"ryzen {ryzen} {b}" if ryzen else f"ultra {ultra} {c}").lower()
            self.cpus[squeeze(key)] = key
        rest = NOT_A_CARD.sub(" ", CPU_IN_TITLE.sub(" ", text))
        self.gpu_numbers = {a.lower() + re.sub(r"\s", "", b.lower()).replace("super", "s")
                            for a, b in BARE_GPU.findall(rest)} & known_numbers
        self.cpu_numbers = {n.lower() for n in BARE_CPU.findall(text)}
        self.compares = bool(COMPARES.search(text))
        self.laptop, self.laptop_brand = bool(SAYS_LAPTOP.search(text)), bool(LAPTOP_BRAND.search(text))

    def check_cpu(self, key, labels, cpus):
        """(status, corrected key or None)"""
        if not self.cpus:
            return "not named", None
        mine, plain = squeeze(key), squeeze(key).rstrip("fk")
        if (mine in self.cpus or re.sub(r"^(i\d|ryzen \d|ultra \d)[ -]", "", key) in self.cpu_numbers
                or any(plain == other.rstrip("fk") for other in self.cpus)):
            return "agrees", None
        only = next(iter(self.cpus))
        others = {n for n in self.cpu_numbers if n.rstrip("fk") not in only}
        if len(self.cpus) > 1 or others or (self.compares and len(labels) > 1):
            return "contradicts: several parts", None
        return ("corrected", self.cpus[only]) if self.cpus[only] in cpus.index else ("contradicts: no score", None)

    def check_gpu(self, key, labels, cards, laptop_cpu):
        if not self.gpus:
            return "not named", None
        if base(key) in self.gpus or number(key) in self.gpu_numbers:
            return "agrees", None
        only = next(iter(self.gpus))
        if len(self.gpus) > 1 or self.gpu_numbers - {number(only)} or (self.compares and len(labels) > 1):
            return "contradicts: several parts", None
        new = self.gpus[only]
        if self.laptop or laptop_cpu:
            new = only + " laptop"
        elif self.laptop_brand:
            return "contradicts: laptop or desktop unclear", None
        return ("corrected", new) if new in cards.index else ("contradicts: no score", None)


def check_titles(d, cards, cpus):
    """Add gpu_check, cpu_check and put the corrected parts in gpu, cpu."""
    titles = {}
    for line in (OUT / "video_titles.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        titles[row["vid"]] = row["title"]
    known = {number(k) for k in d.gpu.unique()} - {""}
    special = {k: k.replace("intel ", "") for k in d.gpu.unique() if re.search(r"^vega|iris|uhd|titan|[678]\d0m$", k)}
    status, fixed = {"gpu": {}, "cpu": {}}, {"gpu": {}, "cpu": {}}
    for video, rows in d.groupby("video"):
        if video not in titles:
            continue
        title = Title(titles[video], cards, known, special)
        for part in ("cpu", "gpu"):
            labels = set(rows[part])
            laptop = any(is_laptop_cpu(fixed["cpu"].get((video, k), k)) for k in rows.cpu.unique())
            for key in labels:
                state, new = (title.check_cpu(key, labels, cpus) if part == "cpu"
                              else title.check_gpu(key, labels, cards, laptop))
                status[part][video, key] = state
                if new:
                    fixed[part][video, key] = new
    setup = ["video", "game", "resolution", "preset"]
    for part in ("gpu", "cpu"):
        # Several labels with results for the same game and settings are a real comparison: list it, do not correct it.
        rows = d[d.video.isin({v for v, _ in fixed[part]})].drop_duplicates([*setup, part])
        compared = set(rows[rows.duplicated(setup)].video)
        for place in [p for p in fixed[part] if p[0] in compared]:
            del fixed[part][place]
            status[part][place] = "contradicts: several results"
        places = list(zip(d.video, d[part]))
        d[part + "_in_data"] = d[part]
        d[part + "_check"] = [status[part].get(p, "no title") for p in places]
        d[part] = [fixed[part].get(p, p[1]) for p in places]
    d["title"] = d.video.map(titles)
    return d


def usually_wrong(d, part):
    """Labels that most titles contradict (at least 5 videos checked): their unconfirmed rows cannot be trusted."""
    seen = d[~d[part + "_check"].isin(["not named", "no title"])].drop_duplicates(["video", part + "_in_data"])
    rate = seen.groupby(part + "_in_data")[part + "_check"].agg(["size", lambda s: (s == "agrees").mean()])
    return set(rate[(rate["size"] >= 5) & (rate.iloc[:, 1] < 0.5)].index)


# ---------------------------------------------------------------- the locked videos
def linked_videos(d):
    """A number per group of videos that repeat each other's results, so copies stay on one side of the test."""
    parent = {}

    def root(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    same = ["gpu_in_data", "cpu_in_data", "game", "resolution", "preset", "avg_fps", "fps_1_low"]
    copies = d[(d.fps_1_low > 0) & d.duplicated(same, keep=False)]
    for videos in copies.groupby(same).video.agg(list):
        for other in videos[1:]:
            parent[root(other)] = root(videos[0])
    return d.video.map(root)


def lock_videos(d):
    path = OUT / "locked_videos.txt"
    if not path.exists():
        rows = d[d.trusted]
        size = rows.link.value_counts()
        # A few chains of copies hold thousands of rows. They would dominate a test, so they always stay in training.
        links = size[size <= 0.01 * len(rows)].sort_index().sample(frac=1, random_state=SEED).index
        videos, want, chosen, count = rows.groupby("link").video.nunique(), LOCKED_SHARE * rows.video.nunique(), [], 0
        for link in links:
            if count >= want:
                break
            chosen.append(link)
            count += videos[link]
        names = sorted(d[d.link.isin(chosen)].video.unique())
        path.write_text("\n".join(names) + "\n", encoding="utf-8")
        print(f"Locked {len(names)} videos for the final test (drawn once, never again).")
    return d.video.isin(path.read_text(encoding="utf-8").split())


# ---------------------------------------------------------------- all together
def main():
    cards, cpus = score_tables()
    d = pd.read_csv(SOURCE, encoding="utf-8-sig")
    found = d.video_id.str.extract(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})")[0]
    d["video"] = found.fillna(d.video_id)
    d["game"] = game_names(d.game_name)
    d["gpu"] = d.gpu_name.map(gpu_key).map(lambda k: SAME_GPU.get(k, k))
    d["gpu"] = d.gpu.map(lambda k: "intel " + k if k not in cards.index and "intel " + k in cards.index else k)
    d["cpu"] = d.cpu_name.map(cpu_key).replace(SAME_CPU)
    d = check_titles(d, cards, cpus)

    # "Vega 7" is the graphics part of a processor: its score is listed under that processor's name.
    built_in = {re.sub(r" with.*", "", k): k for k in cards.index if " with" in k}
    listed = d.gpu.where(d.gpu != "vega 7", d.cpu.map(built_in))
    d["g3d"], d["vram_mb"] = listed.map(cards.g3d_mark), listed.map(cards.vram_mb)
    d[CPU_COLS] = cpus[CPU_COLS].reindex(d.cpu).to_numpy()
    d["resolution"] = d.resolution.map(RESOLUTIONS)
    d["preset"] = d.preset.str.lower()
    d["setting"] = d.preset.map(PRESETS)
    d["laptop"] = d.gpu.map(is_laptop_gpu) | d.cpu.map(is_laptop_cpu)

    bad = {part: usually_wrong(d, part) for part in ("gpu", "cpu")}
    bad["cpu"] |= NEVER_RIGHT
    unsure = pd.Series(False, index=d.index)
    for part in ("gpu", "cpu"):
        unsure |= d[part + "_in_data"].isin(bad[part]) & ~d[part + "_check"].isin(["agrees", "corrected"])
    against = d.gpu_check.str.startswith("contra") | d.cpu_check.str.startswith("contra")
    reasons = [("no video as proof", ~d.video.str.fullmatch(r"[\w-]{11}")), ("not a game", d.game.isin(NOT_GAMES)),
               ("the title contradicts the part", against), ("this label is usually wrong", unsure),
               ("unknown resolution or settings", d.resolution.isna() | d.setting.isna()),
               ("no benchmark score", d.g3d.isna() | d[CPU_COLS[0]].isna()), ("impossible FPS", d.avg_fps < 5)]
    d["left_out"] = ""
    for reason, rows in reasons:
        d.loc[rows & (d.left_out == ""), "left_out"] = reason
    d["trusted"] = d.left_out == ""
    d["link"] = linked_videos(d)
    d["locked"] = lock_videos(d)

    keep = ["id", "video", "link", "game", "gpu", "cpu", "resolution", "setting", "preset", "avg_fps", "fps_1_low", "g3d", "vram_mb",
            *CPU_COLS, "laptop", "gpu_in_data", "cpu_in_data", "gpu_check", "cpu_check", "left_out", "trusted", "locked"]
    d[keep].to_csv(OUT / "measurements.csv", index=False, encoding="utf-8")
    d[~d.trusted & (against | unsure)][["id", "video", "title", "gpu", "gpu_check", "cpu", "cpu_check", "left_out"]].to_csv(
        OUT / "needs_your_eye.csv", index=False, encoding="utf-8-sig")
    print(f"{len(d)} rows read, {d.trusted.sum()} trusted: {(d.trusted & ~d.locked).sum()} for training, "
          f"{(d.trusted & d.locked).sum()} locked ({d[d.trusted & d.locked].video.nunique()} of {d[d.trusted].video.nunique()} videos)")
    print("Left out:", d.left_out[d.left_out != ""].value_counts().to_dict())
    print("Corrected:", int(((d.gpu_check == "corrected") | (d.cpu_check == "corrected")).sum()), "rows; other spelling of the game:",
          int((d.game != d.game_name).sum()))
    print("Usually wrong labels:", {k: sorted(v) for k, v in bad.items()})
    print("Settings:", {name: int((d.trusted & (d.setting == code)).sum()) for name, code in SETTINGS.items()})


if __name__ == "__main__":
    main()

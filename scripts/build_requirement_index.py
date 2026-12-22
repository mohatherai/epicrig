"""Fill dbo.requirement_index and dbo.site_hardware (sql/migrations/004_requirement_index.sql).

A requirement line is matched to hardware only when it names a model we have a score for. "2 GHz", "Intel Core i5"
or "DirectX 9 card" name no model: they stay empty and the website says "Cannot tell". When a line names several
models ("GTX 660 or HD 7870") any one is enough, so the lowest-scoring one is kept.

Run: python -I scripts/db_run.py sql/migrations/004_requirement_index.sql
     python -I scripts/build_requirement_index.py
"""
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict, namedtuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from db_run import ROOT, connect  # noqa: E402

STEAM_CSV = ROOT / "data/raw/steam_full_market_2026/game_analytics.csv"
ADULT = ("hentai", "nsfw", "adult only")               # "nudity" alone also marks games like Rust
TOOLS = ("Design & Illustration", "Animation & Modeling", "Utilities", "Audio Production", "Web Publishing", "Education",
         "Game Development", "Software Training", "Video Production", "Photo Editing", "Accounting", "Documentary", "Movie",
         "Tutorial", "Short", "Episodic")            # Steam's genres for software and films
ADDON = re.compile(r"(?<![a-z])(dlc|demo|prologue|soundtracks?|ost|art ?books?|bundle|playtest|dedicated server|sdk|season pass|premium pass|battle pass|expansion pass|"
                   r"skins?|costumes?|outfits?|wallpapers?|upgrade|add-?on|"
                   r"[a-z'.]+ packs?)(?![a-z])", re.I)        # counts only for items without achievements ("Costume Quest" has them)
# Real games the rules below would hide, found by reading every hidden item with 300 or more reviews (2026-12-23).
KEEP = {22370, 32470, 33930, 1374490, 285330, 1507970, 1170760, 802200, 691020, 907370, 33110, 37400, 282010, 1135240, 317850}
ADULT_NAME = re.compile(r"\b(hentai|porn|nsfw|sex)\b", re.I)
MAX_RAM = 64                                        # a larger "minimum" is a parsing mistake


def clean(text):
    """One spelling for hardware names and requirement text."""
    text = re.sub(r"\(r\)|\(tm\)|\(c\)|[^a-z0-9+./()|,;-]+", " ", str(text or "").lower())
    text = re.sub(r"\b(nvidia|amd|ati|intel|graphics|gpu|cpu|processor|mobility)\b", " ", text)
    text = re.sub(r"\braedon\b", "radeon", text)
    text = re.sub(r"\b(rtx|gtx|gts|gt|rx|hd|uhd|r9|r7|r5|vega|arc|mx)[\s-]*(?=[a-z]?\d)", r"\1 ", text)
    text = re.sub(r"(?<=\d)\s*(ti|super|xt|gt|gts|gs)\b", r" \1", text)
    text = re.sub(r"\b(i[3579])[\s-]+(?=\d{3,5})", r"\1-", text)
    text = re.sub(r"\bfx[\s-]*(?=\d{4}\b)", "fx-", text)
    return re.sub(r"\s+", " ", text).strip()


def gpu_keys(name):
    """The ways a card is written in requirement lines. Bare numbers ("8600") keep their brand word."""
    low = re.sub(r"\s*\bseries\b", "", clean(name))
    if re.search(r"\b(laptop|mobile|max-q|embedded|with|ryzen)\b", low):
        return []
    short = re.sub(r"\b(geforce|radeon)\b", " ", low)
    short = re.sub(r"\s+", " ", short).strip()
    keys = [low]
    if re.search(r"\d", short) and re.search(r"[a-z]", short) and len(short) >= 4:
        keys.append(short)
    return [k for k in keys if re.search(r"\d", k)]


CPU_MODEL = re.compile(r"(i[3579]-\d{3,5}[a-z]{0,2}|fx-\d{4}|ryzen [3579] \d{4}[a-z0-9]{0,3}|phenom ii x[2346] \d{3,4}[a-z]?|"
                       r"athlon ii x[234] \d{3}|athlon 64 x2 \d{4}\+?|(?<=\s)[eqt]\d{4}|pentium g\d{4}|celeron [gn]?\d{3,4}|"
                       r"a(?:4|6|8|10|12)-\d{4}[a-z]?)")


def cpu_keys(name):
    match = CPU_MODEL.search(" " + clean(name))
    return [match.group(1)] if match else []


def table(rows, keys_of):
    """{key: (name, score)}; rows come best first, so the first spelling wins."""
    out = {}
    for name, score in rows:
        for key in keys_of(name):
            out.setdefault(key, (re.sub(r"\s+", " ", name).strip(), float(score)))
    return out


WORD = re.compile(r"[a-z0-9][a-z0-9+.-]*|[/()|,;]")
# "gtx 1050" must not match inside "gtx 1050 ti"; "radeon 3000 series" is a family, not the card "Radeon 3000"
VARIANT = {"ti", "super", "xt", "m", "series"}


def words_of(text):
    return [w.rstrip(".-") or w for w in WORD.findall(clean(text))]


def finder(hardware):
    """A function: requirement text -> the lowest-scoring model it names, or (None, None).

    Looks up runs of words, longest first, so it takes the same time however many models we know."""
    known = {" ".join(words_of(key)): value for key, value in hardware.items()}
    longest = max(len(key.split()) for key in known)
    seen = {}

    def find(text):
        if not text:
            return None, None
        if text not in seen:
            words, at, named = words_of(text), 0, []
            while at < len(words):
                step = 1
                for size in range(min(longest, len(words) - at), 0, -1):
                    after = words[at + size] if at + size < len(words) else ""
                    value = known.get(" ".join(words[at:at + size]))
                    if value and after not in VARIANT:
                        named.append(value)
                        step = size
                        break
                at += step
            seen[text] = min(named, key=lambda x: x[1]) if named else (None, None)
        return seen[text]
    return find


def short_label(name):
    """'Intel Core i5-2500K CPU @ 3.30GHz' -> 'Intel Core i5-2500K'."""
    if not name:
        return None
    name = re.sub(r"\((R|TM|tm|r)\)", "", name)
    name = re.sub(r"\s*(CPU)?\s*@.*$| CPU$| (Two|Dual|Quad|Four|Six|Eight|\d+)-Core Processor$| Processor$", "", name)
    return re.sub(r"\s+", " ", name).replace("CPU ", "").strip()[:200]


def ram(value):
    return float(value) if value is not None and 0 < float(value) <= MAX_RAM else None


def steam_extras():
    """{appid: Extra} from the raw file (read only)."""
    csv.field_size_limit(10**9)
    out = {}
    with open(STEAM_CSV, encoding="utf-8", errors="replace", newline="") as f:
        rows = csv.reader(f)
        header = next(rows)
        appid, good, bad, tags, genre, maker, publisher, wins, dlc = (header.index(k) for k in (
            "appid", "positive_reviews", "negative_reviews", "tags", "genre_primary", "developer", "publisher",
            "achievement_count", "dlc_count"))
        number = lambda text: float(text) if re.fullmatch(r"\d+(\.0+)?", text) else 0  # noqa: E731
        for row in rows:
            if len(row) != len(header) or not row[appid].isdigit():
                continue
            count = int(number(row[good]) + number(row[bad]))
            low = row[tags].lower()
            out[int(row[appid])] = Extra(count, any(word in low for word in ADULT), row[genre], row[maker], row[publisher],
                                          number(row[wins]) > 0, number(row[dlc]) > 0)
    return out


Extra = namedtuple("Extra", "reviews adult genre maker publisher achievements has_dlc")
NOTHING = Extra(0, False, "", "", "", False, False)


def simple(name):
    return re.sub(r"\s+", " ", re.sub(r"[\u2122\u00ae\ufffd]", "", name or "")).strip().lower()


def not_a_game(name, extra, parents):
    """Why this Steam item is hidden, or None. Steam's type field is not in our data, so this is a rule of thumb."""
    if extra.genre in TOOLS:
        return "tool or film"
    if extra.achievements:
        return None
    if ADDON.search(name) or name.startswith(("Fantasy Grounds -", "3DMark")):
        return "add-on, demo, bundle or soundtrack by name"
    low = simple(name)
    for cut in re.finditer(r"\s*[-\u2013\u2014:|]\s*", low):       # "Parent - Something" from the same company
        for maker, publisher in parents.get(low[:cut.start()], ()):
            if (publisher and publisher == extra.publisher) or (maker and maker == extra.maker):
                return "add-on of a game that sells DLC"
    return None


def tiers():
    """A function: (min GPU score, min RAM) -> light / medium / heavy, or None outside what was tested."""
    path = ROOT / "models/v2/tier.json"                 # written by scripts/eval_steam_estimate.py only when it passed
    if not path.exists():
        return lambda values: None
    model = json.loads(path.read_text(encoding="utf-8"))

    def tier(values):
        total = model["middle"]
        for name, slope in model["slope"].items():
            low, high = model["tested_range"][name]
            if not values.get(name) or not low - 1e-6 <= math.log(values[name]) <= high + 1e-6:
                return None
            total += slope * (math.log(values[name]) - model["mean"][name])
        fps = math.expm1(total)
        # Inside the tested range the formula never goes below 70 FPS, so it cannot tell medium from heavy:
        # the site says "medium or heavier" for that value.
        return "light" if fps >= 120 else "medium"
    return tier


def site_hardware(cursor):
    """Scores of the names the website offers."""
    gpus = cursor.execute("SELECT a.alias_name, MAX(g.g3d_mark) FROM dbo.gpu_aliases a JOIN dbo.gpus g "
                          "ON g.gpu_id = a.gpu_id WHERE g.g3d_mark IS NOT NULL GROUP BY a.alias_name").fetchall()
    cpus = {r[0]: r[1] for r in cursor.execute(
        "SELECT m.cpu_name, MAX(c.score_median) FROM dbo.fps_measurements m JOIN dbo.cpus c ON c.cpu_id = m.cpu_id "
        "GROUP BY m.cpu_name").fetchall()}
    gpus += cursor.execute("SELECT DISTINCT o.gpu_name, g.g3d_mark FROM dbo.own_measurements o JOIN dbo.gpus g ON g.gpu_id = o.gpu_id "
                           "WHERE g.g3d_mark IS NOT NULL AND NOT EXISTS (SELECT 1 FROM dbo.gpu_aliases a "
                           "WHERE a.alias_name = o.gpu_name)").fetchall()
    for name in json.loads((ROOT / "models/laptop_cpus.json").read_text(encoding="utf-8"))["cpus"]:
        found = cursor.execute("SELECT TOP 1 score_median FROM dbo.cpus WHERE name_key = ? ORDER BY run_count DESC",
                               name.lower()).fetchone()
        if found:
            cpus.setdefault(name, found[0])
    return [("gpu", n, float(s)) for n, s in gpus] + [("cpu", n, float(s)) for n, s in cpus.items()]


REQUIREMENTS = (
    "SELECT g.steam_appid, g.name, YEAR(g.release_date), f.game_key, r.level, r.parsed_gpu, r.parsed_cpu, r.parsed_ram_gb "
    "FROM dbo.game_requirements r JOIN dbo.games g ON g.game_id = r.game_id "
    "LEFT JOIN dbo.game_links l ON l.steam_game_id = g.game_id LEFT JOIN dbo.games f ON f.game_id = l.fps_game_id "
    "WHERE g.steam_appid IS NOT NULL AND g.name IS NOT NULL "
    "AND (r.parsed_gpu IS NOT NULL OR r.parsed_cpu IS NOT NULL OR r.parsed_ram_gb IS NOT NULL)")


def main():
    connection = connect()
    cursor = connection.cursor()
    gpu_of = finder(table(cursor.execute(
        "SELECT name, g3d_mark FROM dbo.gpus WHERE g3d_mark IS NOT NULL AND ISNULL(is_phone_soc, 0) = 0 "
        "ORDER BY LEN(name), g3d_mark DESC").fetchall(), gpu_keys))
    cpu_of = finder(table(cursor.execute("SELECT name, score_median FROM dbo.cpus ORDER BY run_count DESC").fetchall(), cpu_keys))
    with ThreadPoolExecutor(1) as pool:              # read the file while the database answers
        waiting = pool.submit(steam_extras)
        rows = cursor.execute(REQUIREMENTS).fetchall()
        extras = waiting.result()

        names = cursor.execute("SELECT steam_appid, name FROM dbo.games WHERE steam_appid IS NOT NULL AND name IS NOT NULL").fetchall()

    parents = defaultdict(list)                       # games that sell DLC, by name
    for appid, name in names:
        extra = extras.get(appid, NOTHING)
        if extra.has_dlc:
            parents[simple(name)].append((extra.maker, extra.publisher))
    games, hidden = {}, {}
    adult = 0
    for appid, name, year, key, level, gpu, cpu, memory in rows:
        extra = extras.get(appid, NOTHING)
        if extra.adult or ADULT_NAME.search(name or ""):
            adult += 1
            continue
        why = None if key else not_a_game(name, extra, parents) if appid not in KEEP else None  # a game with measured FPS always stays
        if why:
            hidden[appid] = (name, extra.reviews, why)
            continue
        entry = games.setdefault(appid, [appid, name.replace("\ufffd", "").strip(), year, extra.reviews, key] + [None] * 10)
        at = 5 if level == "minimum" else 10
        gpu_name, gpu_score = gpu_of(gpu)
        cpu_name, cpu_score = cpu_of(cpu)
        entry[at:at + 5] = [short_label(gpu_name), gpu_score, short_label(cpu_name), cpu_score, ram(memory)]

    tier_of = tiers()
    for row in games.values():
        # games with measured FPS have a real estimate instead
        row.append(None if row[4] else tier_of({"min_gpu": row[6], "min_ram": row[9]}))

    hardware = site_hardware(cursor)
    cursor.execute("DELETE FROM dbo.requirement_index; DELETE FROM dbo.site_hardware;")
    cursor.fast_executemany = True
    cursor.executemany(f"INSERT INTO dbo.requirement_index (steam_appid, name, release_year, reviews, game_key, "
                       "min_gpu_name, min_gpu, min_cpu_name, min_cpu, min_ram, rec_gpu_name, rec_gpu, rec_cpu_name, rec_cpu, rec_ram, tier) "
                       f"VALUES ({','.join('?' * 16)})", list(games.values()))
    cursor.executemany("INSERT INTO dbo.site_hardware (kind, name, score) VALUES (?,?,?)", hardware)
    connection.commit()

    with open(ROOT / "data/clean/steam_hidden_items.csv", "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([("steam_appid", "name", "reviews", "why"),
                                 *((k, *v) for k, v in sorted(hidden.items(), key=lambda x: -x[1][1]))])
    print("hidden, listed in data/clean/steam_hidden_items.csv:", len(hidden), dict(Counter(v[2] for v in hidden.values())))
    print("tier:", dict(Counter(r[15] for r in games.values())))
    rows = list(games.values())
    share = lambda i: sum(r[i] is not None for r in rows)  # noqa: E731
    print(f"{len(rows)} games; skipped {adult} requirement rows of games with adult tags; {len(hardware)} site hardware names")
    print(f"minimum named: GPU {share(6)}, CPU {share(8)}, RAM {share(9)}, all three "
          f"{sum(None not in (r[6], r[8], r[9]) for r in rows)}")
    print(f"recommended named: GPU {share(11)}, CPU {share(13)}, RAM {share(14)}, all three "
          f"{sum(None not in (r[11], r[13], r[14]) for r in rows)}")
    connection.close()


if __name__ == "__main__":
    main()

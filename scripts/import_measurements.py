"""Check a CSV of our own FPS measurements and load the good rows into EpicRigData.

Check only (saves nothing): python -I scripts/import_measurements.py data/measurements/my.csv
Load the good rows:         python -I scripts/import_measurements.py data/measurements/my.csv --load
Columns: data/measurements/README.md. Exit code 1 when a row was refused.

Every run is kept in own_measurements. fps_measurements gets the median of the runs of each setup
(kind = measured, source epicrig_measured) with training weight WEIGHT; the website uses it after retraining.
"""
import csv
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect

# ASSUMED: one careful setup of ours counts like 20 public setups with the same hardware. Not tuned: no data to tune it on yet.
WEIGHT = 20
COLUMNS = ["laptop_model", "cpu", "gpu", "ram_gb", "ram_channels", "game", "resolution", "setting", "avg_fps",
           "low_1pct_fps", "tool", "date", "notes"]
OPTIONAL = {"low_1pct_fps", "notes"}
RESOLUTIONS = {"720": 720, "1280x720": 720, "1080": 1080, "1920x1080": 1080, "1440": 1440, "2560x1440": 1440}
SETTINGS = {"low": "low", "med": "med", "medium": "med", "high": "high", "max": "max", "ultra": "max"}
CAPS = (30, 60, 75, 120, 144, 165, 240)


def key(name):
    """One spelling for names: 'NVIDIA GeForce MX130' = 'GeForce MX130', 'Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz' = 'Intel Core i5-8250U'."""
    text = re.sub(r"\((r|tm)\)|[®™]", "", (name or "").lower())
    text = re.sub(r"\bcpu\b|@.*$", " ", text)
    return re.sub(r"^(nvidia|amd|intel)\s+", "", re.sub(r"\s+", " ", text).strip())


def known_hardware(cursor):
    """gpus: {key: (site name, gpu_id, integrated, low_confidence)}; cpus: {key: (site name, cpu_id)}; games: {key: (game_id, game_key)}."""
    gpus, cpus, games = {}, {}, {}
    for name, gpu_id, integrated in cursor.execute("SELECT name, gpu_id, igpu_guess FROM dbo.gpus WHERE g3d_mark IS NOT NULL").fetchall():
        gpus.setdefault(key(name), (name, gpu_id, bool(integrated), False))
    site = json.loads((ROOT / "models/igpu_names.json").read_text(encoding="utf-8"))["names"]
    for name, gpu_id, low in cursor.execute("SELECT alias_name, gpu_id, low_confidence FROM dbo.gpu_aliases").fetchall():
        gpus[key(name)] = (name, gpu_id, name in site, bool(low))              # the name the site uses wins
    for name, cpu_id in cursor.execute("SELECT name, cpu_id FROM dbo.cpus ORDER BY run_count DESC").fetchall():
        cpus.setdefault(key(name), (re.sub(r"\s+CPU\b.*$|\s*@.*$", "", name), cpu_id))
    for name, cpu_id in cursor.execute("SELECT DISTINCT cpu_name, cpu_id FROM dbo.fps_measurements WHERE cpu_id IS NOT NULL").fetchall():
        cpus[key(name)] = (name, cpu_id)
    for game_id, game_key, name in cursor.execute("SELECT game_id, game_key, name FROM dbo.games WHERE game_key IS NOT NULL").fetchall():
        games[game_key.lower()] = (game_id, game_key)
        if name:
            games[name.lower()] = (game_id, game_key)
    for game_key, name in cursor.execute("SELECT game_key, display_name FROM dbo.site_games").fetchall():
        if game_key.lower() in games:
            games[name.lower()] = games[game_key.lower()]
    return gpus, cpus, games


def number(text, low, high, name, problems, whole=False):
    try:
        value = float(text)
    except ValueError:
        value = float("nan")
    if not low <= value <= high or (whole and value != int(value)):
        problems.append(f"{name} must be a {'whole ' if whole else ''}number from {low} to {high}, not {text!r}")
        return None
    return int(value) if whole else value


def check(row, gpus, cpus, games):
    """(values for own_measurements or None, reasons for refusing, warnings)."""
    row = {c: (row.get(c) or "").strip() for c in COLUMNS}
    problems = [f"{c} is empty" for c in COLUMNS if not row[c] and c not in OPTIONAL]
    if problems:
        return None, problems, []
    gpu, cpu, game = gpus.get(key(row["gpu"])), cpus.get(key(row["cpu"])), games.get(row["game"].lower())
    for found, what in ((gpu, "gpu"), (cpu, "cpu"), (game, "game")):
        if not found:
            near = [n for n in {"gpu": gpus, "cpu": cpus, "game": games}[what] if key(row[what]).split(" ")[-1] in n][:3]
            problems.append(f"{what} {row[what]!r} is not in our database" + (f"; similar: {', '.join(near)}" if near else ""))
    resolution = RESOLUTIONS.get(row["resolution"].lower().replace(" ", "").rstrip("p"))
    if not resolution:
        problems.append(f"resolution {row['resolution']!r} is not 720, 1080 or 1440: set one of these inside the game")
    setting = SETTINGS.get(row["setting"].lower())
    if not setting:
        problems.append(f"setting {row['setting']!r} is not low, med, high or max")
    ram = number(row["ram_gb"], 1, 128, "ram_gb", problems, whole=True)
    channels = number(row["ram_channels"], 1, 4, "ram_channels", problems, whole=True)
    if channels == 3:
        problems.append("ram_channels must be 1, 2 or 4")
    fps = number(row["avg_fps"], 1, 1000, "avg_fps", problems)
    low = number(row["low_1pct_fps"], 0, 1000, "low_1pct_fps", problems) if row["low_1pct_fps"] else None
    if fps and low and low > fps:
        problems.append("low_1pct_fps is higher than avg_fps")
    try:
        day = date.fromisoformat(row["date"])
        if not date(2015, 1, 1) <= day <= date.today():
            problems.append(f"date {day} is in the future or before 2015")
    except ValueError:
        problems.append(f"date {row['date']!r} must look like 2026-12-23")
    for column, longest in (("laptop_model", 200), ("tool", 100), ("notes", 500)):
        if len(row[column]) > longest:
            problems.append(f"{column} is longer than {longest} characters")
    if problems:
        return None, problems, []
    warnings = [f"avg_fps is about {cap}: was a frame limit or V-Sync on?" for cap in CAPS if abs(fps - cap) < 0.6]
    values = (row["laptop_model"], cpu[0], cpu[1], gpu[0], gpu[1], gpu[2], ram, channels, *game, resolution, setting,
              round(fps, 2), None if low is None else round(low, 2), row["tool"], day, row["notes"] or None)
    return values, [], warnings


def fingerprint(values, copy):
    """The same line loaded twice gives the same hash; equal lines inside one file are separate runs."""
    return hashlib.sha256("|".join(map(str, (*values, copy))).encode()).hexdigest()


def rebuild_setups(cursor):
    """One row per setup in fps_measurements, from all our runs."""
    source = cursor.execute("SELECT source_id FROM dbo.sources WHERE code = 'epicrig_measured'").fetchone()[0]
    cursor.execute("DELETE dbo.fps_measurements WHERE source_id = ?", source)
    cursor.execute("""
        INSERT dbo.fps_measurements (game_id, gpu_name, cpu_name, gpu_id, cpu_id, gpu_is_integrated, resolution, setting, fps, fps_min,
            fps_max, fps_q25, fps_q75, n_measurements, quality_label, quality_reason, source_id, collected_date, kind, low_confidence,
            training_weight)
        SELECT DISTINCT o.game_id, o.gpu_name, o.cpu_name, o.gpu_id, o.cpu_id, o.is_integrated, o.resolution, o.setting,
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY o.avg_fps) OVER (PARTITION BY o.game_id, o.gpu_name, o.cpu_name, o.resolution, o.setting),
            MIN(o.avg_fps) OVER w, MAX(o.avg_fps) OVER w,
            PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY o.avg_fps) OVER (PARTITION BY o.game_id, o.gpu_name, o.cpu_name, o.resolution, o.setting),
            PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY o.avg_fps) OVER (PARTITION BY o.game_id, o.gpu_name, o.cpu_name, o.resolution, o.setting),
            COUNT(*) OVER w, 'TRUSTED', N'own measurement', ?, MAX(o.measured_on) OVER w, 'measured', ISNULL(a.low_confidence, 0), ?
        FROM dbo.own_measurements o LEFT JOIN dbo.gpu_aliases a ON a.alias_name = o.gpu_name""".replace(
            "OVER w", "OVER (PARTITION BY o.game_id, o.gpu_name, o.cpu_name, o.resolution, o.setting)"), source, WEIGHT)
    return cursor.execute("SELECT COUNT(*) FROM dbo.fps_measurements WHERE source_id = ?", source).fetchone()[0]


def main():
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(files) != 1:
        sys.exit(__doc__)
    connection = connect()                                         # one transaction: all of it or nothing
    cursor = connection.cursor()
    lists = known_hardware(cursor)
    with open(files[0], encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"The file has no column named: {', '.join(missing)}. Start from data/measurements/template.csv.")
        rows = [(reader.line_num, row) for row in reader if any((v or "").strip() for v in row.values() if isinstance(v, str))]
    good, refused, seen = [], 0, {}
    for line, row in rows:
        values, problems, warnings = check(row, *lists)
        if problems:
            refused += 1
            print(f"line {line}: REFUSED: " + "; ".join(problems))
            continue
        copy = seen[values] = seen.get(values, 0) + 1
        good.append((fingerprint(values, copy), *values))
        print(f"line {line}: ok" + "".join(f" (check: {w})" for w in warnings))
    print(f"\n{len(good)} good, {refused} refused")
    if "--load" not in sys.argv:
        print("Checked only, nothing saved. Add --load to save the good rows.")
    elif good:
        have = {r[0] for r in cursor.execute("SELECT row_hash FROM dbo.own_measurements").fetchall()}
        new = [g for g in good if g[0] not in have]
        for g in new:
            cursor.execute("INSERT dbo.own_measurements (row_hash, laptop_model, cpu_name, cpu_id, gpu_name, gpu_id, is_integrated, ram_gb, "
                           "ram_channels, game_id, game_key, resolution, setting, avg_fps, low_1pct_fps, tool, measured_on, notes) "
                           f"VALUES ({','.join('?' * 18)})", g)
        setups = rebuild_setups(cursor)
        connection.commit()
        print(f"Loaded {len(new)} new runs ({len(good) - len(new)} were already there). Our data now has {setups} setups, weight {WEIGHT}.")
        print("Next: python -I scripts/retrain_with_measurements.py")
    sys.exit(1 if refused else 0)


if __name__ == "__main__":
    main()

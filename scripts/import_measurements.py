"""Check a CSV of our own FPS measurements and load the good rows into the database.

Check only (saves nothing): python -I scripts/import_measurements.py data/measurements/my.csv
Load the good rows:         python -I scripts/import_measurements.py data/measurements/my.csv --load
Columns: data/measurements/README.md. Exit code 1 when a row was refused.

Every run is kept in own_measurements. The next training (training/README.md) learns from the middle of the runs of each setup.
"""
import csv
import hashlib
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "database"))
from connection import connect  # noqa: E402
from training_data import count_measurements, known_names, save_measurements  # noqa: E402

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


def lists(cursor):
    """{part: {spelling: id}}. None instead of an id: two different parts are written like this, so we cannot know which one it is."""
    names, found = known_names(cursor), {"gpu": {}, "cpu": {}, "game": {}}
    for part in ("gpu", "cpu"):
        for name, place in names[part]:
            other = found[part].setdefault(key(name), place)
            if part == "gpu" and other != place:               # processors come most tested first: that one is meant
                found[part][key(name)] = None
        found[part].update({key(name): place for name, place in names[part + "_alias"]})     # the site's own names win
    for name, place in names["game"]:
        found["game"].setdefault(name.lower(), place)
    return found


def number(text, low, high, name, problems, whole=False):
    try:
        value = float(text)
    except ValueError:
        value = float("nan")
    if not low <= value <= high or (whole and value != int(value)):
        problems.append(f"{name} must be a {'whole ' if whole else ''}number from {low} to {high}, not {text!r}")
        return None
    return int(value) if whole else value


def check(row, known):
    """(values for own_measurements or None, reasons for refusing, warnings)."""
    row = {c: (row.get(c) or "").strip() for c in COLUMNS}
    problems = [f"{c} is empty" for c in COLUMNS if not row[c] and c not in OPTIONAL]
    if problems:
        return None, problems, []
    ids = {}
    for part in ("gpu", "cpu", "game"):
        text = row[part].lower() if part == "game" else key(row[part])
        ids[part] = known[part].get(text)
        if ids[part] is None and text in known[part]:
            problems.append(f"{part} {row[part]!r} is the name of two different cards")
        elif ids[part] is None:
            near = [n for n in known[part] if text and text.split(" ")[-1] in n][:3]
            problems.append(f"{part} {row[part]!r} is not in our database" + (f"; similar: {', '.join(near)}" if near else ""))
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
    return {"laptop_model": row["laptop_model"], "gpu_id": ids["gpu"], "cpu_id": ids["cpu"], "game_id": ids["game"], "ram_gb": ram,
            "ram_channels": channels, "resolution": resolution, "setting": setting, "avg_fps": round(fps, 2),
            "low_1pct": None if low is None else round(low, 2), "tool": row["tool"], "measured_on": day, "notes": row["notes"] or None}, [], warnings


def fingerprint(values, copy):
    """The same line loaded twice gives the same hash; equal lines inside one file are separate runs."""
    return hashlib.sha256("|".join(map(str, (*values.values(), copy))).encode()).hexdigest()


def read_file(path, known):
    """(good rows, how many were refused). Prints one line per row."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"The file has no column named: {', '.join(missing)}. Start from data/measurements/template.csv.")
        rows = [(reader.line_num, row) for row in reader if any((v or "").strip() for v in row.values() if isinstance(v, str))]
    good, refused, seen = [], 0, {}
    for line, row in rows:
        values, problems, warnings = check(row, known)
        if problems:
            refused += 1
            print(f"line {line}: REFUSED: " + "; ".join(problems))
            continue
        same = tuple(values.values())
        seen[same] = seen.get(same, 0) + 1
        good.append({"row_hash": fingerprint(values, seen[same]), **values})
        print(f"line {line}: ok" + "".join(f" (check: {w})" for w in warnings))
    return good, refused


def main():
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(files) != 1 or set(sys.argv[1:]) - {*files, "--load"}:
        sys.exit(__doc__)
    with connect() as connection, connection.cursor() as cursor:         # one transaction: all of it or nothing
        good, refused = read_file(files[0], lists(cursor))
        print(f"\n{len(good)} good, {refused} refused")
        if "--load" not in sys.argv:
            print("Checked only, nothing saved. Add --load to save the good rows.")
        elif good:
            new = save_measurements(cursor, good)
            print(f"Loaded {new} new runs ({len(good) - new} were already there). The database now has {count_measurements(cursor)}.")
            print("Next: training/README.md")
    sys.exit(1 if refused else 0)


if __name__ == "__main__":
    main()

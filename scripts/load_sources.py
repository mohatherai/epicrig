"""Fill dbo.sources. Every other loader looks its source_id up here by code.  Run: python -I scripts/load_sources.py"""
import hashlib

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect

RAW = ROOT / "data" / "raw"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# (id, code, name, url, license, license_quote, can_publish, allowed_use,
#  collected_date, collected_date_basis, downloaded_date, file, notes)
SOURCES = [
    (1, "openml_42737", "OpenML 42737 fps-in-video-games (Peeters, Melnikov, Huellermeier)",
     "https://www.openml.org/d/42737", "CC BY", "OpenML dataset record: licence = CC_BY", 1,
     "Use and publish with attribution: Peeters, Melnikov, Huellermeier, IDA 2021.",
     "2020-06-01", "OpenML collection_date 'June 2020' (month only)", "2026-10-15",
     RAW / "fps_benchmark_42737.csv",
     "Raw rows come from userbenchmark.com via the dataset author. Loaded as one row per setup "
     "(median of its measurements), from data/processed/fps_42737_agg.csv."),
    (2, "passmark_gpu", "PassMark GPU list (cleaned local copy)", "https://www.videocardbenchmark.net/",
     "Proprietary", None, 0,
     "Private use only. Never publish, export or commit. Its terms forbid republishing (project owner's reading).",
     "2026-12-10", "modified date of data/raw/passmark_gpu_clean.csv (INFERRED)", "2026-12-10",
     RAW / "passmark_gpu_clean.csv", "The igpu_guess and exclude_guess columns are guesses made when the file was cleaned."),
    (3, "steam_full_market_2026", "Steam Full Market Dataset (Kaggle, evyatarbensegal), game_analytics.csv",
     "https://www.kaggle.com/datasets/evyatarbensegal/steam-full-market-dataset", "MIT", "Kaggle license field: MIT", 0,
     "Research use. Not cleared for publishing: the requirement text belongs to Valve and the publishers, "
     "and the uploader's MIT label may not cover it.",
     "2026-03-19", "Kaggle lastUpdated of version 1", "2026-12-21",
     RAW / "steam_full_market_2026" / "game_analytics.csv", None),
    (4, "blender_open_data", "Blender Open Data, snapshot of 2026-12-21", "https://opendata.blender.org/download/",
     "CC0 1.0", "The data in this archive is licensed under the CC0 - Creative Commons Zero license .", 1,
     "Display and comparison only, until the project owner decides otherwise: opendata.blender.org/robots.txt "
     "says 'Content-Signal: search=yes,ai-train=no,use=reference'.",
     "2026-12-21", "snapshot date in the archive's file name", "2026-12-21",
     RAW / "blender_open_data" / "opendata-latest.zip",
     "Scores are Blender Cycles render speed (samples per minute, 3 scenes summed), not gaming performance."),
    (5, "epicrig_gpu_matching", "EpicRig name matching: FPS dataset GPU names to PassMark GPUs", None,
     "Own work", None, 0, "Private: each alias points at a PassMark row.",
     "2026-12-21", "date the matching was run", None, None,
     "exact / same_model (load_gpus.py), spelling (review_gpus.py SAFE_AUTO), manual (apply_gpu_decisions.py). "
     "Unresolved names: data/clean/gpu_review_for_me.csv."),
    (6, "epicrig_cpu_matching", "EpicRig name matching: FPS dataset CPU names to Blender CPUs", None,
     "Own work", None, 1, "Publishable: built from CC BY (OpenML) and CC0 (Blender) names.",
     "2026-12-22", "date the matching was run", None, None,
     "spelling (review_cpus.py SAFE_AUTO), manual (apply_cpu_decisions.py). Unresolved: data/clean/cpu_review_for_me.csv."),
    (7, "epicrig_game_linking", "EpicRig links: FPS dataset games to Steam games", None,
     "Own work", None, 0, "Private until the Steam source is cleared for publishing.",
     "2026-12-22", "date the linking was run", None, None,
     "exact_name (link_games.py), manual (apply_game_decisions.py). Review file: data/clean/game_link_review.csv."),
]


def main():
    connection = connect()
    cursor = connection.cursor()
    # update in place (other tables reference these rows), insert the new ones
    columns = ["source_id", "code", "name", "url", "license", "license_quote", "can_publish", "allowed_use",
               "collected_date", "collected_date_basis", "downloaded_date", "file_sha256", "notes"]
    for row in SOURCES:
        *fields, path, notes = row
        values = fields + [sha256(path) if path else None, notes]
        if cursor.execute("SELECT 1 FROM dbo.sources WHERE source_id = ?", values[0]).fetchone():
            cursor.execute("UPDATE dbo.sources SET " + ", ".join(f"{c} = ?" for c in columns[1:]) + " WHERE source_id = ?",
                           *values[1:], values[0])
        else:
            cursor.execute(f"INSERT INTO dbo.sources ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})", *values)
    connection.commit()
    for r in cursor.execute("SELECT source_id, code, license, can_publish FROM dbo.sources ORDER BY source_id"):
        print(tuple(r))


if __name__ == "__main__":
    main()

"""Build dbo.cpus from the Blender Open Data zip (streamed; nothing is extracted to disk).

Uses schema v4 CPU results only (the older schemas have no samples-per-minute score).
  1. One run = one benchmark id on one Blender version with all three scenes (monster, junkshop, classroom);
     its score is the three samples-per-minute values summed.
  2. Blender versions render at different speeds, so a factor per version (major.minor) is estimated from
     CPUs that were run on several versions: log(score) = cpu effect + version effect, fitted with medians.
     Every run is converted to the reference version (the one with the most runs).
  3. Per CPU: median, 10th and 90th percentile of the converted runs, and the run count.
Writes data/clean/cpu_scores.csv and data/clean/blender_version_factors.csv, then loads dbo.cpus.
Run: python -I scripts/load_cpus.py
"""
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect, sources_by_code

ZIP = ROOT / "data/raw/blender_open_data/opendata-latest.zip"
CLEAN = ROOT / "data/clean"
SCENES = {"monster", "junkshop", "classroom"}


def cpu_key(name):
    """'Intel(R) Core(TM) i5-6200U CPU @ 2.30GHz' -> 'intel core i5-6200u'. Same rule is used for FPS names."""
    s = re.sub(r"\((?:R|TM)\)|\bCPU\b|@.*|\d+-Core Processor|(?:Six|Quad|Eight|Dual|Triple)-Core Processor"
               r"|with Radeon.*|\bAPU\b|Processor|\d+th Gen", "", str(name), flags=re.I)
    return re.sub(r"\s+", " ", s).strip().lower()


def stream_runs():
    rows, bad = [], 0
    with zipfile.ZipFile(ZIP) as z:
        member = next(n for n in z.namelist() if n.endswith(".jsonl"))
        with z.open(member) as f:
            for line in f:
                try:
                    doc = json.loads(line)
                    if doc.get("schema_version") != "v4":
                        continue
                    data = doc["data"] if isinstance(doc["data"], list) else [doc["data"]]
                    for r in data:
                        info = r.get("device_info") or {}
                        if info.get("device_type") != "CPU":
                            continue
                        names = {c.get("name") if isinstance(c, dict) else c for c in info.get("compute_devices") or []}
                        spm = (r.get("stats") or {}).get("samples_per_minute")
                        scene = (r.get("scene") or {}).get("label")
                        version = str((r.get("blender_version") or {}).get("version") or "")
                        if len(names) == 1 and spm and spm > 0 and scene in SCENES and version:
                            rows.append((doc["id"], names.pop(), version, scene, float(spm)))
                except (ValueError, KeyError, TypeError, AttributeError):
                    bad += 1
    return pd.DataFrame(rows, columns=["id", "device", "version", "scene", "spm"]), bad


def main():
    results, bad = stream_runs()
    results = results.drop_duplicates(["id", "version", "scene"])
    runs = results.groupby(["id", "device", "version"]).agg(score=("spm", "sum"), scenes=("scene", "nunique")).reset_index()
    print(f"v4 CPU scene results {len(results):,}, unparsed records {bad}, runs {len(runs):,}, "
          f"complete (3 scenes) {(runs.scenes == 3).sum():,}")
    runs = runs[runs.scenes == 3].copy()
    runs["key"] = runs["device"].map(cpu_key)
    runs = runs[runs["key"] != ""]
    runs["minor"] = runs["version"].str.extract(r"^(\d+\.\d+)")[0]
    runs["log"] = np.log(runs["score"])

    ref = runs["minor"].value_counts().idxmax()
    ver = pd.Series(0.0, index=runs["minor"].unique())
    for _ in range(30):
        cpu = (runs["log"] - runs["minor"].map(ver)).groupby(runs["key"]).median()
        new = (runs["log"] - runs["key"].map(cpu)).groupby(runs["minor"]).median()
        new -= new[ref]
        if np.abs(new - ver).max() < 1e-6:
            break
        ver = new
    factors = pd.DataFrame({"version": ver.index, "factor_vs_ref": np.exp(ver.values).round(4),
                            "runs": runs["minor"].value_counts().reindex(ver.index).values}).sort_values("version")
    factors.to_csv(CLEAN / "blender_version_factors.csv", index=False)
    print(f"reference version {ref}; factors (score on that version / score on {ref}):")
    print(factors.to_string(index=False))

    runs["corrected"] = runs["score"] / runs["minor"].map(np.exp(ver))
    spelling = runs.groupby("key")["device"].agg(lambda s: s.value_counts().idxmax())
    q = runs.groupby("key")["corrected"]
    cpus = pd.DataFrame({"name": spelling, "score_median": q.median(), "score_low": q.quantile(0.1),
                         "score_high": q.quantile(0.9), "run_count": q.size()}).reset_index()
    cpus = cpus.rename(columns={"key": "name_key"}).sort_values("score_median")
    cpus[["score_median", "score_low", "score_high"]] = cpus[["score_median", "score_low", "score_high"]].round(3)
    cpus["low_confidence"] = (cpus["run_count"] < 5).astype(int)
    cpus.to_csv(CLEAN / "cpu_scores.csv", index=False)

    connection = connect()
    cursor = connection.cursor()
    cursor.fast_executemany = True
    source_id, collected = sources_by_code(cursor)["blender_open_data"]
    cursor.execute("UPDATE dbo.fps_measurements SET cpu_id = NULL; DELETE FROM dbo.cpu_aliases; DELETE FROM dbo.cpus;")
    # cpu_aliases are rebuilt by review_cpus.py and apply_cpu_decisions.py afterwards
    cursor.executemany("INSERT INTO dbo.cpus (name, name_key, score_median, score_low, score_high, run_count, "
                       "reference_version, source_id, collected_date, kind) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       [(r.name, r.name_key, r.score_median, r.score_low, r.score_high, int(r.run_count), ref,
                         source_id, collected, "inferred") for r in cpus.itertuples()])
    connection.commit()
    print("cpus loaded:", cursor.execute("SELECT COUNT(*), SUM(CAST(low_confidence AS INT)) FROM dbo.cpus").fetchone(),
          "(rows, low confidence)")


if __name__ == "__main__":
    main()

"""Load the 71,964 FPS setups with their quality labels.

TRUSTED and SUSPECT rows go to dbo.fps_measurements (only TRUSTED is training-eligible);
REJECTED rows go to dbo.fps_rejected. GPU and CPU ids are filled only through safe matches:
  gpu_id  via dbo.gpu_aliases (exact / same-model names); otherwise NULL and listed in data/clean/gpu_review.csv
  cpu_id  via the same CPU-name rule as load_cpus.py, then dbo.cpu_aliases; otherwise NULL and listed in data/clean/cpu_review.csv
Run: python -I scripts/load_fps.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect, sources_by_code
from load_cpus import cpu_key

LABELS = ROOT / "scratch/quality/fps_row_labels.csv"


def main():
    d = pd.read_csv(LABELS)
    print("label file rows:", len(d), d["label"].value_counts().to_dict())
    for c in ["FPS", "fps_min", "fps_max", "q25", "q75"]:
        d[c] = d[c].round(2)

    connection = connect()
    cursor = connection.cursor()
    cursor.fast_executemany = True
    source_id, collected = sources_by_code(cursor)["openml_42737"]
    games = dict(cursor.execute("SELECT game_key, game_id FROM dbo.games WHERE game_key IS NOT NULL").fetchall())
    gpus = dict(cursor.execute("SELECT alias_name, gpu_id FROM dbo.gpu_aliases WHERE alias_source_id = ?", source_id).fetchall())
    cpus = dict(cursor.execute("SELECT name_key, cpu_id FROM dbo.cpus").fetchall())
    d["game_id"] = d["GameName"].map(games)
    d["gpu_id"] = d["GpuName"].map(gpus)
    cpu_alias = dict(cursor.execute("SELECT alias_name, cpu_id FROM dbo.cpu_aliases WHERE alias_source_id = ?", source_id).fetchall())
    d["cpu_id"] = d["CpuName"].map(cpu_key).map(cpus).fillna(d["CpuName"].map(cpu_alias))
    assert d["game_id"].notna().all(), "a game in the FPS file has no games row"

    def opt(v):
        return None if pd.isna(v) else int(v)

    cursor.execute("DELETE FROM dbo.fps_rejected; DELETE FROM dbo.fps_measurements;")
    keep = d[d["label"].isin(["TRUSTED", "SUSPECT"])]
    cursor.executemany(
        "INSERT INTO dbo.fps_measurements (game_id, gpu_name, cpu_name, gpu_id, cpu_id, gpu_is_integrated, resolution, setting, "
        "fps, fps_min, fps_max, fps_q25, fps_q75, n_measurements, quality_label, quality_reason, source_id, collected_date, kind) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(int(r.game_id), r.GpuName, r.CpuName, opt(r.gpu_id), opt(r.cpu_id), int(bool(r.integrated)), int(r.GameResolution),
          r.GameSetting, r.FPS, r.fps_min, r.fps_max, r.q25, r.q75, int(r.n), r.label, r.reason, source_id, collected, "measured")
         for r in keep.itertuples()])
    rejected = d[d["label"] == "REJECTED"]
    cursor.executemany(
        "INSERT INTO dbo.fps_rejected (game_id, gpu_name, cpu_name, gpu_is_integrated, resolution, setting, fps, n_measurements, "
        "quality_label, quality_reason, source_id, collected_date, kind) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(int(r.game_id), r.GpuName, r.CpuName, int(bool(r.integrated)), int(r.GameResolution), r.GameSetting, r.FPS, int(r.n),
          r.label, r.reason, source_id, collected, "measured") for r in rejected.itertuples()])
    cursor.execute("UPDATE m SET m.low_confidence = 1 FROM dbo.fps_measurements m JOIN dbo.gpu_aliases a "
                   "ON a.alias_name = m.gpu_name WHERE a.low_confidence = 1")
    connection.commit()

    cpu_missing = (d[d["cpu_id"].isna()].groupby("CpuName")
                   .agg(fps_rows=("label", "size"), trusted_rows=("label", lambda s: int((s == "TRUSTED").sum())))
                   .reset_index().rename(columns={"CpuName": "fps_cpu_name"}))
    cpu_missing["blender_key_tried"] = cpu_missing["fps_cpu_name"].map(cpu_key)
    cpu_missing.sort_values("trusted_rows", ascending=False).to_csv(ROOT / "data/clean/cpu_review.csv", index=False)

    t = keep[keep["label"] == "TRUSTED"]
    print("fps_measurements:", len(keep), "| fps_rejected:", len(rejected), "| training-eligible:", len(t))
    print(f"training rows with gpu_id: {t['gpu_id'].notna().mean():.1%}, with cpu_id: {t['cpu_id'].notna().mean():.1%}, "
          f"both: {(t['gpu_id'].notna() & t['cpu_id'].notna()).mean():.1%}")
    print("CPU names without a Blender score:", len(cpu_missing), "(data/clean/cpu_review.csv)")
    ig = d[d["integrated"].astype(bool)].groupby("GpuName")["label"].value_counts().unstack(fill_value=0)
    ig = ig.reindex(columns=["TRUSTED", "SUSPECT", "REJECTED"], fill_value=0).sort_values("TRUSTED", ascending=False)
    print("integrated GPUs by label (all rows):", ig.sum().to_dict())
    print(ig.to_string())


if __name__ == "__main__":
    main()

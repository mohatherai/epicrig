"""Load PassMark GPUs (private) and the safe FPS-name -> GPU aliases.

An alias is written only when
  exact:      the normalised FPS name equals the normalised name of exactly ONE PassMark GPU, or
  same_model: the names differ only in spelling - identical model numbers AND identical variant words
              (so 'HD 7970' never matches 'HD 7970M', and 'GTX 1050 3 GB' does match 'GTX 1050 3GB').
Everything else goes to data/clean/gpu_review.csv with the reason. Nothing is guessed.
Run: python -I scripts/load_gpus.py
"""
import difflib
import re

import pandas as pd

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect, sources_by_code

CLEAN = ROOT / "data" / "clean"
DROP = {"nvidia", "geforce", "amd", "ati", "intel", "graphics"}
MODEL_DROP = DROP | {"radeon"}
SIZE = {"gb", "mb"}                 # "3 GB" vs "3GB" is spelling; memory types (GDDR5X) are variants


def norm(name):
    """Lower case, punctuation to spaces, vendor words removed."""
    words = re.sub(r"[^a-z0-9]+", " ", str(name).lower()).split()
    return " ".join(w for w in words if w not in DROP)


def model(name):
    """(model numbers, variant words): '6730M' -> numbers {'6730'}, variants {'m'}."""
    words = re.sub(r"[^a-z0-9]+", " ", str(name).lower().replace("max-q", "maxq")).split()
    numbers, variants = set(), set()
    for w in words:
        if w in MODEL_DROP or w in SIZE:
            continue
        m = re.fullmatch(r"([a-z]*)(\d+)([a-z]*)", w)
        if m:
            numbers.add(m[2])
            variants |= {x for x in (m[1], m[3]) if x and x not in SIZE}
        else:
            variants.add(w)
    return frozenset(numbers), frozenset(variants)


def flag(v):
    return None if pd.isna(v) else v


def positive(v, cast=float):
    """0 or blank in the file means 'not listed', stored as NULL."""
    return cast(v) if pd.notna(v) and v > 0 else None


def main():
    pm = pd.read_csv(ROOT / "data/raw/passmark_gpu_clean.csv", encoding="utf-8-sig")
    fps = pd.read_csv(ROOT / "data/processed/fps_42737_agg.csv", usecols=["GpuName"])
    labels = pd.read_csv(ROOT / "scratch/quality/fps_row_labels.csv", usecols=["GpuName", "label", "integrated"])
    pm["name_key"] = pm["name"].map(norm)

    connection = connect()
    cursor = connection.cursor()
    cursor.fast_executemany = True
    src = sources_by_code(cursor)
    pm_id, pm_date = src["passmark_gpu"]
    cursor.execute("DELETE FROM dbo.gpu_aliases; DELETE FROM dbo.gpus;")
    rows = [(r.name, r.name_key, flag(r.category), int(r.is_mobile), int(r.is_desktop), int(r.is_workstation),
             int(r.igpu_guess), int(r.exclude_guess), int(r.is_phone_soc), int(r.g3d_mark) if r.g3d_mark > 0 else None,
             int(r.g2d_mark) if r.g2d_mark > 0 else None, positive(r.tdp_w), positive(r.vram_mb, int),
             pm_id, pm_date, "measured") for r in pm.itertuples()]
    cursor.executemany("INSERT INTO dbo.gpus (name, name_key, category, is_mobile, is_desktop, is_workstation, igpu_guess, "
                       "exclude_guess, is_phone_soc, g3d_mark, g2d_mark, tdp_w, vram_mb, source_id, collected_date, kind) "
                       "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    gpu_id = dict(cursor.execute("SELECT name, gpu_id FROM dbo.gpus").fetchall())

    by_key = pm.groupby("name_key")["name"].apply(list).to_dict()
    pm_model = pm.assign(model=pm["name"].map(model)).groupby("model")["name"].apply(list).to_dict()
    keys = list(by_key)
    stats = labels.groupby("GpuName").agg(fps_rows=("label", "size"),
                                          trusted_rows=("label", lambda s: int((s == "TRUSTED").sum())),
                                          integrated=("integrated", "max"))
    aliases, review = [], []
    for name in sorted(fps["GpuName"].dropna().unique()):
        exact = by_key.get(norm(name), [])
        same = pm_model.get(model(name), []) if model(name)[0] else []
        if len(exact) == 1:
            aliases.append((name, exact[0], "exact"))
        elif not exact and len(same) == 1:
            aliases.append((name, same[0], "same_model"))
        else:
            near = difflib.get_close_matches(norm(name), keys, n=3, cutoff=0.6)
            options = [n for k in near for n in by_key[k]]
            numbers = model(name)[0]
            if len(exact) > 1:
                reason = f"exact name matches {len(exact)} PassMark GPUs"
                options = exact
            elif len(same) > 1:
                reason = f"same model matches {len(same)} PassMark GPUs"
                options = same
            elif any(model(o)[0] == numbers for o in options):
                reason = "same model number, different variant word (e.g. M, OEM, Ti, Max-Q)"
            elif options:
                reason = "nearest names have a different model number"
            else:
                reason = "no similar PassMark name"
            review.append({"fps_gpu_name": name, "reason": reason, "candidates": " | ".join(options[:5]),
                           **stats.loc[name].to_dict()})
    a_id, a_date = src["epicrig_gpu_matching"]
    cursor.executemany("INSERT INTO dbo.gpu_aliases (alias_name, alias_source_id, gpu_id, match_method, source_id, "
                       "collected_date, kind) VALUES (?,?,?,?,?,?,?)",
                       [(n, src["openml_42737"][0], gpu_id[p], m, a_id, a_date, "inferred") for n, p, m in aliases])
    connection.commit()
    rv = pd.DataFrame(review).sort_values(["trusted_rows", "fps_rows"], ascending=False)
    rv.to_csv(CLEAN / "gpu_review.csv", index=False)

    print("gpus loaded:", cursor.execute("SELECT COUNT(*) FROM dbo.gpus").fetchval(), "of", len(pm))
    print("aliases:", pd.Series([m for *_, m in aliases]).value_counts().to_dict(), "| review:", len(rv),
          "| FPS GPU names:", fps["GpuName"].nunique())
    print(rv["reason"].value_counts().to_string())
    print("same_model aliases:", [(n, p) for n, p, m in aliases if m == "same_model"])
    print("review rows holding the most TRUSTED rows:")
    print(rv.head(12)[["fps_gpu_name", "trusted_rows", "reason", "candidates"]].to_string(index=False))


if __name__ == "__main__":
    main()

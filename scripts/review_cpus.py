"""Classify every FPS CPU name without a Blender score, and write data/clean/cpu_review_for_me.csv.

Candidates are Blender CPUs (dbo.cpus.name_key) of the same family (Pentium, Athlon, Core i7, A6...) with the exact
same model number: letter prefix + digits
('E5700', 'G645', '920', '5350' in 'A6-5350M'). Compared on brand, model, variant (every other word: family such as
i7 / Athlon II X4 / Pentium, suffix letters such as M, T, X, U, E, K) and generation (model's leading digits).
Spelling-only words are ignored: vendor, 'Core', 'CPU', 'Processor', 'Dual-Core', 'Gold'/'Silver' (Pentium branding).
Classes:
  SAFE_AUTO  exactly one Blender CPU with the same brand, model and variant: added to dbo.cpu_aliases ('spelling').
  NEEDS_ME   a Blender CPU with the same model number but a different variant, or several.
  NO_MATCH   no Blender CPU with the same brand and model number.
Run: python -I scripts/review_cpus.py
"""
import difflib
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect, sources_by_code
from load_cpus import cpu_key

OUT = ROOT / "data/clean/cpu_review_for_me.csv"
SPELLING = {"intel", "amd", "core", "cpu", "processor", "dual", "gold", "silver", "r", "tm"}


def brand(name):
    n = name.lower()
    if re.search(r"intel|pentium|celeron|xeon|\bcore\b", n):
        return "intel"
    if re.search(r"\bamd\b|athlon|ryzen|phenom|\bfx\b|sempron|opteron|turion|\ba\d+\b", n):
        return "amd"
    return "other"


FAMILIES = ("pentium", "celeron", "xeon", "athlon", "ryzen", "phenom", "sempron", "turion", "fx",
            "i3", "i5", "i7", "i9", "a4", "a6", "a8", "a9", "a10", "a12")


def family(name):
    """First family word: 'Intel Core i7-920' -> i7, 'AMD Athlon II X2 270' -> athlon, 'AMD A6-5350M' -> a6."""
    words = re.sub(r"[^a-z0-9]+", " ", cpu_key(name)).split()
    return next((w for w in words if w in FAMILIES), None)


def parse(name):
    """-> (model, variant tuple, generation)."""
    words = [w for w in re.sub(r"[^a-z0-9+]+", " ", cpu_key(name)).split() if w not in SPELLING]
    model, variant = None, []
    for w in words:
        m = re.fullmatch(r"([a-z]{0,2})(\d{3,5})([a-z+]*)", w)
        if model is None and m:
            model = m[1] + m[2]
            if m[3]:
                variant.append(m[3])
        else:
            variant.append(w)
    digits = re.sub(r"\D", "", model or "")
    return model, tuple(sorted(variant)), digits[:1] if len(digits) == 4 else "1" if len(digits) == 3 else digits


def classify(name, blender):
    b, fam, (model, variant, gen) = brand(name), family(name), parse(name)
    scored = []
    for c in blender:
        if c["brand"] != b or model is None or c["parsed"][0] != model or c["family"] != fam:
            continue   # same model number in another family (Athlon II X2 270 vs Ryzen 9 270) is not a candidate
        cv, cg = c["parsed"][1], c["parsed"][2]
        only_fps, only_bl = sorted(set(variant) - set(cv)), sorted(set(cv) - set(variant))
        marks = f"brand=Y model=Y variant={'Y' if cv == variant else 'N'} generation={'Y' if cg == gen else 'N'}"
        diff = "; ".join(x for x in (only_fps and "FPS name adds " + "+".join(only_fps),
                                      only_bl and "Blender adds " + "+".join(only_bl)) if x)
        score = marks + (f" ({diff})" if diff else "") + f", {c['run_count']} runs"
        rank = (cv == variant, cg == gen, -len(only_fps) - len(only_bl), c["run_count"],
                difflib.SequenceMatcher(None, cpu_key(name), c["key"]).ratio())
        scored.append((rank, c["key"], score, cv == variant))
    scored.sort(key=lambda s: s[0], reverse=True)
    identical = [s for s in scored if s[3]]
    if len(identical) == 1:
        cls, reason = "SAFE_AUTO", "one Blender CPU with the same brand, model and variant; spelling differs only"
    elif len(identical) > 1:
        cls, reason = "NEEDS_ME", f"{len(identical)} Blender CPUs with the same brand, model and variant"
    elif scored:
        cls, reason = "NEEDS_ME", "same model number, different variant: " + scored[0][2]
    else:
        cls, reason = "NO_MATCH", "no Blender CPU with the same brand, family and model number"
    top = scored[:3] + [(None, None, None, None)] * 3
    return cls, reason, [t[1] for t in top[:3]], [t[2] for t in top[:3]]


def main():
    connection = connect()
    cursor = connection.cursor()
    src = sources_by_code(cursor)
    fps_source = src["openml_42737"][0]
    match_source, match_date = src["epicrig_cpu_matching"]
    unmatched = pd.DataFrame([tuple(r) for r in cursor.execute(
        "SELECT cpu_name, SUM(CASE WHEN quality_label = 'TRUSTED' THEN 1 ELSE 0 END), COUNT(*) FROM dbo.fps_measurements "
        "WHERE cpu_id IS NULL GROUP BY cpu_name")], columns=["fps_name", "training_rows", "kept_rows"])
    resolved = {cpu_key(n) for (n,) in cursor.execute("SELECT DISTINCT cpu_name FROM dbo.fps_measurements WHERE cpu_id IS NOT NULL")}
    aliased = {n for (n,) in cursor.execute("SELECT alias_name FROM dbo.cpu_aliases")}
    rejected_only = [n for (n,) in cursor.execute("SELECT DISTINCT cpu_name FROM dbo.fps_rejected WHERE cpu_name NOT IN "
                                                  "(SELECT cpu_name FROM dbo.fps_measurements)")
                     if cpu_key(n) not in resolved and n not in aliased]
    unmatched = pd.concat([unmatched, pd.DataFrame({"fps_name": rejected_only, "training_rows": 0, "kept_rows": 0})])
    blender = [{"key": k, "brand": brand(n), "family": family(k), "parsed": parse(k), "run_count": r, "cpu_id": i}
               for i, k, n, r in cursor.execute("SELECT cpu_id, name_key, name, run_count FROM dbo.cpus").fetchall()]
    cpu_id = {c["key"]: c["cpu_id"] for c in blender}

    rows = []
    for r in unmatched.itertuples():
        cls, reason, names, scores = classify(r.fps_name, blender)
        rows.append({"fps_name": r.fps_name, "training_rows": int(r.training_rows), "best_candidate": names[0],
                     "runner_up": names[1], "class": cls, "reason": reason, "my_decision": "",
                     "third_candidate": names[2], "best_score": scores[0], "runner_up_score": scores[1],
                     "third_score": scores[2], "all_kept_rows": int(r.kept_rows)})
    out = pd.DataFrame(rows).sort_values(["training_rows", "all_kept_rows", "fps_name"], ascending=[False, False, True])
    if OUT.exists():
        old = pd.read_csv(OUT, dtype=str, keep_default_na=False).set_index("fps_name")["my_decision"]
        out["my_decision"] = out["fps_name"].map(old).fillna("")
    out.to_csv(OUT, index=False)

    auto = out[out["class"] == "SAFE_AUTO"]
    for r in auto.itertuples():
        cursor.execute("INSERT INTO dbo.cpu_aliases (alias_name, alias_source_id, cpu_id, match_method, source_id, "
                       "collected_date, kind) VALUES (?,?,?,?,?,?,?)",
                       r.fps_name, fps_source, cpu_id[r.best_candidate], "spelling", match_source, match_date, "inferred")
        cursor.execute("UPDATE dbo.fps_measurements SET cpu_id = ? WHERE cpu_name = ?", cpu_id[r.best_candidate], r.fps_name)
    connection.commit()
    print(out.groupby("class").agg(names=("fps_name", "size"), names_in_training=("training_rows", lambda s: int((s > 0).sum())),
                                   training_rows=("training_rows", "sum")).to_string())
    print("SAFE_AUTO added:", [(r.fps_name, r.best_candidate) for r in auto.itertuples()])
    print(f"wrote {OUT.relative_to(ROOT)} ({len(out)} names)")


if __name__ == "__main__":
    main()

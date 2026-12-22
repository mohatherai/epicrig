"""Classify every FPS GPU name that has no gpu_id yet, and write data/clean/gpu_review_for_me.csv.

Each name is compared with all PassMark GPUs on four points:
  brand      NVIDIA / AMD / Intel / other
  model      the model number with its letter prefix ('GTX 1060' -> 1060, 'G210' -> g210, '250E' -> 250)
  variant    every other word: suffixes (Ti, Super, M, X, E), OEM, Mobile, Max-Q, memory size, GDDR type, Gbps,
             Rev, Mac Edition, '/' rebrand lists. Vendor words and 'with ... Design' are spelling, not variant.
  generation series (GTX, GT, RX, HD, R7...) and the model's leading digit(s)
Classes:
  SAFE_AUTO  exactly one PassMark GPU has the same brand, model and variant (names differ only in spelling,
             spacing or vendor prefix). Added to dbo.gpu_aliases (match_method 'spelling') by this script.
  NEEDS_ME   some PassMark GPU has the same brand and model, but the variant differs or there are several.
  NO_MATCH   no PassMark GPU with the same brand and model number.
The CSV holds PassMark names: data/clean/ is git-ignored; never publish it.
Run: python -I scripts/review_gpus.py
"""
import difflib
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect, sources_by_code

OUT = ROOT / "data/clean/gpu_review_for_me.csv"
SPELLING = {"nvidia", "geforce", "amd", "ati", "radeon", "intel", "graphics", "with", "design", "series", "tm", "r"}
SERIES = re.compile(r"^(gtx|gts|gt|rtx|rx|hd|mx|r[3-9]|x)(\d+[a-z]*)$")


def brand(name):
    n = name.lower()
    if re.search(r"nvidia|geforce|quadro|\bnvs\b|\bgrid\b|tesla|\bgtx?\b|\brtx\b|nforce", n):
        return "nvidia"
    if re.search(r"\bamd\b|\bati\b|radeon|firepro|firegl|mobility|\brage\b", n):
        return "amd"
    if re.search(r"intel|\biris\b|\buhd\b|\barc\b", n):
        return "intel"
    return "other"


def parse(name):
    """-> (model, variant tuple, generation, other models named after a '/' as in 'RX 470/570')."""
    n = name.lower().replace("max-q", "maxq").replace("(mobile)", " mobile ").replace("/", " / ")
    n = re.sub(r"(\d+)\s*(gb|mb)\b", r"\1\2", n)
    words = []
    for w in re.sub(r"[^a-z0-9+/]+", " ", n).split():
        m = SERIES.match(w)
        words += [m[1], m[2]] if m else [w]
    words = [w for w in words if w not in SPELLING]
    model, series, variant, alts, slash = None, None, [], set(), False
    for w in words:
        slash = slash or w == "/"
        m = re.fullmatch(r"([a-z]{0,2})(\d{2,5})([a-z+]*)", w)
        if slash and m and model is not None:
            alts.add(m[1] + m[2])
        m = re.fullmatch(r"([a-z]{0,2})(\d{2,5})([a-z+]*)", w)
        if model is None and m and not re.fullmatch(r"\d+(gb|mb|gbps)", w) and not re.fullmatch(r"r\d", w):
            model = m[1] + m[2]
            if m[3]:
                variant.append(m[3])
        elif w in ("gtx", "gts", "gt", "rtx", "rx", "hd", "mx", "r3", "r5", "r7", "r9", "x") and model is None:
            series = w
            variant.append(w)
        else:
            variant.append(w)
    digits = re.sub(r"\D", "", model or "")
    lead = digits[:2] if len(digits) == 4 else digits[:1]
    return model, tuple(sorted(variant)), (series, lead), frozenset(alts)


def compare(fps, pm):
    (fm, fv, fg, _), (pm_m, pv, pg, alts) = fps["parsed"], pm["parsed"]
    return {"brand": fps["brand"] == pm["brand"], "model": fm is not None and (fm == pm_m or fm in alts), "variant": fv == pv,
            "generation": fg == pg,
            "only_fps": sorted(set(fv) - set(pv)), "only_pm": sorted(set(pv) - set(fv))}


def describe(c):
    marks = " ".join(f"{k}={'Y' if c[k] else 'N'}" for k in ("brand", "model", "variant", "generation"))
    diff = []
    if c["only_fps"]:
        diff.append("FPS name adds " + "+".join(c["only_fps"]))
    if c["only_pm"]:
        diff.append("PassMark adds " + "+".join(c["only_pm"]))
    return marks + (f" ({'; '.join(diff)})" if diff else "")


def classify(name, passmark):
    me = {"brand": brand(name), "parsed": parse(name)}
    scored = []
    for p in passmark:
        if "ryzen" in p["name"].lower() and "ryzen" not in name.lower():
            continue   # PassMark lists APUs as 'Ryzen ... with Radeon'; not a match for a GPU name
        c = compare(me, p)
        if not (c["brand"] and c["model"]):
            continue
        similarity = difflib.SequenceMatcher(None, name.lower(), p["name"].lower()).ratio()
        scored.append(((c["variant"], c["generation"], len(c["only_fps"]) + len(c["only_pm"]) == 0, -len(c["only_fps"]) - len(c["only_pm"]), similarity), p["name"], c))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:3]
    identical = [s for s in scored if s[2]["variant"]]
    if len(identical) == 1:
        cls, reason = "SAFE_AUTO", "one PassMark GPU with the same brand, model and variant; spelling differs only"
    elif len(identical) > 1:
        cls, reason = "NEEDS_ME", f"{len(identical)} PassMark rows with the same brand, model and variant (duplicates or rebrands)"
    elif scored:
        cls, reason = "NEEDS_ME", "same model number, different variant: " + describe(top[0][2])
    else:
        cls, reason = "NO_MATCH", "no PassMark GPU with the same brand and model number"
    names = [t[1] for t in top] + [None, None, None]
    scores = [describe(t[2]) for t in top] + [None, None, None]
    return cls, reason, names[:3], scores[:3]


def main():
    connection = connect()
    cursor = connection.cursor()
    fps_source = sources_by_code(cursor)["openml_42737"][0]
    match_source, match_date = sources_by_code(cursor)["epicrig_gpu_matching"]
    unmatched = pd.DataFrame([tuple(r) for r in cursor.execute(
        "SELECT gpu_name, SUM(CASE WHEN quality_label = 'TRUSTED' THEN 1 ELSE 0 END), COUNT(*) FROM dbo.fps_measurements "
        "WHERE gpu_id IS NULL GROUP BY gpu_name")], columns=["fps_name", "training_rows", "kept_rows"])
    rejected_only = [r[0] for r in cursor.execute(
        "SELECT DISTINCT gpu_name FROM dbo.fps_rejected r WHERE NOT EXISTS (SELECT 1 FROM dbo.gpu_aliases a "
        "WHERE a.alias_name = r.gpu_name) AND gpu_name NOT IN (SELECT gpu_name FROM dbo.fps_measurements)")]
    unmatched = pd.concat([unmatched, pd.DataFrame({"fps_name": rejected_only, "training_rows": 0, "kept_rows": 0})])
    passmark = [{"name": n, "brand": brand(n), "parsed": parse(n), "gpu_id": i}
                for i, n in cursor.execute("SELECT gpu_id, name FROM dbo.gpus").fetchall()]
    gpu_id = {p["name"]: p["gpu_id"] for p in passmark}

    rows = []
    for r in unmatched.itertuples():
        cls, reason, names, scores = classify(r.fps_name, passmark)
        rows.append({"fps_name": r.fps_name, "training_rows": int(r.training_rows), "best_candidate": names[0],
                     "runner_up": names[1], "class": cls, "reason": reason, "my_decision": "",
                     "third_candidate": names[2], "best_score": scores[0], "runner_up_score": scores[1],
                     "third_score": scores[2], "all_kept_rows": int(r.kept_rows)})
    out = pd.DataFrame(rows).sort_values(["training_rows", "all_kept_rows", "fps_name"], ascending=[False, False, True])
    if OUT.exists():   # keep decisions already typed in
        old = pd.read_csv(OUT, dtype=str, keep_default_na=False).set_index("fps_name")["my_decision"]
        out["my_decision"] = out["fps_name"].map(old).fillna("")
    out.to_csv(OUT, index=False)

    auto = out[out["class"] == "SAFE_AUTO"]
    for r in auto.itertuples():
        cursor.execute("INSERT INTO dbo.gpu_aliases (alias_name, alias_source_id, gpu_id, match_method, source_id, "
                       "collected_date, kind) VALUES (?,?,?,?,?,?,?)",
                       r.fps_name, fps_source, gpu_id[r.best_candidate], "spelling", match_source, match_date, "inferred")
        cursor.execute("UPDATE dbo.fps_measurements SET gpu_id = ? WHERE gpu_name = ?", gpu_id[r.best_candidate], r.fps_name)
    connection.commit()

    summary = out.groupby("class").agg(names=("fps_name", "size"), names_in_training=("training_rows", lambda s: int((s > 0).sum())),
                                       training_rows=("training_rows", "sum"))
    print(summary.to_string())
    print("SAFE_AUTO added:", [(r.fps_name, r.best_candidate) for r in auto.itertuples()])
    print(f"wrote {OUT.relative_to(ROOT)} ({len(out)} names)")


if __name__ == "__main__":
    main()

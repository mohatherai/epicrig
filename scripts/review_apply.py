"""Shared logic for apply_gpu_decisions.py and apply_cpu_decisions.py.

my_decision values (case and spaces ignored):
  accept           alias fps_name -> best_candidate
  pick runner_up   alias fps_name -> runner_up          (also: runner_up, pick runner-up)
  reject           no alias; removes an earlier manual alias for this name
  (empty)          nothing happens
Any other value stops the run before anything changes. Aliases made automatically (exact, same_model,
spelling) are never overwritten; those rows are reported and skipped.
GPU files may have low_confidence (1) and low_confidence_reason columns: the flag is stored on the alias and its FPS rows.
"""
import re

import pandas as pd

KINDS = {
    "gpu": {"table": "dbo.gpus", "id": "gpu_id", "alias": "dbo.gpu_aliases", "fps_col": "gpu_name",
            "target_name": "name", "match_source": "epicrig_gpu_matching"},
    "cpu": {"table": "dbo.cpus", "id": "cpu_id", "alias": "dbo.cpu_aliases", "fps_col": "cpu_name",
            "target_name": "name_key", "match_source": "epicrig_cpu_matching"},
}


def decision(value):
    v = re.sub(r"[\s_\-]+", " ", str(value or "").strip().lower())
    if v == "":
        return None
    if v == "accept":
        return "best_candidate"
    if v in ("pick runner up", "runner up", "pick runnerup", "runnerup"):
        return "runner_up"
    if v == "reject":
        return "reject"
    raise ValueError(f"unknown my_decision {value!r} (use accept, pick runner_up, reject, or leave empty)")


def apply_decisions(cursor, frame, kind):
    """Apply decided rows inside the caller's transaction. Returns a list of (fps_name, action) lines."""
    k = KINDS[kind]
    sources = dict(cursor.execute("SELECT code, source_id FROM dbo.sources").fetchall())
    collected = cursor.execute("SELECT collected_date FROM dbo.sources WHERE code = ?", k["match_source"]).fetchval()
    fps_source = sources["openml_42737"]
    targets = {}
    for name, i in cursor.execute(f"SELECT {k['target_name']}, {k['id']} FROM {k['table']}").fetchall():
        targets.setdefault(name, []).append(i)
    known = {r[0] for r in cursor.execute(f"SELECT {k['fps_col']} FROM dbo.fps_measurements UNION "
                                          f"SELECT {k['fps_col']} FROM dbo.fps_rejected")}

    plan = []
    for r in frame.itertuples():                      # validate everything first
        d = decision(r.my_decision)
        if d is None:
            continue
        if r.fps_name not in known:
            raise ValueError(f"{r.fps_name!r} is not a name in the FPS data")
        if d != "reject":
            target = getattr(r, d)
            if not isinstance(target, str) or target == "":
                raise ValueError(f"{r.fps_name!r}: {d} is empty, nothing to pick")
            if len(targets.get(target, [])) != 1:
                raise ValueError(f"{r.fps_name!r}: {target!r} is not exactly one row of {k['table']}")
            flag = str(getattr(r, "low_confidence", "")).strip() in ("1", "1.0", "true", "True")
            plan.append((r.fps_name, d, target, targets[target][0], flag, getattr(r, "low_confidence_reason", "") or None))
        else:
            plan.append((r.fps_name, d, None, None, False, None))

    log = []
    for fps_name, d, target, target_id, flag, why in plan:
        existing = cursor.execute(f"SELECT match_method FROM {k['alias']} WHERE alias_source_id = ? AND alias_name = ?",
                                  fps_source, fps_name).fetchval()
        if existing and existing != "manual":
            log.append((fps_name, f"skipped: already matched automatically ({existing})"))
            continue
        cursor.execute(f"DELETE FROM {k['alias']} WHERE alias_source_id = ? AND alias_name = ? AND match_method = 'manual'",
                       fps_source, fps_name)
        if d == "reject":
            if existing == "manual":
                if kind == "gpu":
                    cursor.execute("UPDATE dbo.fps_measurements SET low_confidence = 0 WHERE gpu_name = ?", fps_name)
                cursor.execute(f"UPDATE dbo.fps_measurements SET {k['id']} = NULL WHERE {k['fps_col']} = ?", fps_name)
            log.append((fps_name, "rejected" + (" (earlier manual alias removed)" if existing else "")))
            continue
        cursor.execute(f"INSERT INTO {k['alias']} (alias_name, alias_source_id, {k['id']}, match_method, source_id, "
                       "collected_date, kind) VALUES (?,?,?,?,?,?,?)",
                       fps_name, fps_source, target_id, "manual", sources[k["match_source"]], collected, "inferred")
        n = cursor.execute(f"UPDATE dbo.fps_measurements SET {k['id']} = ? WHERE {k['fps_col']} = ?", target_id, fps_name).rowcount
        if kind == "gpu":
            cursor.execute("UPDATE dbo.gpu_aliases SET low_confidence = ?, low_confidence_reason = ? "
                           "WHERE alias_source_id = ? AND alias_name = ?", int(flag), why if flag else None, fps_source, fps_name)
            cursor.execute("UPDATE dbo.fps_measurements SET low_confidence = ? WHERE gpu_name = ?", int(flag), fps_name)
        log.append((fps_name, f"linked to {target!r} ({d}), {n} FPS rows updated" + (", LOW CONFIDENCE" if flag else "")))
    return log


def write_low_confidence_file(cursor):
    """models/low_confidence_gpus.json: FPS-data GPU names (no PassMark content) whose range the website widens."""
    import json
    from pathlib import Path
    names = sorted(r[0] for r in cursor.execute("SELECT alias_name FROM dbo.gpu_aliases WHERE low_confidence = 1"))
    path = Path(__file__).resolve().parents[1] / "models" / "low_confidence_gpus.json"
    path.write_text(json.dumps({"rule": "memory type or clock differs from the scored card; range widened by 12.5%",
                                "widen_factor": 1.125, "names": names}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote models/low_confidence_gpus.json ({len(names)} GPUs)")


def run(path, kind, dry_run):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from db_run import connect
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    connection = connect()
    try:
        log = apply_decisions(connection.cursor(), frame, kind)
        for name, action in log:
            print(f"{name}: {action}")
        if dry_run:
            connection.rollback()
            print(f"DRY RUN: {len(log)} decisions checked, nothing saved")
        else:
            connection.commit()
            print(f"{len(log)} decisions applied")
            if kind == "gpu":
                write_low_confidence_file(connection.cursor())
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

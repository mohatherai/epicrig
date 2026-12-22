"""Apply the my_decision column of data/clean/game_link_review.csv to dbo.game_links.

my_decision (case and spaces ignored):
  accept                         link to candidate_1
  pick runner_up  (or pick 2)    link to candidate_2
  pick 3                         link to candidate_3
  a Steam appid, e.g. 578080     link to that app (must be in dbo.games)
  reject                         no link; removes an earlier manual link
  (empty)                        nothing happens
Any other value stops the run before anything changes. Automatic exact-name links are never overwritten.
  python -I scripts/apply_game_decisions.py [FILE.csv] [--dry-run]
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect, sources_by_code


def target_appid(row):
    v = re.sub(r"[\s_\-]+", " ", str(row.my_decision or "").strip().lower())
    pick = {"accept": 1, "pick runner up": 2, "runner up": 2, "pick 2": 2, "pick 3": 3}
    if v == "":
        return None
    if v == "reject":
        return "reject"
    if v in pick:
        appid = getattr(row, f"candidate_{pick[v]}_appid")
        if not appid:
            raise ValueError(f"{row.fps_game_key}: {v} but candidate_{pick[v]} is empty")
        return int(appid)
    if re.fullmatch(r"\d+", v):
        return int(v)
    raise ValueError(f"{row.fps_game_key}: unknown my_decision {row.my_decision!r}")


def apply(cursor, frame):
    source_id, collected = sources_by_code(cursor)["epicrig_game_linking"]
    fps_ids = dict(cursor.execute("SELECT game_key, game_id FROM dbo.games WHERE game_key IS NOT NULL").fetchall())
    plan = []
    for row in frame.itertuples():
        t = target_appid(row)
        if t is None:
            continue
        if row.fps_game_key not in fps_ids:
            raise ValueError(f"{row.fps_game_key!r} is not an FPS game")
        steam_id = None
        if t != "reject":
            steam_id = cursor.execute("SELECT game_id FROM dbo.games WHERE steam_appid = ?", t).fetchval()
            if steam_id is None:
                raise ValueError(f"{row.fps_game_key}: Steam appid {t} is not in dbo.games")
        plan.append((row.fps_game_key, fps_ids[row.fps_game_key], t, steam_id))
    log = []
    for key, fps_id, t, steam_id in plan:
        existing = cursor.execute("SELECT match_method FROM dbo.game_links WHERE fps_game_id = ?", fps_id).fetchval()
        if existing and existing != "manual":
            log.append((key, f"skipped: already linked automatically ({existing})"))
            continue
        cursor.execute("DELETE FROM dbo.game_links WHERE fps_game_id = ? AND match_method = 'manual'", fps_id)
        if t == "reject":
            log.append((key, "rejected" + (" (earlier manual link removed)" if existing else "")))
            continue
        cursor.execute("INSERT INTO dbo.game_links (fps_game_id, steam_game_id, match_method, source_id, collected_date, kind) "
                       "VALUES (?,?,?,?,?,?)", fps_id, steam_id, "manual", source_id, collected, "inferred")
        log.append((key, f"linked to Steam appid {t}"))
    return log


def main():
    sys.stdout.reconfigure(errors="replace")
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    dry = "--dry-run" in sys.argv
    frame = pd.read_csv(Path(args[0]) if args else ROOT / "data/clean/game_link_review.csv", dtype=str, keep_default_na=False)
    connection = connect()
    try:
        log = apply(connection.cursor(), frame)
        for key, action in log:
            print(f"{key}: {action}")
        (connection.rollback if dry else connection.commit)()
        print(f"DRY RUN: {len(log)} decisions checked, nothing saved" if dry else f"{len(log)} decisions applied")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()

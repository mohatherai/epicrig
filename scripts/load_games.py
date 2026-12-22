"""Load dbo.games and dbo.game_requirements from the Steam file, plus the FPS dataset's 15 games.

Parsing is conservative. Only Steam's structured form '<li><strong>Label:</strong> value' is read:
  parsed_cpu     the Processor / CPU field, as written
  parsed_gpu     the Graphics / Video Card / Video field, as written
  parsed_ram_gb  the Memory / RAM field, only if it holds exactly one size (e.g. '8 GB RAM'); MB converted to GB
  parsed_directx the DirectX field, only if it names exactly one major version from 7 to 12
A field that appears twice with different values, or is a placeholder ('N/A', 'TBD', '-'), stays NULL.
Free-text requirements (no list) are kept as text with every parsed field NULL. The raw text is always kept.
Run: python -I scripts/load_games.py
"""
import html
import re
import sys
from pathlib import Path

import pandas as pd
import pyodbc

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect, sources_by_code

STEAM = ROOT / "data/raw/steam_full_market_2026/game_analytics.csv"
FIELD = re.compile(r"<li>\s*<strong>(.{1,60}?)</strong>(.*?)(?=</li>|<li>|$)", re.S | re.I)
PLACEHOLDER = re.compile(r"^(?:n/?a|tba|tbd|tbc|none|no|any|-+|\.+|\?+|unknown|not required|na)$", re.I)
SIZE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(GB|MB|G|M)(?![a-z])", re.I)
CHUNK = 2000


def plain(text):
    """Tags removed, entities decoded, whitespace collapsed. Nothing else changed."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def label_kind(label):
    k = re.sub(r"[^a-z ]", "", html.unescape(label).lower()).strip()
    if k in ("processor", "cpu"):
        return "cpu"
    if k in ("memory", "ram", "system memory"):
        return "ram"
    if k in ("graphics", "video card", "video"):
        return "gpu"
    if k.startswith("directx") or k.startswith("direct x") or k == "directreg":
        return "dx"
    return None


def parse(text):
    found = {}
    for label, value in FIELD.findall(text):
        kind = label_kind(label)
        if kind:
            found.setdefault(kind, set()).add(plain(value))
    out = {}
    for kind in ("cpu", "gpu"):
        values = {v for v in found.get(kind, ()) if v and not PLACEHOLDER.match(v)}
        out[kind] = values.pop()[:400] if len(values) == 1 else None
    rams = found.get("ram", set())
    sizes = {(float(n.replace(",", ".")), u[0].upper()) for v in rams for n, u in SIZE.findall(v)}
    if len(rams) == 1 and len(sizes) == 1:
        number, unit = sizes.pop()
        gb = number if unit == "G" else number / 1024
        out["ram"] = round(gb, 3) if 0 < gb <= 256 else None
    else:
        out["ram"] = None
    dxs = found.get("dx", set())
    majors = {int(m) for v in dxs for m in re.findall(r"(?<![\d.])(7|8|9|10|11|12)(?:\.\d+[a-z]?|[a-z])?(?![\d])", v)}
    out["dx"] = majors.pop() if len(dxs) == 1 and len(majors) == 1 else None
    return out


def flag(v):
    return {True: 1, False: 0, "True": 1, "False": 0}.get(v)


def text(v):
    return None if pd.isna(v) or str(v).strip() == "" else str(v)


def main():
    steam = pd.read_csv(STEAM, low_memory=False, usecols=["appid", "name", "release_date", "genre_primary", "developer",
                                                           "publisher", "is_free", "is_early_access", "pc_req_min", "pc_req_rec"])
    steam["release"] = pd.to_datetime(steam["release_date"], errors="coerce").dt.date
    fps_games = sorted(pd.read_csv(ROOT / "data/processed/fps_42737_agg.csv", usecols=["GameName"])["GameName"].unique())
    with connect("EpicRig") as site:
        display = dict(site.execute("SELECT game_key, display_name FROM dbo.games").fetchall())

    connection = connect()
    cursor = connection.cursor()
    cursor.fast_executemany = True
    src = sources_by_code(cursor)
    steam_id, steam_date = src["steam_full_market_2026"]
    fps_id, fps_date = src["openml_42737"]
    cursor.execute("DELETE FROM dbo.game_links; DELETE FROM dbo.fps_rejected; DELETE FROM dbo.fps_measurements; "
                   "DELETE FROM dbo.game_requirements; DELETE FROM dbo.games;")
    connection.commit()

    rows = [(int(r.appid), None, text(r.name), r.release if pd.notna(r.release) else None, text(r.genre_primary),
             text(r.developer), text(r.publisher), flag(r.is_free), flag(r.is_early_access), steam_id, steam_date, "measured")
            for r in steam.itertuples()]
    rows += [(None, g, display.get(g), None, None, None, None, None, None, fps_id, fps_date, "measured") for g in fps_games]
    sql = ("INSERT INTO dbo.games (steam_appid, game_key, name, release_date, genre_primary, developer, publisher, is_free, "
           "is_early_access, source_id, collected_date, kind) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)")
    for i in range(0, len(rows), 20000):
        cursor.executemany(sql, rows[i:i + 20000])
    connection.commit()
    game_id = dict(cursor.execute("SELECT steam_appid, game_id FROM dbo.games WHERE steam_appid IS NOT NULL").fetchall())

    stats = []
    sql = ("INSERT INTO dbo.game_requirements (game_id, level, raw_text, plain_text, parsed_cpu, parsed_ram_gb, parsed_gpu, "
           "parsed_directx, source_id, collected_date, kind) VALUES (?,?,?,?,?,?,?,?,?,?,?)")
    # long texts bound as NVARCHAR(MAX); the other parameters are typed by pyodbc
    cursor.setinputsizes([None, None, (pyodbc.SQL_WVARCHAR, 0, 0), (pyodbc.SQL_WVARCHAR, 0, 0)] + [None] * 7)
    batch = []
    for r in steam.itertuples():
        for level, raw in (("minimum", r.pc_req_min), ("recommended", r.pc_req_rec)):
            raw = text(raw)
            if raw is None:
                continue
            p = parse(raw)
            body = plain(raw)
            structured = "<li>" in raw.lower()
            stats.append((level, structured, len(re.sub(r"^(minimum|recommended)\s*:?", "", body, flags=re.I).strip()) > 0,
                          p["cpu"] is not None, p["ram"] is not None, p["gpu"] is not None, p["dx"] is not None))
            batch.append((game_id[int(r.appid)], level, raw, body, p["cpu"], p["ram"], p["gpu"], p["dx"],
                          steam_id, steam_date, "measured"))
            if len(batch) == CHUNK:
                cursor.executemany(sql, batch)
                batch = []
    if batch:
        cursor.executemany(sql, batch)
    connection.commit()

    s = pd.DataFrame(stats, columns=["level", "structured", "has_content", "cpu", "ram", "gpu", "dx"])
    print("games:", cursor.execute("SELECT COUNT(*), SUM(CASE WHEN steam_appid IS NULL THEN 1 ELSE 0 END) FROM dbo.games")
          .fetchone(), "(all, FPS-only)", "| requirement rows:", len(s))
    table = s.groupby("level")[["structured", "has_content", "cpu", "ram", "gpu", "dx"]].mean().mul(100).round(1)
    table.insert(0, "rows", s.groupby("level").size())
    print("percent of requirement rows with each field parsed:")
    print(table.to_string())
    content = s[s.has_content].groupby("level")[["cpu", "ram", "gpu", "dx"]].mean().mul(100).round(1)
    print("same, only rows with any content:")
    print(content.to_string())


if __name__ == "__main__":
    main()

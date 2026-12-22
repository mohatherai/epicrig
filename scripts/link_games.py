"""Suggest Steam games for the 15 FPS-dataset games and write data/clean/game_link_review.csv.

Auto-link (dbo.game_links, match_method 'exact_name') ONLY when exactly one Steam app has the same name after
case folding, removing (TM) (R) (C) signs and collapsing spaces. Everything else waits for my_decision.
Candidates: Steam apps sharing a word with the game name, ranked by name similarity, then review count.
Run: python -I scripts/link_games.py
"""
import difflib
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect, sources_by_code

OUT = ROOT / "data/clean/game_link_review.csv"
STEAM = ROOT / "data/raw/steam_full_market_2026/game_analytics.csv"
STOP = {"of", "the", "a", "an", "and", "to", "in", "on", "for"}
# Never auto-link these, even on an exact name: the Steam app now serves a different game (owner's rule, 2026-12-22).
NO_AUTO = {"counterStrikeGlobalOffensive": "Steam app 730 now serves Counter-Strike 2 (its requirements are CS2's: "
                                           "DirectX 11, 8 GB RAM); CS2 is a sequel, not the CS:GO measured in 2020"}
# Extra names to SEARCH for candidates only (current store names). Never used for auto-linking.
SEARCH_ALSO = {"playerUnknownsBattlegrounds": ["PUBG: BATTLEGROUNDS"], "overwatch": ["Overwatch 2"],
               "grandTheftAuto5": ["Grand Theft Auto V Enhanced", "Grand Theft Auto V Legacy"]}


def exact_key(name):
    return re.sub(r"\s+", " ", re.sub(r"[\u2122\u00ae\u00a9]|\((?:tm|r|c)\)", "", str(name).casefold())).strip()


def loose(name):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", exact_key(name))).strip()


def main():
    sys.stdout.reconfigure(errors="replace")   # some Steam names do not fit the Windows console code page
    connection = connect()
    cursor = connection.cursor()
    src = sources_by_code(cursor)
    link_source, link_date = src["epicrig_game_linking"]
    fps_games = [tuple(r) for r in cursor.execute(
        "SELECT g.game_id, g.game_key, g.name, (SELECT COUNT(*) FROM dbo.fps_measurements m WHERE m.game_id = g.game_id "
        "AND m.quality_label = 'TRUSTED') FROM dbo.games g WHERE g.game_key IS NOT NULL ORDER BY g.game_key")]
    steam = pd.DataFrame([tuple(r) for r in cursor.execute(
        "SELECT game_id, steam_appid, name, YEAR(release_date) FROM dbo.games WHERE steam_appid IS NOT NULL AND name IS NOT NULL")],
        columns=["game_id", "appid", "name", "year"])
    reviews = pd.read_csv(STEAM, usecols=["appid", "positive_reviews", "negative_reviews"])
    steam = steam.merge(reviews.assign(reviews=reviews.positive_reviews + reviews.negative_reviews)[["appid", "reviews"]],
                        on="appid", how="left")
    steam["exact"] = steam["name"].map(exact_key)
    steam["loose"] = steam["name"].map(loose)
    steam["words"] = steam["loose"].str.split().map(set)

    cursor.execute("DELETE FROM dbo.game_links WHERE match_method = 'exact_name'")
    rows = []
    for game_id, key, name, trusted in fps_games:
        exact = steam[steam["exact"] == exact_key(name)]
        searches = [loose(n) for n in [name] + SEARCH_ALSO.get(key, [])]
        words = set(" ".join(searches).split()) - STOP
        pool = steam[steam["words"].map(lambda w: bool(w & words))].copy()
        pool["similarity"] = pool["loose"].map(lambda s: max(difflib.SequenceMatcher(None, q, s).ratio() for q in searches))
        pool = pool.sort_values(["similarity", "reviews"], ascending=False).head(3)
        row = {"fps_game_key": key, "fps_name": name, "training_rows": trusted}
        for i, c in enumerate(list(pool.itertuples()) + [None] * 3, start=1):
            if i > 3:
                break
            row[f"candidate_{i}_appid"] = c.appid if c else None
            row[f"candidate_{i}_name"] = c.name if c else None
            row[f"candidate_{i}_year"] = int(c.year) if c and pd.notna(c.year) else None
            row[f"candidate_{i}_reviews"] = int(c.reviews) if c and pd.notna(c.reviews) else None
            row[f"candidate_{i}_similarity"] = round(c.similarity, 3) if c else None
        if len(exact) == 1 and key not in NO_AUTO:
            row["class"], row["auto_linked_appid"] = "AUTO_EXACT", int(exact.iloc[0].appid)
            row["reason"] = "exactly one Steam app with this exact name: linked"
            cursor.execute("INSERT INTO dbo.game_links (fps_game_id, steam_game_id, match_method, source_id, collected_date, kind) "
                           "SELECT ?, ?, 'exact_name', ?, ?, 'inferred' WHERE NOT EXISTS "
                           "(SELECT 1 FROM dbo.game_links WHERE fps_game_id = ?)",
                           game_id, int(exact.iloc[0].game_id), link_source, link_date, game_id)
        else:
            row["class"], row["auto_linked_appid"] = "NEEDS_ME", None
            if key in NO_AUTO:
                row["reason"] = "exact name found but not linked: " + NO_AUTO[key]
                row["class"] = "NEEDS_ME"
                rows.append({**row, "my_decision": ""})
                continue
            row["reason"] = (f"{len(exact)} Steam apps share this exact name" if len(exact) > 1
                             else "no Steam app with this exact name in the dataset; the game may not be sold on Steam")
            if key in SEARCH_ALSO:
                row["reason"] += "; also searched for " + " / ".join(SEARCH_ALSO[key])
        row["my_decision"] = ""
        rows.append(row)
    connection.commit()

    out = pd.DataFrame(rows).sort_values("training_rows", ascending=False)
    if OUT.exists():
        old = pd.read_csv(OUT, dtype=str, keep_default_na=False).set_index("fps_game_key")["my_decision"]
        out["my_decision"] = out["fps_game_key"].map(old).fillna("")
    for c in [c for c in out.columns if c.endswith(("_appid", "_year", "_reviews"))]:
        out[c] = out[c].astype("Int64")
    out.to_csv(OUT, index=False)
    show = out[["fps_name", "class", "auto_linked_appid", "candidate_1_appid", "candidate_1_name", "candidate_1_year",
                "candidate_1_reviews", "candidate_2_name", "candidate_3_name"]]
    print(show.to_string(index=False))
    print(f"wrote {OUT.relative_to(ROOT)}; links in dbo.game_links:",
          cursor.execute("SELECT match_method, COUNT(*) FROM dbo.game_links GROUP BY match_method").fetchall())


if __name__ == "__main__":
    main()

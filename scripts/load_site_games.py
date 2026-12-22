"""Copy the website's game list into EpicRigData.dbo.site_games. The old EpicRig database is only read.

Then details are filled from the Steam data for the games linked to a Steam game (dbo.game_links):
release_year (year of the date on Steam, which can be later than the game's first release), genre (Steam's
primary genre) and age_rating (Steam's required_age, when it is above 0). The Steam file has no descriptions.

Run: python -I scripts/load_site_games.py
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from db_run import connect  # noqa: E402

COLUMNS = "game_key, display_name, genre, description, age_rating"   # not release_year: Steam only


STEAM_CSV = Path(__file__).resolve().parents[1] / "data/raw/steam_full_market_2026/game_analytics.csv"
LINKED = ("FROM dbo.site_games s JOIN dbo.games f ON f.game_key = s.game_key "
          "JOIN dbo.game_links l ON l.fps_game_id = f.game_id JOIN dbo.games g ON g.game_id = l.steam_game_id")


def fill_from_steam(cursor):
    """Fill only what is empty; never overwrite a value that came from the website's own list."""
    cursor.execute("UPDATE s SET release_year = YEAR(g.release_date), "
                   f"genre = COALESCE(s.genre, LEFT(g.genre_primary, 50)) {LINKED}")
    appids = {str(r[1]): r[0] for r in cursor.execute(f"SELECT s.game_key, g.steam_appid {LINKED}").fetchall()}
    if not STEAM_CSV.exists():
        print("Steam file not found: age ratings left empty")
        return len(appids)
    csv.field_size_limit(10**9)
    with open(STEAM_CSV, encoding="utf-8", errors="replace", newline="") as f:       # read only
        for row in csv.DictReader(f):
            age = (row.get("required_age") or "").strip()
            if row.get("appid") in appids and age.isdigit() and 0 < int(age) <= 21:
                cursor.execute("UPDATE dbo.site_games SET age_rating = COALESCE(age_rating, ?) WHERE game_key = ?",
                               f"{int(age)}+", appids[row["appid"]])
    return len(appids)


def main():
    old = connect("EpicRig")
    try:
        rows = old.cursor().execute(f"SELECT id, {COLUMNS} FROM dbo.games ORDER BY id").fetchall()
    finally:
        old.close()
    new = connect()
    cursor = new.cursor()
    cursor.execute("DELETE FROM dbo.site_games")
    for row in rows:
        cursor.execute(f"INSERT INTO dbo.site_games (sort_id, {COLUMNS}) VALUES (?,?,?,?,?,?)", *row)
    linked = fill_from_steam(cursor)
    new.commit()
    new.close()
    print(f"{len(rows)} games copied to EpicRigData.dbo.site_games; {linked} filled from Steam data")


if __name__ == "__main__":
    main()

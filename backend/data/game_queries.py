"""Games with FPS results."""
import csv

from ..config import ROOT
from .database import query


def fps_games():
    """The minimum RAM comes from the game's store page, or from the edition whose page is used for it."""
    return query("""
        SELECT coalesce(g.site_key, g.fps_name) AS key, g.fps_name AS name, g.steam_appid,
               extract(year FROM g.release_date)::int AS year, r.ram_gb::float AS min_ram_gb
        FROM games g
        LEFT JOIN game_requirements r ON r.game_id = coalesce(g.requirements_game_id, g.game_id) AND r.level = 'minimum'
        WHERE g.fps_name IS NOT NULL
        ORDER BY g.fps_name""")


def games_by_key(keys):
    return query("SELECT game_id, site_key, steam_appid FROM games WHERE site_key = ANY(%(keys)s)", keys=list(keys))


def ram_from_other_pages():
    """{game key: minimum RAM} of the games that are not on Steam, from their publishers' pages (each has its source in the file)."""
    with open(ROOT / "data" / "game_requirements_manual.csv", encoding="utf-8-sig", newline="") as f:
        return {row["game_key"]: float(row["min_ram_gb"]) for row in csv.DictReader(f) if row["min_ram_gb"]}

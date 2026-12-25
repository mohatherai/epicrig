"""The games we can estimate FPS for."""
from functools import lru_cache
from types import SimpleNamespace

from ..data import game_queries
from . import fps_estimator


@lru_cache(maxsize=1)
def games():
    """{key: game}. The key is what links and pictures use."""
    measured, old, ram = fps_estimator.model()["game_weight"].index, fps_estimator.old_games(), game_queries.ram_from_other_pages()
    return {row["key"]: SimpleNamespace(key=row["key"], name=row["name"], steam_appid=row["steam_appid"], year=row["year"],
                                        min_ram_gb=ram.get(row["key"], row["min_ram_gb"]))
            for row in game_queries.fps_games() if row["name"] in measured or row["key"] in old}

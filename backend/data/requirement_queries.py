"""What the Steam pages ask for."""
from .database import query

NEEDS = """
    LEFT JOIN game_requirements mn ON mn.game_id = g.game_id AND mn.level = 'minimum'
    LEFT JOIN gpus mg ON mg.gpu_id = mn.gpu_id
    LEFT JOIN cpus mc ON mc.cpu_id = mn.cpu_id
    LEFT JOIN game_requirements rn ON rn.game_id = g.game_id AND rn.level = 'recommended'
    LEFT JOIN gpus rg ON rg.gpu_id = rn.gpu_id
    LEFT JOIN cpus rc ON rc.cpu_id = rn.cpu_id"""


def all_needs():
    """The few columns that filter and sort, for every listed game (about 155,000). Read once, when the server starts."""
    return query(f"""
        SELECT g.steam_appid, g.name, extract(year FROM g.release_date)::int AS year, g.reviews, g.load_tier,
               coalesce(g.site_key, g.fps_name) AS fps_key,
               mg.g3d_score AS min_gpu, mc.score::float AS min_cpu, mn.ram_gb::float AS min_ram,
               rg.g3d_score AS rec_gpu, rc.score::float AS rec_cpu, rn.ram_gb::float AS rec_ram
        FROM games g {NEEDS}
        WHERE g.is_listed""")


def hardware_names(steam_appids):
    """The names of the hardware these pages ask for: read only for the games that are shown."""
    return query(f"""
        SELECT g.steam_appid, mg.name AS min_gpu, mc.name AS min_cpu, rg.name AS rec_gpu, rc.name AS rec_cpu
        FROM games g {NEEDS}
        WHERE g.steam_appid = ANY(%(appids)s)""", appids=steam_appids)

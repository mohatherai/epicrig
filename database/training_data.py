"""What the training and the own measurements read from the database and save in it."""


def _table(cursor, query):
    """(column names, rows)"""
    cursor.execute(query)
    return [column.name for column in cursor.description], cursor.fetchall()


def graphics_cards(cursor):
    return _table(cursor, """SELECT name, match_key AS key, g3d_score::float8 AS g3d_mark, vram_mb::float8 AS vram_mb, is_laptop AS is_mobile,
                                    is_builtin AS igpu_guess, is_phone_chip AS is_phone_soc FROM gpus ORDER BY gpu_id""")


def processors(cursor):
    return _table(cursor, """SELECT name, match_key AS key, score::float8 AS score_median, score_low::float8 AS score_low,
                                    score_high::float8 AS score_high, run_count FROM cpus ORDER BY cpu_id""")


def store_pages(cursor):
    """Requirements of every listed Steam game. Processor scores and RAM are rounded to 32 bits (real), as for the model in use."""
    return _table(cursor, """
        SELECT g.steam_appid, g.name, extract(year FROM g.release_date)::float8 AS release_year, g.reviews::float8 AS reviews,
               mg.g3d_score::float8 AS min_gpu, mc.score::real::float8 AS min_cpu, m.ram_gb::real::float8 AS min_ram,
               rg.g3d_score::float8 AS rec_gpu, rc.score::real::float8 AS rec_cpu, r.ram_gb::real::float8 AS rec_ram
        FROM games g
        LEFT JOIN game_requirements m ON m.game_id = g.game_id AND m.level = 'minimum'
        LEFT JOIN gpus mg ON mg.gpu_id = m.gpu_id
        LEFT JOIN cpus mc ON mc.cpu_id = m.cpu_id
        LEFT JOIN game_requirements r ON r.game_id = g.game_id AND r.level = 'recommended'
        LEFT JOIN gpus rg ON rg.gpu_id = r.gpu_id
        LEFT JOIN cpus rc ON rc.cpu_id = r.cpu_id
        WHERE g.is_listed AND g.steam_appid IS NOT NULL""")


def own_setups(cursor):
    """One row per laptop and setup: the middle of its runs."""
    return _table(cursor, """
        SELECT o.laptop_model, u.match_key AS gpu, c.match_key AS cpu, g.fps_name AS game, o.resolution, o.setting,
               u.g3d_score::float8 AS g3d, u.vram_mb::float8 AS vram_mb, c.score::float8 AS score_median, c.score_low::float8 AS score_low,
               c.score_high::float8 AS score_high, u.is_laptop, u.is_builtin, c.is_laptop AS is_laptop_cpu,
               percentile_cont(0.5) WITHIN GROUP (ORDER BY o.avg_fps::float8) AS avg_fps, count(*) AS runs
        FROM own_measurements o JOIN gpus u USING (gpu_id) JOIN cpus c USING (cpu_id) JOIN games g USING (game_id)
        GROUP BY o.laptop_model, u.gpu_id, c.cpu_id, g.game_id, o.resolution, o.setting
        ORDER BY o.laptop_model, g.fps_name, o.resolution, o.setting""")


# ---------------------------------------------------------------- loading own measurements
def known_names(cursor):
    """{part: [(name, id)]}: the names in the benchmark lists, then the other names of the same hardware. games: only those with FPS results."""
    def read(query):
        return cursor.execute(query).fetchall()
    return {"gpu": read("SELECT name, gpu_id FROM gpus ORDER BY gpu_id"), "cpu": read("SELECT name, cpu_id FROM cpus ORDER BY run_count DESC, cpu_id"),
            "gpu_alias": read("SELECT alias, gpu_id FROM gpu_aliases ORDER BY source_id, alias"),
            "cpu_alias": read("SELECT alias, cpu_id FROM cpu_aliases ORDER BY source_id, alias"),
            "game": read("SELECT fps_name, game_id FROM games WHERE fps_name IS NOT NULL UNION ALL "
                         "SELECT site_key, game_id FROM games WHERE site_key IS NOT NULL AND fps_name IS NOT NULL UNION ALL "
                         "SELECT alias, game_id FROM game_aliases JOIN games USING (game_id) WHERE fps_name IS NOT NULL")}


def save_measurements(cursor, rows):
    """How many rows were new. rows: dicts with every column except own_id."""
    before = count_measurements(cursor)
    cursor.executemany("""
        INSERT INTO own_measurements (row_hash, laptop_model, gpu_id, cpu_id, game_id, ram_gb, ram_channels, resolution, setting, avg_fps,
                                      low_1pct, tool, measured_on, notes)
        VALUES (%(row_hash)s, %(laptop_model)s, %(gpu_id)s, %(cpu_id)s, %(game_id)s, %(ram_gb)s, %(ram_channels)s, %(resolution)s, %(setting)s,
                %(avg_fps)s, %(low_1pct)s, %(tool)s, %(measured_on)s, %(notes)s)
        ON CONFLICT (row_hash) DO NOTHING""", rows)
    return count_measurements(cursor) - before


def count_measurements(cursor):
    return cursor.execute("SELECT count(*) FROM own_measurements").fetchone()[0]

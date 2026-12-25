-- Our own FPS measurements on real laptops (docs/MEASUREMENT_PROTOCOL.md). One row per run. Can be run again without harm.
-- Run by load_data.py. Alone, on a loaded database: python -I database/load_data.py --measurements

CREATE TABLE IF NOT EXISTS own_measurements (
    own_id       integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    row_hash     text NOT NULL UNIQUE,          -- the same line of a file is loaded once
    laptop_model text NOT NULL,
    gpu_id       integer NOT NULL REFERENCES gpus,
    cpu_id       integer NOT NULL REFERENCES cpus,
    game_id      integer NOT NULL REFERENCES games,
    ram_gb       smallint NOT NULL CHECK (ram_gb BETWEEN 1 AND 128),
    ram_channels smallint NOT NULL CHECK (ram_channels IN (1, 2, 4)),
    resolution   smallint NOT NULL CHECK (resolution IN (720, 1080, 1440)),
    setting      text NOT NULL CHECK (setting IN ('low', 'med', 'high', 'max')),
    avg_fps      numeric(7,2) NOT NULL CHECK (avg_fps BETWEEN 1 AND 1000),
    low_1pct     numeric(7,2) CHECK (low_1pct BETWEEN 0 AND avg_fps),
    tool         text NOT NULL,
    measured_on  date NOT NULL,
    notes        text
);

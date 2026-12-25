-- EpicRig catalog: hardware, games, store requirements and FPS results. PostgreSQL 17.
-- Loaded by database/load_data.py. The shop tables are in shop_schema.sql.
-- PRIVATE: gpus.g3d_score is PassMark data and must never be shown, exported or committed.

CREATE TABLE sources (
    source_id      smallint PRIMARY KEY,
    code           text NOT NULL UNIQUE,
    name           text NOT NULL,
    url            text,
    license        text NOT NULL,
    license_quote  text,
    can_publish    boolean NOT NULL,
    allowed_use    text NOT NULL,
    collected_date date,
    notes          text
);

CREATE TABLE gpus (
    gpu_id        integer PRIMARY KEY,
    name          text NOT NULL,
    match_key     text NOT NULL,                -- the short name used in the FPS data; two cards can share one
    category      text,
    is_laptop     boolean NOT NULL,             -- the source lists it as mobile (some cards are both)
    is_builtin    boolean NOT NULL,             -- judged from the name
    is_phone_chip boolean NOT NULL,
    g3d_score     integer NOT NULL CHECK (g3d_score > 0),
    tdp_w         numeric CHECK (tdp_w > 0),
    vram_mb       integer CHECK (vram_mb > 0),
    source_id     smallint NOT NULL REFERENCES sources
);
CREATE UNIQUE INDEX gpus_name ON gpus (lower(name));

CREATE TABLE cpus (
    cpu_id     integer PRIMARY KEY,
    name       text NOT NULL,
    match_key  text NOT NULL,
    is_laptop  boolean NOT NULL,                -- judged from the name
    score      numeric NOT NULL CHECK (score > 0),
    score_low  numeric NOT NULL,
    score_high numeric NOT NULL,
    run_count  integer NOT NULL CHECK (run_count > 0),
    source_id  smallint NOT NULL REFERENCES sources,
    CHECK (score_low <= score AND score <= score_high)
);
CREATE UNIQUE INDEX cpus_name ON cpus (lower(name));

CREATE TABLE gpu_aliases (
    alias          text NOT NULL,
    gpu_id         integer NOT NULL REFERENCES gpus,
    source_id      smallint NOT NULL REFERENCES sources,
    is_approximate boolean NOT NULL,            -- the score is shared by versions with different memory
    note           text
);
CREATE UNIQUE INDEX gpu_aliases_alias ON gpu_aliases (lower(alias));

CREATE TABLE cpu_aliases (
    alias          text NOT NULL,
    cpu_id         integer NOT NULL REFERENCES cpus,
    source_id      smallint NOT NULL REFERENCES sources,
    is_approximate boolean NOT NULL,
    note           text
);
CREATE UNIQUE INDEX cpu_aliases_alias ON cpu_aliases (lower(alias));

CREATE TABLE games (
    game_id              integer PRIMARY KEY,
    steam_appid          integer UNIQUE,
    site_key             text UNIQUE,           -- the name in the website's addresses, for its first 15 games
    name                 text,                  -- empty for Steam items the source gave no name
    fps_name             text UNIQUE,           -- our name for a game that has FPS results
    release_date         date,
    genre                text,
    developer            text,
    publisher            text,
    is_free              boolean,
    description          text,
    age_rating           text,
    reviews              integer CHECK (reviews >= 0),
    is_listed            boolean NOT NULL,      -- shown in the games list
    hidden_reason        text,
    load_tier            text CHECK (load_tier IN ('light', 'medium', 'heavy')),
    is_measured          boolean NOT NULL,      -- has at least one usable FPS result
    requirements_game_id integer REFERENCES games,   -- another edition whose store page is used for this game
    source_id            smallint NOT NULL REFERENCES sources,
    CHECK (name IS NOT NULL OR NOT is_listed),
    CHECK (hidden_reason IS NULL OR NOT is_listed)
);
CREATE INDEX games_name ON games (lower(name));
CREATE INDEX games_popular ON games (reviews DESC, steam_appid) WHERE is_listed;

CREATE TABLE game_aliases (
    alias     text NOT NULL,
    game_id   integer NOT NULL REFERENCES games,
    source_id smallint NOT NULL REFERENCES sources
);
CREATE UNIQUE INDEX game_aliases_alias ON game_aliases (lower(alias));

CREATE TABLE game_requirements (
    game_id   integer NOT NULL REFERENCES games,
    level     text NOT NULL CHECK (level IN ('minimum', 'recommended')),
    gpu_id    integer REFERENCES gpus,          -- empty when the store page names no model we have a score for
    cpu_id    integer REFERENCES cpus,
    ram_gb    numeric CHECK (ram_gb > 0 AND ram_gb <= 64),
    gpu_text  text,
    cpu_text  text,
    directx   smallint,
    full_text text NOT NULL,
    source_id smallint NOT NULL REFERENCES sources,
    PRIMARY KEY (game_id, level)
);

CREATE TABLE videos (
    video_id     text PRIMARY KEY CHECK (video_id ~ '^[A-Za-z0-9_-]{11}$'),
    title        text,
    copy_group   text NOT NULL,                 -- videos that repeat the same recordings share a group
    is_test_only boolean NOT NULL               -- locked for the final test: never train on it
);

CREATE TABLE fps_results (
    result_id        integer PRIMARY KEY,       -- the id in new_data/EpicRig.csv
    video_id         text REFERENCES videos,    -- empty when the row came without a video
    game_id          integer REFERENCES games,
    gpu_id           integer REFERENCES gpus,
    cpu_id           integer REFERENCES cpus,
    resolution       smallint CHECK (resolution IN (480, 600, 720, 768, 900, 1080, 1440, 2160)),
    setting          text CHECK (setting IN ('low', 'med', 'high', 'max')),
    avg_fps          integer NOT NULL,
    low_1pct         integer CHECK (low_1pct > 0),
    gpu_key          text NOT NULL,             -- names after cleaning
    cpu_key          text NOT NULL,
    is_laptop        boolean NOT NULL,
    is_builtin       boolean NOT NULL,
    is_approximate   boolean NOT NULL,          -- the graphics score is shared by versions with different memory
    quality          text NOT NULL CHECK (quality IN ('clean', 'repaired', 'low', 'unusable')),
    quality_reason   text,
    repairs          text,
    gpu_check        text,                      -- what the video title says about the part
    cpu_check        text,
    gpu_unsure       boolean NOT NULL,
    two_results      boolean NOT NULL,
    resolution_from  text,
    setting_from     text,
    -- exactly as it was in the original file
    game_label       text NOT NULL,
    gpu_label        text NOT NULL,
    cpu_label        text NOT NULL,
    resolution_label text NOT NULL,
    setting_label    text NOT NULL,
    video_label      text NOT NULL,
    source_id        smallint NOT NULL REFERENCES sources,
    CHECK ((quality IN ('low', 'unusable')) = (quality_reason IS NOT NULL)),
    CHECK ((quality = 'repaired') <= (repairs IS NOT NULL)),
    CHECK (quality = 'unusable' OR (game_id IS NOT NULL AND avg_fps >= 5))
);
CREATE INDEX fps_results_game ON fps_results (game_id, gpu_id);
CREATE INDEX fps_results_gpu ON fps_results (gpu_id);
CREATE INDEX fps_results_video ON fps_results (video_id);

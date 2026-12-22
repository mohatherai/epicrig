/*  EpicRig clean data foundation (SQL Server 2019+).

    Creates the database EpicRigData and its tables. The website's own database (EpicRig) is not touched.
    Re-running this file DROPS AND RECREATES every table below, so it wipes loaded data: run the loaders again after it.
    Run:  python -I scripts/db_run.py sql/clean_schema.sql      (or sqlcmd -S <server> -E -b -i sql/clean_schema.sql)

    Every data row carries source_id, collected_date and kind:
      kind = 'measured'  taken as-is from the source (a benchmark result, a published spec, a store text)
      kind = 'inferred'  computed by us (a version-corrected median, a name match)
*/
IF DB_ID(N'EpicRigData') IS NULL
    CREATE DATABASE EpicRigData;
GO
USE EpicRigData;
GO

DROP VIEW  IF EXISTS dbo.v_training_rows;
DROP TABLE IF EXISTS dbo.game_links;
DROP TABLE IF EXISTS dbo.cpu_aliases;
DROP TABLE IF EXISTS dbo.fps_rejected;
DROP TABLE IF EXISTS dbo.fps_measurements;
DROP TABLE IF EXISTS dbo.game_requirements;
DROP TABLE IF EXISTS dbo.games;
DROP TABLE IF EXISTS dbo.cpus;
DROP TABLE IF EXISTS dbo.gpu_aliases;
DROP TABLE IF EXISTS dbo.gpus;
DROP TABLE IF EXISTS dbo.sources;
GO

-- Where each row came from, under which terms, and whether it may appear on the public site.
CREATE TABLE dbo.sources (
    source_id            SMALLINT       NOT NULL CONSTRAINT PK_sources PRIMARY KEY,
    code                 VARCHAR(40)    NOT NULL CONSTRAINT UQ_sources_code UNIQUE,
    name                 NVARCHAR(200)  NOT NULL,
    url                  NVARCHAR(400)  NULL,
    license              NVARCHAR(100)  NOT NULL,          -- 'UNKNOWN' when the source does not say
    license_quote        NVARCHAR(1000) NULL,              -- the source's own words
    can_publish          BIT            NOT NULL,          -- 0 = never show or export publicly (PassMark = 0)
    allowed_use          NVARCHAR(500)  NOT NULL,
    collected_date       DATE           NULL,              -- when the source collected its data
    collected_date_basis NVARCHAR(200)  NULL,              -- how that date is known
    downloaded_date      DATE           NULL,
    file_sha256          CHAR(64)       NULL,
    notes                NVARCHAR(1000) NULL
);

-- GPUs as listed by PassMark. Private: their source has can_publish = 0.
CREATE TABLE dbo.gpus (
    gpu_id          INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_gpus PRIMARY KEY,
    name            NVARCHAR(200) NOT NULL,
    name_key        NVARCHAR(200) NOT NULL,                -- normalised name used for matching
    category        NVARCHAR(40)  NULL,
    is_mobile       BIT NOT NULL,
    is_desktop      BIT NOT NULL,
    is_workstation  BIT NOT NULL,
    igpu_guess      BIT NOT NULL,                          -- a guess carried over from the cleaned file, not verified
    exclude_guess   BIT NOT NULL,
    is_phone_soc    BIT NOT NULL,
    g3d_mark        INT NULL CONSTRAINT CK_gpus_g3d CHECK (g3d_mark > 0),
    g2d_mark        INT NULL CONSTRAINT CK_gpus_g2d CHECK (g2d_mark > 0),
    tdp_w           DECIMAL(6,1) NULL CONSTRAINT CK_gpus_tdp CHECK (tdp_w > 0),
    vram_mb         INT NULL CONSTRAINT CK_gpus_vram CHECK (vram_mb > 0),
    source_id       SMALLINT NOT NULL CONSTRAINT FK_gpus_source REFERENCES dbo.sources (source_id),
    collected_date  DATE NOT NULL,
    kind            VARCHAR(8) NOT NULL CONSTRAINT CK_gpus_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT UQ_gpus_name UNIQUE (source_id, name)
);
CREATE INDEX IX_gpus_name_key ON dbo.gpus (name_key);

-- A GPU name as written in another dataset, pointing at one gpus row. Only safe matches live here;
-- everything doubtful is in data/clean/gpu_review.csv instead.
CREATE TABLE dbo.gpu_aliases (
    alias_id        INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_gpu_aliases PRIMARY KEY,
    alias_name      NVARCHAR(200) NOT NULL,
    alias_source_id SMALLINT NOT NULL CONSTRAINT FK_gpu_aliases_alias_source REFERENCES dbo.sources (source_id),
    gpu_id          INT NOT NULL CONSTRAINT FK_gpu_aliases_gpu REFERENCES dbo.gpus (gpu_id),
    match_method    VARCHAR(20) NOT NULL
        CONSTRAINT CK_gpu_aliases_method CHECK (match_method IN ('exact', 'same_model', 'spelling', 'manual')),
    -- exact / same_model: load_gpus.py;  spelling: review_gpus.py (SAFE_AUTO);  manual: apply_gpu_decisions.py
    source_id       SMALLINT NOT NULL CONSTRAINT FK_gpu_aliases_source REFERENCES dbo.sources (source_id),
    collected_date  DATE NOT NULL,
    kind            VARCHAR(8) NOT NULL CONSTRAINT CK_gpu_aliases_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT UQ_gpu_aliases UNIQUE (alias_source_id, alias_name)
);

-- CPUs with Blender Open Data render scores (samples per minute, 3 scenes summed), corrected to one Blender version.
CREATE TABLE dbo.cpus (
    cpu_id            INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_cpus PRIMARY KEY,
    name              NVARCHAR(200) NOT NULL,              -- the most common spelling in the source
    name_key          NVARCHAR(200) NOT NULL CONSTRAINT UQ_cpus_name_key UNIQUE,
    score_median      DECIMAL(10,3) NOT NULL,
    score_low         DECIMAL(10,3) NOT NULL,              -- 10th percentile of runs
    score_high        DECIMAL(10,3) NOT NULL,              -- 90th percentile of runs
    run_count         INT NOT NULL CONSTRAINT CK_cpus_runs CHECK (run_count >= 1),
    low_confidence    AS CAST(CASE WHEN run_count < 5 THEN 1 ELSE 0 END AS BIT) PERSISTED,
    reference_version VARCHAR(12) NOT NULL,                -- scores are expressed as if run on this Blender version
    source_id         SMALLINT NOT NULL CONSTRAINT FK_cpus_source REFERENCES dbo.sources (source_id),
    collected_date    DATE NOT NULL,
    kind              VARCHAR(8) NOT NULL CONSTRAINT CK_cpus_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT CK_cpus_order CHECK (score_low > 0 AND score_low <= score_median AND score_median <= score_high)
);

-- Games: Steam apps, plus the FPS dataset's games (game_key). A game can have both.
CREATE TABLE dbo.games (
    game_id         INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_games PRIMARY KEY,
    steam_appid     INT NULL,
    game_key        NVARCHAR(100) NULL,                    -- GameName in the FPS dataset
    name            NVARCHAR(400) NULL,                    -- NULL when the source gives none
    release_date    DATE NULL,
    genre_primary   NVARCHAR(100) NULL,
    developer       NVARCHAR(400) NULL,
    publisher       NVARCHAR(400) NULL,
    is_free         BIT NULL,
    is_early_access BIT NULL,
    source_id       SMALLINT NOT NULL CONSTRAINT FK_games_source REFERENCES dbo.sources (source_id),
    collected_date  DATE NOT NULL,
    kind            VARCHAR(8) NOT NULL CONSTRAINT CK_games_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT CK_games_identity CHECK (steam_appid IS NOT NULL OR game_key IS NOT NULL)
);
CREATE UNIQUE INDEX UX_games_steam_appid ON dbo.games (steam_appid) WHERE steam_appid IS NOT NULL;
CREATE UNIQUE INDEX UX_games_game_key ON dbo.games (game_key) WHERE game_key IS NOT NULL;

-- Store requirement text exactly as published, next to conservatively parsed fields (NULL = not sure).
CREATE TABLE dbo.game_requirements (
    requirement_id  INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_game_requirements PRIMARY KEY,
    game_id         INT NOT NULL CONSTRAINT FK_game_requirements_game REFERENCES dbo.games (game_id),
    level           VARCHAR(11) NOT NULL CONSTRAINT CK_game_requirements_level CHECK (level IN ('minimum', 'recommended')),
    raw_text        NVARCHAR(MAX) NOT NULL,                -- original HTML from the store
    plain_text      NVARCHAR(MAX) NOT NULL,                -- tags removed, nothing else changed
    parsed_cpu      NVARCHAR(400) NULL,                    -- the "Processor:" field, as written
    parsed_ram_gb   DECIMAL(7,3) NULL CONSTRAINT CK_game_requirements_ram CHECK (parsed_ram_gb > 0 AND parsed_ram_gb <= 256),
    parsed_gpu      NVARCHAR(400) NULL,                    -- the "Graphics:" field, as written
    parsed_directx  TINYINT NULL CONSTRAINT CK_game_requirements_dx CHECK (parsed_directx BETWEEN 7 AND 12),
    source_id       SMALLINT NOT NULL CONSTRAINT FK_game_requirements_source REFERENCES dbo.sources (source_id),
    collected_date  DATE NOT NULL,
    kind            VARCHAR(8) NOT NULL CONSTRAINT CK_game_requirements_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT UQ_game_requirements UNIQUE (game_id, level)
);

-- One row per setup (CPU, GPU, game, resolution, setting) of the FPS dataset: median of its measurements.
-- TRUSTED rows are training-eligible; SUSPECT rows stay here, flagged. REJECTED rows are in fps_rejected.
CREATE TABLE dbo.fps_measurements (
    measurement_id       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_fps_measurements PRIMARY KEY,
    game_id              INT NOT NULL CONSTRAINT FK_fps_measurements_game REFERENCES dbo.games (game_id),
    gpu_name             NVARCHAR(200) NOT NULL,           -- as written in the FPS dataset
    cpu_name             NVARCHAR(200) NOT NULL,
    gpu_id               INT NULL CONSTRAINT FK_fps_measurements_gpu REFERENCES dbo.gpus (gpu_id),   -- NULL = no safe match yet
    cpu_id               INT NULL CONSTRAINT FK_fps_measurements_cpu REFERENCES dbo.cpus (cpu_id),
    gpu_is_integrated    BIT NOT NULL,
    resolution           SMALLINT NOT NULL CONSTRAINT CK_fps_measurements_res CHECK (resolution IN (720, 1080, 1440)),
    setting              VARCHAR(4) NOT NULL CONSTRAINT CK_fps_measurements_setting CHECK (setting IN ('low', 'med', 'high', 'max')),
    fps                  DECIMAL(7,2) NOT NULL CONSTRAINT CK_fps_measurements_fps CHECK (fps >= 0),
    fps_min              DECIMAL(7,2) NOT NULL CONSTRAINT CK_fps_measurements_min CHECK (fps_min >= 0),
    fps_max              DECIMAL(7,2) NOT NULL,
    fps_q25              DECIMAL(7,2) NOT NULL,
    fps_q75              DECIMAL(7,2) NOT NULL,
    n_measurements       INT NOT NULL CONSTRAINT CK_fps_measurements_n CHECK (n_measurements >= 1),
    quality_label        VARCHAR(8) NOT NULL CONSTRAINT CK_fps_measurements_label CHECK (quality_label IN ('TRUSTED', 'SUSPECT')),
    quality_reason       NVARCHAR(500) NOT NULL,
    is_training_eligible AS CAST(CASE WHEN quality_label = 'TRUSTED' THEN 1 ELSE 0 END AS BIT) PERSISTED,
    source_id            SMALLINT NOT NULL CONSTRAINT FK_fps_measurements_source REFERENCES dbo.sources (source_id),
    collected_date       DATE NOT NULL,
    kind                 VARCHAR(8) NOT NULL CONSTRAINT CK_fps_measurements_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT CK_fps_measurements_range CHECK (fps_min <= fps AND fps <= fps_max AND fps_q25 <= fps_q75),
    CONSTRAINT UQ_fps_measurements UNIQUE (game_id, gpu_name, cpu_name, resolution, setting)
);
CREATE INDEX IX_fps_measurements_gpu ON dbo.fps_measurements (gpu_id);
CREATE INDEX IX_fps_measurements_cpu ON dbo.fps_measurements (cpu_id);

-- Rows that cannot be right (0 FPS, impossible CPU / integrated GPU pair). Kept for the record, never trained on.
CREATE TABLE dbo.fps_rejected (
    rejected_id       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_fps_rejected PRIMARY KEY,
    game_id           INT NOT NULL CONSTRAINT FK_fps_rejected_game REFERENCES dbo.games (game_id),
    gpu_name          NVARCHAR(200) NOT NULL,
    cpu_name          NVARCHAR(200) NOT NULL,
    gpu_is_integrated BIT NOT NULL,
    resolution        SMALLINT NOT NULL CONSTRAINT CK_fps_rejected_res CHECK (resolution IN (720, 1080, 1440)),
    setting           VARCHAR(4) NOT NULL CONSTRAINT CK_fps_rejected_setting CHECK (setting IN ('low', 'med', 'high', 'max')),
    fps               DECIMAL(7,2) NOT NULL CONSTRAINT CK_fps_rejected_fps CHECK (fps >= 0),
    n_measurements    INT NOT NULL CONSTRAINT CK_fps_rejected_n CHECK (n_measurements >= 1),
    quality_label     VARCHAR(8) NOT NULL CONSTRAINT CK_fps_rejected_label CHECK (quality_label = 'REJECTED'),
    quality_reason    NVARCHAR(500) NOT NULL,
    source_id         SMALLINT NOT NULL CONSTRAINT FK_fps_rejected_source REFERENCES dbo.sources (source_id),
    collected_date    DATE NOT NULL,
    kind              VARCHAR(8) NOT NULL CONSTRAINT CK_fps_rejected_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT UQ_fps_rejected UNIQUE (game_id, gpu_name, cpu_name, resolution, setting)
);

-- A CPU name as written in another dataset, pointing at one cpus row, for names the cpu_key rule does not resolve.
CREATE TABLE dbo.cpu_aliases (
    alias_id        INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_cpu_aliases PRIMARY KEY,
    alias_name      NVARCHAR(200) NOT NULL,
    alias_source_id SMALLINT NOT NULL CONSTRAINT FK_cpu_aliases_alias_source REFERENCES dbo.sources (source_id),
    cpu_id          INT NOT NULL CONSTRAINT FK_cpu_aliases_cpu REFERENCES dbo.cpus (cpu_id),
    match_method    VARCHAR(20) NOT NULL
        CONSTRAINT CK_cpu_aliases_method CHECK (match_method IN ('spelling', 'manual')),
    source_id       SMALLINT NOT NULL CONSTRAINT FK_cpu_aliases_source REFERENCES dbo.sources (source_id),
    collected_date  DATE NOT NULL,
    kind            VARCHAR(8) NOT NULL CONSTRAINT CK_cpu_aliases_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT UQ_cpu_aliases UNIQUE (alias_source_id, alias_name)
);

-- Links an FPS-dataset game row to its Steam game row. Both rows stay; nothing is merged.
CREATE TABLE dbo.game_links (
    fps_game_id    INT NOT NULL CONSTRAINT PK_game_links PRIMARY KEY
                   CONSTRAINT FK_game_links_fps REFERENCES dbo.games (game_id),
    steam_game_id  INT NOT NULL CONSTRAINT FK_game_links_steam REFERENCES dbo.games (game_id),
    match_method   VARCHAR(20) NOT NULL CONSTRAINT CK_game_links_method CHECK (match_method IN ('exact_name', 'manual')),
    source_id      SMALLINT NOT NULL CONSTRAINT FK_game_links_source REFERENCES dbo.sources (source_id),
    collected_date DATE NOT NULL,
    kind           VARCHAR(8) NOT NULL CONSTRAINT CK_game_links_kind CHECK (kind IN ('measured', 'inferred')),
    CONSTRAINT CK_game_links_different CHECK (fps_game_id <> steam_game_id)
);
GO

-- Training-eligible rows (TRUSTED only), with hardware and game attached.
-- LEFT JOINs on purpose: a row whose GPU or CPU is not resolved yet stays visible (gpu_id / cpu_id NULL),
-- and sql/checks.sql reports it instead of it silently disappearing.
CREATE VIEW dbo.v_training_rows AS
SELECT m.measurement_id, m.game_id, g.game_key, g.name AS game_name,
       m.gpu_name, m.gpu_id, gp.g3d_mark, m.gpu_is_integrated,
       m.cpu_name, m.cpu_id, c.score_median AS cpu_score, c.low_confidence AS cpu_score_low_confidence,
       m.resolution, m.setting, m.fps, m.fps_q25, m.fps_q75, m.n_measurements,
       m.quality_reason, m.source_id, m.collected_date, m.kind
FROM dbo.fps_measurements AS m
JOIN dbo.games AS g ON g.game_id = m.game_id
LEFT JOIN dbo.gpus AS gp ON gp.gpu_id = m.gpu_id
LEFT JOIN dbo.cpus AS c ON c.cpu_id = m.cpu_id
WHERE m.quality_label = 'TRUSTED';
GO

-- low_confidence flag (same statements as sql/migrations/002_low_confidence.sql)
IF COL_LENGTH('dbo.gpu_aliases', 'low_confidence') IS NULL
    ALTER TABLE dbo.gpu_aliases ADD
        low_confidence BIT NOT NULL CONSTRAINT DF_gpu_aliases_lowconf DEFAULT 0,
        low_confidence_reason NVARCHAR(400) NULL;
GO
IF COL_LENGTH('dbo.fps_measurements', 'low_confidence') IS NULL
    ALTER TABLE dbo.fps_measurements ADD low_confidence BIT NOT NULL CONSTRAINT DF_fps_measurements_lowconf DEFAULT 0;
GO
-- Training rows (TRUSTED only). fps_range_low/high = the middle half of the measurements, widened by 12.5%
-- on each side for flagged rows (12.5% = the largest memory-clock gap that was accepted).
CREATE OR ALTER VIEW dbo.v_training_rows AS
SELECT m.measurement_id, m.game_id, g.game_key, g.name AS game_name,
       m.gpu_name, m.gpu_id, gp.g3d_mark, m.gpu_is_integrated,
       m.cpu_name, m.cpu_id, c.score_median AS cpu_score, c.low_confidence AS cpu_score_low_confidence,
       m.resolution, m.setting, m.fps, m.fps_q25, m.fps_q75, m.n_measurements,
       m.quality_reason, m.source_id, m.collected_date, m.kind,
       m.low_confidence,
       CAST(CASE WHEN m.low_confidence = 1 THEN m.fps_q25 / 1.125 ELSE m.fps_q25 END AS DECIMAL(9,2)) AS fps_range_low,
       CAST(CASE WHEN m.low_confidence = 1 THEN m.fps_q75 * 1.125 ELSE m.fps_q75 END AS DECIMAL(9,2)) AS fps_range_high
FROM dbo.fps_measurements AS m
JOIN dbo.games AS g ON g.game_id = m.game_id
LEFT JOIN dbo.gpus AS gp ON gp.gpu_id = m.gpu_id
LEFT JOIN dbo.cpus AS c ON c.cpu_id = m.cpu_id
WHERE m.quality_label = 'TRUSTED';
GO

-- website game list (same statements as sql/migrations/003_site_games.sql)
IF OBJECT_ID(N'dbo.site_games', N'U') IS NULL
    CREATE TABLE dbo.site_games (
        sort_id      INT           NOT NULL PRIMARY KEY,
        game_key     NVARCHAR(100) NOT NULL UNIQUE,   -- must equal games.game_key of the FPS data
        display_name NVARCHAR(100) NOT NULL,
        release_year SMALLINT      NULL,
        genre        NVARCHAR(50)  NULL,
        description  NVARCHAR(500) NULL,
        age_rating   NVARCHAR(20)  NULL
    );
GO

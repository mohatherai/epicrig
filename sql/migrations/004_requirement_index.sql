-- Search table for the website's "Requirements check": one row per Steam game with a parsed requirement.
-- Filled by scripts/build_requirement_index.py. The scores are private (PassMark terms): the API returns only
-- statuses and hardware names, never a score.
USE EpicRigData;
GO
IF OBJECT_ID('dbo.requirement_index') IS NULL
    CREATE TABLE dbo.requirement_index (
        steam_appid   INT           NOT NULL CONSTRAINT PK_requirement_index PRIMARY KEY,
        name          NVARCHAR(400) NOT NULL,
        release_year  SMALLINT      NULL,
        reviews       INT           NOT NULL,          -- used only to put well-known games first
        game_key      NVARCHAR(100) NULL,              -- set when we also have measured FPS for the game
        min_gpu_name  NVARCHAR(200) NULL,  min_gpu REAL NULL,
        min_cpu_name  NVARCHAR(200) NULL,  min_cpu REAL NULL,
        min_ram       REAL          NULL,
        rec_gpu_name  NVARCHAR(200) NULL,  rec_gpu REAL NULL,
        rec_cpu_name  NVARCHAR(200) NULL,  rec_cpu REAL NULL,
        rec_ram       REAL          NULL
    );
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_requirement_index_reviews')
    CREATE INDEX IX_requirement_index_reviews ON dbo.requirement_index (reviews DESC, steam_appid);
GO
-- Scores of the hardware a visitor can pick on the website (private, as above).
IF OBJECT_ID('dbo.site_hardware') IS NULL
    CREATE TABLE dbo.site_hardware (
        kind  CHAR(3)       NOT NULL CONSTRAINT CK_site_hardware_kind CHECK (kind IN ('gpu', 'cpu')),
        name  NVARCHAR(200) NOT NULL,
        score REAL          NOT NULL,
        CONSTRAINT PK_site_hardware PRIMARY KEY (kind, name)
    );
GO
-- Lower-case copy with a binary collation: name search is then a plain byte comparison (about 10 times faster).
IF COL_LENGTH('dbo.requirement_index', 'search_name') IS NULL
    ALTER TABLE dbo.requirement_index ADD search_name AS (LOWER(name) COLLATE Latin1_General_BIN2) PERSISTED;
GO

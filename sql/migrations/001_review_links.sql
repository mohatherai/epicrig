/*  001: tables and alias methods for the review step (2026-12-22).
    For a database built from the older clean_schema.sql. Safe to run twice; keeps all loaded data.
    A fresh build from sql/clean_schema.sql already includes this.
    Run: python -I scripts/db_run.py sql/migrations/001_review_links.sql
*/
USE EpicRigData;
GO
IF EXISTS (SELECT 1 FROM sys.check_constraints WHERE name = 'CK_gpu_aliases_method'
           AND definition NOT LIKE '%manual%')
BEGIN
    ALTER TABLE dbo.gpu_aliases DROP CONSTRAINT CK_gpu_aliases_method;
    ALTER TABLE dbo.gpu_aliases ADD CONSTRAINT CK_gpu_aliases_method
        CHECK (match_method IN ('exact', 'same_model', 'spelling', 'manual'));
END
GO
IF OBJECT_ID('dbo.cpu_aliases') IS NULL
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
GO
IF OBJECT_ID('dbo.game_links') IS NULL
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

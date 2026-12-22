/*  003: the website's game list, inside EpicRigData (2026-12-22).
    Filled by scripts/load_site_games.py, which only READS the old EpicRig database.
    Run: python -I scripts/db_run.py sql/migrations/003_site_games.sql
*/
USE EpicRigData;
GO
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

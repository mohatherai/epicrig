/*  006: how demanding a game is (light / medium / heavy), estimated from its requirements (2026-12-23).
    Filled by scripts/build_requirement_index.py for games without measured FPS. Safe to run twice.
    Run: python -I scripts/db_run.py sql/migrations/006_game_tier.sql
*/
USE EpicRigData;
GO
IF COL_LENGTH('dbo.requirement_index', 'tier') IS NULL
    ALTER TABLE dbo.requirement_index ADD tier VARCHAR(6) NULL
        CONSTRAINT CK_requirement_index_tier CHECK (tier IN ('light', 'medium', 'heavy'));
GO

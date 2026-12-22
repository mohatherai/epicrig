/*  005: our own measurements on real laptops (2026-12-23).
    Each run stays in own_measurements. scripts/import_measurements.py also puts the median per setup in
    fps_measurements (kind = measured, source epicrig_measured, higher training weight), next to the OpenML setups.
    Safe to run twice; keeps all loaded data.
    Run: python -I scripts/db_run.py sql/migrations/005_own_measurements.sql
*/
USE EpicRigData;
GO
IF COL_LENGTH('dbo.fps_measurements', 'training_weight') IS NULL
    ALTER TABLE dbo.fps_measurements ADD training_weight REAL NOT NULL
        CONSTRAINT DF_fps_measurements_weight DEFAULT 1 CONSTRAINT CK_fps_measurements_weight CHECK (training_weight > 0);
GO
-- the same setup may now come from two sources
IF EXISTS (SELECT 1 FROM sys.key_constraints k JOIN sys.index_columns c ON c.object_id = k.parent_object_id
           AND c.index_id = k.unique_index_id WHERE k.name = 'UQ_fps_measurements' GROUP BY k.name HAVING COUNT(*) = 5)
BEGIN
    ALTER TABLE dbo.fps_measurements DROP CONSTRAINT UQ_fps_measurements;
    ALTER TABLE dbo.fps_measurements ADD CONSTRAINT UQ_fps_measurements
        UNIQUE (game_id, gpu_name, cpu_name, resolution, setting, source_id);
END
GO
IF OBJECT_ID('dbo.own_measurements') IS NULL
CREATE TABLE dbo.own_measurements (
    own_id        INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_own_measurements PRIMARY KEY,
    row_hash      CHAR(64)      NOT NULL CONSTRAINT UQ_own_measurements_hash UNIQUE,    -- the same row is loaded once
    laptop_model  NVARCHAR(200) NOT NULL,
    cpu_name      NVARCHAR(200) NOT NULL,
    cpu_id        INT           NOT NULL CONSTRAINT FK_own_measurements_cpu REFERENCES dbo.cpus (cpu_id),
    gpu_name      NVARCHAR(200) NOT NULL,
    gpu_id        INT           NOT NULL CONSTRAINT FK_own_measurements_gpu REFERENCES dbo.gpus (gpu_id),
    is_integrated BIT           NOT NULL,
    ram_gb        TINYINT       NOT NULL,
    ram_channels  TINYINT       NOT NULL CONSTRAINT CK_own_measurements_channels CHECK (ram_channels IN (1, 2, 4)),
    game_id       INT           NOT NULL CONSTRAINT FK_own_measurements_game REFERENCES dbo.games (game_id),
    game_key      NVARCHAR(100) NOT NULL,
    resolution    SMALLINT      NOT NULL,
    setting       VARCHAR(4)    NOT NULL,
    avg_fps       DECIMAL(7,2)  NOT NULL CONSTRAINT CK_own_measurements_fps CHECK (avg_fps BETWEEN 1 AND 1000),
    low_1pct_fps  DECIMAL(7,2)  NULL,
    tool          NVARCHAR(100) NOT NULL,
    measured_on   DATE          NOT NULL,
    notes         NVARCHAR(500) NULL
);
GO
IF NOT EXISTS (SELECT 1 FROM dbo.sources WHERE code = 'epicrig_measured')
    INSERT dbo.sources (source_id, code, name, url, license, license_quote, can_publish, allowed_use, collected_date_basis)
    SELECT MAX(source_id) + 1, 'epicrig_measured', N'EpicRig own measurements (docs/MEASUREMENT_PROTOCOL.md)', NULL, N'Own data',
           NULL, 1, N'Training and display.', N'each run has its own date in own_measurements' FROM dbo.sources;
GO
-- as in 002, plus the weight and where the row came from
CREATE OR ALTER VIEW dbo.v_training_rows AS
SELECT m.measurement_id, m.game_id, g.game_key, g.name AS game_name,
       m.gpu_name, m.gpu_id, gp.g3d_mark, m.gpu_is_integrated,
       m.cpu_name, m.cpu_id, c.score_median AS cpu_score, c.low_confidence AS cpu_score_low_confidence,
       m.resolution, m.setting, m.fps, m.fps_q25, m.fps_q75, m.n_measurements,
       m.quality_reason, m.source_id, m.collected_date, m.kind,
       m.low_confidence,
       CAST(CASE WHEN m.low_confidence = 1 THEN m.fps_q25 / 1.125 ELSE m.fps_q25 END AS DECIMAL(9,2)) AS fps_range_low,
       CAST(CASE WHEN m.low_confidence = 1 THEN m.fps_q75 * 1.125 ELSE m.fps_q75 END AS DECIMAL(9,2)) AS fps_range_high,
       m.training_weight, s.code AS source_code
FROM dbo.fps_measurements AS m
JOIN dbo.games AS g ON g.game_id = m.game_id
JOIN dbo.sources AS s ON s.source_id = m.source_id
LEFT JOIN dbo.gpus AS gp ON gp.gpu_id = m.gpu_id
LEFT JOIN dbo.cpus AS c ON c.cpu_id = m.cpu_id
WHERE m.quality_label = 'TRUSTED';
GO

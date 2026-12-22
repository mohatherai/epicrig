/*  002: low_confidence flag for GPU matches that are not exact hardware twins (2026-12-22).
    Flag = same chip, cores, memory size and bus width, but memory type or a clock differs by under ~15%.
    For a database built from an older clean_schema.sql. Safe to run twice; keeps all loaded data.
    Run: python -I scripts/db_run.py sql/migrations/002_low_confidence.sql
*/
USE EpicRigData;
GO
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

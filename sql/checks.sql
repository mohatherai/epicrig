/*  Quality checks for EpicRigData. Each check returns one row: check_name, failures, detail.
    failures = 0 means PASS. Run with: python -I scripts/run_checks.py   (or in SSMS against EpicRigData)
*/
SET NOCOUNT ON;

DECLARE @r TABLE (check_name NVARCHAR(120), failures INT, detail NVARCHAR(400));

-- 1. Foreign keys: none disabled or untrusted (a trusted FK means SQL Server has verified every row)
INSERT @r SELECT N'foreign keys enabled and trusted', COUNT(*),
       ISNULL(STRING_AGG(name, N', '), N'') FROM sys.foreign_keys WHERE is_disabled = 1 OR is_not_trusted = 1;

-- 2. Orphan foreign keys, counted directly as well
INSERT @r SELECT N'orphan rows (any foreign key)', SUM(n), ISNULL(STRING_AGG(CASE WHEN n > 0 THEN t END, N', '), N'') FROM (
    SELECT N'gpus.source' t, COUNT(*) n FROM dbo.gpus x LEFT JOIN dbo.sources s ON s.source_id = x.source_id WHERE s.source_id IS NULL
    UNION ALL SELECT N'gpu_aliases.gpu', COUNT(*) FROM dbo.gpu_aliases x LEFT JOIN dbo.gpus g ON g.gpu_id = x.gpu_id WHERE g.gpu_id IS NULL
    UNION ALL SELECT N'cpus.source', COUNT(*) FROM dbo.cpus x LEFT JOIN dbo.sources s ON s.source_id = x.source_id WHERE s.source_id IS NULL
    UNION ALL SELECT N'game_requirements.game', COUNT(*) FROM dbo.game_requirements x LEFT JOIN dbo.games g ON g.game_id = x.game_id WHERE g.game_id IS NULL
    UNION ALL SELECT N'fps_measurements.game', COUNT(*) FROM dbo.fps_measurements x LEFT JOIN dbo.games g ON g.game_id = x.game_id WHERE g.game_id IS NULL
    UNION ALL SELECT N'fps_measurements.gpu', COUNT(*) FROM dbo.fps_measurements x LEFT JOIN dbo.gpus g ON g.gpu_id = x.gpu_id WHERE x.gpu_id IS NOT NULL AND g.gpu_id IS NULL
    UNION ALL SELECT N'fps_measurements.cpu', COUNT(*) FROM dbo.fps_measurements x LEFT JOIN dbo.cpus c ON c.cpu_id = x.cpu_id WHERE x.cpu_id IS NOT NULL AND c.cpu_id IS NULL
    UNION ALL SELECT N'fps_rejected.game', COUNT(*) FROM dbo.fps_rejected x LEFT JOIN dbo.games g ON g.game_id = x.game_id WHERE g.game_id IS NULL
) o;

-- 3. No duplicate (game, gpu, cpu, resolution, setting) among training rows: by name, and by resolved ids
INSERT @r SELECT N'no duplicate training setups (by name)', COUNT(*), N'' FROM (
    -- the TRUSTED rows of the table itself: the same rows as the view, but this can use the table's unique index (107 s -> under 1 s)
    SELECT 1 x FROM dbo.fps_measurements WHERE quality_label = 'TRUSTED'
    GROUP BY game_id, gpu_name, cpu_name, resolution, setting, source_id HAVING COUNT(*) > 1) d;
INSERT @r SELECT N'no duplicate training setups (by gpu_id, cpu_id)', COUNT(*), N'' FROM (
    SELECT 1 x FROM dbo.v_training_rows WHERE gpu_id IS NOT NULL AND cpu_id IS NOT NULL
    GROUP BY game_id, gpu_id, cpu_id, resolution, setting, source_code HAVING COUNT(*) > 1) d;

-- 4. FPS within plausible bounds for training: 1 to 1000, and median inside its own min/max
INSERT @r SELECT N'training FPS between 1 and 1000', SUM(CASE WHEN fps < 1 OR fps > 1000 THEN 1 ELSE 0 END),
       N'training range ' + CAST(MIN(fps) AS NVARCHAR(20)) + N' to ' + CAST(MAX(fps) AS NVARCHAR(20))
FROM dbo.v_training_rows;
INSERT @r SELECT N'FPS median inside min..max (all kept rows)', COUNT(*), N''
FROM dbo.fps_measurements WHERE fps < fps_min OR fps > fps_max OR fps_q25 > fps_q75;

-- 5. Every GPU / CPU name used by training rows resolves to a row
INSERT @r SELECT N'training GPU names resolve to dbo.gpus', COUNT(DISTINCT gpu_name),
       CAST(COUNT(*) AS NVARCHAR(20)) + N' training rows unresolved; see data/clean/gpu_review_for_me.csv'
FROM dbo.v_training_rows WHERE gpu_id IS NULL;
INSERT @r SELECT N'training CPU names resolve to dbo.cpus', COUNT(DISTINCT cpu_name),
       CAST(COUNT(*) AS NVARCHAR(20)) + N' training rows unresolved; see data/clean/cpu_review_for_me.csv'
FROM dbo.v_training_rows WHERE cpu_id IS NULL;

-- 6. Labels are where they belong, and nothing was lost
INSERT @r SELECT N'training view holds TRUSTED rows only', COUNT(*), N''
FROM dbo.v_training_rows v JOIN dbo.fps_measurements m ON m.measurement_id = v.measurement_id WHERE m.quality_label <> 'TRUSTED';
INSERT @r SELECT N'no setup in both fps_measurements and fps_rejected', COUNT(*), N''
FROM dbo.fps_measurements m JOIN dbo.fps_rejected r
  ON r.game_id = m.game_id AND r.gpu_name = m.gpu_name AND r.cpu_name = m.cpu_name AND r.resolution = m.resolution AND r.setting = m.setting;
INSERT @r SELECT N'all 71,964 setups loaded', ABS(71964 - ((SELECT COUNT(*) FROM dbo.fps_measurements m JOIN dbo.sources s ON s.source_id = m.source_id WHERE s.code <> 'epicrig_measured') + (SELECT COUNT(*) FROM dbo.fps_rejected))),
       CAST((SELECT COUNT(*) FROM dbo.fps_measurements) + (SELECT COUNT(*) FROM dbo.fps_rejected) AS NVARCHAR(20)) + N' in total, own measurements included';

-- 7. Licensing: PassMark never publishable, and every source states a license
INSERT @r SELECT N'PassMark source has can_publish = 0', COUNT(*), N'' FROM dbo.sources WHERE code = 'passmark_gpu' AND can_publish <> 0;
INSERT @r SELECT N'derived-from-PassMark sources have can_publish = 0', COUNT(*), N'' FROM dbo.sources WHERE code = 'epicrig_gpu_matching' AND can_publish <> 0;
INSERT @r SELECT N'every source has a license', COUNT(*), N'' FROM dbo.sources WHERE NULLIF(LTRIM(license), N'') IS NULL;

-- 8. CPU scores are internally consistent
INSERT @r SELECT N'CPU low_confidence matches run_count < 5', COUNT(*), N''
FROM dbo.cpus WHERE low_confidence <> CASE WHEN run_count < 5 THEN 1 ELSE 0 END;

-- 9. Review links point the right way
INSERT @r SELECT N'game_links go from an FPS game to a Steam game', COUNT(*), N''
FROM dbo.game_links l JOIN dbo.games f ON f.game_id = l.fps_game_id JOIN dbo.games s ON s.game_id = l.steam_game_id
WHERE f.game_key IS NULL OR s.steam_appid IS NULL;
INSERT @r SELECT N'FPS gpu_id agrees with gpu_aliases', COUNT(*), N''
FROM dbo.fps_measurements m JOIN dbo.gpu_aliases a ON a.alias_name = m.gpu_name WHERE m.gpu_id IS NULL OR m.gpu_id <> a.gpu_id;
INSERT @r SELECT N'FPS cpu_id agrees with cpu_aliases', COUNT(*), N''
FROM dbo.fps_measurements m JOIN dbo.cpu_aliases a ON a.alias_name = m.cpu_name WHERE m.cpu_id IS NULL OR m.cpu_id <> a.cpu_id;

INSERT @r SELECT N'low_confidence on FPS rows matches gpu_aliases', COUNT(*), N''
FROM dbo.fps_measurements m LEFT JOIN dbo.gpu_aliases a ON a.alias_name = m.gpu_name
WHERE m.low_confidence <> ISNULL(a.low_confidence, 0);
INSERT @r SELECT N'flagged training rows have a widened range', COUNT(*), N''
FROM dbo.v_training_rows WHERE low_confidence = 1 AND NOT (fps_range_low < fps_q25 AND fps_range_high > fps_q75);

INSERT @r SELECT N'every website game exists in the FPS data', COUNT(*), N''
FROM dbo.site_games s WHERE NOT EXISTS (SELECT 1 FROM dbo.games g WHERE g.game_key = s.game_key);

-- 10. Our own measurements: every run is behind exactly one training setup, with the median of its runs
INSERT @r SELECT N'own measurements match their training setups', COUNT(*), N'' FROM
    (SELECT game_id, gpu_name, cpu_name, resolution, setting, COUNT(*) n FROM dbo.own_measurements
     GROUP BY game_id, gpu_name, cpu_name, resolution, setting) o
    FULL JOIN (SELECT * FROM dbo.v_training_rows WHERE source_code = 'epicrig_measured') v
      ON v.game_id = o.game_id AND v.gpu_name = o.gpu_name AND v.cpu_name = o.cpu_name AND v.resolution = o.resolution
     AND v.setting = o.setting
    WHERE o.n IS NULL OR v.n_measurements IS NULL OR o.n <> v.n_measurements OR v.kind <> 'measured' OR v.training_weight <= 1;
INSERT @r SELECT N'no tier on games with measured FPS', COUNT(*), N'' FROM dbo.requirement_index WHERE game_key IS NOT NULL AND tier IS NOT NULL;

SELECT check_name, failures, detail FROM @r;

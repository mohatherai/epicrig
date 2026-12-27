-- Every query counts rows that break a rule: 0 is right. Run by load_data.py before it saves, and by tests/test_database.py.

-- name: a listed game has no requirements
SELECT count(*) FROM games g WHERE is_listed AND NOT EXISTS (SELECT 1 FROM game_requirements r WHERE r.game_id = g.game_id);

-- name: is_measured does not match the FPS rows
SELECT count(*) FROM games g WHERE is_measured <> EXISTS (SELECT 1 FROM fps_results f WHERE f.game_id = g.game_id AND f.quality <> 'unusable');

-- name: an FPS row uses a processor whose cleaned name differs
SELECT count(*) FROM fps_results f JOIN cpus c USING (cpu_id) WHERE c.match_key <> f.cpu_key;

-- name: an FPS row uses a graphics card whose cleaned name differs (built-in Vega 7 is scored per processor)
SELECT count(*) FROM fps_results f JOIN gpus g USING (gpu_id) WHERE g.match_key <> f.gpu_key AND f.gpu_key <> 'vega 7';

-- name: an FPS row without a readable name is linked to hardware
SELECT count(*) FROM fps_results WHERE (gpu_key = '' AND gpu_id IS NOT NULL) OR (cpu_key = '' AND cpu_id IS NOT NULL);

-- name: a clean or repaired row without its hardware, game, resolution, setting or video
SELECT count(*) FROM fps_results WHERE quality IN ('clean', 'repaired') AND num_nulls(gpu_id, cpu_id, game_id, resolution, setting, video_id) > 0;

-- name: a videos row no FPS row uses
SELECT count(*) FROM videos v WHERE NOT EXISTS (SELECT 1 FROM fps_results f WHERE f.video_id = v.video_id);

-- name: a test video shares its recordings with a training video
SELECT count(*) FROM (SELECT 1 FROM videos GROUP BY copy_group HAVING bool_or(is_test_only) AND NOT bool_and(is_test_only)) x;

-- name: a graphics card alias is also the name of another card
SELECT count(*) FROM gpu_aliases a JOIN gpus g ON lower(g.name) = lower(a.alias) WHERE g.gpu_id <> a.gpu_id;

-- name: a processor alias is also the name of another processor
SELECT count(*) FROM cpu_aliases a JOIN cpus c ON lower(c.name) = lower(a.alias) WHERE c.cpu_id <> a.cpu_id;

-- name: a game borrows the store page of a game that borrows too
SELECT count(*) FROM games a JOIN games b ON b.game_id = a.requirements_game_id WHERE b.requirements_game_id IS NOT NULL;

-- name: private benchmark data is marked as publishable
SELECT count(*) FROM gpus JOIN sources USING (source_id) WHERE can_publish;

# Changelog

## 2026-12-23 (accuracy)

### Added
- `/predict`: `likely_low`, `likely_high` (the "most likely" band inside the range) and `game_sample_count`.
- `/requirements`: `tier` and `tier_label` (`light` or `medium_or_heavier`, estimated from the requirements).
- Own measurements: `data/measurements/template.csv`, `scripts/import_measurements.py`, `scripts/retrain_with_measurements.py`,
  `docs/MEASUREMENT_PROTOCOL.md` (English and Arabic), and a "Contribute a measurement" section on the page.
- `sql/migrations/005_own_measurements.sql` and `006_game_tier.sql`; `docs/EVALUATION_PLAN.md` with the pass marks and results.

### Changed
- The model was retrained without results of 0 FPS; ranges were calibrated again and widened for the noisiest games.
- `status_label` for `below` is now "Below the stated minimum, may still run" (`status` itself is unchanged).
- `/requirements` no longer lists add-ons, demos, bundles, soundtracks and tools (about 155,000 items instead of 185,000).
- Page: the most likely band is the big number and the full range stands next to it; "Measured data" appears only when we have results
  for that card in that game; games without a local picture try Steam's header, then a drawn placeholder; "Best settings" is one
  sentence when no setting can be recommended.

## 2026-12-23

### Added
- `GET /api/v1/requirements`: search, filters and pages over about 185,000 Steam games, compared with a computer's
  graphics card, processor and RAM. A requirements check, not an FPS prediction. Nothing else in `/api/v1` changed.
- Tables `requirement_index` and `site_hardware` (`sql/migrations/004_requirement_index.sql`), filled by
  `scripts/build_requirement_index.py`; accuracy report in `scripts/eval_requirement_check.py`.
- Page: searchable pickers, common laptops, compare two laptops, link to a result, explained terms, Steam games section,
  and a 3D scene that follows the steps. Design notes in `docs/DESIGN_BRIEF.md`.

## 2026-12-22

### Changed (breaking, made before any outside client used the API)
- `POST /settings` (with and without `/v1`): `guaranteed_fps` is now `fps_low_estimate`, also inside `pso_point`.
  The number is unchanged. It was never a guarantee: it is the low estimate of the second, simpler settings model.
- `GET /games` (`/v1`) and `GET /catalog`: `release_year` is now `steam_release_year`; `genre` now comes with
  `genre_reliable: false`. The page shows "On Steam: <year>" and no longer shows the genre.

### Fixed
- A wrong method on an API path (for example `GET /api/v1/predict`) now returns 405 with an `Allow` header, not 404.
  An unknown `/api/` path returns 404 for every method.

### Added
- Game details from the Steam data for the 7 games linked to Steam: `steam_release_year` (year on Steam, which can be later
  than the first release), `genre`, and `age_rating` (only where Steam states one). No descriptions: the data has none.
- `scripts/test_api.py`: tests for a running server.

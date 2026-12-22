# Changelog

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

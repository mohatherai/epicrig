# Changelog

## 2026-12-27 (third round of the new look)

Same colours; every page got the same motion, and a living background.

### Added
- A 3D hall behind every page with light that runs through it. It follows the pointer and the scroll, and stands still in light motion.
- A clear header that becomes a floating glass bar, and a search over pages, games and laptops (Ctrl+K, `/`, or the button). It knows short names such as GTA and CS2.
- "About us" in place of "How it works": live numbers, why the site exists, the three steps, who it is for, and what the numbers cannot say.
- One side menu for the three admin pages with what waits on each, and a search in the lists of the page.
- A question before a step that takes something away: block, remove, cancel, take back.
- A page for wrong addresses. Programs still get the short JSON answer. It needs a restart of the server.
- A new foot of the page.

### Undo
- `git revert` the commit of this round, then `npm run build` in `frontend` and restart the server.

## 2026-12-26 (second round of the new look)

Same colours and words; more detail and motion. Only the pages changed.

### Changed
- The window of a game: its large picture, a richer dial, what the range means at 30 and 60 FPS, minimum and recommended parts side by side, and arrows (also on the keyboard) to the next game.
- Compare: every game with its picture, the games that reach 30 FPS on one laptop only, filters and a search. Games without an estimate on one laptop are counted, not listed.
- The moving strip is back on the Check page, now with game pictures. It stops under the mouse and in light motion.
- My shop, private seller and the three admin pages: number tiles, a menu that follows, counts beside headings, lines for money and time left, drawn empty places, loading shapes, and a row that lights up when it changed. The admin page lists everything that waits for an answer.
- New photos of a laptop are shown before the form is saved.

### Undo
- `git checkout 1589e4e -- frontend`, delete `src/account/board.ts`, `src/components/gameSheet.ts` and `src/components/ticker.ts`, then `npm run build` in `frontend`.

## 2026-12-26 (new look)

Only the pages changed: the data, the model and the server did not.

### Changed
- Gunmetal, orange and ice in place of violet and magenta; new icons, digits and share picture.
- Check page: the picture of the chosen game stands behind the number, a shelf of covers, a slider to feel the FPS, laptops from the market.
- Market: every laptop on one page with search, budget, order and kind. Choose a game and each card shows its FPS range. Pick two laptops to compare them.
- Every game has a picture: Steam's, or one of 11 drawn for the games that are not on Steam.
- The labels about confidence and the "not a promise" lines are gone. Ranges stay ranges; notes are under "How we got this".
- Compare counts the games each laptop runs at 30 and 60 FPS. It still names no winner when the data is thin.

### Removed
- The city drawings and the moving ticker.

### Undo
- `git checkout before-redesign-2026-12-26 -- frontend`, then `npm run build` in `frontend`.

## 2026-12-26 (training and own measurements on PostgreSQL)

Nothing in the project needs SQL Server any more. The model in use did not change.

### Added
- `training/clean_results.py`, `training/train_model.py`: the cleaning and training from the archive, reading PostgreSQL ([how](training/README.md)).
  Checked: the cleaned file is byte for byte the same, and the trained model gives the same estimates as the one in use.
- `scripts/import_measurements.py` and the empty table `own_measurements`. A name that two different cards share is refused.
- `tests/test_training.py`.

### Changed
- Own measurements now go into the model the site uses. The old script put them into the older model, which is no longer used.
- A new model is saved as `models/full/candidate.joblib`; only you put it in use.
- `anyio` 4.13.0 to 4.16.0, `idna` 3.11 to 3.22.

### Undo
- `git revert training-on-postgresql`, then `pip install anyio==4.13.0 idna==3.11`. The table is empty and does no harm.

## 2026-12-26 (switch to the new site)

Phase 6. The new site is now the only one: `python -I scripts/serve.py`, http://127.0.0.1:8000. Port 8002 is not used any more.

### Changed
- `backend_new/` is now `backend/`, `frontend_v2/` is `frontend/`, `scripts/serve_v2.py` is `scripts/serve.py`. Older entries below use the old names.
- The project no longer needs SQL Server. `pyodbc` left `requirements.txt`; it stays installed.
- `docs/ARCHITECTURE.md` describes the new server. `tests/test_security.py` and `tests/test_requirements.py` now test it.

### Fixed
- On phones the price box of a laptop page covered the photos; in Arabic the shop name and its city ran together.

### Archived, nothing deleted
- The old site, its scripts, SQL files, tests and guides, and `notebooks/real_device_check.ipynb`, which needs the old server:
  `C:\EpicRig_archive\old_site_2026-12-26`, with checksums. The SQL Server databases and their `.bak` files are untouched.
- The scripts that train the FPS model and load own measurements are there too. They must be moved to PostgreSQL before the next training.

### Undo
- [docs/BACKUP.md](docs/BACKUP.md): back to the old site, and back to the saved database.

## 2026-12-26 (monthly fees, buyer reward, private sellers)

Last part of phase 5, only on the new site (port 8002). [docs/RESERVATIONS.md](docs/RESERVATIONS.md), [docs/SELLERS.md](docs/SELLERS.md).

### Added
- Monthly fees are written down by themselves; late shops are hidden after 7 days and come back with the payment.
- A shop writes its reward for buyers who confirm, and marks it as given.
- Private sellers: registration, phone check on WhatsApp, approval of each laptop, 3 at a time for 30 days.
- Paid featured places. The price and the days are settings and start empty.
- `database/seller_schema.sql` (new columns, one index), `tests/test_sellers.py`.

### Changed
- "Commission in all" is now "Charged in all", because it includes monthly fees. The sign-in page also names sellers.

### Undo
- `git revert` this commit, then `npm run build` in `frontend_v2`. Keep the new columns; they harm nothing.

## 2026-12-25 (reservation codes, sales, commission)

Third part of phase 5, only on the new site (port 8002). How it works: [docs/RESERVATIONS.md](docs/RESERVATIONS.md).

### Added
- A buyer reserves a laptop and gets a code and a private link, without an account.
- The shop confirms the sale with the buyer's code; the buyer confirms on the private link. Both together make a sale.
- For commission shops each sale is written down as money owed, from the price bands the shop accepted.
- Admin page "Sales and money": reservations, sales, owed, paid, cases to decide, payments with "Take back".
- Limits against fake and repeated reservations; buyers' numbers are removed after 90 days.
- `database/reservation_schema.sql` (three settings, one view), `tests/test_reservations.py`.

### Changed
- "Ask on WhatsApp" on a laptop's page is now the second button; "Get my code" is the main one.
- A sold laptop shows "Sold" in the shop's list; "I have another one" puts it on sale again.

### Undo
- `git revert` this commit, then `npm run build` in `frontend_v2`. Keep the new columns and the view; they harm nothing.

## 2026-12-25 (Market is open, newer Pillow)

### Changed
- "Soon" is gone next to Market in the menu and the footer, and from the title of the market page.
- Pillow, which opens uploaded photos, is now 13.0.0 on this computer, as `requirements.txt` already asked.

### Undo
- `git revert` this commit, then `npm run build` in `frontend_v2`.

## 2026-12-25 (laptops of shops, their public pages, the 15-day ending)

Second part of phase 5, only on the new site (port 8002). How it works: [docs/ACCOUNTS.md](docs/ACCOUNTS.md).

### Added
- An active shop adds, edits, shows and hides its laptops: specs, new or used, price in dinars, up to 8 photos.
- Photos are checked, drawn again and saved in `media/` (not in git); the database holds the paths.
- Real pages for the market, one shop and one laptop, with specs, strength and the FPS estimate of every game.
- Either side can end the agreement with 15 days' notice. After that the shop is hidden by itself; money owed stays owed.
- `database/listing_schema.sql` (one table, two views), `tests/test_laptops.py`.

### Changed
- The preview cards, the closed filters and the empty templates of the market are gone.
- `load_data.py --accounts` is now `--shops`.
- The old note about `[[ ]]` is gone from the admin page and the guide.

### Undo
- `git revert` this commit, then `npm run build` in `frontend_v2`. Keep the new table and `media/`; they harm nothing.

## 2026-12-25 (accounts, shop invites, the agreement, activation)

First part of phase 5, only on the new site (port 8002). How to use it: [docs/ACCOUNTS.md](docs/ACCOUNTS.md).

### Added
- Sign-in, a page for each shop, and an admin page: activate or block shops, make invites, settings.
- Invite links that work once and end after 7 days. The owner must accept the agreement; it is saved with the date and amounts.
- Commission amounts and the agreement text are settings. Both start open: nothing was decided for you.
- Passwords are stored only as argon2id hashes. `scripts/account.py` makes the admin account.
- `database/account_schema.sql` (4 tables), `tests/test_accounts.py`, `argon2-cffi` in `requirements.txt`.

### Changed
- `dashboard.html` was an empty template; it is now the shop's own page. The footer has a "Shop sign-in" link.

### Undo
- `git revert` this commit, then `npm run build` in `frontend_v2`. The new tables harm nothing and may hold signed agreements: keep them.

## 2026-12-25 (four card names, a new button, no winner on low confidence)

Only the new site on port 8002 changes.

### Changed
- Compare names no winner when the confidence of either laptop is low, and says in how many games. Before, a weaker card could look faster.
- "Common laptops": UHD 620 with i5-8250U replaces HD 5500, which has no estimate in any game.

### Added
- Four graphics card names, linked to the same card under its normal name (`database/extra_names.sql`, [why](docs/MISSING_HARDWARE.md)).

### Undo
- `git revert` this commit, `npm run build` in `frontend_v2`, then in the database: `DELETE FROM gpu_aliases WHERE source_id = 10; DELETE FROM sources WHERE source_id = 10;`

## 2026-12-25 (the new site uses the new backend)

Only port 8002 changes. The current site and its server are untouched.

### Changed
- Check, Compare and Steam games in `frontend_v2` ask the new backend. `scripts/serve_v2.py` starts it, and it also serves the pages.
- All 205 games: the first 24, then a button shows the rest. Games without an estimate stand last and say why.
- Numbers and bars show the full range. One most likely number appears only with high confidence.
- Every game shows its confidence: high, medium or low. Low ones say what is missing.
- The big number is the likely FPS with high confidence, otherwise the low end of the range.
- `EPICRIG_FRONTEND=frontend_v2/dist` no longer works with the current server.

### Added
- `docs/MISSING_HARDWARE.md`: names the new site does not have. Only a list, nothing is linked.
- Tests: the pages arrive, only built files are public, every server sentence has Arabic, the example on the Check page is true.

### Undo
- `git revert` this commit, then `npm run build` in `frontend_v2`.

## 2026-12-25 (new backend, beside the current one)

The current site does not use it, so nothing changes for visitors. How it works: [docs/NEW_BACKEND.md](docs/NEW_BACKEND.md).

### Added
- `backend_new/`: the server in three layers (presentation, business, data) on PostgreSQL, with one FPS model. Port 8003, addresses under `/api/v2`.
- 7 graphics cards and 20 processors linked by exact name to the full model.
- Estimates for World of Tanks, Black Ops 4 and Overwatch, always with low confidence: `training/fit_old_games.py` learns one correction per
  game from results of 2020. Typical error on cards left out: 14%, 15% and 14% (without the correction 38%, 30% and 52%).
- Shops: public pages only (shops, their devices, the FPS of a device). Accounts, invites, reservations and money come later.
- `tests/test_new_layers.py`, `tests/test_new_backend.py`, `tests/test_new_same_as_old.py`.

### Not in the new menus
- 63 graphics cards and 82 processors of the current site (mostly old or OEM versions) have no exact match in the full model.

## 2026-12-25 (PostgreSQL database)

The site does not use it yet, so nothing changes for visitors.

### Added
- `database/`: 10 tables for hardware, games, store requirements and all 83,325 FPS rows, and 15 empty tables for shops. How to create it: [docs/DATABASE.md](docs/DATABASE.md).
- `tests/test_database.py`, and the package `psycopg`.
- `database/setup_postgres.ps1`: one script that sets the passwords, creates the database, loads it and tests it.

The older 71,964 FPS rows are not in it. They stay in the old database, its backup and the exported files.

## 2026-12-25 (best settings removed)

The state before this is the git tag `restore-point-before-restructure`.

### Removed
- The settings optimizer: `backend/optimizer.py`, `models/candidates/settings_constants.json` and the "Best settings" box on both sites.
- `POST /settings` and `POST /settings/options`, with and without `/v1`. They now answer 404. Nothing else in `/api/v1` changed.

The PSO notebooks, scripts and guides stay, with `models/candidates/equation_params.json`, which they read.

## 2026-12-25 (new full model)

Used only with `EPICRIG_FULL_MODEL=on`. The state before this is in `C:\EpicRig_archive\backup_before_model_v2`.

### Changed
- `models/full/model.joblib` is now trained on the second cleaning (60,477 rows, before 35,616). On the locked videos the error is 15.8% (before 15.7%), and 17.5% (before 18.9%) where a card had under 3 videos in that game.
- The confidence explanation shows the new errors: about 9% (high), 15% (medium) and 21% (low).

### Added
- `scripts/clean_new_data_v2.py` and `scripts/train_full_v2.py`. Their data is in `data/clean/full_v2/` (not in git).

## 2026-12-25 (the pages use the full model when it is on)

With `EPICRIG_FULL_MODEL` off, the API answers and the pages are the same as before. The state before this is in
`C:\EpicRig_archive\backup_before_full_pages`.

### Added
- With the flag on, Check and Compare show the full-coverage range with its confidence level, for 205 games. The likely FPS is shown for high confidence only.
- `backend/api_full_site.py`, `frontend/src/full.ts` (loaded by the browser only when the flag is on), `tests/test_full_site.py`.
- `scripts/link_site_names.py`: which site name is which card, processor and game in the full model (`models/full/site_names.json`, not in git).
- Hardware or games without a certain match still get the current model's answer, and the answer says so.

## 2026-12-25 (full coverage, off by default)

Without `EPICRIG_FULL_MODEL=on` nothing changes. The state before this is in `C:\EpicRig_archive\backup_before_full_model`.

### Added
- `/api/v1/full/...`: an FPS range with a confidence level (high, medium, low, none) for 202 measured games, 2,995 graphics cards and other Steam games.
- `scripts/clean_new_data.py`, `scripts/train_full.py`, `src/features_full.py`, `backend/full_model.py`, `backend/api_full.py`, `tests/test_full_model.py`, `data/game_name_aliases.txt`.
- The model (`models/full/`) and the clean data (`data/clean/full/`) hold PassMark scores and are not in git.

## 2026-12-23 (cleanup)

- Old work left the project for `C:\EpicRig_archive\from_project_2026-12-23` (list and checksums inside): `_archive/`, `db/`, old screenshots, two unused data files.
- `scripts/README.md` lists every script by job.
- `node_modules/` was removed. It is needed only to change a frontend: `npm ci` brings it back.
- The built pages of `frontend_v2` (`dist/`) are not in git. After a fresh clone: `npm ci`, `npm run build`.

## 2026-12-23 (new site beside the old one)

Answers of `/api/v1` are the same. The state before this is in `C:\EpicRig_archive\backup_before_frontend_v2`.

### Added
- `frontend_v2/`: a new site with its own port (`scripts/serve_v2.py`). `EPICRIG_FRONTEND` chooses which site the server shows.
- Marketplace page templates, marked "coming soon", and a design for their data (`docs/MARKETPLACE_DATA_MODEL.md`).
- `scripts/backup_db.py`: a checked backup of EpicRigData. `docs/BACKEND_REVIEW.md`: what was found and what needs a decision.
- Slow API answers are written to the server log (`EPICRIG_SLOW_MS`).

### Fixed
- One prediction could take 5 to 65 seconds on a busy computer, because its threads waited for each other. It now uses one thread.

## 2026-12-23 (design system)

Only the pages changed. Answers of `/api/v1` are the same. The design before this is in
`C:\EpicRig_archive\backup_before_redesign3`.

### Added
- `compare.html` and `about.html`, with a menu of four pages. Old links (`#compare`, `#about`, `#library`, links with two laptops) still lead to the right page.
- One design system in `styles/`: tokens, components, layout, pages (rules in `docs/DESIGN_BRIEF.md`).
- Fonts with Latin and Arabic letters: Alexandria for titles, IBM Plex Sans Arabic for text (SIL Open Font License, texts next to the fonts).
- Server faults and "too many requests" have their own messages instead of "Please check your choices".

### Changed
- Games are compact rows that open for the evidence. A caution that holds for every game is written once.
- Every verdict has its own icon, words and fill. Amber is used for warnings only.
- Arabic pages are laid out right to left before anything is painted.
- Game covers are 240 px wide, twice the size they are shown at.

### Removed
- The 3D laptop, scroll story, glow, glass, entrance and counting animations, and the code behind them.
- Anton, Inter, `hero-laptop.svg`, repeated laptop buttons, repeated notes.

## 2026-12-23 (foundation)

Answers of `/api/v1` keep the same fields and values.

### Added
- Security headers, a limit of 300 API requests a minute per address (429 `rate_limited`) and of 16 KB per request (413 `payload_too_large`).
- Production mode (`EPICRIG_ENV=production`): no `/docs`, fixed host names, HSTS. All settings are read in `backend/config.py`.
- `games.html`: the Steam requirements check has its own page. The guide page also holds "Contribute a measurement". Old links still lead there.
- `tests/`, `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/SHOP_DESIGN.md` (a proposal, not built), `sql/setup/readonly_login.sql` (not run).

### Changed
- `/requirements` searches in memory: sorting by name or year no longer fails with 503 after 10 seconds. Names in other scripts may
  sort slightly differently from before. Only the first 8 search words count.
- CORS: addresses on the local network are no longer allowed unless named in `EPICRIG_CORS_ORIGINS`, as the API page already said.
- `requirements.txt` has exact versions, with newer `anyio`, `idna` and `pillow`.
- Page: square corners, cut-corner buttons, one lime band; stronger outlines on fields.

### Removed
- Unused code, texts and styles (list in `docs/ARCHITECTURE.md`).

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

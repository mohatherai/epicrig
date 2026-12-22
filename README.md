# EpicRig

Estimates game FPS on cheap laptops and suggests a resolution and graphics level. Estimates only.

## Folder map

| Folder | What it is | Who uses it |
|---|---|---|
| `backend/` | The server: API, FPS prediction and best-settings code | The running website |
| `frontend/` | The web page. TypeScript in `src/` (built into `js/`), stylesheets in `styles/` (bundled into `style.css`; `styles/tokens.css` holds every colour, size and timing), `assets/` for fonts and game pictures, plus the icons and web manifest | Visitors; the server serves it |
| `src/` | Shared feature code (`features.py`) | Server and notebook 03 |
| `models/` | Saved model, preprocessor, offsets and equation constants. Do not edit | Server and PSO files |
| `data/` | Raw and processed benchmark data, and `real_checks.csv` | Server, notebooks, PSO files |
| `db/` | Games table: schema and seed script | Whoever sets up the database |
| `notebooks/` | Data and model notebooks, `PSO.ipynb`, `pso_final.py`, `pso_settings_study.py` | The team |
| `docs/` | Plain-text guides: `pso_worked_example.txt` (solve by hand), `who_explains_what.txt` | The team |
| `.vscode/` | Editor settings | VS Code |
| `_archive/` | Old experiments, old backups, replaced files (see `_archive/MANIFEST.md`) | Nobody; undo and reference |
| `backup_before_structure/` | Copy of the whole project before the folders were reorganised | Undo only |
| `backup_before_design/` | Copy of `frontend/` and this README before the first redesign | Undo only |
| `backup_before_small/`, `backup_before_polish2/` | Copies of the files changed in the small fixes and in the second redesign (frontend, `backend/*.py`, README) | Undo only |

## How to run

All commands are run from the project folder (`C:\EpicRig`).

**Website**

    uvicorn backend.main:app --reload

Then open http://127.0.0.1:8000.

**Database.** The website reads only `EpicRigData` (server and login from `EPICRIG_DB` in `.env`; copy `.env.example`.
The database name written there is replaced; `EPICRIG_DB_NAME` overrides it). On this computer it is already set up.
To add the two later changes to an `EpicRigData` built earlier:

    python -I scripts/db_run.py sql/migrations/002_low_confidence.sql
    python -I scripts/db_run.py sql/migrations/003_site_games.sql
    python -I scripts/load_site_games.py      # copies the game list; only reads the old EpicRig database
    python -I scripts/db_run.py sql/migrations/004_requirement_index.sql
    python -I scripts/db_run.py sql/migrations/005_own_measurements.sql
    python -I scripts/db_run.py sql/migrations/006_game_tier.sql
    python -I scripts/build_requirement_index.py  # Steam requirements check, about 70 seconds
    python -I scripts/run_checks.py           # 2 checks fail today: names not yet matched

Without the database, estimates still work (sample counts show as unavailable) and the games list does not.

**Model.** The retrained model (v2) is the default. To go back to the first one, set `EPICRIG_MODEL=old` in `.env` and restart.
v2 is weaker than the first model on integrated graphics (error 0.392 against 0.275 on held-out chips; lower is better).
The full data quality report is not in git: it stays on the machine that builds the data, in the ignored `data/clean/` folder.
To rebuild it: `python -I scripts/train_v2.py compare` (hours), then `python -I scripts/train_v2.py bands`
(ranges, about 4 minutes) and `python -I scripts/train_v2.py save quantile`.
`models/v2/` holds PassMark scores and is git-ignored; without that file the old model is used.

**Own measurements.** Measure with [docs/MEASUREMENT_PROTOCOL.md](docs/MEASUREMENT_PROTOCOL.md), then follow
[data/measurements/README.md](data/measurements/README.md): check and load a CSV, compare the model before and after, save.
The pass marks and results of every accuracy test are in [docs/EVALUATION_PLAN.md](docs/EVALUATION_PLAN.md).

**API.** A new frontend should use `/api/v1`, described in [docs/API.md](docs/API.md)
(changes in [CHANGELOG.md](CHANGELOG.md)). Test a running server with `python -I scripts/test_api.py`.

**What an answer means.** Always a range, with a "most likely" band inside it (about half of the results; not confirmed for integrated graphics). The verdict uses the low end only: 60+ smooth, 30+ playable,
20+ borderline, under 20 likely not playable. Confidence is `low` or `medium`, never higher, because nothing
has been checked on a real laptop. "Estimate, not measured" marks integrated graphics, cards flagged
`low_confidence`, cards without trusted rows, and laptop processors added in `models/laptop_cpus.json`.
On start the server does a short warm-up (one test prediction, a few seconds), so the first request is fast.
After editing `frontend/src` or `frontend/styles`, run `npm run build` inside `frontend`: it compiles the TypeScript,
bundles the stylesheets into `style.css`, turns `docs/MEASUREMENT_PROTOCOL.md` into `protocol.html` and writes file versions into `index.html`.

**PSO**

    python notebooks/pso_final.py             # results table, then one figure
    python notebooks/pso_settings_study.py    # how the PSO settings were chosen, about 5 minutes

`pso_final.py` also saves the figure to `notebooks/audit_results/pso_final.png`. The notebook version is
`notebooks/PSO.ipynb`. The PSO files need `matplotlib`, listed in `requirements.txt`;
the notebooks also need Jupyter, which is not listed.

## Limits

- Every FPS number is an **estimate** from other people's benchmark results, not a measurement.
- It has **not been validated on real laptops**.
- The picture quality score `Q = (R/720) x (1+S)` is **our assumption**, not something measured.
- "Guaranteed FPS" in the code and study sheets is shown on the website as "Cautious (low-end) estimate".
  It is **not** a guarantee: about 1 in 10 past results fell below it.
- Game pictures are Steam header images copied once for a university demo (credits in `frontend/assets/game-art.json`);
  four games that are not sold on Steam show a placeholder. Pictures in "Steam games" load from Steam in the visitor's browser.
- Only 5 of the 9 PSO answers stay stable across the 15 saved versions of the equation.
- The effect of the graphics setting is weak in our data, and integrated graphics are less certain.

## PSO: two sets of settings (known difference)

| Where | Particles | Rounds | Inertia |
|---|---|---|---|
| Website (`backend/optimizer.py`) and `notebooks/PSO.ipynb` | 40 | 100 | falls from 0.9 to 0.4 |
| `notebooks/pso_final.py` and the guides in `docs/` | 40 | 30 | fixed 0.7 |

The new setting is **cheaper** (1200 evaluations instead of 4000), **not more reliable**: on 980 new seeds in
each of the 7 solvable cases it failed 35 of 6860 runs, and the old setting failed 39. The 9 answers match at
the printed precision. The website and the notebook were deliberately left unchanged.

## What the website's recommendation is based on

The setting on the page is picked by checking all 12 menu options against two models. The PSO point is returned
by `/api/settings` (`pso_point`) but the page does not display it. When no option passes both models, the page
lists all 12 with what each model says (`POST /api/settings/options`, display only).

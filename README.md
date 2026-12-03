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

Then open http://127.0.0.1:8000. The games list also needs the SQL Server database named in `.env`
(copy `.env.example`; set it up with `db/schema.sql` and `python db/seed_games.py`).
On start the server does a short warm-up (one test prediction, a few seconds), so the first request is fast.
After editing `frontend/src` or `frontend/styles`, run `npm run build` inside `frontend`: it compiles the TypeScript,
bundles the stylesheets into `style.css` and writes file versions into `index.html`.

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
  four games that are not sold on Steam show a placeholder.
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

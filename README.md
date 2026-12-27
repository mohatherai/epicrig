# EpicRig

Estimates game FPS on cheap laptops. Estimates only.

## Folder map

| Folder | What it is |
|---|---|
| `backend/` | The server: API, FPS estimate, Steam requirements, shops and sellers ([how it works](docs/ARCHITECTURE.md)) |
| `frontend/` | The pages, English and Arabic ([how](frontend/README.md)) |
| `database/` | The PostgreSQL database ([how to create it](docs/DATABASE.md)) |
| `models/` | Saved models and small lists. The site uses only `models/full/` (not in git); the others belong to the notebooks and the old site |
| `training/` | Cleans the results and trains the FPS model ([how](training/README.md)) |
| `scripts/` | Start the site, make the admin account, load own measurements |
| `tests/` | Tests ([list](docs/ARCHITECTURE.md#tests)) |
| `media/` | Photos of the shops, from the first upload on. Not in git: back it up with the database |
| `data/` | Raw (never edited), cleaned and own measurements |
| `notebooks/` | Data and model notebooks, `PSO.ipynb`, `pso_final.py`, `pso_settings_study.py` |
| `docs/` | Guides. Start with [ARCHITECTURE.md](docs/ARCHITECTURE.md), [SECURITY.md](docs/SECURITY.md) and [BACKUP.md](docs/BACKUP.md) |
| `scratch/`, `new_data/` | Results of the data reviews and the original data. Not in git |

The old site, with SQL Server, is in `C:\EpicRig_archive\old_site_2026-12-26`. How to go back: [docs/BACKUP.md](docs/BACKUP.md).

## How to run

All commands are run from the project folder (`C:\EpicRig`).

    python -I scripts/serve.py

Then open http://127.0.0.1:8000. Every address of the API: http://127.0.0.1:8000/docs. Settings are listed in `.env.example`. After editing
`frontend/`, run `npm run build` inside it. Before putting the site online read [docs/SECURITY.md](docs/SECURITY.md), "Still open", and set
`EPICRIG_ENV=production`.

**Shops and sellers.** [ACCOUNTS.md](docs/ACCOUNTS.md), [RESERVATIONS.md](docs/RESERVATIONS.md), [SELLERS.md](docs/SELLERS.md).

**Own measurements.** Measure with [docs/MEASUREMENT_PROTOCOL.md](docs/MEASUREMENT_PROTOCOL.md) keep the filled file in
`data/measurements/` and load it ([how](data/measurements/README.md)). The site uses it after the next training.

**What an answer means.** Always a range, with a "most likely" band inside it (about half of the results; not confirmed for integrated graphics). The verdict uses the low end only: 60+ smooth, 30+ playable,
20+ borderline, under 20 likely not playable. Confidence is high, medium or low and says how much
comparable data stands behind the answer. Nothing has been checked on a real laptop yet. Some hardware and games get "no estimate" on purpose.
The first start takes some seconds, because the games and the model are read into memory.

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
- "Guaranteed FPS" in the PSO study code and sheets is a cautious low-end estimate.
  It is **not** a guarantee: about 1 in 10 past results fell below it.
- Game pictures are Steam header images copied once for a university demo (credits in `frontend/public/assets/game-art.json`);
  four games that are not sold on Steam show a placeholder. Pictures in "Steam games" load from Steam in the visitor's browser.
- Only 5 of the 9 PSO answers stay stable across the 15 saved versions of the equation.
- The effect of the graphics setting is weak in our data, and integrated graphics are less certain.

## PSO: two sets of settings (known difference)

| Where | Particles | Rounds | Inertia |
|---|---|---|---|
| `notebooks/PSO.ipynb` | 40 | 100 | falls from 0.9 to 0.4 |
| `notebooks/pso_final.py` and the guides in `docs/` | 40 | 30 | fixed 0.7 |

The new setting is **cheaper** (1200 evaluations instead of 4000), **not more reliable**: on 980 new seeds in
each of the 7 solvable cases it failed 35 of 6860 runs, and the old setting failed 39. The 9 answers match at
the printed precision. The notebook was deliberately left unchanged.

The website used this method for "Best settings" until 2026-12-25; it was removed (see [CHANGELOG.md](CHANGELOG.md)).

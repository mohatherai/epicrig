# The new backend

It runs beside the current one and reads only PostgreSQL. The pages are connected in phase 4; in phase 6 it takes the name `backend`.

    python -I -m uvicorn backend_new.main:app --port 8003

Then open http://127.0.0.1:8003/docs to see and try every address. It needs the loaded database ([DATABASE.md](DATABASE.md)) and
`models/full/` (not in git). **Undo:** delete `backend_new/`, `training/`, the three `tests/test_new_*.py` and `models/full/old_games.json`.

## Three layers

Each layer uses only the one below it. `tests/test_new_layers.py` fails when a file breaks this, when SQL stands outside `data/`, or when
anything of the old database appears.

| Folder | Job | Files |
|---|---|---|
| `presentation/` | Addresses, JSON shapes, errors, protection | `routes_fps`, `routes_hardware`, `routes_games`, `routes_shops`, `schemas`, `errors`, `security` |
| `business/` | The rules | `fps_check` (names in, answers out), `fps_estimator`, `fps_features`, `hardware_search`, `game_list`, `requirements_check`, `shop_pages`, `startup` |
| `data/` | SQL and files, reading only | `database`, `hardware_queries`, `game_queries`, `requirement_queries`, `shop_queries`, `model_file` |

`config.py` reads the settings, `main.py` puts the parts together. A future settings optimizer goes into `business/settings_advisor.py`.

## Addresses (`/api/v2`)

| Address | Answer |
|---|---|
| `GET /health`, `/options` | Is the database up; resolutions and settings |
| `GET /gpus`, `/cpus` (`q`, `limit`) | Names to pick |
| `GET /games` | The games with FPS estimates |
| `POST /fps` | One game or all: range, confidence, verdict, reasons |
| `GET /requirements` | The Steam requirements check |
| `GET /shops`, `/shops/{slug}` | Active shops; one shop with its devices |
| `GET /listings/{id}`, `/listings/{id}/fps` | One device; its FPS in every game |

Errors have the same shape as in [API.md](API.md).

## Good to know

- **FPS is never stored.** Every answer is calculated, also for a device in a shop.
- **Three older games** (World of Tanks, Black Ops 4, Overwatch) have no recent tests. The model estimates them from their stated
  requirements, and one number per game, learned from results of 2020, corrects it. They are always shown with low confidence.
  After a new model is trained, run `training/fit_old_games.py` again.
- **Requirements are kept in memory** (about 155,000 games, read at the start). The same check as one SQL query took 0.8 seconds.
- **Names are linked exactly or not at all.** 63 graphics cards and 82 processors of the current menus have no exact match and are left out.
- **Serial numbers** of shop devices are never read by this server.

## Tests

    python -I tests/test_new_layers.py          # needs no database
    python -I tests/test_new_backend.py         # needs PostgreSQL and the model
    python -I tests/test_new_same_as_old.py     # the same answers as the current backend; removed together with it

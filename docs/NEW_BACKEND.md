# The new backend

It runs beside the current one, uses only PostgreSQL and shows the pages of `frontend_v2`. In phase 6 it takes the name `backend`.

    python -I scripts/serve_v2.py

Then open http://127.0.0.1:8002 for the site, or http://127.0.0.1:8002/docs to try every address. It needs the built pages
(`npm ci` and `npm run build` in `frontend_v2`), the loaded database ([DATABASE.md](DATABASE.md)) and
`models/full/` (not in git). **Undo:** see the last lines of the [changelog](../CHANGELOG.md) entries; the current site does not use any of this.

## Three layers

Each layer uses only the one below it. `tests/test_new_layers.py` fails when a file breaks this, when SQL stands outside `data/`, or when
anything of the old database appears.

| Folder | Job | Files |
|---|---|---|
| `presentation/` | Addresses, JSON shapes, errors, protection | `routes_fps`, `routes_hardware`, `routes_games`, `routes_shops`, `routes_accounts`, `routes_laptops`, `routes_reservations`, `routes_sellers`, `schemas`, `errors`, `security`, `static_files` (the pages) |
| `business/` | The rules | `fps_check` (names in, answers out), `fps_estimator`, `fps_features`, `hardware_search`, `game_list`, `requirements_check`, `shop_pages`, `accounts`, `passwords`, `shop_joining`, `shop_laptops`, `shop_ending`, `fees`, `private_sellers`, `reservations`, `photos`, `terms_draft`, `problems`, `startup` |
| `data/` | SQL and files; writing only through `database.changes()` | `database`, `hardware_queries`, `game_queries`, `requirement_queries`, `shop_queries`, `account_queries`, `invite_queries`, `laptop_queries`, `seller_queries`, `reservation_queries`, `money_queries`, `ending_queries`, `audit`, `photo_files`, `model_file` |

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

Sign-in, invites, a shop's own laptops and the admin: [ACCOUNTS.md](ACCOUNTS.md).

Errors have the same shape as in [API.md](API.md).

## Good to know

- **FPS is never stored.** Every answer is calculated, also for a device in a shop.
- **Three older games** (World of Tanks, Black Ops 4, Overwatch) have no recent tests. The model estimates them from their stated
  requirements, and one number per game, learned from results of 2020, corrects it. They are always shown with low confidence.
  After a new model is trained, run `training/fit_old_games.py` again.
- **Requirements are kept in memory** (about 155,000 games, read at the start). The same check as one SQL query took 0.8 seconds.
- **Names are linked exactly or not at all.** 59 graphics cards and 82 processors of the current menus have no certain match and are left out ([the list](MISSING_HARDWARE.md)).
- **A new sentence for visitors** also needs its Arabic text in `frontend_v2/src/text.server.ts`. A test checks this.
- **Serial numbers** of shop devices are never read by this server.

## Tests

    python -I tests/test_new_layers.py          # needs no database
    python -I tests/test_new_backend.py         # needs PostgreSQL, the model and the built pages
    python -I tests/test_new_same_as_old.py     # the same answers as the current backend; removed together with it

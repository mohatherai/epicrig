# EpicRig architecture

State on 2026-12-23. VERIFIED = checked in the code or by running it. INFERRED = our reading, not proven.

## The system on one page

```mermaid
flowchart LR
  V[Visitor's browser] -->|pages, /api/v1| M[backend/main.py<br/>headers, limits, CORS]
  M --> F[frontend/<br/>built pages]
  M --> A[api_v1.py<br/>routes, JSON shapes]
  A --> S[services.py + model_v2.py<br/>FPS estimate] --> MO[(models/)]
  A --> O[optimizer.py<br/>best settings] --> MO
  A --> R[requirements.py<br/>Steam check]
  A --> C[catalog.py, evidence.py<br/>game list, result counts]
  R & C --> D[db.py] --> DB[(SQL Server<br/>EpicRigData)]
  RAW[data/raw] --> SC[scripts/] --> DB
  DB --> T[scripts/train_v2.py] --> MO
```

The website only reads. Everything that writes (loading data, training) is a script a person starts by hand.

## Folders

| Folder | Job | In git |
|---|---|---|
| `backend/` | The server | yes |
| `frontend/` | The five pages. `src/`, `styles/`, `partials/` are the sources; `js/`, `style.css`, `protocol.html` are built from them | yes |
| `frontend_v2/` | The proposed new site, not in use. Same API. Served when `EPICRIG_FRONTEND=frontend_v2/dist` | yes, except `node_modules/` |
| `src/` | `features.py`, `features_v2.py`: shared by the server, the training scripts and the notebooks | yes |
| `models/` | Model files and small lists. `models/v2/` holds private benchmark scores | yes, except `v2/` |
| `sql/` | Database definition, migrations, checks; `setup/` is run once by an administrator | yes |
| `scripts/` | Load data, review names, train, measure accuracy, test | yes |
| `tests/` | Quick tests that need no database and no running server | yes |
| `data/` | `raw/` (never edited), `clean/` (private), `processed/`, `measurements/` | partly |
| `notebooks/`, `docs/` | Study notebooks, guides | yes |
| `scratch/` | `quality/` and `merge_check/`: results of the data reviews. `load_fps.py`, `load_gpus.py` and others read them, so keep them | no |

## Backend: one job per file

| File | Job | May use |
|---|---|---|
| `main.py` | Puts the parts together, nothing else | all |
| `config.py` | The only place that reads `.env` and environment variables | nothing |
| `security.py` | Headers, request size limit, request rate limit | `errors` |
| `errors.py` | One error shape; details stay in the log | nothing |
| `web.py` | Static files, compression, cache; list of files that are public | nothing |
| `api_v1.py`, `schemas.py` | Routes and JSON shapes of `/api/v1` | services, never SQL |
| `api_legacy.py` | The first routes, without `/v1`. The site no longer uses them | services |
| `services.py`, `model_v2.py`, `optimizer.py` | Estimate FPS, find best settings | `models/` |
| `requirements.py` | The Steam requirements check. Searches in memory, reads only the shown page from the database | `db` |
| `catalog.py`, `evidence.py` | Game list; how many real results stand behind an answer | `db` |
| `db.py` | Connection and queries. Values are always passed as parameters | `config` |
| `warmup.py` | Slow one-time work before the first request | services |

## Frontend: five pages, one set of parts

| Page | Holds | Script |
|---|---|---|
| `index.html` | Check: the form, the answer, best settings, every game | `src/main.ts` |
| `compare.html` | Two laptops, the same games and settings | `src/compare.ts` |
| `games.html` | Steam requirements check | `src/games.ts` |
| `about.html` | How it works, what the verdicts mean, limits of the data | `src/about.ts` |
| `protocol.html` | How to measure and send a result (built from `docs/MEASUREMENT_PROTOCOL.md`) | `src/guide.ts` |

`partials/` holds the head, header, footer and laptop fields once; the build puts them in every page. The chosen laptop travels in the link, so
nothing is stored about the visitor except the language. `styles/tokens.css` holds every colour, size and timing.
Build with `npm run build` in `frontend/`.

## What was unused, repeated or in the wrong place

Removed or moved (all VERIFIED: no other file used them, and the answers of the API stayed the same):

| What | Was | Now |
|---|---|---|
| Environment read in several files | `main`, `db`, `services` | `config.py` only |
| Error handling, security, old routes inside `main.py` | one long file | `errors.py`, `security.py`, `api_legacy.py` |
| `GPU_MEASUREMENTS`, `overall()`, a `sys.path` trick | unused | removed |
| `fillList`, `prettyName`, `capitalize`, `fps` icon, ghost button, round-corner sizes, several texts | unused | removed |
| Header and footer copied in each page | repeated | `partials/` |
| Steam search, guide and check on one long page | mixed | three pages |

Needs a decision (nothing here was deleted):

| What | Finding | Suggestion |
|---|---|---|
| `/api/...` without `/v1` | VERIFIED: the site does not call them. INFERRED: nobody else does | Remove after a notice in the changelog |
| `C:\EpicRig_archive` (about 650 MB) | VERIFIED: old backups and old work, moved out of the project; nothing reads it | Keep the newest ones on another disk |
| `backend/optimizer.py` and `notebooks/pso_final.py` | VERIFIED: two sets of PSO settings (see README) | Keep; documented on purpose |
| PSO point in `/settings` | VERIFIED: returned, not shown on the page | Keep; part of the v1 contract |
| `src/` at the top and `frontend/src/` | VERIFIED: same name, different things | Rename `src/` only together with the notebooks |

## Rules for new code

1. Routes do not contain SQL, and `db.py` does not know about JSON.
2. A new setting goes into `config.py` and `.env.example`.
3. A new public file must be added to the list in `web.py`; everything else answers 404.
4. A new outside address (picture, script) must be added to the policy in `security.py`.
5. Inside `/api/v1` fields are added, never renamed or removed.

## Checks

    python -I -m unittest discover -s tests      # rules and protection, under a second
    python -I scripts/test_api.py                     # every endpoint of a running server
    python -I scripts/run_checks.py                   # the data; 2 checks fail today (names not matched)
    npm run build                                     # in frontend/; also checks the types

# Data sources

One entry per download in `data/raw/`. Files there are never edited.

## steam_full_market_2026

| Field | Value |
|---|---|
| Source | "Steam Full Market Dataset" by evyatarbensegal, Kaggle, version 1, last updated 2026-03-19 |
| URL | https://www.kaggle.com/datasets/evyatarbensegal/steam-full-market-dataset |
| Download date | 2026-12-21 |
| File | `steam_full_market_2026/game_analytics.csv` (the cleaned table only; the 2.9 GB `raw_game_data.csv` was not taken) |
| File size | 185,459,881 bytes |
| SHA-256 | `ec1192df3ed0a8720d34d1b69ed652d41f847d70af455e8668c1dde82541d831` |
| Integrity | MD5 matches the one Kaggle's file host reports |
| Row count | 220,702 rows, 28 columns |
| License, as stated by Kaggle | "MIT" |
| Use, as stated by the author | "This repository is intended for econometric research" |
| Caution | The text was collected from Steam's store API. The uploader's MIT label may not cover the requirement text itself, which belongs to Valve and the publishers. The page does not address this: UNKNOWN. |

## blender_open_data

| Field | Value |
|---|---|
| Source | Blender Open Data, daily snapshot of 2026-12-21 (user-submitted Blender Benchmark results) |
| URL | https://opendata.blender.org/snapshots/opendata-latest.zip (page: https://opendata.blender.org/download/) |
| Download date | 2026-12-21 |
| File | `blender_open_data/opendata-latest.zip`, kept zipped (holds one 1,927,636,895-byte JSONL file, `LICENSE.txt`, `README.txt`) |
| File size | 103,908,558 bytes |
| SHA-256 | `9bdfb73ca980dee2dcac41c1760dcb9928b80abb6c90110d5f7718cb65770e7c` |
| Integrity | Size matches the server; every file in the zip passes its CRC check |
| Row count | 441,917 records |
| License, as stated on the page | "The data in this archive is licensed under the CC0 - Creative Commons Zero license ." |
| License file | `LICENSE.txt` in the archive is the CC0 1.0 Universal text |
| Caution | The URL always serves the newest snapshot, so a later download will differ. The site's `robots.txt` says `ai-train=no`. Scores measure rendering, not gaming, and shift between Blender versions. |
| Allowed use in EpicRig | **Display and comparison only, until the project owner decides otherwise.** The data is CC0, but `opendata.blender.org/robots.txt` says `Content-Signal: search=yes,ai-train=no,use=reference`, so the CPU scores are not used as model training features for now. Recorded in `dbo.sources.allowed_use`. |

## openml_42737 (FPS measurements, already in the project)

| Field | Value |
|---|---|
| Source | OpenML dataset 42737 `fps-in-video-games`, by Sven Peeters (raw rows from userbenchmark.com, fpsbenchmark.com, techpowerup.com) |
| URL | https://www.openml.org/d/42737 |
| License, as stated on the page | OpenML record field `licence`: "CC_BY" (checked 2026-12-21 through the OpenML API) |
| Citation asked for | Peeters, Melnikov, Huellermeier. Performance Prediction for Hardware-Software Configurations: A Case Study for Video Games. IDA 2021. |
| Collected | "June 2020" (OpenML `collection_date`) |
| Used as | `data/processed/fps_42737_agg.csv` (71,964 setups), labelled in `scratch/quality/fps_row_labels.csv`, loaded into `fps_measurements` / `fps_rejected` |

## passmark_gpu (private, never published)

| Field | Value |
|---|---|
| File | `data/raw/passmark_gpu_clean.csv` (git-ignored), 3,055 GPUs |
| License | Proprietary. PassMark's terms forbid republishing. `dbo.sources.can_publish = 0`. |
| Rule | Never commit, export or show publicly. Everything derived from it (`dbo.gpus`, `dbo.gpu_aliases`, `data/clean/gpu_review.csv`) is private too. |

## Derived files in data/clean/ (git-ignored)

The scripts and the `sql/` folder named here are in `C:\EpicRig_archive\old_site_2026-12-26` since 2026-12-26.

| File | Built by | From | Publishable |
|---|---|---|---|
| `cpu_scores.csv` | `scripts/load_cpus.py` | Blender Open Data | CC0 data, but display and comparison only (see above) |
| `blender_version_factors.csv` | `scripts/load_cpus.py` | Blender Open Data | as above |
| `gpu_review.csv` | `scripts/load_gpus.py` | FPS GPU names + PassMark names | **No** (contains PassMark names) |
| `cpu_review.csv` | `scripts/load_fps.py` | FPS CPU names without a Blender score | yes (CC BY source) |
| `gpu_review_for_me.csv` | `scripts/review_gpus.py` | unmatched FPS GPU names, PassMark candidates, my_decision | **No** (contains PassMark names) |
| `cpu_review_for_me.csv` | `scripts/review_cpus.py` | unmatched FPS CPU names, Blender candidates, my_decision | yes |
| `steam_hidden_items.csv` | `scripts/build_requirement_index.py` | Steam names hidden as not games, with the reason | No (Steam source not cleared) |
| `game_link_review.csv` | `scripts/link_games.py` | FPS games with Steam candidates, my_decision | No (Steam source not cleared) |

The database `EpicRigData` (SQL Server, built by `sql/clean_schema.sql` (tracked; `sql/migrations/` upgrades an existing database) and the `scripts/load_*.py` loaders) holds all of the above; its `sources` table records each source's license and `can_publish`.

Rebuild order: `sql/clean_schema.sql`, `load_sources`, `load_gpus`, `load_cpus`, `load_games`, `load_fps`, then
`review_gpus`, `review_cpus`, `link_games` (automatic matches), then `apply_gpu_decisions`, `apply_cpu_decisions`,
`apply_game_decisions` (your decisions), then `run_checks`. Sources 6 (`epicrig_cpu_matching`, publishable) and
7 (`epicrig_game_linking`, private) record the matching work.

`data/raw/fps_benchmark_44992.csv` looks like FPS data but is calculated by a formula (checked 2026-12-23): do not train on it.
`data/measurements/` holds our own runs (source `epicrig_measured`, publishable; no personal details). `data/game_requirements_manual.csv` holds the
requirements of 8 games that are not linked to Steam, with a source per row.

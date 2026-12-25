# Scripts

Run from the project folder with `python -I scripts/<name>.py`. They import each other, so they stay in one folder.

**Every day**

| Script | Job | Changes data? |
|---|---|---|
| `serve_v2.py` | Shows the new site on port 8002 | no |
| `test_api.py` | Tests every endpoint of a running server | no |
| `run_checks.py` | 25 checks of the database and of private files | no |
| `backup_db.py` | Backs up EpicRigData; `--check` looks for damage | no |

**Fill the database** (order in the main README)

| Script | Job |
|---|---|
| `db_run.py` | Runs a `.sql` file; the other scripts take their connection from it |
| `load_sources.py`, `load_games.py`, `load_gpus.py`, `load_cpus.py`, `load_fps.py`, `load_site_games.py` | Load one kind of data each |
| `link_games.py` | Connects the FPS games to their Steam pages |
| `build_requirement_index.py` | Builds the table of the Steam requirements check |
| `import_measurements.py` | Loads FPS measured on real laptops |

**Review names**

| Script | Job |
|---|---|
| `audit_fps_quality.py`, `audit_gpu_name_matches.py` | Write the review files in `scratch/` |
| `review_gpus.py`, `review_cpus.py` | Make the lists for you to decide |
| `apply_gpu_decisions.py`, `apply_cpu_decisions.py`, `apply_game_decisions.py` | Store your decisions (`review_apply.py` is their shared part) |

**Model**

| Script | Job |
|---|---|
| `train_v2.py` | Compares, calibrates and saves the model |
| `clean_new_data.py` | Makes the clean copy of `new_data/` and locks 20% of the videos for testing |
| `train_full.py` | `save`: trains the full-coverage model (off by default). `test`: before/after on the locked videos |
| `link_site_names.py` | Links the site's names to the full model's names. Run it after `train_full.py save` |
| `clean_new_data_v2.py` | Second cleaning: keeps every row, with repairs and a quality level. Writes only `data/clean/full_v2/` |
| `train_full_v2.py` | Candidate model on that data (`cv`, `save`, `test`). Never touches the live model |
| `retrain_with_measurements.py` | Trains again with our own measurements |
| `eval_leakage.py`, `eval_requirement_check.py`, `eval_steam_estimate.py` | Measure how good the answers are |

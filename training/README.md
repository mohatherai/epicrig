# Training the FPS model

Everything comes from PostgreSQL and `data/clean/`. Run from the project folder. The site keeps its model until step 4.

1. Only when `new_data/EpicRig.csv` changed, clean it: `python -X utf8 -I training/clean_results.py`
2. Train (2 to 3 minutes): `python -X utf8 -I training/train_model.py save` writes `models/full/candidate.joblib`.
   Our own measurements are included ([how to load them](../data/measurements/README.md)).
3. Compare it with the model in use, on videos neither has learned from: `python -X utf8 -I training/train_model.py test`.
   Never change settings because of this result: then the test is worth nothing.
4. If the candidate is better, stop the site and run in PowerShell:

       Copy-Item models\full "C:\EpicRig_archive\model_$(Get-Date -Format yyyyMMdd_HHmm)" -Recurse
       Move-Item models\full\candidate.joblib models\full\model.joblib -Force
       python -X utf8 -I training/fit_old_games.py C:\EpicRig_archive\sqlserver_export\csv\fps_measurements.csv.gz

   Start the site and run `python -I tests/test_backend.py`. To go back, copy `model.joblib` and `old_games.json` from the backup into `models\full`.

| File | What it does |
|---|---|
| `names.py` | One spelling for hardware and games, and the benchmark scores |
| `video_titles.py` | What a video's title says about its hardware |
| `clean_results.py` | Repairs or marks every row of the raw file; none is thrown away |
| `train_model.py` | Trains, sets confidence and ranges, compares |
| `fit_old_games.py` | One correction for each of three older games (reads a file exported once from the old database) |

- `data/clean/full/` must be kept: the locked test videos were drawn once and must never be drawn again.
- One own setup counts like 20 results from videos. This is an assumption; there is no measurement yet to check it with.
- Not in git, because they hold private PassMark scores: `models/full/`, `data/clean/`.

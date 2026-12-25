# Scripts

Run from the project folder.

| Script | Job | Changes data? |
|---|---|---|
| `python -I scripts/serve.py` | Starts the site on port 8000 | no |
| `python -I scripts/account.py admin` | Makes your admin account; `password` gives somebody a new password | yes |
| `python -I scripts/import_measurements.py FILE` | Checks our own measurements; `--load` saves the good rows ([how](../data/measurements/README.md)) | only with `--load` |

Training the model: [training/README.md](../training/README.md). The scripts of the old SQL Server database are in `C:\EpicRig_archive\old_site_2026-12-26\scripts`.

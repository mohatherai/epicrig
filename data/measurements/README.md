# Our own FPS measurements

How to measure: [docs/MEASUREMENT_PROTOCOL.md](../../docs/MEASUREMENT_PROTOCOL.md) (English and Arabic).

1. Copy `template.csv`, for example to `2026-12-lenovo-v15.csv`. One line per run: 3 runs of a game are 3 lines.
2. Check it (nothing is saved): `python -I scripts/import_measurements.py data/measurements/2026-12-lenovo-v15.csv`
3. Load it: the same command with `--load` at the end. Wrong lines are refused with the reason; correct them and run it again.
   A line that is already loaded is skipped.
4. The site does not change by itself. To let the model learn from the new rows: [training/README.md](../../training/README.md).

| Column | What to write |
|---|---|
| laptop_model | The model on the sticker, for example `Lenovo V15 G2` |
| cpu, gpu | The full name, for example `Intel Core i5-8250U`, `Intel UHD Graphics 620` |
| ram_gb, ram_channels | Total size; channels 1 (one stick), 2 or 4 |
| game | The name in the "Game" menu of the site, for example `Minecraft` |
| resolution | `720`, `1080` or `1440` (the resolution set in the game) |
| setting | `low`, `med`, `high` or `max` |
| avg_fps, low_1pct_fps | From the tool. The 1% low may be empty |
| tool, date | `CapFrameX` or `MSI Afterburner`; the date as `2026-12-23` |
| notes | Plugged in or not, driver, game version, mods, anything unusual |

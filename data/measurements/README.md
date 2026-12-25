# Our own FPS measurements

How to measure: [docs/MEASUREMENT_PROTOCOL.md](../../docs/MEASUREMENT_PROTOCOL.md) (English and Arabic).

**Since 2026-12-26 only step 1 works.** The scripts of steps 2 to 4 wrote to the old SQL Server database and are in
`C:\EpicRig_archive\old_site_2026-12-26`. Keep your filled files here; loading them into PostgreSQL is not built yet.

1. Copy `template.csv`, for example to `2026-12-lenovo-v15.csv`. One line per run: 3 runs of a game are 3 lines.
2. Check it (nothing is saved): `python -I scripts/import_measurements.py data/measurements/2026-12-lenovo-v15.csv`
3. Load it: the same command with `--load` at the end. Wrong lines are refused with the reason; correct them and run it again.
   A line that is already loaded is skipped.
4. See what the new rows change: `python -I scripts/retrain_with_measurements.py` (about 5 minutes; add `--save` to use the new model).

Until 5 different built-in graphics chips are measured, the safety margin for built-in graphics never gets smaller than before. Even
so, look at the "outer: integrated" lines before saving: a few laptops cannot prove that the ranges may shrink.

| Column | What to write |
|---|---|
| laptop_model | The model on the sticker, for example `Lenovo V15 G2` |
| cpu, gpu | The full name, for example `Intel Core i5-8250U`, `Intel UHD Graphics 620` |
| ram_gb, ram_channels | Total size; channels 1 (one stick), 2 or 4 |
| game | The name on the site, for example `Minecraft`, or its key |
| resolution | `720`, `1080` or `1440` (the resolution set in the game) |
| setting | `low`, `med`, `high` or `max` |
| avg_fps, low_1pct_fps | From the tool. The 1% low may be empty |
| tool, date | `CapFrameX` or `MSI Afterburner`; the date as `2026-12-23` |
| notes | Plugged in or not, driver, game version, mods, anything unusual |

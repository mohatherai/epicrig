"""Learn one correction number for each game that has results from 2020 but no recent tests -> models/full/old_games.json.

Run: python -I training/fit_old_games.py FILE      (FILE: fps_measurements.csv.gz, the exported results of 2020 in the archive)

The FPS model first estimates such a game from its stated requirements. The trusted results of 2020 then say how far off that
is: the middle of the differences is the correction, and their spread is the range. Tested on graphics cards left out of the fit.
"""
import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from backend_new.business import fps_estimator as fps  # noqa: E402
from backend_new.business.fps_features import SETTINGS, STORE_PAGE  # noqa: E402
from backend_new.business.requirements_check import short_name  # noqa: E402
from backend_new.config import MODEL_FOLDER  # noqa: E402
from backend_new.data import game_queries, hardware_queries  # noqa: E402

GAMES = ("overwatch", "worldOfTanks", "callOfDutyBlackOps4")
RANGE = (0.08, 0.92)                    # wider than 10% to 90%: on cards left out of the fit a range holds a little less than it promises
GROUPS = 5


def stated_requirements():
    """{game: page}. World of Tanks from Steam, the others from data/game_requirements_manual.csv. "A or B": the weaker one."""
    scores = {}
    for rows in (hardware_queries.graphics_cards(), hardware_queries.processors()):
        for row in rows:
            scores.setdefault(short_name(row["name"]).lower(), float(row["score"]))
    pages = {}
    with open(ROOT / "data" / "game_requirements_manual.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            named = {c: [scores[n.strip().lower()] for n in row[c].split(" / ") if n.strip().lower() in scores]
                     for c in ("min_gpu", "min_cpu", "rec_gpu", "rec_cpu")}
            pages[row["game_key"]] = {**{c: min(v) if v else None for c, v in named.items()}, "release_year": float(row["year"]),
                                      **{c: float(row[c + "_gb"]) if row[c + "_gb"] else None for c in ("min_ram", "rec_ram")}}
    steam = fps.model()["steam"]
    for row in game_queries.games_by_key(GAMES):
        if row["steam_appid"] is None:
            continue
        page = steam.loc[row["steam_appid"], STORE_PAGE]
        pages[row["site_key"]] = {c: None if pd.isna(page[c]) else float(page[c]) for c in STORE_PAGE}
    return {key: pages[key] for key in GAMES}


def old_results(path):
    """Trusted results of 2020 for these games, with the model's keys for their hardware."""
    m = fps.model()
    keys = {row["gpu_id"]: row["match_key"] for row in hardware_queries.graphics_cards()}
    names = {name: key for key, name in m["cpus"].name.items()}
    cpus = {row["cpu_id"]: names.get(row["name"]) for row in hardware_queries.processors()}
    ids = {row["game_id"]: row["site_key"] for row in game_queries.games_by_key(GAMES)}
    # World of Tanks had an entry of its own in the old database (game 662151) before it was joined to its Steam page.
    ids[662151] = "worldOfTanks"
    rows = []
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if int(r["game_id"]) in ids and r["is_training_eligible"] == "1" and r["gpu_id"] and r["cpu_id"] and int(r["resolution"]) in fps.RESOLUTIONS:
                card, processor = keys.get(int(r["gpu_id"])), cpus.get(int(r["cpu_id"]))
                if card in m["cards"].index and processor is not None and r["setting"] in SETTINGS:
                    rows.append({**fps.computer(card, processor, int(r["resolution"]), r["setting"]), "key": ids[int(r["game_id"])], "fps": float(r["fps"])})
    return pd.DataFrame(rows)


def spread(difference):
    shift = float(np.median(difference))
    low, high = np.quantile(difference - shift, RANGE)
    return {"shift": shift, "low": float(low), "high": float(high)}


def main():
    data, pages, out = old_results(sys.argv[1]), stated_requirements(), {}
    nothing = {"shift": 0.0, "low": 0.0, "high": 0.0}
    for key in GAMES:
        rows = data[data.key == key].reset_index(drop=True)
        r = fps.estimate_old_game(fps.model(), rows, key, {"page": pages[key], **nothing})
        rows, r = rows[r.middle.notna()].reset_index(drop=True), r[r.middle.notna()].reset_index(drop=True)
        difference = np.log1p(rows.fps) - r.middle.astype(float)
        cards = rows.gpu.unique()
        group = rows.gpu.map(dict(zip(np.random.default_rng(0).permutation(cards), np.arange(len(cards)) % GROUPS)))
        middle, inside = np.zeros(len(rows)), np.zeros(len(rows), dtype=bool)
        for g in range(GROUPS):
            here, c = (group == g).to_numpy(), spread(difference[group != g])
            middle[here] = np.expm1(r.middle[here] + c["shift"])
            inside[here] = difference[here].between(c["shift"] + c["low"], c["shift"] + c["high"])
        before, after = (np.median(abs(guess - rows.fps) / rows.fps) for guess in (np.expm1(r.middle.astype(float)), middle))
        out[key] = {"page": pages[key], **spread(difference), "results": len(rows)}
        print(f"{key:20} {len(rows):4} results, {len(cards):3} cards | typical error {before:.0%} -> {after:.0%} | inside the range {inside.mean():.0%}")
    (MODEL_FOLDER / "old_games.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

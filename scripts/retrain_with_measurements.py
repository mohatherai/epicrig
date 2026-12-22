"""What do our own measurements change? Repeats the v2 test (every graphics card is predicted by a model that never saw it)
with the new rows and prints before / after. About 5 minutes.

Compare only:       python -I scripts/retrain_with_measurements.py
Use the new model:  python -I scripts/retrain_with_measurements.py --save     (backs up the old model first; then restart the server)
"""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
import train_v2 as t

BACKUPS = t.ROOT / "_archive"
FILES = [t.OUT / "model.joblib", t.ROOT / "models/game_ram.json", t.CLEAN / "v2_eval.json", t.CLEAN / "v2_pred_quantile.npy"]


def numbers(out):
    """The figures worth comparing, from bands()."""
    flat = {"setups": out["rows"], "single results": out["measurements"]}
    for name, value in out["errors"].items():
        flat[f"error, {name}"] = value
    for band in ("outer", "inner"):
        for name, value in out[band]["coverage"].items():
            flat[f"{band}: {name}"] = value
    lines = {}
    for name, value in flat.items():                      # one level deeper: {"all": .., "integrated": ..}
        lines.update({f"{name}, {k}": v for k, v in value.items()} if isinstance(value, dict) else {name: value})
    return lines


def own_rows(frame, pred):
    """Predictions for our own setups by models that never saw that graphics card."""
    for i in np.flatnonzero(frame.own.to_numpy()):
        r, (low, mid, high) = frame.iloc[i], np.expm1(pred[i, :3])
        print(f"  {r.GpuName} | {r.CpuName} | {r.game_key} {r.resolution:.0f}p: measured {np.expm1(r.y):.0f}, "
              f"middle estimate {mid:.0f} (before calibration {low:.0f} to {high:.0f})")


def main():
    frame = t.load()[0]
    if not frame.own.any():
        sys.exit("There are no measurements of our own yet. Load some with scripts/import_measurements.py.")
    old = json.loads((t.CLEAN / "v2_eval.json").read_text(encoding="utf-8")).get("bands")
    if not old or old["rows"] != int((~frame.own).sum()):  # the stored test already had other rows: repeat it without ours
        print("Testing without our rows first (about 4 more minutes) ...")
        old = t.bands(frame[~frame.own].reset_index(drop=True), write=False)[0]
    saving = "--save" in sys.argv
    if saving:
        folder = BACKUPS / f"model_{datetime.now():%Y%m%d_%H%M%S}"
        folder.mkdir(parents=True)
        for file in FILES:
            shutil.copy2(file, folder)
        print("The old model is backed up in", folder)
    new, pred = t.bands(frame, write=saving)
    before, after = numbers(old), numbers(new)
    print(f"\n{'':52}{'before':>12}{'after':>12}")
    for name in after:
        print(f"{name:52}{before.get(name, '')!s:>12}{after[name]!s:>12}")
    print("\nOur setups, predicted without their own graphics card:")
    own_rows(frame, pred)
    if saving:
        t.save("quantile")
        print("Saved. Restart the server, and run scripts/build_requirement_index.py if a graphics card is new.")
    else:
        print("\nNothing saved. Add --save to use the new model.")


if __name__ == "__main__":
    main()

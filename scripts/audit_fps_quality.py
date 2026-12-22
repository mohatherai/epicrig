"""Label every row of fps_42737_agg.csv TRUSTED / SUSPECT / REJECTED, with written reasons.

Reads:  data/processed/fps_42737_agg.csv, data/raw/fps_benchmark_42737.csv, models/igpu_names.json
Writes: scratch/quality/ only (git-ignored).      Run: python -I scripts/audit_fps_quality.py

REJECTED = cannot be right (0 FPS, or a built-in GPU with a CPU that does not contain it).
SUSPECT  = may be right, but there is a stated reason for doubt. TRUSTED = no rule fired; that is
"no known problem", not proof the number is correct.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "scratch" / "quality"
KEY = ["CpuName", "GpuName", "GameName", "GameSetting", "GameResolution"]
STEP = 10              # FPS is rounded to 10, so a rise of one step proves nothing
IQR_RATIO = 2.0        # 75th / 25th percentile of the raw measurements

# Which CPUs really contain each built-in GPU (only CPUs that occur with it in this data matter).
IGPU_CPUS = {
    "Intel HD Graphics 2500": r"i3-32[124]0T?$|i5-3(?:330|450|470|550|570)$",
    "Intel HD Graphics 5000": r"i[57]-4(?:250|260|350|360|550|650)U$",
    "Intel HD Graphics 520": r"i[357]-6\d{3}D?U$",
    "Intel HD Graphics 5500": r"i[357]-5(?:005|010|015|020|200|300|500|600)U$",
    "Intel HD Graphics 6000": r"i[57]-5(?:250|350|550|650)U$",
    "Intel Iris Graphics 6100": r"i[357]-5(?:157|257|287|557)U$",
    "Intel UHD Graphics 605": r"J5005$|N5000$|N5030$|J5040$",
    "AMD Radeon RX Vega 11": r"2400G|3400G",
    "AMD Radeon RX Vega 11 Mobile": r"2400G|3400G|3780U",
    "AMD Radeon Vega 8": r"3200G|2200G|2500U|3500U|3550H",
}
MOBILE_CPU = re.compile(r"\d(U|H|HQ|HK|M|MQ|QM|XM|Y|HS)$|Pentium (B9\d0|P6\d00|Dual-Core T)")
MOBILE_GPU = re.compile(r"\d{3,4}MX?\b|\bM\d{3}X?\b|\bMX\d|Mobile|Max-Q|Mobility|NVS \d+M|FirePro M|M\d{3,4}M\b")
IMAC_GPU = re.compile(r"R9 M(?:290X|295X|380|390|395)|HD 6[79]\d0M|Mac Edition")
# Names that laptops and desktops share, so a laptop CPU with them is normal.
SHARED_NAME = re.compile(r"GTX 10|GTX 16|RTX 20|Radeon (?:Pro )?5\d0X?$|RX 5[4-9]0|Quadro P|RX Vega 56")


def rising(d, along, order):
    """Rows in a pair where the harder setting is faster by more than one rounding step."""
    rank = d[along].map(order)
    group = d.groupby([c for c in KEY if c != along], sort=False).ngroup()
    s = pd.DataFrame({"g": group, "r": rank, "fps": d.FPS, "row": np.arange(len(d))})
    p = s.merge(s, on="g")
    p = p[(p.r_x < p.r_y) & (p.fps_y > p.fps_x + STEP)]
    return np.isin(s.row, np.concatenate([p.row_x, p.row_y]))


def main():
    d = pd.read_csv(ROOT / "data/processed/fps_42737_agg.csv")
    raw = pd.read_csv(ROOT / "data/raw/fps_benchmark_42737.csv", usecols=KEY + ["FPS"])
    q = raw.groupby(KEY).FPS.quantile([.25, .75]).unstack().rename(columns={.25: "q25", .75: "q75"})
    d = d.merge(q.reset_index(), on=KEY, how="left", validate="1:1")
    igpus = set(json.loads((ROOT / "models/igpu_names.json").read_text())["names"])
    ig = d.GpuName.isin(igpus)
    cpu_m = d.CpuName.map(lambda x: bool(MOBILE_CPU.search(x)))
    gpu_m = d.GpuName.map(lambda x: bool(MOBILE_GPU.search(x)))
    pair_ok = [bool(re.search(IGPU_CPUS[g], c)) if g in IGPU_CPUS else True
               for g, c in zip(d.GpuName, d.CpuName)]

    rejected = {
        "zero FPS": d.FPS.eq(0),
        "impossible pair: this CPU does not contain this integrated GPU": ~pd.Series(pair_ok),
        "duplicate setup": d.duplicated(KEY, keep=False),
    }
    suspect = {
        "single measurement": d.n.eq(1),
        "measurements disagree (75th pct is 2x+ the 25th)": d.n.gt(1) & (d.q75 >= IQR_RATIO * d.q25.clip(lower=1)),
        "FPS rises with resolution": rising(d, "GameResolution", {720: 0, 1080: 1, 1440: 2}),
        "FPS rises with graphics level": rising(d, "GameSetting", {"low": 0, "med": 1, "high": 2, "max": 3}),
        "laptop GPU with desktop CPU": gpu_m & ~ig & ~cpu_m & ~d.GpuName.str.contains(IMAC_GPU),
        "laptop GPU with desktop CPU (possible iMac)": gpu_m & ~ig & ~cpu_m & d.GpuName.str.contains(IMAC_GPU),
        "laptop CPU with desktop-only GPU name": cpu_m & ~gpu_m & ~ig & ~d.GpuName.str.contains(SHARED_NAME),
        "GPU name says Mobile but the CPU is a desktop chip": d.GpuName.eq("AMD Radeon RX Vega 11 Mobile"),
        "old chipset graphics: pairing not checked": ig & ~d.GpuName.isin(IGPU_CPUS),
        "no GPU compute figure": d.GpuFP32Performance.isna(),
    }
    R = pd.DataFrame({k: np.asarray(v) for k, v in rejected.items()})
    S = pd.DataFrame({k: np.asarray(v) for k, v in suspect.items()})
    d["label"] = np.where(R.any(axis=1), "REJECTED", np.where(S.any(axis=1), "SUSPECT", "TRUSTED"))
    both = pd.concat([R, S], axis=1)
    names = np.array(both.columns)
    d["reason"] = ["; ".join(names[row]) or "no rule fired" for row in both.to_numpy()]
    d["integrated"] = ig
    d[KEY + ["integrated", "FPS", "fps_min", "fps_max", "q25", "q75", "n", "label", "reason"]].to_csv(
        OUT / "fps_row_labels.csv", index=False)

    rules = pd.DataFrame({"rows": both.sum(), "rows_with_only_this_reason": both[both.sum(axis=1) == 1].sum()})
    rules.to_csv(OUT / "rule_counts.csv", index_label="reason")
    t = d[d.label == "TRUSTED"]
    per = d[ig].groupby("GpuName").agg(total=("n", "size"), distinct_games=("GameName", "nunique"),
                                       distinct_cpus=("CpuName", "nunique"))
    for lab in ("TRUSTED", "SUSPECT", "REJECTED"):
        per[lab.lower()] = d[ig & (d.label == lab)].groupby("GpuName").size()
    per["trusted_games"] = t.groupby("GpuName").GameName.nunique()
    per["trusted_cpus"] = t.groupby("GpuName").CpuName.nunique()
    per = per.fillna(0).astype(int).sort_values("total", ascending=False)
    per.to_csv(OUT / "igpu_counts.csv")

    print(len(d), d.label.value_counts().to_dict(), "| trusted with n>=3:", int((t.n >= 3).sum()))
    print(rules.to_string()); print(per.to_string())
    print("trusted: iGPU rows", int(t.integrated.sum()), "| median FPS by level", t.groupby("GameSetting").FPS.median().to_dict(),
          "by resolution", t.groupby("GameResolution").FPS.median().to_dict())


if __name__ == "__main__":
    main()

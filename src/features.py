"""Feature steps shared by training (notebook 03) and inference (backend).

Keep this file the single source of truth: if the backend applied these steps
differently from training, predictions would silently be wrong.
"""

# Columns that do not exist for some vendors (e.g. Execution Units only for Intel).
# Missing means "not applicable", so we add a 0/1 flag and fill with 0.
STRUCT_COLS = [
    "GpuNumberOfExecutionUnits",
    "GpuNumberOfComputeUnits",
    "CpuNumberOfTransistors",
    "CpuDieSize",
]


def add_structural_flags(d):
    """Return a copy of `d` with <col>_missing flags added and the columns filled with 0."""
    d = d.copy()
    for c in STRUCT_COLS:
        d[c + "_missing"] = d[c].isna().astype(int)
    d[STRUCT_COLS] = d[STRUCT_COLS].fillna(0)
    return d

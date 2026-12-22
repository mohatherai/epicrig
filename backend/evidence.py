"""How much trusted data stands behind an estimate (counted from EpicRigData.v_training_rows).

The counts are read once and remembered. If the database cannot be read, estimates still work:
the counts are then unknown, and a new attempt is made after RETRY_SECONDS.
"""
import logging
import time

RETRY_SECONDS = 60
_cache = None                  # (exact counts, per-GPU counts, per GPU and game)
_failed_at = None


def _load():
    global _cache, _failed_at
    if _cache is not None:
        return _cache
    if _failed_at is not None and time.monotonic() - _failed_at < RETRY_SECONDS:
        return None
    try:
        from backend.db import trusted_counts      # here: a broken pyodbc must not stop the app
        exact, per_gpu, per_game = {}, {}, {}
        for r in trusted_counts():
            exact[r["gpu_name"], r["game_key"], int(r["resolution"]), r["setting"]] = int(r["n"])
            per_gpu[r["gpu_name"]] = per_gpu.get(r["gpu_name"], 0) + int(r["n"])
            pair = r["gpu_name"], r["game_key"]
            per_game[pair] = per_game.get(pair, 0) + int(r["n"])
        _cache, _failed_at = (exact, per_gpu, per_game), None
    except Exception:
        _failed_at = time.monotonic()
        logging.getLogger("uvicorn.error").exception("Could not read sample counts from EpicRigData")
    return _cache


def gpu_count(gpu):
    """Trusted measurements for this GPU, or None when unknown."""
    data = _load()
    return None if data is None else data[1].get(gpu, 0)


def game_count(gpu, game):
    """Trusted measurements for this GPU in this game, at any settings, or None when unknown."""
    data = _load()
    return None if data is None else data[2].get((gpu, game), 0)


def exact_count(gpu, game, resolution, setting):
    """Trusted measurements for exactly this GPU, game and settings (any CPU), or None."""
    data = _load()
    return None if data is None else data[0].get((gpu, game, resolution, setting), 0)


def available():
    return _load() is not None

"""Start-up warm-up.

The libraries load some parts lazily, so the very first prediction after a start is slow.
We pay that cost once, before the server accepts requests, and never change any result.
"""
import time

from backend import services
from backend.config import log


def _first_valid_choice():
    """A GPU, CPU, game, resolution and setting the model accepts."""
    gpu = next(name for name, spec in services.GPU_SPECS.items() if spec["GpuFP32Performance"] > 0)
    cpu = next(iter(services.CPU_SPECS))
    return gpu, cpu, services.GAMES[0], services.RESOLUTIONS[0], services.SETTINGS[0]


def run() -> None:
    """One dummy prediction, one dummy best-settings run, and the imports the routes load late."""
    started = time.perf_counter()
    gpu, cpu, game, resolution, setting = _first_valid_choice()
    services.predict(gpu, cpu, game, resolution, setting)
    try:
        from backend import catalog, optimizer      # noqa: F401  (imported to load them now)
        optimizer.best_settings(gpu, cpu, game)
    except Exception:                  # a broken extra must never stop the server starting
        log.exception("Warm-up of the settings optimizer failed; the server starts anyway")
    try:
        from backend import requirements
        requirements.index()
    except Exception:                  # no database: the search tries again when somebody uses it
        log.exception("Could not read the requirements index; the server starts anyway")
    log.info("Warm-up finished in %d ms", (time.perf_counter() - started) * 1000)

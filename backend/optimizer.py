"""Best settings for one laptop and game (the same idea as notebooks/PSO.ipynb).

Find the resolution R and graphics level S with the best picture quality whose
cautious (low-end) FPS is at least 30. The code calls that number the "low estimate"
FPS; it is not a guarantee. A simple equation estimates the FPS and Particle
Swarm Optimization (PSO) searches R 720..1440 and S 0..3; its point is returned
separately. The recommended MENU option is the one with the highest
quality where BOTH this equation and the website's FPS estimate (/api/predict)
put the low end at 30 FPS or more.
"""
import json
from functools import lru_cache

import numpy as np

from backend import services

PARAMS_FILE = services.MODELS / "candidates" / "equation_params.json"
CONSTANTS_FILE = services.MODELS / "candidates" / "settings_constants.json"

TARGET_FPS = 30
PENALTY = 1e9                       # breaking the 30 FPS rule must never pay off
PARTICLES, ROUNDS, SEED = 40, 100, 0        # fixed seed: same input, same answer
RESOLUTIONS = [720, 1080, 1440]             # real menu options
LEVELS = ["low", "med", "high", "max"]      # S = 0, 1, 2, 3
LEVEL_NAMES = {"low": "Low", "med": "Medium", "high": "High", "max": "Max"}


@lru_cache(maxsize=1)
def load_constants():
    """(main fit, constants). Raises if a file is missing; a failure is not cached."""
    params = json.loads(PARAMS_FILE.read_text())
    constants = json.loads(CONSTANTS_FILE.read_text())
    if services.IGPU_LIST is None:
        raise FileNotFoundError("models/igpu_names.json is missing")
    main_fit = next(f for f in params["fits"] if f["id"] == params["best_ga_real_fit_id"])
    return main_fit, constants


def _hardware(gpu, cpu):
    """The numbers the equation needs. G in TFLOPS, C in GHz, K = number of cores."""
    if gpu not in services.GPU_SPECS:
        raise ValueError(f"Unknown GPU: {gpu!r}")
    if cpu not in services.CPU_SPECS:
        raise ValueError(f"Unknown CPU: {cpu!r}")
    if not services.GPU_SPECS[gpu]["GpuFP32Performance"] > 0:                    # also catches NaN
        # The page shows this sentence as it is (it looks for the first three words).
        raise ValueError(
            "No performance number for this graphics card, so we cannot suggest settings.")
    hw = {
        "gpu_power": services.GPU_SPECS[gpu]["GpuFP32Performance"] / 1e6,
        "cpu_clock": services.CPU_SPECS[cpu]["CpuTurboClock"] / 1000,
        "cpu_cores": services.CPU_SPECS[cpu]["CpuNumberOfCores"],
        "integrated": gpu in services.IGPU_LIST["names"],
        "extra_widening": services.extra_widening(gpu, cpu),
    }
    # also catches NaN
    if not (hw["gpu_power"] > 0 and hw["cpu_clock"] > 0 and hw["cpu_cores"] > 0):
        raise ValueError(f"No performance figures for this hardware: {gpu!r}, {cpu!r}")
    return hw


def equation_fps(fit, game, hw, R, S):
    """Middle FPS estimate. R and S may be single numbers or arrays."""
    p = fit["parameters"]
    D = fit["game_difficulty"][game]
    fps_gpu = (p["a_g"] * hw["gpu_power"] ** p["alpha"]
               / (D * (R / 720) ** p["rho"] * (1 + S) ** p["sigma"]))
    fps_cpu = p["a_c"] * hw["cpu_clock"] ** p["gamma"] * hw["cpu_cores"] ** p["delta"] / D
    return (fps_gpu ** -p["p"] + fps_cpu ** -p["p"]) ** (-1 / p["p"])     # the slower part wins


def fps_low_estimate(fit, game, hw, R, S):
    """Cautious low-end FPS: the estimate minus a safety offset (wider for integrated GPUs)."""
    constants = load_constants()[1]
    offset = constants["offset_integrated" if hw["integrated"] else "offset_dedicated"]
    offset -= hw.get("extra_widening", 0.0)       # same widening as the estimate range
    return np.expm1(np.log1p(equation_fps(fit, game, hw, R, S)) + offset)


def quality(R, S):
    """ASSUMED proxy for how good the picture looks (not a measurement)."""
    return (R / 720) * (1 + S)


def fitness(fit, game, hw, R, S):
    """Smaller is better: minus the quality, plus a huge penalty below 30 FPS."""
    shortfall = np.maximum(0, (TARGET_FPS - fps_low_estimate(fit, game, hw, R, S)) / TARGET_FPS)
    return -quality(R, S) + PENALTY * shortfall


def pso(fit, game, hw):
    """Particle Swarm Optimization, all particles scored at once (vectorised). Returns (R, S)."""
    rng = np.random.default_rng(SEED)
    start, size = np.array([720.0, 0.0]), np.array([720.0, 3.0])      # box: R 720..1440, S 0..3

    def score(position):                          # position is 0..1 in both directions
        R, S = (start + position * size).T
        return fitness(fit, game, hw, R, S)

    position = rng.random((PARTICLES, 2))
    velocity = np.zeros((PARTICLES, 2))
    own_best, own_score = position.copy(), score(position)
    for step in range(ROUNDS):
        inertia = 0.9 - 0.5 * step / ROUNDS                           # explore first, settle later
        swarm_best = own_best[own_score.argmin()]
        velocity = (inertia * velocity                                            # inertia
                    + 2 * rng.random((PARTICLES, 2)) * (own_best - position)      # own best
                    + 2 * rng.random((PARTICLES, 2)) * (swarm_best - position))   # swarm best
        velocity = np.clip(velocity, -0.2, 0.2)                       # speed limit
        position = np.clip(position + velocity, 0, 1)                 # stay inside the box
        new_score = score(position)
        better = new_score < own_score
        own_best[better], own_score[better] = position[better], new_score[better]
    R, S = start + own_best[own_score.argmin()] * size
    return float(R), float(S)


@lru_cache(maxsize=1024)
def _website_estimates(gpu, cpu, game):
    """The website's estimate for all 12 menu options, {(resolution, level): result}.

    Same numbers as 12 calls of services.predict, computed in one batch and remembered (bounded).
    Read-only: do not change the results. /api/settings and the option table both need them.
    """
    combos = [(game, resolution, name) for resolution in RESOLUTIONS for name in LEVELS]
    results = services.predict_many(gpu, cpu, combos)
    return {(resolution, name): result for (_, resolution, name), result in zip(combos, results)}


def website_options(gpu, cpu, game):
    """The menu options whose low end on the website is 30 FPS or more: {(resolution, level): low}.

    Uses the same function as /api/predict. Its verdict is "smooth" or "playable"
    exactly when the unrounded low end is at least 30.
    """
    good = {}
    estimates = _website_estimates(gpu, cpu, game)
    for resolution in RESOLUTIONS:
        for name in LEVELS:
            estimate = estimates[resolution, name]
            if estimate["verdict"] in ("smooth", "playable"):
                good[resolution, name] = estimate["fps_low"]
    return good


def menu_choice(fit, game, hw, website):
    """The highest-quality option where BOTH models reach 30 FPS, or None.

    On equal quality the option with more headroom wins. Headroom is the smaller
    of the two low-end FPS values.
    """
    allowed = []
    for (resolution, name), website_low in website.items():
        level = LEVELS.index(name)
        low = float(fps_low_estimate(fit, game, hw, resolution, level))
        if low >= TARGET_FPS:                                            # no tolerance here
            allowed.append((quality(resolution, level), min(low, website_low), resolution, name))
    return max(allowed)[2:] if allowed else None


def option_table(gpu, cpu, game):
    """For display only: which model accepts each of the 12 menu options.

    Same functions and same 30 FPS rules as best_settings; nothing there is changed.
    The yes/no values use the unrounded numbers. Raises ValueError for a bad choice.
    """
    main_fit = load_constants()[0]
    hw = _hardware(gpu, cpu)
    if game not in services.GAMES or game not in main_fit["game_difficulty"]:
        raise ValueError(f"Unknown game: {game!r}")
    good = website_options(gpu, cpu, game)
    estimates = _website_estimates(gpu, cpu, game)
    rows = []
    for resolution in RESOLUTIONS:
        for level, name in enumerate(LEVELS):
            low = float(fps_low_estimate(main_fit, game, hw, resolution, level))
            rows.append({
                "resolution": resolution, "setting": name,
                "equation_low_fps": round(low, 1), "equation_ok": low >= TARGET_FPS,
                "website_low_fps": estimates[resolution, name]["fps_low"],
                "website_ok": (resolution, name) in good,
            })
    return rows


def best_settings(gpu, cpu, game):
    """The answer of POST /api/settings. Raises ValueError for a bad choice."""
    main_fit, constants = load_constants()
    hw = _hardware(gpu, cpu)
    if game not in services.GAMES or game not in main_fit["game_difficulty"]:
        raise ValueError(f"Unknown game: {game!r}")
    fits = constants["stability_fits"]
    R, S = pso(main_fit, game, hw)                      # continuous point, equation only
    website = website_options(gpu, cpu, game)
    choice = menu_choice(main_fit, game, hw, website)
    notes = [
        "Estimate from a simple model; the effect of settings is weak in our data.",
        "A setting is recommended only if this model and the FPS estimate on this page "
        "both put its low end at 30 FPS or more.",
    ]

    low = middle = website_low = None
    if choice is None:
        status = "no_solution"
        # fits with no option either
        agreeing = sum(menu_choice(f, game, hw, website) is None for f in fits)
        notes.append("Our two models do not both promise 30 FPS at any setting.")
    else:
        resolution, setting = choice
        website_low = website[resolution, setting]          # the number /api/predict shows
        level = LEVELS.index(setting)
        low = float(fps_low_estimate(main_fit, game, hw, resolution, level))
        middle = float(equation_fps(main_fit, game, hw, resolution, level))
        agreeing = sum(bool(fps_low_estimate(f, game, hw, resolution, level) >= TARGET_FPS)
                       for f in fits)
        status = "ok" if agreeing == len(fits) else "approximate"
        if status == "approximate":
            notes.append(f"The answer depends on the model: {agreeing} of {len(fits)} "
                         f"versions say {resolution}p {LEVEL_NAMES[setting]} "
                         "still keeps a cautious 30 FPS low end.")
    if hw["integrated"]:
        notes.append("Integrated graphics: the safety margin is wide because data is thin.")
        notes.append(services.SHARED_MEMORY_NOTE)

    return {
        "status": status,
        "resolution": resolution if choice else None,
        "setting": setting if choice else None,
        "fps_low_estimate": round(low, 1) if choice else None,
        "middle_fps": round(middle, 1) if choice else None,
        "website_low_fps": website_low,                   # low end from the website's own model
        # if fps_low_estimate is below 30 here, PSO found no solution
        "pso_point": {"resolution": R, "setting": S,
                      "fps_low_estimate": float(fps_low_estimate(main_fit, game, hw, R, S))},
        "fits_agreeing": agreeing,
        "fits_total": len(fits),
        "notes": notes,
    }


# ---- Cached versions used by the routes --------------------------------------
# The same (gpu, cpu, game) always gives the same answer, so we remember it.
# Bounded: after CACHE_SIZE different inputs the least recently used one is dropped,
# so memory cannot grow forever (a few KB per entry). Errors (ValueError) are not cached.
CACHE_SIZE = 1024
best_settings_cached = lru_cache(maxsize=CACHE_SIZE)(best_settings)
option_table_cached = lru_cache(maxsize=CACHE_SIZE)(option_table)

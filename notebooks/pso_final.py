"""Best R (720..1440) and S (0=low..3=max) at 30 FPS or more. Settings: pso_settings_study.py."""
# PSO.ipynb and the website use 40 particles, 100 rounds and falling inertia.
# The settings here are cheaper, NOT more reliable.
import json, pathlib
import numpy as np, pandas as pd, matplotlib.pyplot as plt

# ===================== PART 1 - problem and data =====================
ROOT = pathlib.Path(__file__).resolve().parent.parent                       # project folder
saved = json.loads((ROOT / "models/candidates/equation_params.json").read_text())
igpu_names = set(json.loads((ROOT / "models/igpu_names.json").read_text())["names"])
data = pd.read_csv(ROOT / "data/processed/fps_42737_agg.csv")
data = data[data.GpuName.isin(saved["gpu_fold"])].reset_index(drop=True)    # never the test GPUs
data = data.assign(gpu_power=data.GpuFP32Performance / 1e6,                 # TFLOPS
                   cpu_clock=data.CpuTurboClock / 1000, cpu_cores=data.CpuNumberOfCores)

def laptop_specs(gpu, cpu):
    """The numbers the equation needs for one laptop."""
    g, c = data[data.GpuName == gpu].iloc[0], data[data.CpuName == cpu].iloc[0]
    return {"integrated": gpu in igpu_names, "gpu_power": g.gpu_power,
            "cpu_clock": c.cpu_clock, "cpu_cores": c.cpu_cores}

laptops = {
    "cheap integrated": laptop_specs("Intel HD Graphics 520", "Intel Core i5-6500"),
    "older dedicated": laptop_specs("NVIDIA GeForce GTX 960M", "Intel Core i5-7300HQ"),
    "stronger dedicated": laptop_specs("NVIDIA GeForce GTX 1660 Ti Mobile", "Intel Core i7-9750H")}
games = ["minecraft", "fortnite", "grandTheftAuto5"]
fits = [f for f in saved["fits"] if f["method"] == "GA real-coded"]          # 15 saved versions
main_fit = next(f for f in fits if f["id"] == saved["best_ga_real_fit_id"])

# ===================== PART 2 - equation and guaranteed FPS =====================
def equation_fps(fit, difficulty, hw, R, S):
    """Estimated FPS: the slower of graphics card and processor wins."""
    p = fit["parameters"]
    slowdown = difficulty * (R / 720) ** p["rho"] * (1 + S) ** p["sigma"]
    gpu_side = p["a_g"] * hw["gpu_power"] ** p["alpha"] / slowdown
    cpu_power = hw["cpu_clock"] ** p["gamma"] * hw["cpu_cores"] ** p["delta"]
    cpu_side = p["a_c"] * cpu_power / difficulty
    return (gpu_side ** -p["p"] + cpu_side ** -p["p"]) ** (-1 / p["p"])

def safety_offsets():
    """10th percentile of past errors (log scale) on GPUs each fit never saw."""
    rows, errors = data[data.GpuFP32Performance.notna()], []
    for fit in fits:
        held = rows[rows.GpuName.map(saved["gpu_fold"]) == fit["fold"]]
        level = held.GameSetting.map(saved["mapping"]["S"]["values"])
        difficulty = held.GameName.map(fit["game_difficulty"])
        predicted = equation_fps(fit, difficulty, held, held.GameResolution, level)
        errors.append(np.log1p(held.FPS) - np.log1p(predicted))             # real minus predicted
        assert np.isclose(errors[-1].abs().mean(), fit["held_out_mae"], atol=1e-5)
    errors = pd.concat(errors)
    weak = data.GpuName[errors.index].isin(igpu_names).to_numpy()
    return {True: np.quantile(errors[weak], 0.10), False: np.quantile(errors[~weak], 0.10)}

offsets = safety_offsets()

def guaranteed_fps(laptop, game, R, S, fit=main_fit):
    """Cautious FPS (not a guarantee): the estimate moved down by the safety margin."""
    fps = equation_fps(fit, fit["game_difficulty"][game], laptop, R, S)
    return np.expm1(np.log1p(fps) + offsets[laptop["integrated"]])

# ===================== PART 3 - judging a choice: fitness, grid, picture =====================
def quality(R, S):
    """Picture quality: our assumption, not a measurement."""
    return (R / 720) * (1 + S)

def meets_30(fps):
    """At least 30 FPS, allowing for rounding."""
    return fps >= 30 - 1e-6

def fitness(R, S, laptop, game, fit=main_fit):
    """Smaller is better: minus quality, plus a huge penalty below 30 FPS."""
    shortfall = np.maximum(0, (30 - guaranteed_fps(laptop, game, R, S, fit)) / 30)
    return -quality(R, S) + 1e9 * shortfall

def grid_agrees(laptop, game, R, S):
    """Compare an answer with trying 50 x 50 settings."""
    grid_R, grid_S = np.meshgrid(np.linspace(720, 1440, 50), np.linspace(0, 3, 50))
    ok = meets_30(guaranteed_fps(laptop, game, grid_R, grid_S))
    if not meets_30(guaranteed_fps(laptop, game, R, S)):
        return not ok.any()                             # both say: no solution
    return ok.any() and -1e-6 <= quality(R, S) - quality(grid_R, grid_S)[ok].max() <= 0.25

def draw_swarm(laptop, game, history, R, S):
    """Draw the allowed area, the swarm at three moments and the answer."""
    R_map, S_map = np.meshgrid(np.linspace(720, 1440, 500), np.linspace(0, 3, 500))
    allowed = meets_30(guaranteed_fps(laptop, game, R_map, S_map))
    plt.figure(figsize=(10, 5.5))
    plt.contourf(R_map, S_map, allowed, [0.5, 1], colors=["#d5ecd4"])
    plt.fill([], [], color="#d5ecd4", label="guaranteed FPS >= 30")
    for step, color, mark in [(0, "gray", "o"), (20, "tab:blue", "^"), (100, "black", "x")]:
        plt.scatter(*history[step].T, c=color, marker=mark, label=f"round {step}",
                    clip_on=False, zorder=5)
    plt.scatter(R, S, s=250, c="red", marker="*", label="answer", clip_on=False, zorder=4)
    plt.title(f"PSO: older dedicated, {game}")
    plt.xlabel("resolution R")
    plt.ylabel("level S")
    plt.xlim(720, 1440)
    plt.ylim(0, 3)
    plt.legend(loc="upper left", bbox_to_anchor=(1.02, 1))
    plt.tight_layout()
    plt.savefig(ROOT / "notebooks/audit_results/pso_final.png", dpi=120)
    plt.show()

# ===================== PART 4 - the algorithm: PSO =====================
PARTICLES, ROUNDS, INERTIA = 40, 30, 0.7
START, SIZE = np.array([720.0, 0.0]), np.array([720.0, 3.0])    # particles live in 0..1

def run_pso(laptop, game, fit=main_fit, rounds=ROUNDS):
    """Particle Swarm Optimization. Returns R, S and the positions of every round."""
    rng = np.random.default_rng(0)                        # seed 0: same result every run
    def score(position):
        return fitness(*(START + position * SIZE).T, laptop, game, fit)
    position, velocity = rng.random((PARTICLES, 2)), np.zeros((PARTICLES, 2))
    own_best, own_score = position.copy(), score(position)
    history = [START + position * SIZE]
    for _ in range(rounds):
        swarm_best = own_best[own_score.argmin()]
        velocity = (INERTIA * velocity                                          # keep going
                    + 2 * rng.random((PARTICLES, 2)) * (own_best - position)    # to own best
                    + 2 * rng.random((PARTICLES, 2)) * (swarm_best - position)) # to swarm best
        velocity = np.clip(velocity, -0.2, 0.2)                                 # speed limit
        position = np.clip(position + velocity, 0, 1)                           # stay in the box
        new_score = score(position)
        better = new_score < own_score
        own_best[better], own_score[better] = position[better], new_score[better]
        history.append(START + position * SIZE)
    return *(START + own_best[own_score.argmin()] * SIZE), history   # R, S, history

# ===================== PART 5 - results and how far to trust them =====================
table, agree = [], 0
for name, laptop in laptops.items():
    for game in games:
        R, S, _ = run_pso(laptop, game)
        low = guaranteed_fps(laptop, game, R, S)
        agree += grid_agrees(laptop, game, R, S)
        found = []                                       # answers of all 15 saved versions
        for fit in fits:
            r, s, _ = run_pso(laptop, game, fit)
            if meets_30(guaranteed_fps(laptop, game, r, s, fit)):
                found.append((r, s))
        spread = np.ptp(found, axis=0) if found else (0, 0)
        stable = len(found) in (0, 15) and spread[0] <= 150 and spread[1] <= 0.5
        before = guaranteed_fps(laptop, game, 1080, 2)   # the usual 1080p High
        after = [f"{R:.0f}", f"{S:.2f}", f"{quality(R, S):.2f}", f"{low:.1f}"]
        after = after if meets_30(low) else ["-", "-", "-", "not smooth"]
        row = [name, game, f"{before:.1f}", *after, f"{len(found)}/15"]
        table.append(row + ["yes" if stable else "NO"])
columns = ["laptop", "game", "before FPS", "R", "S", "Q", "after FPS", "solved by", "stable"]
print(pd.DataFrame(table, columns=columns).to_string(index=False))
print(f"grid check: agree in {agree} of {len(table)}")
older = laptops["older dedicated"]                       # the one figure
R, S, _ = run_pso(older, "fortnite")
history = run_pso(older, "fortnite", rounds=100)[2]      # same run continued, only for the picture
draw_swarm(older, "fortnite", history, R, S)

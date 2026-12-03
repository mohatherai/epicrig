"""Which PSO settings are enough? This is the study behind the numbers in pso_final.py.

THE RULE (fixed before the first run): the chosen setting is the cheapest one (fewest particles
x rounds) that reaches the grid's best quality Q within 0.05 in all 9 cases and 20 seeds.
Ties: falling inertia first, then fewer rounds.  Run: python notebooks/pso_settings_study.py
"""
import pathlib
import numpy as np
# Reuse parts 1-3 of pso_final.py (data, equation, margins, fitness): nothing is copied.
source = pathlib.Path(__file__).with_name("pso_final.py")
shared = {"__file__": str(source)}
exec(source.read_text().split("# ===================== PART 4")[0], shared)
laptops, games = shared["laptops"], shared["games"]
quality, meets_30, fitness = shared["quality"], shared["meets_30"], shared["fitness"]
guaranteed_fps = shared["guaranteed_fps"]

def pso(laptop, game, particles, rounds, falling, seed):
    """PSO as in pso_final.py, but with the settings as inputs. Returns (R, S)."""
    rng = np.random.default_rng(seed)
    start, size = np.array([720.0, 0.0]), np.array([720.0, 3.0])
    position, velocity = rng.random((particles, 2)), np.zeros((particles, 2))
    own_best, own_score = position.copy(), fitness(*(start + position * size).T, laptop, game)
    for step in range(rounds):
        inertia = 0.9 - 0.5 * step / rounds if falling else 0.7
        swarm_best = own_best[own_score.argmin()]
        velocity = (inertia * velocity
                    + 2 * rng.random((particles, 2)) * (own_best - position)
                    + 2 * rng.random((particles, 2)) * (swarm_best - position))
        velocity = np.clip(velocity, -0.2, 0.2)
        position = np.clip(position + velocity, 0, 1)
        score = fitness(*(start + position * size).T, laptop, game)
        better = score < own_score
        own_best[better], own_score[better] = position[better], score[better]
    return start + own_best[own_score.argmin()] * size

grid_R, grid_S = np.meshgrid(np.linspace(720, 1440, 50), np.linspace(0, 3, 50))
cases = []                                   # (laptop, game, best Q on the grid or None)
for laptop in laptops.values():
    for game in games:
        ok = meets_30(guaranteed_fps(laptop, game, grid_R, grid_S))
        cases.append((laptop, game, quality(grid_R, grid_S)[ok].max() if ok.any() else None))

def judge(setting, seeds):
    """Cases passed in every seed, failed runs, and the worst Q shortfall against the grid."""
    passed, failed, worst = 0, 0, 0.0
    for laptop, game, best in cases:
        misses = 0
        for seed in seeds:
            R, S = pso(laptop, game, *setting, seed)
            found = meets_30(guaranteed_fps(laptop, game, R, S))
            if best is None:                 # no solution on the grid: PSO must not find one
                misses += bool(found)
                continue
            gap = best - quality(R, S) if found else np.inf
            worst, misses = max(worst, gap), misses + (gap > 0.05)
        passed, failed = passed + (misses == 0), failed + misses
    return passed, failed, worst

print(f"{'particles x rounds':>18} {'evaluations':>11} | falling 0.9->0.4 | fixed 0.7")
print(f"{'':>30} | {'cases':>5} {'gap':>7}    | {'cases':>5} {'gap':>7}")
sizes = sorted(((p, t) for p in (10, 20, 40, 80) for t in (30, 60, 100, 200)),
               key=lambda pt: (pt[0] * pt[1], pt[1]))
winners = []
for particles, rounds in sizes:
    row = f"{particles:>9} x {rounds:<6} {particles * rounds:>11}"
    for falling in (True, False):
        passed, _, worst = judge((particles, rounds, falling), range(20))
        row += f" | {passed:>3}/9 {worst:>7.3f}   "
        if passed == 9:
            winners.append((particles * rounds, not falling, rounds, particles))
    print(row, flush=True)
_, fixed, rounds, particles = min(winners)
print(f"CHOSEN BY THE RULE: {particles} particles, {rounds} rounds, "
      f"{'fixed 0.7' if fixed else 'falling'}")

print("\nExtra check on 980 NEW seeds (20..999), not used to choose. Failed runs out of 6860:")
for name, setting in [("chosen: 40 x 30, fixed", (40, 30, False)),
                      ("old: 40 x 100, falling", (40, 100, True))]:
    print(f"  {name:24s} {judge(setting, range(20, 1000))[1]}")

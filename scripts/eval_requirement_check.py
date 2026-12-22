"""How well does the requirements check agree with FPS? Only games with both measured FPS and a Steam page count.

A. against measured rows (v_training_rows): "reaches the minimum" should mean 30+ FPS at low or medium settings.
B. against the website's own FPS verdicts, on a random sample of computers it offers.
RAM is left out: the FPS data has none, so only graphics card and processor are checked here.
Run: python -I scripts/eval_requirement_check.py      (about half a minute)
"""
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from backend import requirements, services  # noqa: E402
from db_run import connect  # noqa: E402

PAIRS, SEED = 400, 0
LEVEL_WORDS = {"min": "minimum", "rec": "recommended"}


def answer(game, gpu, cpu, level):
    """True / False / None for graphics card and processor together."""
    both = [requirements.compare(gpu, game[f"{level}_gpu"]), requirements.compare(cpu, game[f"{level}_cpu"])]
    return False if False in both else None if None in both else True


def report(title, rows):
    """rows: (game, check True/False/None, fps good True/False, weight)."""
    print(f"\n{title}")
    print(f"{'game':30}{'rows':>8}{'told':>7}{'agree':>8}{'always yes':>12}{'met, but slow':>15}{'below, but fine':>17}")
    by_game = defaultdict(Counter)
    for game, check, good, weight in rows:
        for key in (game, "ALL"):
            by_game[key][check, good] += weight
    for game in sorted(by_game, key=lambda g: (g == "ALL", g)):
        c = by_game[game]
        total = sum(c.values())
        told = {k: v for k, v in c.items() if k[0] is not None}
        n = sum(told.values())
        if not n:
            print(f"{game:30}{total:8}{'0%':>7}   cannot tell")
            continue
        met, below = c[True, True] + c[True, False], c[False, True] + c[False, False]
        share = lambda a, b: f"{a / b:.0%}" if b else "-"  # noqa: E731
        print(f"{game:30}{total:8}{share(n, total):>7}{share(c[True, True] + c[False, False], n):>8}"
              f"{share(c[True, True] + c[False, True], n):>12}{share(c[True, False], met):>15}{share(c[False, True], below):>17}")


def main():
    cursor = connect().cursor()
    cursor.execute("SELECT * FROM dbo.requirement_index WHERE game_key IS NOT NULL")
    names = [d[0] for d in cursor.description]
    games = {row["game_key"]: row for row in (dict(zip(names, r)) for r in cursor.fetchall())}
    print(f"{len(games)} of {len(services.GAMES)} measured games have a Steam page in our data: {', '.join(sorted(games))}")
    print("not covered:", ", ".join(sorted(set(services.GAMES) - set(games))))

    measured = [r for r in cursor.execute(
        "SELECT game_key, resolution, setting, fps, g3d_mark, cpu_score FROM dbo.v_training_rows "
        "WHERE g3d_mark IS NOT NULL AND cpu_score IS NOT NULL").fetchall() if r.game_key in games]
    for title, level, settings in (("A1. minimum vs measured 30+ FPS, low/medium", "min", ("low", "med")),
                                   ("A2. recommended vs measured 60+ FPS, high/max", "rec", ("high", "max"))):
        goal = 30 if level == "min" else 60
        report(title, [(r.game_key, answer(games[r.game_key], float(r.g3d_mark), float(r.cpu_score), level),
                        float(r.fps) >= goal, 1) for r in measured if r.setting in settings and r.resolution <= 1080])

    scores = requirements._scores()
    pick = random.Random(SEED)
    gpus = sorted(n for k, n in scores if k == "gpu" and n in services.GPU_SPECS)
    cpus = sorted(n for k, n in scores if k == "cpu" and n in services.CPU_SPECS)
    rows, unknown = {"min": [], "rec": []}, Counter()
    for _ in range(PAIRS):
        gpu, cpu = pick.choice(gpus), pick.choice(cpus)
        keys = sorted(games)
        results = services.predict_many(gpu, cpu, [(k, 1080, s) for k in keys for s in ("low", "high")])
        for i, key in enumerate(keys):
            for level, result, good in (("min", results[2 * i], ("smooth", "playable")), ("rec", results[2 * i + 1], ("smooth",))):
                if result["verdict"] == "unknown":          # the website itself does not say: nothing to agree with
                    unknown[level] += 1
                    continue
                check = answer(games[key], scores["gpu", gpu], scores["cpu", cpu], level)
                rows[level].append((key, check, result["verdict"] in good, 1))
    report(f"B1. minimum vs website verdict Playable or better, 1080p low ({PAIRS} random computers; "
           f"{unknown['min']} 'Unknown' verdicts left out)", rows["min"])
    report(f"B2. recommended vs website verdict Smooth, 1080p high ({unknown['rec']} left out)", rows["rec"])


if __name__ == "__main__":
    main()

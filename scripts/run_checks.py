"""Run sql/checks.sql, plus file checks that SQL cannot see, and print a PASS/FAIL list.
Exit code 1 when any check fails.  Run: python -I scripts/run_checks.py
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT, connect


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          env={"GIT_OPTIONAL_LOCKS": "0", **__import__("os").environ}).stdout


def main():
    cursor = connect().cursor()
    results = [tuple(r) for r in cursor.execute((ROOT / "sql/checks.sql").read_text(encoding="utf-8")).fetchall()]

    tracked = git("ls-files").splitlines()
    staged = git("diff", "--cached", "--name-only").splitlines()
    pm_tracked = [f for f in tracked + staged if "passmark" in f.lower() or f.startswith("data/clean/")]
    results.append(("no PassMark or data/clean file tracked or staged in git", len(pm_tracked), ", ".join(pm_tracked)))
    not_ignored = [p for p in ["data/clean/gpu_review.csv", "data/clean/cpu_scores.csv", "data/raw/passmark_gpu_clean.csv"]
                   if subprocess.run(["git", "check-ignore", "-q", p], cwd=ROOT).returncode != 0]
    results.append(("data/clean and PassMark files are git-ignored", len(not_ignored), ", ".join(not_ignored)))

    failed = 0
    for name, failures, detail in results:
        ok = failures == 0
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({failures} failing)" if not ok else "") + (f"  [{detail}]" if detail else ""))
    print(f"\n{len(results) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

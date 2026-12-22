"""Apply the my_decision column of data/clean/gpu_review_for_me.csv to dbo.gpu_aliases and dbo.fps_measurements.

  python -I scripts/apply_gpu_decisions.py              apply and save
  python -I scripts/apply_gpu_decisions.py --dry-run    check and show, save nothing
  python -I scripts/apply_gpu_decisions.py FILE.csv     use another file with the same columns
Decision values: accept / pick runner_up / reject / empty. See scripts/review_apply.py.
Safe to run again: manual aliases are replaced, automatic ones are never touched.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python -I leaves out the script's folder
from db_run import ROOT
from review_apply import run

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    run(Path(args[0]) if args else ROOT / "data/clean/gpu_review_for_me.csv", "gpu", "--dry-run" in sys.argv)

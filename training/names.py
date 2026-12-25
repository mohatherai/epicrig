"""One spelling for the hardware and games in the FPS data, and the benchmark scores by that spelling."""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "database")]
import training_data  # noqa: E402
from connection import connect  # noqa: E402

from backend.business.fps_features import CPU_SCORES  # noqa: E402

LAPTOP_GPU = re.compile(r"laptop|6500m|6600m|6700m|6800m|7600s")
LAPTOP_CPU = re.compile(r"\d(?:hx|hs|h|u)$")
BUILT_IN = re.compile(r"^vega (?:3|7|8|11)$|uhd|iris|intel hd|(?<!gtx )(?:680m|780m|660m|880m)")


def is_laptop_gpu(key):
    return bool(LAPTOP_GPU.search(key))


def is_laptop_cpu(key):
    return bool(LAPTOP_CPU.search(key))


def is_built_in(key):
    return bool(BUILT_IN.search(key))


# The data's short names -> the name the benchmark list uses.
SAME_GPU = {"gtx 1060 6gb": "gtx 1060", "rtx 3050": "rtx 3050 8gb", "rx 580 8gb": "rx 580", "rx 580 4gb": "rx 580",
            "rtx 5060 ti": "rtx 5060 ti 16gb", "rx 9060 xt": "rx 9060 xt 16gb", "rx 570": "rx 470/570",
            "rx 570 4gb": "rx 470/570", "rx 570 8gb": "rx 470/570", "rx 470": "rx 470/570",
            "hd 7970": "hd 7970 / r9 280x", "rtx 3060 12gb": "rtx 3060"}
SAME_CPU = {"i5-750": "i5 750", "i5-760": "i5 760", "i7-860": "i7 860", "i7-920": "i7 920"}


def gpu_key(name):
    text = name.lower().replace("(mobile)", "laptop")
    text = re.sub(r"nvidia|geforce|amd|radeon|graphics|gpu|\btm\b|\(r\)|\(tm\)", "", text)
    return re.sub(r"\s+", " ", re.sub(r"(\d)\s+gb", r"\1gb", text)).strip().replace("rx vega", "vega")


def cpu_key(name):
    text = re.sub(r"\d+th gen|intel|amd|coret?|\(r\)|\(tm\)|cpu|@.*|processor|\d+-core|"
                  r"(?:dual|quad|six|eight|twelve|sixteen)-core|with .*|w/ .*|\btm\b", "", name.lower())
    text = re.sub(r"\s+", " ", text).strip().lstrip("-").strip()
    return text.replace("ryzen threadripper", "threadripper")


def read(query):
    """A query of database/training_data.py as a table. The database is only read."""
    with connect() as connection:
        connection.read_only = True
        columns, rows = query(connection.cursor())
    return pd.DataFrame(rows, columns=columns)


def score_tables():
    """(cards, processors): benchmark scores by our short key. Two cards with one key: the first; processors: the most tested."""
    cards = read(training_data.graphics_cards).drop_duplicates("key").set_index("key")
    cpus = read(training_data.processors).sort_values("run_count", ascending=False, kind="stable").drop_duplicates("key").set_index("key")
    return cards, cpus


def game_names(names):
    alias = {}
    for line in (ROOT / "data" / "game_name_aliases.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            forms = line.split("|")
            alias.update(dict.fromkeys(forms, forms[0]))
    plain = names.map(lambda s: re.sub(r"[^\x20-\x7e]+", "?", s))
    return plain.map(lambda s: alias.get(s, s))

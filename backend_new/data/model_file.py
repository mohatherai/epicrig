"""The trained FPS model and the corrections for three older games. Both hold private benchmark scores and are not in git."""
import json

import joblib

from ..config import MODEL_FOLDER


def load_model():
    return joblib.load(MODEL_FOLDER / "model.joblib")


def load_old_games():
    """Written by training/fit_old_games.py."""
    return json.loads((MODEL_FOLDER / "old_games.json").read_text(encoding="utf-8"))

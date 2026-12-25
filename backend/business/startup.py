"""The slow one-time work, done before the first visitor: read the model, the lists and the requirements."""
import time

from ..config import log
from ..data import database
from ..data.database import DatabaseUnavailable
from . import fps_check, game_list, hardware_search, requirements_check


def prepare():
    started = time.perf_counter()
    try:
        requirements_check.index()
        card, processor = (next(iter(menu().values())) for menu in (hardware_search.graphics_cards, hardware_search.processors))
        fps_check.results(card, processor, 1080, "med")
        log.info("Ready in %.1f s: %d games, %d graphics cards, %d processors", time.perf_counter() - started, len(game_list.games()),
                 len(hardware_search.graphics_cards()), len(hardware_search.processors()))
    except Exception:                  # the server starts anyway and tries again when somebody asks
        log.exception("Could not prepare the lists")


def database_answers():
    try:
        database.ping()
        return True
    except DatabaseUnavailable:
        log.exception("Database check failed")
        return False

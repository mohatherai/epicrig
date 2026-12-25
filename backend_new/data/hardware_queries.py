"""Graphics cards and processors."""
from .database import query

SITE_NAMES = 1          # sources.source_id of the names the site's menus have always used
EXTRA_NAMES = 10        # other names of a card that also keeps its own name (database/extra_names.sql)


def graphics_cards():
    return query("SELECT gpu_id, name, match_key, g3d_score AS score FROM gpus ORDER BY gpu_id")


def processors():
    return query("SELECT cpu_id, name, match_key, score::float AS score FROM cpus ORDER BY cpu_id")


def graphics_card_site_names():
    return query("SELECT alias, gpu_id, is_approximate FROM gpu_aliases WHERE source_id = %(source)s", source=SITE_NAMES)


def graphics_card_extra_names():
    return query("SELECT alias, gpu_id, is_approximate FROM gpu_aliases WHERE source_id = %(source)s", source=EXTRA_NAMES)


def processor_site_names():
    return query("SELECT alias, cpu_id FROM cpu_aliases WHERE source_id = %(source)s", source=SITE_NAMES)

"""The photo files, in the folder media/ (not in git; back it up together with the database). The database holds their paths."""
import secrets

from .. import config


def save(listing_id, content):
    """The name is ours, never the one of the uploaded file."""
    path = f"listings/{int(listing_id)}/{secrets.token_hex(16)}.webp"
    file = config.MEDIA_FOLDER / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(content)
    return path


def remove(path):
    (config.MEDIA_FOLDER / path).unlink(missing_ok=True)


def find(path):
    file = config.MEDIA_FOLDER / path
    return file if file.is_file() else None

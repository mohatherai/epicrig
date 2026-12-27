"""Makes a safe photo from an uploaded file: it is opened, checked, and drawn again by us. Nothing of the original file is kept,
so hidden code and the place where the photo was taken are gone."""
import io
import threading

from PIL import Image, ImageOps

from ..config import MAX_PHOTO_BYTES
from .problems import Problem

MAX_PIXELS = 25_000_000
LONGEST_SIDE = 1600
KINDS = ("JPEG", "PNG", "WEBP")                     # by what is inside the file, whatever its name says
_places = threading.BoundedSemaphore(2)             # an open photo takes up to 100 MB of memory


def cleaned(content):
    if not content or len(content) > MAX_PHOTO_BYTES:
        raise Problem("photo_size")
    with _places:
        try:
            with Image.open(io.BytesIO(content), formats=KINDS) as photo:
                if photo.width * photo.height > MAX_PIXELS:                 # known before the picture is unpacked
                    raise Problem("photo_size")
                upright = ImageOps.exif_transpose(photo).convert("RGB")
            upright.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
            fresh = Image.new("RGB", upright.size)
            fresh.paste(upright)
            out = io.BytesIO()
            fresh.save(out, "WEBP", quality=82)
            return out.getvalue()
        except Problem:
            raise
        except Exception:                          # a damaged or false file can fail in many ways
            raise Problem("photo_kind") from None

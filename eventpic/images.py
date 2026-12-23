"""Read uploaded photos safely, and make QR codes."""
import io
from urllib.parse import urlencode, urlsplit, urlunsplit

import cv2
import numpy as np
from PIL import Image, ImageOps

MAX_PIXELS = 40_000_000
KEEP_SIZE = 1920


class BadPhoto(ValueError):
    pass


def open_photo(data):
    """Turn uploaded bytes into an upright RGB image, or raise BadPhoto."""
    try:
        image = Image.open(io.BytesIO(data))
        if image.width * image.height > MAX_PIXELS:
            raise BadPhoto("This photo is too large.")
        return ImageOps.exif_transpose(image).convert("RGB")
    except BadPhoto:
        raise
    except Exception as error:
        raise BadPhoto("This file is not a photo we can read.") from error


def to_cv(image):
    return cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)


def to_jpeg(image):
    """Shrink and re-save. This also drops hidden data such as GPS location."""
    small = image.copy()
    small.thumbnail((KEEP_SIZE, KEEP_SIZE))
    clean = Image.new("RGB", small.size)
    clean.paste(small)
    out = io.BytesIO()
    clean.save(out, "JPEG", quality=88)
    return out.getvalue()


def guest_link(page_url, code):
    parts = urlsplit(page_url)
    # Streamlit Cloud runs the app at an inner address that ends in /~/+
    path = parts.path.split("/~/+")[0].rstrip("/") + "/"
    return urlunsplit((parts.scheme, parts.netloc, path, urlencode({"event": code}), ""))


def qr_png(text, size=480):
    code = cv2.QRCodeEncoder.create().encode(text)
    code = cv2.copyMakeBorder(code, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    scale = max(1, size // code.shape[0])
    code = cv2.resize(code, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    return cv2.imencode(".png", code)[1].tobytes()

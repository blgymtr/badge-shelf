"""Turn icon files into small data URIs that can live inside a badge."""
from __future__ import annotations

import io
import re

from .svg import data_uri, monogram

MAX_ICON_BYTES = 1_500_000      # refuse anything bigger
RASTER_TARGET = 64              # px, longest side after downscaling
RASTER_SOFT_LIMIT = 24_000      # bytes; bigger rasters get downscaled (or a warning)

_SVG_RE = re.compile(rb"<svg[\s>]", re.I)


def sniff(data: bytes) -> str | None:
    """Return the MIME type of an image from its first bytes, or None."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:4] == b"\x00\x00\x01\x00":
        return "image/x-icon"
    head = data[:4096].lstrip()
    if _SVG_RE.search(head) and (head.startswith(b"<") or head.startswith(b"\xef\xbb\xbf")):
        return "image/svg+xml"
    return None


def _pillow():
    try:
        from PIL import Image  # noqa: F401
        return Image
    except Exception:  # pragma: no cover - depends on environment
        return None


def downscale(data: bytes, target: int = RASTER_TARGET) -> bytes | None:
    """Shrink a raster image to ``target`` px PNG with Pillow; None if Pillow is missing."""
    Image = _pillow()
    if Image is None:
        return None
    im = Image.open(io.BytesIO(data))
    im = im.convert("RGBA")
    im.thumbnail((target, target), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def to_data_uri(data: bytes, name: str, warn) -> str | None:
    """Encode icon bytes as a data URI, shrinking big rasters when possible.

    ``warn`` is called with a message for anything the user should know.
    Returns None when the bytes are not a usable image.
    """
    if len(data) > MAX_ICON_BYTES:
        warn(f"{name}: icon is {len(data) // 1024} KB, too big; using a monogram instead")
        return None
    mime = sniff(data)
    if mime is None:
        warn(f"{name}: icon is not a recognised image; using a monogram instead")
        return None
    if mime == "image/svg+xml":
        if len(data) > 200_000:
            warn(f"{name}: SVG icon is {len(data) // 1024} KB; consider a smaller file")
        return data_uri(mime, data)
    if len(data) > RASTER_SOFT_LIMIT or mime in ("image/x-icon", "image/webp"):
        try:
            small = downscale(data)
        except Exception as exc:  # broken image
            warn(f"{name}: could not read icon ({exc}); using a monogram instead")
            return None
        if small is not None:
            return data_uri("image/png", small)
        warn(f"{name}: icon is {len(data) // 1024} KB and Pillow is not installed, so it is embedded "
             "as-is; `pip install pillow` to shrink it")
    return data_uri(mime, data)


def monogram_uri(name: str) -> str:
    return data_uri("image/svg+xml", monogram(name).encode("utf-8"))


EXT_FOR_MIME = {
    "image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif",
    "image/webp": ".webp", "image/svg+xml": ".svg", "image/x-icon": ".ico",
}

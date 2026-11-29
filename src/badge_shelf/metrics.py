"""Text measurement for Verdana Bold 10 px without a font file.

The advance widths ship as data (``data/verdana_bold_10.json``), generated
once by ``tools/make_width_table.py``. Badges then pin the measured width
with SVG ``textLength`` so every renderer draws the same box.
"""
from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from importlib import resources

LETTER_SPACING = 1.2  # px added between characters


@lru_cache(maxsize=1)
def _table() -> tuple[dict[int, float], float]:
    raw = resources.files("badge_shelf").joinpath("data/verdana_bold_10.json").read_text("utf-8")
    data = json.loads(raw)
    widths = {int(k): float(v) for k, v in data["widths"].items()}
    return widths, float(data.get("fallback", 9.0))


def char_width(ch: str) -> float:
    """Advance width of one character in px."""
    widths, fallback = _table()
    cp = ord(ch)
    if cp in widths:
        return widths[cp]
    if unicodedata.combining(ch):
        return 0.0
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 10.0
    return fallback


def text_width(text: str, letter_spacing: float = LETTER_SPACING) -> float:
    """Width of ``text`` in px, including letter spacing between characters."""
    if not text:
        return 0.0
    return sum(char_width(c) for c in text) + letter_spacing * (len(text) - 1)


def known_chars() -> int:
    return len(_table()[0])

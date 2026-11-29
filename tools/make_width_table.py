"""Regenerate src/badge_shelf/data/verdana_bold_10.json.

This is a maintainer tool, not needed at runtime. It needs Pillow and
fontTools plus a local copy of Verdana Bold (verdanab.ttf).

    python tools/make_width_table.py path/to/verdanab.ttf

The table maps code points to the hinted advance width (in px) that
Pillow's basic layout reports for Verdana Bold at 10 px. Basic layout
applies no kerning, so a string's width is the plain sum of advances.
"""
import json
import os
import sys

from fontTools.ttLib import TTFont
from PIL import ImageFont

RANGES = [
    (0x0020, 0x024F),  # Basic Latin, Latin-1, Latin Extended-A/B
    (0x0370, 0x03FF),  # Greek
    (0x0400, 0x052F),  # Cyrillic
    (0x1E00, 0x1EFF),  # Latin Extended Additional
    (0x2000, 0x206F),  # General Punctuation
    (0x20A0, 0x20CF),  # Currency symbols
    (0x2100, 0x214F),  # Letterlike symbols
    (0x2190, 0x21FF),  # Arrows
]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else r"C:\Windows\Fonts\verdanab.ttf"
    cmap = TTFont(path).getBestCmap()
    font = ImageFont.truetype(path, 10)
    widths = {}
    for lo, hi in RANGES:
        for cp in range(lo, hi + 1):
            if cp in cmap:
                w = font.getlength(chr(cp))
                widths[str(cp)] = int(w) if float(w).is_integer() else round(w, 3)
    out = {
        "font": "Verdana Bold",
        "size": 10,
        "note": "Hinted advance widths in px (Pillow basic layout, no kerning).",
        "fallback": font.getlength("M"),
        "widths": widths,
    }
    dest = os.path.join(os.path.dirname(__file__), "..", "src", "badge_shelf", "data", "verdana_bold_10.json")
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"), sort_keys=False)
        fh.write("\n")
    print(f"wrote {len(widths)} glyph widths to {os.path.normpath(dest)}")


if __name__ == "__main__":
    main()

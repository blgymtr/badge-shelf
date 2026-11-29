"""SVG builders: two-part badge, banner and monogram icon."""
from __future__ import annotations

import base64
import hashlib
from xml.sax.saxutils import escape as _escape

from .metrics import LETTER_SPACING, text_width

HEIGHT = 28
PAD = 12
ICON = 16
ICON_GAP = 7
BASELINE = 18
FONT = 'font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="10" font-weight="700"'


def esc(text: str) -> str:
    """Escape text for XML element content and double-quoted attributes."""
    return _escape(str(text), {'"': "&quot;", "'": "&#39;"})


def _clean(text: str) -> str:
    # Drop control characters that are not allowed in XML 1.0.
    return "".join(c for c in str(text) if c in "\t\n" or ord(c) >= 0x20).replace("\n", " ").strip()


def badge(label: str, message: str, theme: dict, icon_uri: str | None = None,
          uppercase: bool = True, rounded: bool = False) -> str:
    """Return a standalone SVG for a two-part badge."""
    label, message = _clean(label), _clean(message)
    if uppercase:
        label, message = label.upper(), message.upper()
    lw_text = text_width(label, LETTER_SPACING)
    mw_text = text_width(message, LETTER_SPACING)
    has_icon = bool(icon_uri)
    icon_space = ICON + ICON_GAP if has_icon else 0
    if not label:
        icon_space = ICON if has_icon else 0
    lw = round(PAD + icon_space + lw_text + PAD)
    mw = round(PAD + mw_text + PAD) if message else 0
    width = lw + mw
    title = f"{label}: {message}" if message else label
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{HEIGHT}" '
        f'viewBox="0 0 {width} {HEIGHT}" role="img" aria-label="{esc(title)}">',
        f"<title>{esc(title)}</title>",
    ]
    body = []
    body.append(f'<rect width="{lw}" height="{HEIGHT}" fill="{theme["label_bg"]}"/>')
    if mw:
        body.append(f'<rect x="{lw}" width="{mw}" height="{HEIGHT}" fill="{theme["message_bg"]}"/>')
    if has_icon:
        body.append(f'<image x="{PAD}" y="{(HEIGHT - ICON) // 2}" width="{ICON}" height="{ICON}" '
                    f'href="{esc(icon_uri)}"/>')
    if label:
        body.append(f'<text x="{PAD + icon_space}" y="{BASELINE}" {FONT} fill="{theme["label_fg"]}" '
                    f'textLength="{lw_text:.1f}" lengthAdjust="spacing">{esc(label)}</text>')
    if mw:
        body.append(f'<text x="{lw + PAD}" y="{BASELINE}" {FONT} fill="{theme["message_fg"]}" '
                    f'textLength="{mw_text:.1f}" lengthAdjust="spacing">{esc(message)}</text>')
    if rounded:
        parts.append(f'<clipPath id="r"><rect width="{width}" height="{HEIGHT}" rx="5"/></clipPath>')
        parts.append('<g clip-path="url(#r)">')
        parts.extend(body)
        parts.append("</g>")
    else:
        parts.extend(body)
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def banner(title: str, tagline: str, theme: dict) -> str:
    """Return a 1200x240 banner with a name and a tagline."""
    title, tagline = _clean(title), _clean(tagline)
    a1, a2 = theme["accent1"], theme["accent2"]
    # A small field of accent squares on the right, like a pixel trail.
    squares = [
        (1000, 54, a1, 1), (1024, 54, a2, .8), (1048, 78, a1, .6), (1024, 102, a2, .5),
        (1072, 102, a1, .35), (1096, 126, a2, .25), (1048, 150, a1, .2),
    ]
    sq = "".join(f'<rect x="{x}" y="{y}" width="18" height="18" fill="{c}" opacity="{o}"/>'
                 for x, y, c, o in squares)
    title_size = 56 if len(title) <= 24 else 40
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="240" viewBox="0 0 1200 240" '
        f'role="img" aria-label="{esc(title)}">',
        f"<title>{esc(title)}</title>",
        "<defs>",
        f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{theme["banner_bg1"]}"/>'
        f'<stop offset="1" stop-color="{theme["banner_bg2"]}"/></linearGradient>',
        f'<linearGradient id="ac" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{a1}"/>'
        f'<stop offset="1" stop-color="{a2}"/></linearGradient>',
        '<pattern id="px" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<rect width="2" height="2" fill="{theme["banner_fg"]}" opacity=".06"/></pattern>',
        "</defs>",
        '<rect width="1200" height="240" rx="14" fill="url(#bg)"/>',
        '<rect width="1200" height="240" rx="14" fill="url(#px)"/>',
        f'<g opacity=".9">{sq}</g>',
        f'<text x="64" y="112" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="{title_size}" '
        f'font-weight="700" fill="{theme["banner_fg"]}" letter-spacing="2">{esc(title)}</text>',
        '<rect x="66" y="132" width="120" height="5" rx="2.5" fill="url(#ac)"/>',
    ]
    if tagline:
        lines.append(f'<text x="64" y="176" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="19" '
                     f'fill="{theme["banner_sub"]}">{esc(tagline)}</text>')
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


MONOGRAM_PALETTE = [
    ("#2b3350", "#151a2b"), ("#3a2b50", "#1d152b"), ("#1f4037", "#0f201b"),
    ("#4a2f23", "#24160f"), ("#203a55", "#0f1d2b"), ("#4a2340", "#24101f"),
    ("#3b3f1f", "#1d1f0f"), ("#23424a", "#0f2024"),
]


def initials(name: str) -> str:
    words = [w for w in "".join(c if c.isalnum() else " " for c in name).split() if w]
    if not words:
        return "?"
    if len(words) == 1:
        w = words[0]
        # Split camelCase: "badgeShelf" -> "BS"
        caps = [c for c in w[1:] if c.isupper()]
        return (w[0] + caps[0]).upper() if caps else w[:2].upper()
    return (words[0][0] + words[1][0]).upper()


def monogram(name: str) -> str:
    """A 128x128 rounded gradient square with the name's initials."""
    text = initials(name)
    idx = int(hashlib.sha1(name.encode("utf-8")).hexdigest(), 16) % len(MONOGRAM_PALETTE)
    c1, c2 = MONOGRAM_PALETTE[idx]
    size = 56 if len(text) <= 2 else 44
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/>'
        f'<stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
        '<rect width="128" height="128" rx="28" fill="url(#g)"/>'
        f'<text x="64" y="64" dy=".36em" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" '
        f'font-size="{size}" font-weight="700" fill="#ffffff">{esc(text)}</text></svg>\n'
    )


def data_uri(mime: str, data: bytes) -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")

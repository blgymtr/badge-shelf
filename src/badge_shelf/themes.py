"""Color themes. A theme colors the badges and the optional banner."""
from __future__ import annotations

import re

COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")

KEYS = (
    "label_bg", "label_fg", "message_bg", "message_fg",
    "banner_bg1", "banner_bg2", "banner_fg", "banner_sub", "accent1", "accent2",
)

THEMES: dict[str, dict[str, str]] = {
    "shelf": {
        "description": "Default: near-black label, light grey message.",
        "label_bg": "#121212", "label_fg": "#ffffff",
        "message_bg": "#f2f2f2", "message_fg": "#333333",
        "banner_bg1": "#0d1117", "banner_bg2": "#1b2230",
        "banner_fg": "#ffffff", "banner_sub": "#adbac7",
        "accent1": "#f0a33a", "accent2": "#e5534b",
    },
    "ocean": {
        "description": "Deep navy label, pale blue message.",
        "label_bg": "#0b2540", "label_fg": "#e8f4ff",
        "message_bg": "#d6ecff", "message_fg": "#0b2540",
        "banner_bg1": "#06182b", "banner_bg2": "#0f3459",
        "banner_fg": "#ffffff", "banner_sub": "#a9cbea",
        "accent1": "#3fa7ff", "accent2": "#7ee0c3",
    },
    "ember": {
        "description": "Charcoal label, amber message.",
        "label_bg": "#1c1310", "label_fg": "#ffd9a8",
        "message_bg": "#f0a33a", "message_fg": "#1c1310",
        "banner_bg1": "#140d0b", "banner_bg2": "#2e1a12",
        "banner_fg": "#fff3e3", "banner_sub": "#e3b98c",
        "accent1": "#f0a33a", "accent2": "#e5534b",
    },
    "forest": {
        "description": "Dark green label, mint message.",
        "label_bg": "#12261c", "label_fg": "#e6ffef",
        "message_bg": "#d9f2e3", "message_fg": "#14532d",
        "banner_bg1": "#0a1a12", "banner_bg2": "#173826",
        "banner_fg": "#ffffff", "banner_sub": "#a7d7b9",
        "accent1": "#4ade80", "accent2": "#facc15",
    },
    "paper": {
        "description": "Warm ink on paper, quiet on both light and dark pages.",
        "label_bg": "#2d2a26", "label_fg": "#fdf6e3",
        "message_bg": "#fdf6e3", "message_fg": "#5b4636",
        "banner_bg1": "#fdf6e3", "banner_bg2": "#efe6cf",
        "banner_fg": "#2d2a26", "banner_sub": "#6f5d4b",
        "accent1": "#b58900", "accent2": "#cb4b16",
    },
}

DEFAULT_THEME = "shelf"


class ThemeError(ValueError):
    pass


def resolve(spec) -> dict[str, str]:
    """Turn a theme name or ``{"base": name, key: color, ...}`` into a full palette."""
    if spec is None:
        spec = DEFAULT_THEME
    if isinstance(spec, str):
        if spec not in THEMES:
            raise ThemeError(f"unknown theme {spec!r}; choose one of: {', '.join(THEMES)}")
        return {k: THEMES[spec][k] for k in KEYS}
    if isinstance(spec, dict):
        theme = resolve(spec.get("base", DEFAULT_THEME))
        for key, value in spec.items():
            if key in ("base", "description"):
                continue
            if key not in KEYS:
                raise ThemeError(f"unknown theme key {key!r}")
            if not isinstance(value, str) or not COLOR_RE.match(value):
                raise ThemeError(f"theme color {key} must look like #rrggbb, got {value!r}")
            theme[key] = value
        return theme
    raise ThemeError("theme must be a name or an object")


def listing() -> list[dict[str, str]]:
    return [{"name": n, **t} for n, t in THEMES.items()]

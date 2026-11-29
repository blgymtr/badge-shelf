"""The JSON config: load, validate, normalise, save."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path, PurePosixPath

from . import themes

VERSION = 1
STYLES = ("html", "markdown")
_ID_RE = re.compile(r"[^a-z0-9._-]+")


class ConfigError(ValueError):
    pass


def slug(text: str) -> str:
    s = _ID_RE.sub("-", str(text).lower()).strip("-.")
    return s[:80] or "badge"


def safe_rel_path(value: str, what: str) -> str:
    """Accept a relative POSIX-style path that cannot climb out of its base folder."""
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{what} must be a non-empty relative path")
    value = value.strip().replace("\\", "/")
    p = PurePosixPath(value)
    if p.is_absolute() or re.match(r"^[A-Za-z]:", value) or any(part in ("..", "") for part in p.parts):
        raise ConfigError(f"{what} must be a relative path inside the project folder, got {value!r}")
    return p.as_posix()


def is_http_url(value) -> bool:
    return isinstance(value, str) and re.match(r"^https?://[^\s<>\"']+$", value) is not None


def new_config(user: str = "") -> dict:
    return {
        "version": VERSION,
        "user": user,
        "theme": themes.DEFAULT_THEME,
        "uppercase": True,
        "rounded": False,
        "style": "html",
        "asset_dir": "assets",
        "banner": {"enabled": False, "title": user, "tagline": ""},
        "intro": "",
        "outro": "",
        "groups": [{"title": "Projects", "badges": []}],
    }


def new_badge(id_: str, label: str, message: str = "", url: str = "", icon: str = "monogram") -> dict:
    return {"id": slug(id_), "label": label, "message": message, "url": url, "icon": icon, "enabled": True}


def _str(obj, key, default="", limit=400):
    v = obj.get(key, default)
    if v is None:
        v = default
    if not isinstance(v, str):
        raise ConfigError(f"{key} must be text")
    return v[:limit]


def normalise(raw: dict) -> dict:
    """Validate a config dict and fill in defaults. Raises ConfigError."""
    if not isinstance(raw, dict):
        raise ConfigError("config must be a JSON object")
    cfg = new_config(_str(raw, "user", "", 100))
    if raw.get("version", VERSION) != VERSION:
        raise ConfigError(f"unsupported config version {raw.get('version')!r}")
    theme = raw.get("theme", themes.DEFAULT_THEME)
    try:
        themes.resolve(theme)
    except themes.ThemeError as exc:
        raise ConfigError(str(exc)) from None
    cfg["theme"] = theme
    cfg["uppercase"] = bool(raw.get("uppercase", True))
    cfg["rounded"] = bool(raw.get("rounded", False))
    style = raw.get("style", "html")
    if style not in STYLES:
        raise ConfigError(f"style must be one of {STYLES}")
    cfg["style"] = style
    cfg["asset_dir"] = safe_rel_path(raw.get("asset_dir", "assets"), "asset_dir")
    b = raw.get("banner") or {}
    if not isinstance(b, dict):
        raise ConfigError("banner must be an object")
    cfg["banner"] = {"enabled": bool(b.get("enabled", False)),
                     "title": _str(b, "title", cfg["user"], 60),
                     "tagline": _str(b, "tagline", "", 120)}
    cfg["intro"] = _str(raw, "intro", "", 4000)
    cfg["outro"] = _str(raw, "outro", "", 4000)
    groups = raw.get("groups", [])
    if not isinstance(groups, list):
        raise ConfigError("groups must be a list")
    seen = set()
    cfg["groups"] = []
    for g in groups:
        if not isinstance(g, dict):
            raise ConfigError("each group must be an object")
        items = g.get("badges", [])
        if not isinstance(items, list):
            raise ConfigError("group badges must be a list")
        out = []
        for item in items:
            if not isinstance(item, dict):
                raise ConfigError("each badge must be an object")
            bid = slug(item.get("id") or item.get("label") or "badge")
            if bid in seen:
                raise ConfigError(f"duplicate badge id {bid!r}")
            seen.add(bid)
            badge = {
                "id": bid,
                "label": _str(item, "label", bid, 60),
                "message": _str(item, "message", "", 60),
                "url": _str(item, "url", "", 500),
                "icon": _str(item, "icon", "monogram", 500) or "none",
                "enabled": bool(item.get("enabled", True)),
            }
            if badge["url"] and not is_http_url(badge["url"]):
                raise ConfigError(f"{bid}: url must start with http:// or https://")
            icon = badge["icon"]
            if icon not in ("monogram", "none") and not is_http_url(icon):
                badge["icon"] = safe_rel_path(icon, f"{bid}: icon")
            if "repo" in item:
                badge["repo"] = _str(item, "repo", "", 200)
            if "theme" in item:
                try:
                    themes.resolve(item["theme"])
                except themes.ThemeError as exc:
                    raise ConfigError(f"{bid}: {exc}") from None
                badge["theme"] = item["theme"]
            out.append(badge)
        cfg["groups"].append({"title": _str(g, "title", "", 100), "badges": out})
    return cfg


def load(path: str | os.PathLike) -> dict:
    p = Path(path)
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"config not found: {p} (run `badge-shelf scan <user>` first)") from None
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{p}: invalid JSON ({exc})") from None
    return normalise(raw)


def dumps(cfg: dict) -> str:
    return json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"


def save(cfg: dict, path: str | os.PathLike) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(dumps(normalise(cfg)), encoding="utf-8")
    os.replace(tmp, p)


def all_badges(cfg: dict):
    for g in cfg["groups"]:
        yield from g["badges"]

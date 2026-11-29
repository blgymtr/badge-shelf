"""Render a config to files: badges, banner, snippet and preview page."""
from __future__ import annotations

import io
import os
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from . import net, snippet, themes
from .config import all_badges, is_http_url
from .icons import monogram_uri, to_data_uri
from .svg import badge as badge_svg, banner as banner_svg

_URI_CACHE: dict = {}


@dataclass
class Rendered:
    files: dict = field(default_factory=dict)      # relative posix path -> text
    badges: dict = field(default_factory=dict)     # id -> svg text
    banner: str | None = None
    snippet: str = ""
    warnings: list = field(default_factory=list)


def inside(base: Path, rel: str) -> Path:
    """Join ``rel`` to ``base`` and refuse anything that escapes ``base``."""
    base = Path(base).resolve()
    target = (base / rel).resolve()
    if target != base and base not in target.parents:
        raise ValueError(f"path {rel!r} leaves {base}")
    return target


def icon_uri(b: dict, base_dir: Path, warn) -> str | None:
    icon = b.get("icon") or "none"
    name = b["id"]
    fallback = b["label"] or name
    if icon == "none":
        return None
    if icon == "monogram":
        return monogram_uri(fallback)
    if is_http_url(icon):
        key = ("url", icon)
        if key not in _URI_CACHE:
            status, data, _ = net.http_get(icon)
            if status != 200:
                warn(f"{name}: icon URL returned HTTP {status}; using a monogram instead")
                return monogram_uri(fallback)
            _URI_CACHE[key] = to_data_uri(data, name, warn)
        return _URI_CACHE[key] or monogram_uri(fallback)
    try:
        path = inside(base_dir, icon)
    except ValueError:
        warn(f"{name}: icon path {icon!r} is outside the project folder; using a monogram instead")
        return monogram_uri(fallback)
    if not path.is_file():
        warn(f"{name}: icon file {icon} not found; using a monogram instead")
        return monogram_uri(fallback)
    st = path.stat()
    key = ("file", str(path), st.st_mtime_ns, st.st_size)
    if key not in _URI_CACHE:
        _URI_CACHE[key] = to_data_uri(path.read_bytes(), name, warn)
    return _URI_CACHE[key] or monogram_uri(fallback)


def render(cfg: dict, base_dir: str | os.PathLike) -> Rendered:
    """Render everything in memory. ``base_dir`` is where relative icon paths live."""
    base = Path(base_dir)
    r = Rendered()
    warn = r.warnings.append
    prefix = cfg["asset_dir"].rstrip("/")
    default_theme = themes.resolve(cfg["theme"])
    for b in all_badges(cfg):
        if not b.get("enabled", True):
            continue
        theme = themes.resolve(b["theme"]) if b.get("theme") else default_theme
        svg = badge_svg(b["label"], b.get("message", ""), theme, icon_uri(b, base, warn),
                        uppercase=cfg["uppercase"], rounded=cfg["rounded"])
        r.badges[b["id"]] = svg
        r.files[f"{prefix}/badges/{b['id']}.svg"] = svg
    if cfg["banner"]["enabled"]:
        r.banner = banner_svg(cfg["banner"]["title"] or cfg["user"], cfg["banner"]["tagline"], default_theme)
        r.files[f"{prefix}/banner.svg"] = r.banner
    r.snippet = snippet.render(cfg)
    r.files["snippet.md"] = r.snippet
    r.files["preview.html"] = snippet.preview_page(cfg)
    return r


def write(r: Rendered, out_dir: str | os.PathLike, asset_dir: str = "assets") -> list[Path]:
    """Write rendered files under ``out_dir`` and nowhere else. Returns the written paths."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    badge_prefix = f"{asset_dir.rstrip('/')}/badges/"
    bdir = inside(out, badge_prefix)
    if bdir.is_dir():
        # Drop stale badge SVGs from earlier builds (only *.svg in our own badges folder).
        keep = {rel[len(badge_prefix):] for rel in r.files if rel.startswith(badge_prefix)}
        for f in bdir.glob("*.svg"):
            if f.name not in keep:
                f.unlink()
    written = []
    for rel, text in r.files.items():
        target = inside(out, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        written.append(target)
    return written


def zip_bytes(r: Rendered) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, text in sorted(r.files.items()):
            z.writestr(rel, text)
    return buf.getvalue()

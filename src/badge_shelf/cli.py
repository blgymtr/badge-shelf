"""Command line: badge-shelf scan | build | ui | themes."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, build, config as cfgmod, snippet, themes

DEFAULT_CONFIG = "badge-shelf.json"

EPILOG = """examples:
  badge-shelf scan octocat                 # write badge-shelf.json + icons/
  badge-shelf ui                           # edit it in the browser
  badge-shelf build --out out              # write out/assets/badges/*.svg + out/snippet.md
  badge-shelf build --readme ../octocat/README.md
"""


def _err(msg: str) -> int:
    print(f"badge-shelf: error: {msg}", file=sys.stderr)
    return 2


def _default_out(config_path: Path) -> Path:
    return config_path.resolve().parent / "out"


def cmd_scan(a) -> int:
    from .scan import ScanError, scan
    path = Path(a.output)
    if path.exists() and not a.force:
        return _err(f"{path} already exists; use --force to overwrite it")
    try:
        cfg = scan(a.user, path, include_forks=a.include_forks, include_archived=a.include_archived,
                   group_by=a.group_by, fetch_icons=not a.no_icons)
    except ScanError as exc:
        return _err(str(exc))
    n = sum(len(g["badges"]) for g in cfg["groups"])
    print(f"wrote {path} with {n} badges in {len(cfg['groups'])} group(s)")
    print(f"next: badge-shelf ui {path}   or   badge-shelf build {path}")
    return 0


def cmd_build(a) -> int:
    path = Path(a.config)
    try:
        cfg = cfgmod.load(path)
    except cfgmod.ConfigError as exc:
        return _err(str(exc))
    if a.theme:
        if a.theme not in themes.THEMES:
            return _err(f"unknown theme {a.theme!r}; see `badge-shelf themes`")
        cfg["theme"] = a.theme
    out = Path(a.out) if a.out else _default_out(path)
    r = build.render(cfg, path.resolve().parent)
    if a.zip:
        Path(a.zip).write_bytes(build.zip_bytes(r))
        print(f"wrote {a.zip}")
    else:
        if a.assets_only:
            prefix = cfg["asset_dir"].rstrip("/") + "/"
            r.files = {k: v for k, v in r.files.items() if k.startswith(prefix)}
        build.write(r, out, cfg["asset_dir"])
        print(f"wrote {len(r.badges)} badges{' and a banner' if r.banner else ''} to {out}")
        if not a.assets_only:
            print(f"  snippet: {out / 'snippet.md'}")
            print(f"  preview: {out / 'preview.html'}")
    for w in r.warnings:
        print(f"warning: {w}", file=sys.stderr)
    if a.readme:
        readme = Path(a.readme)
        try:
            text = readme.read_text(encoding="utf-8")
            readme.write_text(snippet.splice(text, r.snippet), encoding="utf-8")
        except (OSError, ValueError) as exc:
            return _err(str(exc))
        print(f"updated the badge-shelf block in {readme}")
    if a.print:
        sys.stdout.write(r.snippet)
    return 0


def cmd_ui(a) -> int:
    from .server import serve
    path = Path(a.config)
    if path.exists():
        try:
            cfgmod.load(path)
        except cfgmod.ConfigError as exc:
            return _err(str(exc))
    else:
        print(f"{path} does not exist yet; starting with an empty shelf (Save creates it)")
    out = Path(a.out) if a.out else _default_out(path)
    serve(path, out, port=a.port, open_browser=not a.no_browser)
    return 0


def cmd_themes(a) -> int:
    for t in themes.listing():
        mark = " (default)" if t["name"] == themes.DEFAULT_THEME else ""
        print(f"{t['name']:<8} {t['label_bg']} / {t['message_bg']}  {t['description']}{mark}")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="badge-shelf",
        description="Build a GitHub profile 'project shelf': one two-part SVG badge per repository.",
        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"badge-shelf {__version__}")
    sub = p.add_subparsers(dest="cmd", metavar="command")

    s = sub.add_parser("scan", help="list a user's public repos and write a starting config")
    s.add_argument("user", help="GitHub user or organisation name")
    s.add_argument("-o", "--output", default=DEFAULT_CONFIG, help=f"config file to write (default {DEFAULT_CONFIG})")
    s.add_argument("--include-forks", action="store_true", help="also list forks")
    s.add_argument("--include-archived", action="store_true", help="also list archived repos")
    s.add_argument("--group-by", choices=["none", "language", "topic"], default="none",
                   help="how to split repos into groups (default none: one group)")
    s.add_argument("--no-icons", action="store_true", help="skip icon lookup, use monograms")
    s.add_argument("--force", action="store_true", help="overwrite an existing config")
    s.set_defaults(func=cmd_scan)

    b = sub.add_parser("build", help="write badge SVGs, banner and README snippet")
    b.add_argument("config", nargs="?", default=DEFAULT_CONFIG, help=f"config file (default {DEFAULT_CONFIG})")
    b.add_argument("--out", help="output folder (default: out/ next to the config)")
    b.add_argument("--theme", help="override the theme from the config")
    b.add_argument("--zip", metavar="FILE", help="write a zip instead of a folder")
    b.add_argument("--readme", metavar="FILE",
                   help="also replace the <!-- badge-shelf:start/end --> block in this README")
    b.add_argument("--assets-only", action="store_true",
                   help="write only the asset folder (no snippet.md / preview.html), e.g. straight into a profile repo")
    b.add_argument("--print", action="store_true", help="print the snippet to stdout")
    b.set_defaults(func=cmd_build)

    u = sub.add_parser("ui", help="open the local editor in your browser")
    u.add_argument("config", nargs="?", default=DEFAULT_CONFIG, help=f"config file (default {DEFAULT_CONFIG})")
    u.add_argument("--out", help="output folder for Build (default: out/ next to the config)")
    u.add_argument("--port", type=int, default=8765, help="port on 127.0.0.1 (default 8765)")
    u.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    u.set_defaults(func=cmd_ui)

    t = sub.add_parser("themes", help="list the built-in color themes")
    t.set_defaults(func=cmd_themes)
    return p


def main(argv=None) -> int:
    p = parser()
    a = p.parse_args(argv)
    if not getattr(a, "func", None):
        p.print_help()
        return 0
    return a.func(a)

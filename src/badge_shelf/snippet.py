"""README snippet (HTML or Markdown) and a local preview page."""
from __future__ import annotations

import re
from html import escape as html_escape

from .config import is_http_url

START = "<!-- badge-shelf:start -->"
END = "<!-- badge-shelf:end -->"


def _attr(text: str) -> str:
    return html_escape(str(text), quote=True)


def _md_alt(text: str) -> str:
    return re.sub(r"([\\\[\]])", r"\\\1", str(text)).replace("\n", " ")


def alt_text(b: dict) -> str:
    return f"{b['label']}: {b['message']}" if b.get("message") else b["label"]


def enabled_groups(cfg: dict):
    for g in cfg["groups"]:
        items = [b for b in g["badges"] if b.get("enabled", True)]
        if items:
            yield g, items


def render(cfg: dict) -> str:
    """Markdown text to paste into a profile README."""
    prefix = cfg["asset_dir"].rstrip("/")
    style = cfg.get("style", "html")
    out = [START]
    if cfg["banner"]["enabled"]:
        alt = cfg["banner"]["title"] + (f": {cfg['banner']['tagline']}" if cfg["banner"]["tagline"] else "")
        out.append(f'<img src="{_attr(prefix)}/banner.svg" width="100%" alt="{_attr(alt)}">')
        out.append("")
    if cfg.get("intro", "").strip():
        out.append(cfg["intro"].strip())
        out.append("")
    for g, items in enabled_groups(cfg):
        if g["title"].strip():
            out.append(f"#### {html_escape(g['title'].strip(), quote=False)}")
            out.append("")
        if style == "markdown":
            lines = []
            for b in items:
                img = f"![{_md_alt(alt_text(b))}]({prefix}/badges/{b['id']}.svg)"
                lines.append(f"[{img}]({b['url']})" if is_http_url(b.get("url")) else img)
            out.append("\n".join(lines))
        else:
            out.append("<p>")
            for b in items:
                img = (f'<img src="{_attr(prefix)}/badges/{_attr(b["id"])}.svg" height="28" '
                       f'alt="{_attr(alt_text(b))}">')
                if is_http_url(b.get("url")):
                    out.append(f'<a href="{_attr(b["url"])}">{img}</a>')
                else:
                    out.append(img)
            out.append("</p>")
        out.append("")
    if cfg.get("outro", "").strip():
        out.append(cfg["outro"].strip())
        out.append("")
    out.append(END)
    return "\n".join(out) + "\n"


def splice(readme_text: str, snippet_text: str) -> str:
    """Replace the marked block in an existing README. Raises ValueError without markers."""
    s, e = readme_text.find(START), readme_text.find(END)
    if s == -1 or e == -1 or e < s:
        raise ValueError(f"README has no {START} ... {END} block; add both markers where the shelf should go")
    return readme_text[:s] + snippet_text.strip("\n") + readme_text[e + len(END):]


PREVIEW_CSS = """
body{margin:0;font-family:-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
section{padding:28px 40px}
.dark{background:#0d1117;color:#e6edf3}.light{background:#ffffff;color:#1f2328}
.tag{font:600 11px/1 ui-monospace,Consolas,monospace;letter-spacing:.08em;opacity:.55;margin:0 0 16px}
h4{margin:22px 0 10px;font-size:14px}.row{display:flex;flex-wrap:wrap;gap:4px;margin:0}
.row img{display:block}.banner{width:100%;max-width:1200px;display:block}
.intro{white-space:pre-wrap;max-width:860px}
"""


def preview_page(cfg: dict) -> str:
    """A standalone HTML page that shows the shelf on a dark and a light background."""
    prefix = cfg["asset_dir"].rstrip("/")
    blocks = []
    if cfg["banner"]["enabled"]:
        blocks.append(f'<img class="banner" src="{_attr(prefix)}/banner.svg" alt="">')
    if cfg.get("intro", "").strip():
        blocks.append(f'<p class="intro">{html_escape(cfg["intro"].strip())}</p>')
    for g, items in enabled_groups(cfg):
        if g["title"].strip():
            blocks.append(f"<h4>{html_escape(g['title'].strip())}</h4>")
        imgs = "".join(
            f'<a href="{_attr(b["url"]) if is_http_url(b.get("url")) else "#"}">'
            f'<img src="{_attr(prefix)}/badges/{_attr(b["id"])}.svg" height="28" alt="{_attr(alt_text(b))}"></a>'
            for b in items)
        blocks.append(f'<p class="row">{imgs}</p>')
    inner = "\n".join(blocks)
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>badge-shelf preview</title>\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<style>{PREVIEW_CSS}</style></head><body>\n"
        f'<section class="dark"><p class="tag">DARK</p>\n{inner}\n</section>\n'
        f'<section class="light"><p class="tag">LIGHT</p>\n{inner}\n</section>\n'
        "</body></html>\n"
    )

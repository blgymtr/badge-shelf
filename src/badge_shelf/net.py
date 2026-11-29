"""Tiny HTTP helper on top of urllib. Tests replace ``http_get``."""
from __future__ import annotations

import os
import urllib.error
import urllib.request

from . import __version__

USER_AGENT = f"badge-shelf/{__version__} (+https://github.com/blgymtr/badge-shelf)"
MAX_BYTES = 4_000_000


def http_get(url: str, headers: dict | None = None, timeout: float = 20.0) -> tuple[int, bytes, dict]:
    """GET ``url``. Returns (status, body, headers); HTTP errors come back as status codes."""
    h = {"User-Agent": USER_AGENT}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(MAX_BYTES + 1)
            return resp.status, body, dict(resp.headers)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(65536)
        except Exception:
            body = b""
        return exc.code, body, dict(exc.headers or {})
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 0, str(exc).encode("utf-8", "replace"), {}


def github_headers() -> dict:
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        h["Authorization"] = f"Bearer {token.strip()}"
    return h

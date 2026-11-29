"""Local editor: a stdlib HTTP server on 127.0.0.1 that serves the bundled UI.

It serves only its own static files and one JSON API. Writes go to the
config file and the output folder chosen on the command line, nothing else.
Every API call needs a per-run token that is baked into the page, and the
Host header must be the loopback address, which blocks other websites and
DNS-rebinding tricks from talking to it.
"""
from __future__ import annotations

import json
import secrets
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from . import __version__, build, config as cfgmod, themes

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
}
MAX_BODY = 4_000_000


class EditorState:
    def __init__(self, config_path: Path, out_dir: Path):
        self.config_path = Path(config_path).resolve()
        self.base_dir = self.config_path.parent
        self.out_dir = Path(out_dir).resolve()
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()

    def load(self) -> dict:
        if self.config_path.exists():
            return cfgmod.load(self.config_path)
        return cfgmod.new_config()


def _static(name: str) -> bytes:
    return resources.files("badge_shelf").joinpath("web", name).read_bytes()


def make_handler(state: EditorState):
    class Handler(BaseHTTPRequestHandler):
        server_version = f"badge-shelf/{__version__}"
        sys_version = ""

        def log_message(self, fmt, *args):  # keep the terminal quiet
            pass

        # -- helpers ---------------------------------------------------
        def _host_ok(self) -> bool:
            host = (self.headers.get("Host") or "").strip().lower()
            port = self.server.server_address[1]
            return host in (f"127.0.0.1:{port}", f"localhost:{port}")

        def _send(self, status, body: bytes, ctype: str, extra: dict | None = None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
                "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, status, obj):
            self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _error(self, status, msg):
            self._json(status, {"error": msg})

        def _read_json(self):
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if length < 0 or length > MAX_BODY:
                raise ValueError("request body too large")
            raw = self.rfile.read(length) if length else b"{}"
            return json.loads(raw.decode("utf-8"))

        # -- routes ----------------------------------------------------
        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            if not self._host_ok():
                return self._error(HTTPStatus.FORBIDDEN, "bad host")
            path = self.path.split("?", 1)[0]
            if path in STATIC:
                name, ctype = STATIC[path]
                body = _static(name)
                if name == "index.html":
                    body = body.replace(b"__BADGE_SHELF_TOKEN__", state.token.encode("ascii"))
                return self._send(HTTPStatus.OK, body, ctype)
            if path.startswith("/api/"):
                if self.headers.get("X-Badge-Shelf-Token") != state.token:
                    return self._error(HTTPStatus.FORBIDDEN, "missing token")
                if path == "/api/config":
                    try:
                        cfg = state.load()
                    except cfgmod.ConfigError as exc:
                        return self._error(HTTPStatus.BAD_REQUEST, str(exc))
                    return self._json(HTTPStatus.OK, {
                        "config": cfg, "themes": themes.listing(),
                        "config_path": state.config_path.name, "out_dir": state.out_dir.name,
                        "version": __version__})
            return self._error(HTTPStatus.NOT_FOUND, "not found")

        def do_POST(self):
            if not self._host_ok():
                return self._error(HTTPStatus.FORBIDDEN, "bad host")
            if self.headers.get("X-Badge-Shelf-Token") != state.token:
                return self._error(HTTPStatus.FORBIDDEN, "missing token")
            ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
            if ctype != "application/json":
                return self._error(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "send application/json")
            path = self.path.split("?", 1)[0]
            try:
                payload = self._read_json()
                cfg = cfgmod.normalise(payload.get("config"))
            except (ValueError, cfgmod.ConfigError) as exc:
                return self._error(HTTPStatus.BAD_REQUEST, str(exc))
            if path == "/api/preview":
                r = build.render(cfg, state.base_dir)
                return self._json(HTTPStatus.OK, {"badges": r.badges, "banner": r.banner,
                                                  "snippet": r.snippet, "warnings": r.warnings})
            if path == "/api/save":
                with state.lock:
                    cfgmod.save(cfg, state.config_path)
                return self._json(HTTPStatus.OK, {"saved": state.config_path.name})
            if path == "/api/build":
                with state.lock:
                    cfgmod.save(cfg, state.config_path)
                    r = build.render(cfg, state.base_dir)
                    written = build.write(r, state.out_dir, cfg["asset_dir"])
                rel = [p.relative_to(state.out_dir).as_posix() for p in written]
                return self._json(HTTPStatus.OK, {"out_dir": str(state.out_dir), "files": rel,
                                                  "warnings": r.warnings})
            if path == "/api/zip":
                r = build.render(cfg, state.base_dir)
                return self._send(HTTPStatus.OK, build.zip_bytes(r), "application/zip",
                                  {"Content-Disposition": 'attachment; filename="badge-shelf.zip"'})
            return self._error(HTTPStatus.NOT_FOUND, "not found")

    return Handler


def make_server(config_path, out_dir, port: int = 0) -> tuple[ThreadingHTTPServer, EditorState]:
    state = EditorState(config_path, out_dir)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(state))
    httpd.daemon_threads = True
    return httpd, state


def serve(config_path, out_dir, port: int = 8765, open_browser: bool = True, log=print) -> None:
    try:
        httpd, state = make_server(config_path, out_dir, port)
    except OSError:
        httpd, state = make_server(config_path, out_dir, 0)  # port busy: take any free one
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    log(f"badge-shelf editor running at {url}")
    log(f"  config: {state.config_path}")
    log(f"  output: {state.out_dir}")
    log("  press Ctrl+C to stop")
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        log("stopped")
    finally:
        httpd.server_close()

import base64
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from badge_shelf import cli, config, scan

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"/>'


def quiet():
    stack = contextlib.ExitStack()
    stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
    stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
    return stack


def repo(name, desc="", **kw):
    r = {"name": name, "full_name": f"demo/{name}", "description": desc, "html_url": f"https://github.com/demo/{name}",
         "default_branch": "main", "fork": False, "archived": False, "private": False, "language": "Python",
         "owner": {"login": "demo"}, "topics": []}
    r.update(kw)
    return r


REPOS = [
    repo("pixel-forge", "A tiny sprite editor for the browser."),
    repo("tiny_notes", "Markdown notes - with sync", language="Rust", topics=["notes"]),
    repo("plain", None, language=None),
    repo("forked-thing", "fork", fork=True),
    repo("old", "archived", archived=True),
    repo("demo", "profile readme"),
]

FILES = {
    "https://raw.githubusercontent.com/demo/pixel-forge/main/assets/icon.svg": SVG,
    "https://raw.githubusercontent.com/demo/tiny_notes/main/README.md":
        b'# Tiny notes\n[![CI](https://github.com/demo/tiny_notes/actions/workflows/ci.yml/badge.svg)](x)\n'
        b'<p align="center"><img src="./docs/shot.png" width="96"></p>\n',
    "https://raw.githubusercontent.com/demo/tiny_notes/main/docs/shot.png": PNG_1PX,
    "https://raw.githubusercontent.com/demo/plain/main/README.md": b"# plain\nno images here\n",
}


class FakeNet:
    def __init__(self):
        self.calls = []

    def __call__(self, url, headers=None, timeout=20.0):
        self.calls.append(url)
        if url.startswith("https://api.github.com/users/demo/repos"):
            return 200, json.dumps(REPOS).encode(), {}
        if url.startswith("https://api.github.com/users/ghost/repos"):
            return 404, b"{}", {}
        if url.startswith("https://api.github.com/users/limited/repos"):
            return 403, b"{}", {"X-RateLimit-Reset": "123"}
        if url in FILES:
            return 200, FILES[url], {}
        return 404, b"404: Not Found", {}


class HelpersTest(unittest.TestCase):
    def test_prettify(self):
        self.assertEqual(scan.prettify("multi-lesson-path"), "Multi Lesson Path")
        self.assertEqual(scan.prettify("tiny_notes"), "Tiny Notes")
        self.assertEqual(scan.prettify("iOS-app"), "iOS App")
        self.assertEqual(scan.prettify("CLI-tools"), "CLI Tools")

    def test_short_message(self):
        cases = {
            "A tiny sprite editor for the browser.": "sprite editor",
            "Private, offline health dashboard for lab PDFs": "health dashboard",
            "Offline Windows radiology image viewer: open DICOM": "radiology image viewer",
            "Windows app that reads your dreams, offline or with an AI API": "windows app",
            "Automated App Store release notes & metadata": "store release notes",
            "Spotify-style music player for Windows": "music player",
            "Markdown notes - with sync": "markdown notes",
            "Cuts body parts from sprites": "cuts body parts",
        }
        for desc, want in cases.items():
            self.assertEqual(scan.short_message(desc), want, desc)
        self.assertEqual(scan.short_message(None, "Go"), "go")
        self.assertEqual(scan.short_message("", None), "project")
        self.assertLessEqual(len(scan.short_message("Extraordinarily longwinded description words")), 24)

    def test_readme_image_skips_badges(self):
        text = ("![build](https://img.shields.io/badge/x-y-green)\n"
                "[![ci](https://github.com/a/b/actions/workflows/t.yml/badge.svg)](z)\n"
                '<img alt="logo" src="assets/logo.png">\n')
        self.assertEqual(scan.readme_image(text), "assets/logo.png")
        self.assertIsNone(scan.readme_image("# nothing"))

    def test_resolve_readme_src(self):
        raw = "https://raw.githubusercontent.com/o/r/main/"
        self.assertEqual(scan.resolve_readme_src("./a b.png", "o", "r", "main"), raw + "a%20b.png")
        self.assertEqual(scan.resolve_readme_src(".github/logo.png", "o", "r", "main"), raw + ".github/logo.png")
        self.assertEqual(scan.resolve_readme_src("https://github.com/o/r/blob/dev/x.png", "o", "r", "main"),
                         "https://raw.githubusercontent.com/o/r/dev/x.png")
        self.assertIsNone(scan.resolve_readme_src("../x.png", "o", "r", "main"))


class ScanTest(unittest.TestCase):
    def test_scan_writes_config_and_icons(self):
        fake = FakeNet()
        with tempfile.TemporaryDirectory() as tmp, mock.patch("badge_shelf.net.http_get", fake):
            path = Path(tmp) / "shelf.json"
            cfg = scan.scan("demo", path, log=lambda *_: None, workers=1)
            badges = {b["id"]: b for b in config.all_badges(cfg)}
            self.assertEqual(sorted(badges), ["pixel-forge", "plain", "tiny_notes"])
            self.assertEqual(badges["pixel-forge"]["icon"], "icons/pixel-forge.svg")
            self.assertEqual(badges["tiny_notes"]["icon"], "icons/tiny_notes.png")
            self.assertEqual(badges["plain"]["icon"], "monogram")
            self.assertEqual(badges["pixel-forge"]["label"], "Pixel Forge")
            self.assertEqual(badges["pixel-forge"]["message"], "sprite editor")
            self.assertEqual(badges["pixel-forge"]["url"], "https://github.com/demo/pixel-forge")
            self.assertTrue((Path(tmp) / "icons" / "pixel-forge.svg").is_file())
            self.assertEqual(config.load(path), cfg)
        # Only one API call; everything else goes to raw.githubusercontent.com.
        self.assertEqual(sum(1 for u in fake.calls if "api.github.com" in u), 1)
        self.assertTrue(all(u.startswith("https://") for u in fake.calls))

    def test_group_by_language_and_forks(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("badge_shelf.net.http_get", FakeNet()):
            cfg = scan.scan("demo", Path(tmp) / "s.json", include_forks=True, include_archived=True,
                            group_by="language", fetch_icons=False, log=lambda *_: None)
        titles = [g["title"] for g in cfg["groups"]]
        self.assertEqual(titles, ["Python", "Rust", "Other"])
        ids = [b["id"] for b in config.all_badges(cfg)]
        self.assertIn("forked-thing", ids)
        self.assertIn("old", ids)
        self.assertNotIn("demo", ids)

    def test_errors(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("badge_shelf.net.http_get", FakeNet()):
            with self.assertRaises(scan.ScanError):
                scan.scan("ghost", Path(tmp) / "s.json", log=lambda *_: None)
            with self.assertRaises(scan.ScanError) as ctx:
                scan.scan("limited", Path(tmp) / "s.json", log=lambda *_: None)
            self.assertIn("rate limit", str(ctx.exception))
            with self.assertRaises(scan.ScanError):
                scan.list_repos("bad/name")

    def test_cli_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("badge_shelf.net.http_get", FakeNet()):
            path = Path(tmp) / "s.json"
            path.write_text("{}", encoding="utf-8")
            with quiet():
                self.assertEqual(cli.main(["scan", "demo", "-o", str(path)]), 2)
            self.assertEqual(path.read_text(encoding="utf-8"), "{}")


if __name__ == "__main__":
    unittest.main()

import contextlib
import io
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from badge_shelf import build, cli, config, snippet

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "demo.json"


def quiet():
    stack = contextlib.ExitStack()
    stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
    stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
    return stack


class SnippetTest(unittest.TestCase):
    def setUp(self):
        self.cfg = config.load(EXAMPLE)

    def test_html_snippet(self):
        s = snippet.render(self.cfg)
        self.assertTrue(s.startswith(snippet.START))
        self.assertTrue(s.rstrip().endswith(snippet.END))
        self.assertIn("#### Apps and tools", s)
        self.assertIn('<a href="https://github.com/your-name/pixel-forge"><img src="assets/badges/pixel-forge.svg" '
                      'height="28" alt="Pixel Forge: sprite editor"></a>', s)
        self.assertIn('<img src="assets/banner.svg" width="100%"', s)
        self.assertNotIn("old-dotfiles", s)          # disabled badge
        self.assertNotIn("#### Archive", s)          # group with nothing enabled

    def test_markdown_snippet(self):
        self.cfg["style"] = "markdown"
        s = snippet.render(self.cfg)
        self.assertIn("[![Pixel Forge: sprite editor](assets/badges/pixel-forge.svg)]"
                      "(https://github.com/your-name/pixel-forge)", s)

    def test_snippet_escapes_text(self):
        self.cfg["groups"][0]["title"] = "<b>Tools</b>"
        self.cfg["groups"][0]["badges"][0]["label"] = 'Say "hi" <now>'
        s = snippet.render(self.cfg)
        self.assertIn("#### &lt;b&gt;Tools&lt;/b&gt;", s)
        self.assertIn('alt="Say &quot;hi&quot; &lt;now&gt;: sprite editor"', s)
        self.cfg["style"] = "markdown"
        self.cfg["groups"][0]["badges"][0]["label"] = "a]b"
        self.assertIn(r"![a\]b: sprite editor]", snippet.render(self.cfg))

    def test_splice(self):
        readme = f"# Hi\n\n{snippet.START}\nold\n{snippet.END}\n\nbye\n"
        out = snippet.splice(readme, snippet.render(self.cfg))
        self.assertTrue(out.startswith("# Hi\n\n<!-- badge-shelf:start -->"))
        self.assertTrue(out.endswith("<!-- badge-shelf:end -->\n\nbye\n"))
        self.assertNotIn("\nold\n", out)
        with self.assertRaises(ValueError):
            snippet.splice("# no markers", "x")

    def test_preview_page_escapes(self):
        self.cfg["intro"] = "<script>x</script>"
        page = snippet.preview_page(self.cfg)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)


class BuildTest(unittest.TestCase):
    def test_render_and_write(self):
        cfg = config.load(EXAMPLE)
        r = build.render(cfg, EXAMPLE.parent)
        self.assertEqual(r.warnings, [])
        self.assertEqual(len(r.badges), 6)
        for text in r.badges.values():
            ET.fromstring(text)
        ET.fromstring(r.banner)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            stale = out / "assets" / "badges" / "stale.svg"
            stale.parent.mkdir(parents=True)
            stale.write_text("<svg/>")
            keep = out / "assets" / "badges" / "notes.txt"
            keep.write_text("mine")
            written = build.write(r, out, cfg["asset_dir"])
            self.assertFalse(stale.exists())
            self.assertTrue(keep.exists())
            root = out.resolve()
            for p in written:
                self.assertTrue(p == root or root in p.resolve().parents, p)
            self.assertTrue((out / "snippet.md").is_file())
            self.assertTrue((out / "preview.html").is_file())
            self.assertTrue((out / "assets" / "badges" / "pixel-forge.svg").is_file())
        names = zipfile.ZipFile(io.BytesIO(build.zip_bytes(r))).namelist()
        self.assertIn("assets/banner.svg", names)
        self.assertIn("snippet.md", names)

    def test_inside_refuses_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                build.inside(Path(tmp), "../x")
            self.assertEqual(build.inside(Path(tmp), "a/b"), (Path(tmp) / "a" / "b").resolve())

    def test_cli_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            readme = Path(tmp) / "README.md"
            readme.write_text(f"top\n{snippet.START}\n{snippet.END}\n", encoding="utf-8")
            with quiet():
                code = cli.main(["build", str(EXAMPLE), "--out", str(Path(tmp) / "o"), "--theme", "ember",
                                 "--readme", str(readme)])
            self.assertEqual(code, 0)
            self.assertIn("pixel-forge.svg", readme.read_text(encoding="utf-8"))
            svg = (Path(tmp) / "o" / "assets" / "badges" / "moss-runner.svg").read_text(encoding="utf-8")
            self.assertIn("#1c1310", svg)
            with quiet():
                self.assertEqual(cli.main(["build", str(Path(tmp) / "missing.json")]), 2)
            with quiet():
                self.assertEqual(cli.main(["build", str(EXAMPLE), "--out", str(Path(tmp) / "a"), "--assets-only"]), 0)
            self.assertTrue((Path(tmp) / "a" / "assets" / "banner.svg").is_file())
            self.assertFalse((Path(tmp) / "a" / "snippet.md").exists())


if __name__ == "__main__":
    unittest.main()

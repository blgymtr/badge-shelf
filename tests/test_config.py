import json
import tempfile
import unittest
from pathlib import Path

from badge_shelf import config

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "demo.json"


class ConfigTest(unittest.TestCase):
    def test_round_trip(self):
        cfg = config.load(EXAMPLE)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sub" / "shelf.json"
            config.save(cfg, p)
            again = config.load(p)
            self.assertEqual(cfg, again)
            self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["version"], 1)
            config.save(again, p)
            self.assertEqual(config.load(p), cfg)

    def test_defaults_are_filled(self):
        cfg = config.normalise({"groups": [{"title": "A", "badges": [{"id": "My Repo!", "label": "x"}]}]})
        b = cfg["groups"][0]["badges"][0]
        self.assertEqual(b["id"], "my-repo")
        self.assertEqual(b["icon"], "monogram")
        self.assertTrue(b["enabled"])
        self.assertEqual(cfg["theme"], "shelf")
        self.assertEqual(cfg["asset_dir"], "assets")

    def test_rejections(self):
        bad = [
            {"version": 99},
            {"theme": "neon"},
            {"style": "rst"},
            {"asset_dir": "../outside"},
            {"asset_dir": "/abs"},
            {"asset_dir": "C:/abs"},
            {"groups": [{"badges": [{"id": "a"}, {"id": "a"}]}]},
            {"groups": [{"badges": [{"id": "a", "url": "javascript:alert(1)"}]}]},
            {"groups": [{"badges": [{"id": "a", "icon": "../../secret.png"}]}]},
            {"groups": [{"badges": [{"id": "a", "label": 5}]}]},
            "not an object",
        ]
        for raw in bad:
            with self.assertRaises(config.ConfigError, msg=repr(raw)):
                config.normalise(raw)

    def test_slug(self):
        self.assertEqual(config.slug("../../evil"), "evil")
        self.assertEqual(config.slug("Hello World"), "hello-world")
        self.assertEqual(config.slug("!!!"), "badge")

    def test_missing_and_broken_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(config.ConfigError):
                config.load(Path(tmp) / "nope.json")
            p = Path(tmp) / "broken.json"
            p.write_text("{", encoding="utf-8")
            with self.assertRaises(config.ConfigError):
                config.load(p)


if __name__ == "__main__":
    unittest.main()

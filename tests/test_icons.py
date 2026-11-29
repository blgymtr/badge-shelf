import base64
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from badge_shelf import build, config, icons

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"><rect width="8" height="8"/></svg>'


class SniffTest(unittest.TestCase):
    def test_sniff(self):
        self.assertEqual(icons.sniff(PNG_1PX), "image/png")
        self.assertEqual(icons.sniff(SVG), "image/svg+xml")
        self.assertEqual(icons.sniff(b'<?xml version="1.0"?>\n' + SVG), "image/svg+xml")
        self.assertEqual(icons.sniff(b"\xff\xd8\xff\xe0rest"), "image/jpeg")
        self.assertIsNone(icons.sniff(b"<html><body>404</body></html>"))
        self.assertIsNone(icons.sniff(b""))

    def test_small_icons_embed_as_is(self):
        warnings = []
        uri = icons.to_data_uri(PNG_1PX, "x", warnings.append)
        self.assertTrue(uri.startswith("data:image/png;base64,"))
        self.assertEqual(warnings, [])
        self.assertTrue(icons.to_data_uri(SVG, "x", warnings.append).startswith("data:image/svg+xml;base64,"))

    def test_big_png_without_pillow_warns(self):
        big = PNG_1PX + b"\0" * 30_000
        warnings = []
        with mock.patch.object(icons, "_pillow", return_value=None):
            uri = icons.to_data_uri(big, "big", warnings.append)
        self.assertTrue(uri.startswith("data:image/png;base64,"))
        self.assertEqual(len(warnings), 1)
        self.assertIn("Pillow", warnings[0])

    def test_garbage_and_huge_files_are_refused(self):
        warnings = []
        self.assertIsNone(icons.to_data_uri(b"not an image", "g", warnings.append))
        huge = b"\x89PNG\r\n\x1a\n" + b"0" * (icons.MAX_ICON_BYTES + 1)
        self.assertIsNone(icons.to_data_uri(huge, "h", warnings.append))
        self.assertEqual(len(warnings), 2)


class IconFallbackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        (self.base / "icons").mkdir()
        (self.base / "icons" / "ok.png").write_bytes(PNG_1PX)
        (self.base / "icons" / "bad.png").write_bytes(b"this is text")

    def tearDown(self):
        self.tmp.cleanup()

    def uri(self, icon):
        warnings = []
        b = config.new_badge("demo", "Demo App", "x", icon=icon)
        return build.icon_uri(b, self.base, warnings.append), warnings

    def test_local_file(self):
        uri, w = self.uri("icons/ok.png")
        self.assertTrue(uri.startswith("data:image/png"))
        self.assertEqual(w, [])

    def test_missing_or_broken_file_falls_back_to_monogram(self):
        for icon in ("icons/missing.png", "icons/bad.png"):
            uri, w = self.uri(icon)
            self.assertTrue(uri.startswith("data:image/svg+xml"), icon)
            self.assertIn(b">DA<", base64.b64decode(uri.split(",", 1)[1]))
            self.assertEqual(len(w), 1)

    def test_path_outside_project_is_refused(self):
        uri, w = self.uri("../../etc/passwd")
        self.assertTrue(uri.startswith("data:image/svg+xml"))
        self.assertIn("outside", w[0])

    def test_none_and_monogram(self):
        self.assertEqual(self.uri("none"), (None, []))
        self.assertTrue(self.uri("monogram")[0].startswith("data:image/svg+xml"))

    def test_remote_icon_uses_http_helper(self):
        with mock.patch("badge_shelf.net.http_get", return_value=(404, b"", {})):
            uri, w = self.uri("https://example.invalid/missing-icon.png")
        self.assertTrue(uri.startswith("data:image/svg+xml"))
        self.assertIn("404", w[0])


if __name__ == "__main__":
    unittest.main()

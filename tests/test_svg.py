import base64
import unittest
import xml.etree.ElementTree as ET

from badge_shelf import svg, themes

NS = "{http://www.w3.org/2000/svg}"
THEME = themes.resolve("shelf")


def parse(text):
    return ET.fromstring(text)


class BadgeTest(unittest.TestCase):
    def test_valid_svg_with_geometry(self):
        root = parse(svg.badge("Cutven", "video editor", THEME, "data:image/png;base64,AAAA"))
        self.assertEqual(root.tag, NS + "svg")
        self.assertEqual(root.get("width"), "219")
        self.assertEqual(root.get("height"), "28")
        rects = root.findall(NS + "rect")
        self.assertEqual(rects[0].get("width"), "98")
        self.assertEqual(rects[0].get("fill"), "#121212")
        texts = root.findall(NS + "text")
        self.assertEqual([t.text for t in texts], ["CUTVEN", "VIDEO EDITOR"])
        self.assertEqual(texts[0].get("x"), "35")
        self.assertIsNotNone(root.find(NS + "image"))

    def test_without_icon_and_without_message(self):
        root = parse(svg.badge("tool", "", THEME))
        self.assertIsNone(root.find(NS + "image"))
        self.assertEqual(len(root.findall(NS + "rect")), 1)
        self.assertEqual(root.findall(NS + "text")[0].get("x"), "12")

    def test_case_is_kept_when_asked(self):
        root = parse(svg.badge("MixedCase", "words", THEME, uppercase=False))
        self.assertEqual(root.findall(NS + "text")[0].text, "MixedCase")

    def test_escapes_user_text(self):
        evil = '<script>alert(1)</script> & "quotes" \x01'
        text = svg.badge(evil, evil, THEME, 'data:x" onload="alert(1)')
        root = parse(text)  # must still be well-formed XML
        self.assertNotIn("<script", text)
        self.assertEqual(root.findall(NS + "text")[0].text, evil.upper().replace("\x01", "").strip())
        self.assertEqual(root.find(NS + "image").get("href"), 'data:x" onload="alert(1)')
        self.assertIsNone(root.find(NS + "image").get("onload"))

    def test_rounded_uses_clip_path(self):
        root = parse(svg.badge("a", "b", THEME, rounded=True))
        self.assertIsNotNone(root.find(NS + "clipPath"))

    def test_every_theme_renders(self):
        for name in themes.THEMES:
            parse(svg.badge("x", "y", themes.resolve(name)))
            parse(svg.banner("Name", "tag & line", themes.resolve(name)))


class BannerAndMonogramTest(unittest.TestCase):
    def test_banner(self):
        root = parse(svg.banner("octo<cat>", "tools & games", THEME))
        self.assertEqual(root.get("width"), "1200")
        texts = [t.text for t in root.iter(NS + "text")]
        self.assertEqual(texts, ["octo<cat>", "tools & games"])

    def test_monogram(self):
        root = parse(svg.monogram("badge-shelf"))
        self.assertEqual(root.get("width"), "128")
        self.assertEqual(root.find(NS + "text").text, "BS")
        self.assertEqual(svg.initials("cutven"), "CU")
        self.assertEqual(svg.initials("badgeShelf"), "BS")
        self.assertEqual(svg.initials("!!!"), "?")

    def test_data_uri(self):
        uri = svg.data_uri("image/png", b"abc")
        self.assertEqual(uri, "data:image/png;base64," + base64.b64encode(b"abc").decode())


class ThemeTest(unittest.TestCase):
    def test_custom_theme_validates_colors(self):
        t = themes.resolve({"base": "ocean", "label_bg": "#000000"})
        self.assertEqual(t["label_bg"], "#000000")
        self.assertEqual(t["message_bg"], themes.THEMES["ocean"]["message_bg"])
        with self.assertRaises(themes.ThemeError):
            themes.resolve({"label_bg": 'red" onload="x'})
        with self.assertRaises(themes.ThemeError):
            themes.resolve("nope")
        with self.assertRaises(themes.ThemeError):
            themes.resolve({"bogus": "#fff"})


if __name__ == "__main__":
    unittest.main()

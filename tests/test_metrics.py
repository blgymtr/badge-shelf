import unittest

from badge_shelf import metrics


class WidthTableTest(unittest.TestCase):
    def test_table_covers_printable_ascii(self):
        for cp in range(0x20, 0x7F):
            self.assertGreater(metrics.char_width(chr(cp)), 0, chr(cp))
        self.assertGreater(metrics.known_chars(), 600)

    def test_known_values(self):
        # Hinted Verdana Bold 10 px advances.
        self.assertEqual(metrics.char_width("C"), 7)
        self.assertEqual(metrics.char_width("I"), 5)
        self.assertEqual(metrics.char_width(" "), 3)
        self.assertEqual(metrics.text_width("CUTVEN", 0), 45)

    def test_letter_spacing(self):
        self.assertAlmostEqual(metrics.text_width("CUTVEN"), 45 + 1.2 * 5)
        self.assertEqual(metrics.text_width(""), 0)
        self.assertEqual(metrics.text_width("A", 5), metrics.char_width("A"))

    def test_wide_letters_are_wider(self):
        self.assertGreater(metrics.char_width("W"), metrics.char_width("I"))
        self.assertGreater(metrics.char_width("M"), metrics.char_width("l"))

    def test_non_latin_and_fallback(self):
        self.assertGreater(metrics.char_width("Ö"), 0)   # Ö
        self.assertGreater(metrics.char_width("Ж"), 0)   # Cyrillic Zhe
        self.assertEqual(metrics.char_width("一"), 10.0)  # CJK: full width
        self.assertEqual(metrics.char_width("́"), 0.0)   # combining accent
        self.assertGreater(metrics.char_width("\U0001F600"), 0)


if __name__ == "__main__":
    unittest.main()

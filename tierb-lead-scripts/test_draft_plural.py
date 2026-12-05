"""Unit tests for the draft.py plural fix (Dec 5, 2026): nouns ending in
's' take 'es' (class -> classes), not a bare 's' (classs)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draft import plural_en, build


class TestPluralEn(unittest.TestCase):
    def test_class(self):
        self.assertEqual(plural_en("class"), "classes")

    def test_regular(self):
        self.assertEqual(plural_en("visit"), "visits")
        self.assertEqual(plural_en("appointment"), "appointments")
        self.assertEqual(plural_en("table"), "tables")
        self.assertEqual(plural_en("booking"), "bookings")

    def test_education_draft_no_classs(self):
        c = {"name": "Mosaic Art Studio", "vertical": "education",
             "website": "https://example.com", "channel": "whatsapp",
             "has_booking": True}
        draft, lang, gap = build(c, channel="whatsapp", variant="A", lang="en")
        self.assertIn("classes", draft)
        self.assertNotIn("classs", draft)


if __name__ == "__main__":
    unittest.main()

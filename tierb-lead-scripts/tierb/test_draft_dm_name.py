"""Unit tests for the draft.py DM-name guard (Dec 5, 2026): a scraped word
("Google", "Cart", "Enter", "Like", "Hong") must never become a greeting.
Regression: Hong Kong send, row 6629 Ball3shop Sports drafted "Hi Google,"
because the CRM DM name held the platform name."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draft import valid_dm_name, build


class TestValidDmName(unittest.TestCase):
    def test_blocklist_words(self):
        for bad in ("Google", "Cart", "Enter", "Like", "Facebook",
                    "WhatsApp", "Menu", "Checkout", "Subscribe"):
            self.assertFalse(valid_dm_name(bad, "Some Business"),
                             f"{bad} should be rejected")

    def test_blocklist_inside_phrase(self):
        self.assertFalse(valid_dm_name("Google Maps", "Some Business"))
        self.assertFalse(valid_dm_name("Enter Here", "Some Business"))

    def test_business_name_prefix(self):
        self.assertFalse(valid_dm_name("Hong", "Hong Kong Canine"))
        self.assertFalse(valid_dm_name("Hong Kong", "Hong Kong Canine"))
        self.assertFalse(valid_dm_name("Singapore", "Singapore Photographer"))

    def test_empty(self):
        self.assertFalse(valid_dm_name("", "Some Business"))
        self.assertFalse(valid_dm_name(None, "Some Business"))
        self.assertFalse(valid_dm_name("   ", "Some Business"))

    def test_real_names(self):
        self.assertTrue(valid_dm_name("Dr. Leung", "Hong Kong Sports Clinic"))
        self.assertTrue(valid_dm_name("Dr. Hong", "Hong Kong Canine"))
        self.assertTrue(valid_dm_name("Sarah", "Bloom Nails"))
        self.assertTrue(valid_dm_name("Liam", "Ental Singapore"))
        self.assertTrue(valid_dm_name("Maisie", "Bloom Nails"))


class TestBuildGreeting(unittest.TestCase):
    def _candidate(self, name, dm_name):
        return {"name": name, "vertical": "retail",
                "website": "https://example.com", "channel": "whatsapp",
                "dm_name": dm_name, "has_booking": False}

    def test_google_dm_falls_back_to_team(self):
        draft, lang, gap = build(self._candidate("Ball3shop Sports", "Google"),
                                 channel="whatsapp", variant="A", lang="en")
        self.assertTrue(draft.startswith("Hi team at Ball3shop Sports,"))
        self.assertNotIn("Hi Google", draft)

    def test_cart_dm_falls_back_to_team(self):
        draft, lang, gap = build(self._candidate("Green Strike International", "Cart"),
                                 channel="whatsapp", variant="B", lang="en")
        self.assertTrue(draft.startswith("Hi team at Green Strike International,"))
        self.assertNotIn("Hi Cart", draft)

    def test_real_dm_kept(self):
        draft, lang, gap = build(self._candidate("Hong Kong Sports Clinic", "Dr. Leung"),
                                 channel="whatsapp", variant="A", lang="en")
        self.assertTrue(draft.startswith("Hi Dr. Leung,"))


if __name__ == "__main__":
    unittest.main()

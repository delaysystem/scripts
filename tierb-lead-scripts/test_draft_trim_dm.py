"""Unit tests for the draft.py word-count trim guard (Dec 7, 2026): the
trim loop must not chop the business name when the name is not in the
draft. Regression: Cartagena run, "Cartagena English Speaking Dentist"
(DM greeting "Hola Dr. Rodriguez,") produced a 65-word Spanish draft;
the loop trimmed the name word by word down to "Cartagena" without ever
shortening the draft, and "Cartagena" reached the CRM as name_clean.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draft import build


class TestTrimKeepsNameWhenDmGreeting(unittest.TestCase):
    def _candidate(self):
        # Mirrors the Cartagena dentist: dental, DM greeting, has booking,
        # two listed services -> 65-word Spanish draft, variant B.
        return {"name": "Cartagena English Speaking Dentist",
                "vertical": "dental",
                "website": "http://cartagenaenglishspeakingdentist.com/",
                "channel": "whatsapp", "dm_name": "Dr. Rodriguez",
                "has_booking": True,
                "services": [["whitening", "blanqueamiento"],
                             ["veneers", "carillas"]],
                "site": {}}

    def test_dm_greeting_name_not_chopped(self):
        c = self._candidate()
        draft, lang, gap = build(c, channel="whatsapp", variant="B",
                                 lang="es")
        self.assertEqual(len(draft.split()), 65)
        self.assertEqual(c["name_clean"],
                         "Cartagena English Speaking Dentist")
        self.assertTrue(draft.startswith("Hola Dr. Rodriguez,"))

    def test_team_greeting_name_still_trims(self):
        # Same lead without a DM name: the name IS in the draft, so the
        # trim loop may shorten it to get under 65 words.
        c = self._candidate()
        c["dm_name"] = ""
        draft, lang, gap = build(c, channel="whatsapp", variant="B",
                                 lang="es")
        self.assertLess(len(draft.split()), 65)
        self.assertIn(c["name_clean"], draft)


if __name__ == "__main__":
    unittest.main()

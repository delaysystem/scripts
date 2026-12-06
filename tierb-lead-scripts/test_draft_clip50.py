#!/usr/bin/env python3
"""Unit tests for the clip length change (Dec 5, 2026, Joe: "change it to
50 second clip"): new drafts name a 50 second clip, not a 45-second one,
in both English ("50 second clip", no hyphen) and Spanish
("clip de 50 segundos"). Covers Touch #1, Touch #2, and Touch #3, and
the check() guard that requires the draft to name the clip.
Run: python3 test_draft_clip50.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draft import build, build_followup, check


def _cand(lang="en"):
    # English: a Singapore lead (English by country rule). Spanish: a
    # Mexico lead (Spanish by country rule); the Spanish clip wording is
    # the same clip, so it must name 50 seconds too.
    if lang == "es":
        return {"name": "Alpha Salon", "vertical": "salon",
                "country": "MX", "lang": lang,
                "address": {"country": "MX"},
                "site": {"fetch": "ok", "english_ratio": 0.1,
                         "has_booking": False, "has_whatsapp": False,
                         "has_ai_chatbot": False, "strong_booking": False},
                "phone": "+526641234567", "dm": "", "services": [],
                "gaps": ["ai_agent_gap"]}
    return {"name": "Alpha Salon", "vertical": "salon",
            "country": "SG", "lang": lang,
            "address": {"country": "SG"},
            "site": {"fetch": "ok", "english_ratio": 1.0,
                     "has_booking": False, "has_whatsapp": False,
                     "has_ai_chatbot": False, "strong_booking": False},
            "phone": "+6581234567", "dm": "", "services": [],
            "gaps": ["ai_agent_gap"]}


class TestClip50(unittest.TestCase):
    def test_touch1_english_names_50_second_clip(self):
        draft, lang, _ = build(_cand("en"), channel="WhatsApp")
        self.assertIn("50 second clip", draft)
        self.assertNotIn("45-second", draft)
        self.assertNotIn("45 second", draft)

    def test_touch1_spanish_names_50_second_clip(self):
        draft, lang, _ = build(_cand("es"), channel="WhatsApp")
        self.assertIn("clip de 50 segundos", draft)
        self.assertNotIn("45 segundos", draft)

    def test_touch1_variant_b_english(self):
        draft, lang, _ = build(_cand("en"), channel="WhatsApp", variant="B")
        self.assertIn("50 second clip", draft)
        self.assertNotIn("45-second", draft)

    def test_touch2_names_50_second_clip(self):
        draft, lang = build_followup(_cand("en"), 2, channel="WhatsApp")
        self.assertIn("50 second clip", draft)
        self.assertNotIn("45-second", draft)

    def test_touch3_names_50_second_clip(self):
        draft, lang = build_followup(_cand("en"), 3, channel="WhatsApp")
        self.assertIn("50 second clip", draft)
        self.assertNotIn("45-second", draft)

    def test_check_requires_50_second_clip(self):
        # The guard accepts a draft naming the 50 second clip and
        # rejects one that names no clip at all.
        good = build(_cand("en"), channel="WhatsApp")[0]
        self.assertNotIn("CTA does not name what the clip shows", check(good))
        bad = "Hi team at Alpha Salon, no clip here. Maximo"
        self.assertIn("CTA does not name what the clip shows", check(bad))


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Unit tests for the Dec 3, 2026 Abu Dhabi-run fixes:
  (1) extract_dm_name rejects specialty/role/chrome words as DM names
      ("Dr. Specialist", "Phone", "Visa", ...) and checks every part of
      the match, not just the last word.
  (2) draft.build() takes a lang override so the language-fix step can
      regenerate a non-English draft in an English run.

Run: python3 test_dm_name_and_lang.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gapcheck import extract_dm_name
from draft import build


def test_dm_junk_rejected():
    junk_texts = [
        "Meet Dr. Specialist at our clinic",
        "Dr. Cosmetic Surgery Center",
        "Dr. Founder of the practice",
        "Dr. Animals Hospital",
        "Dr. Chief Medical Officer",
        "Dr. Head of Department",
        "Dr. Dermatologist on staff",
        "Dr. Implantology expert",
        "Dr. Aesthetic Medicine",
        "Dr. Dr. Smith",
        "Contact Phone for appointments",
        "Owner Visa services available",
        "Manager Number for bookings",
        "Contact our Facebook page",
        "Join our team today",
        "Licensed practitioner on site",
        "Fees and WhatsApp us",
        "View our gallery",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_real_names_kept():
    assert extract_dm_name("Meet Dr. Martinez at the clinic", "", "") == "Dr. Martinez"
    assert extract_dm_name("Dr. Carlos Ruiz Dental Clinic", "", "") == "Dr. Ruiz"
    assert extract_dm_name("Owner: Sarah runs the salon", "", "") == "Sarah"
    assert extract_dm_name("Meet Dr. Dina Sabih, orthodontist", "", "") == "Dr. Sabih"
    assert extract_dm_name("Founder John Smith", "", "") == "John"
    assert extract_dm_name("Dr. José Bernés", "", "") == "Dr. Bernés"


def test_build_lang_override():
    row = {
        "name": "C House Lounge Cafe",
        "vertical": "restaurant",
        "phone": "+97126411777",
        "address": {"country": "AE"},
        "services": [],
        "gaps": ["ai_agent_gap"],
        "site": {"fetch": "ok", "english_ratio": 0.35,
                 "has_ai_chatbot": False, "strong_booking": False},
    }
    draft_es, lang_es, _ = build(row, channel="whatsapp", variant="A")
    assert lang_es == "es", lang_es
    assert draft_es.startswith("Hola"), draft_es[:20]
    draft_en, lang_en, _ = build(row, channel="whatsapp", variant="A", lang="en")
    assert lang_en == "en", lang_en
    assert draft_en.startswith("Hi"), draft_en[:20]
    assert "Maximo" in draft_en
    assert len(draft_en.split()) < 65, len(draft_en.split())


def test_build_lang_default_unchanged():
    # Without lang, an English-ratio site still drafts English.
    row = {
        "name": "Test Dental",
        "vertical": "dental",
        "phone": "+97126661234",
        "address": {"country": "AE"},
        "services": [],
        "gaps": ["ai_agent_gap"],
        "site": {"fetch": "ok", "english_ratio": 0.9,
                 "has_ai_chatbot": False, "strong_booking": False},
    }
    draft, lang, _ = build(row, channel="whatsapp", variant="A")
    assert lang == "en" and draft.startswith("Hi"), (lang, draft[:20])


def test_variant_b_cta_is_a_statement():
    # Joe, Dec 4, 2026: variant B ("Reply YES and I'll send...") is a
    # statement, not a question, so it ends with a period. Variant A
    # ("Want me to send...?") stays a question. Both languages.
    row_en = {
        "name": "Test Dental",
        "vertical": "dental",
        "phone": "+97126661234",
        "address": {"country": "AE"},
        "services": [],
        "gaps": ["ai_agent_gap"],
        "site": {"fetch": "ok", "english_ratio": 0.9,
                 "has_ai_chatbot": False, "strong_booking": False},
    }
    draft_b, _, _ = build(row_en, channel="whatsapp", variant="B")
    assert "Reply YES and I'll send a 45-second clip of the assistant booking a visit. Maximo" in draft_b, draft_b[-80:]
    draft_a, _, _ = build(row_en, channel="whatsapp", variant="A")
    assert "Want me to send a 45-second clip of the assistant booking a visit? Maximo" in draft_a, draft_a[-80:]
    row_es = dict(row_en)
    row_es["address"] = {"country": "MX"}
    row_es["site"] = {"fetch": "ok", "english_ratio": 0.1,
                      "has_ai_chatbot": False, "strong_booking": False}
    draft_b_es, lang_es, _ = build(row_es, channel="whatsapp", variant="B")
    assert lang_es == "es"
    assert "Responda SÍ y le mando un clip de 45 segundos donde el asistente agenda una cita. Maximo" in draft_b_es, draft_b_es[-80:]
    draft_a_es, _, _ = build(row_es, channel="whatsapp", variant="A")
    assert "¿Le mando un clip de 45 segundos donde el asistente agenda una cita? Maximo" in draft_a_es, draft_a_es[-80:]


TESTS = [test_dm_junk_rejected, test_dm_real_names_kept,
         test_build_lang_override, test_build_lang_default_unchanged,
         test_variant_b_cta_is_a_statement]

if __name__ == "__main__":
    for t in TESTS:
        t()
        print("PASS %s" % t.__name__)
    print("%d/%d tests passed" % (len(TESTS), len(TESTS)))

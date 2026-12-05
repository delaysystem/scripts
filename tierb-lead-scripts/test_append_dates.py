#!/usr/bin/env python3
"""Unit tests for append.py run-date handling (fixed Dec 3, 2026, Abu Dhabi run).

The discovery date, follow-up date, AD stamp, and evidence/notes strings
were hardcoded to Dec 2, 2026, so a Dec 3 run would have stamped the wrong
dates on every row. They now derive from --date (default: today).

Run: python3 test_append_dates.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import append


def _fake_lead():
    return {
        "name": "Test Dental Abu Dhabi",
        "name_clean": "Test Dental Abu Dhabi",
        "website": "https://testdental.example",
        "vertical": "dental",
        "phone": "+97126661234",
        "score": 75,
        "gaps": ["ai_agent_gap"],
        "rating": 4.5,
        "reviews": 30,
        "draft": "Hi team at Test Dental Abu Dhabi, no AI assistant on WhatsApp. Maximo",
        "draft_variant": "A",
        "draft_channel": "whatsapp",
        "whatsapp_status": "candidate",
        "dm_name": "",
        "site": {"fetch": "ok", "strong_booking": False, "has_chat": False,
                 "has_ai_chatbot": False, "has_whatsapp": False,
                 "emails": [], "social": [], "english_ratio": 0.9},
        "services": [],
    }


def test_set_run_date():
    append.CITY = "Abu Dhabi"
    append.set_run_date("2026-12-03")
    assert append.DISC == "2026-12-03", append.DISC
    assert append.FU == "2026-12-06", append.FU  # +3 days
    assert append.RUN_LABEL == "Dec 3, 2026", append.RUN_LABEL
    assert append.AD == "ultra-marathon v1 - tier B Abu Dhabi (2026-12-03)", append.AD


def test_build_row_stamps_run_date():
    append.CITY = "Abu Dhabi"
    append.LOCATION = "Abu Dhabi, UAE"
    append.CHANNEL = "whatsapp"
    append.PLATFORM = "Abu Dhabi WhatsApp (Google Maps Ultra-Marathon)"
    append.set_run_date("2026-12-03")
    row = append.build_row(_fake_lead(), 4950)
    assert len(row) == 33, len(row)
    assert row[18] == "2026-12-03", row[18]  # S discovery date
    assert row[20] == "2026-12-06", row[20]  # U follow-up date
    assert row[26] == "2026-12-03", row[26]  # AA verified date
    assert row[29] == "ultra-marathon v1 - tier B Abu Dhabi (2026-12-03)", row[29]  # AD
    assert row[31] == "2026-12-03", row[31]  # AF
    assert "Dec 3, 2026" in row[11], row[11]  # L evidence
    assert "Dec 3, 2026" in row[25], row[25]  # Z notes
    assert "Dec 2, 2026" not in row[11] and "Dec 2, 2026" not in row[25]


def test_default_is_today_not_dec2():
    # A fresh import without --date must not stamp Dec 2 anymore.
    import importlib
    importlib.reload(append)
    assert append.DISC != "2026-12-02", append.DISC
    assert append.FU != "2026-12-05", append.FU


def test_build_row_landline_not_labelled_whatsapp():
    # Al Rayyan run, Dec 4, 2026: a landline-only lead kept for its email
    # was appended with AB "WhatsApp +97444...", a landline presented as a
    # WhatsApp number. AB must say Phone (landline) instead; a candidate or
    # confirmed MOBILE number still says WhatsApp.
    # Extended Dec 4, 2026 (Al Wakrah run): the landline label applies even
    # when gapcheck said "candidate" or "confirmed" (its has_whatsapp also
    # matches share buttons, and the Maps phone itself is a landline).
    lead = _fake_lead()
    lead["phone"] = "+97441473033"
    lead["whatsapp_status"] = "landline"
    lead["site"] = dict(lead["site"], emails=["info@example.com"])
    row = append.build_row(lead, 6061)
    assert row[27] == "Phone +97441473033 (landline)", row[27]  # AB
    lead["whatsapp_status"] = "candidate"
    row = append.build_row(lead, 6061)
    assert row[27] == "Phone +97441473033 (landline)", row[27]  # AB
    lead["whatsapp_status"] = "confirmed"
    row = append.build_row(lead, 6061)
    assert row[27] == "Phone +97441473033 (landline)", row[27]  # AB
    lead["phone"] = "+97455123456"
    lead["whatsapp_status"] = "candidate"
    row = append.build_row(lead, 6061)
    assert row[27] == "WhatsApp +97455123456", row[27]  # AB
    lead["whatsapp_status"] = "confirmed"
    row = append.build_row(lead, 6061)
    assert row[27] == "WhatsApp +97455123456", row[27]  # AB


TESTS = [test_set_run_date, test_build_row_stamps_run_date,
         test_default_is_today_not_dec2, test_build_row_landline_not_labelled_whatsapp]

if __name__ == "__main__":
    for t in TESTS:
        t()
        print("PASS %s" % t.__name__)
    print("%d/%d tests passed" % (len(TESTS), len(TESTS)))

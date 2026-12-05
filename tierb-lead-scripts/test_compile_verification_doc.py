#!/usr/bin/env python3
"""Unit tests for compile_verification_doc.py. Run: python3 test_compile_verification_doc.py

No pytest needed: plain asserts, one function per rule, exit code 1 on
the first failure so a broken guard cannot slip into a run.
"""

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compile_verification_doc as cvd


def test_digits_and_urls():
    assert cvd.digits_only("+52 1 662 123 0309") == "5216621230309"
    assert cvd.digits_only(None) == ""
    assert cvd.e164("+52 662 123 0309") == "+526621230309"
    assert cvd.e164("") == ""
    assert cvd.click_to_chat_url("+526621230309") == \
        "https://web.whatsapp.com/send?phone=526621230309"
    assert cvd.click_to_chat_url("") == ""


def test_mexican_mobile_form():
    # Mexican number: insert 1 after the 52 country code.
    assert cvd.mexican_mobile_form("+523221313891") == "+5213221313891"
    # Already in mobile form (13 digits): no second form.
    assert cvd.mexican_mobile_form("+5213221313891") == ""
    # US number: no second form.
    assert cvd.mexican_mobile_form("+12063229447") == ""
    assert cvd.mexican_mobile_form("") == ""


def test_parse_z_level():
    assert cvd.parse_z_level("Low 35") == ("Low", 35)
    assert cvd.parse_z_level("Medium 70") == ("Medium", 70)
    assert cvd.parse_z_level("High 100") == ("High", 100)
    assert cvd.parse_z_level("Low 20. WhatsApp Web check 2026-12-03: number NOT on WhatsApp.") == ("Low", 20)
    assert cvd.parse_z_level("Promoted to Tier A") == (None, None)
    assert cvd.parse_z_level("") == (None, None)
    assert cvd.parse_z_level(None) == (None, None)


def test_batches():
    leads = [{"row": i} for i in range(32)]
    parts = cvd.batches(leads, 15)
    assert [len(p) for p in parts] == [15, 15, 2]
    assert cvd.batches([], 15) == []


def _write(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def _synthetic_tierb(tmp):
    """A tiny fake city: 2 Low (1 removed by audit), 2 Medium, 1 no-phone, 1 landline."""
    slug = "testcity"
    _write(os.path.join(tmp, slug + "-low.json"), [
        {"row": 10, "name": "Low One", "website": "https://low1.example",
         "phone": "+526621111111", "score": 30},
        {"row": 11, "name": "Low Removed", "website": "https://removed.example",
         "phone": "+526622222222", "score": 20},
        {"row": 12, "name": "Low No Phone", "website": "https://nophone.example",
         "phone": "", "score": 25},
    ])
    _write(os.path.join(tmp, slug + "-sheet-rows.json"), [
        {"row": 20, "name": "Med One", "website": "https://med1.example",
         "ab": "WhatsApp +526623333333", "score": "70", "z": "Medium 70"},
        {"row": 21, "name": "Med Two", "website": "https://med2.example",
         "ab": "WhatsApp +526624444444", "score": "65", "z": "Medium 65"},
        {"row": 22, "name": "High One", "website": "https://high.example",
         "ab": "WhatsApp +526625555555", "score": "90", "z": "High 90"},
    ])
    _write(os.path.join(tmp, slug + "-drafts.json"), {
        "city": slug, "count": 6, "rows": [
            {"place_id": "p1", "phone": "+526621111111",
             "whatsapp_status": "candidate", "dm_name": "Dr. Lopez"},
            {"place_id": "p2", "phone": "+526623333333",
             "whatsapp_status": "confirmed", "dm_name": None},
            {"place_id": "p3", "phone": "+526624444444",
             "whatsapp_status": "landline", "dm_name": None},
        ]})
    _write(os.path.join(tmp, slug + "-audit-rows.json"), {
        "city": slug, "remove": [
            {"row": 11, "name": "Low Removed", "reason": "non-SMB"}]})
    return slug


def test_compile_leads_low_fallback_and_remove():
    with tempfile.TemporaryDirectory() as tmp:
        slug = _synthetic_tierb(tmp)
        leads, skipped = cvd.compile_leads(tmp, slug)
        rows = [r["row"] for r in leads]
        # Low 10 in, Low 11 removed by audit, Low 12 skipped (no phone),
        # Med 20 in, Med 21 skipped (landline), High 22 never in scope.
        assert rows == [10, 20], rows
        assert leads[0]["confidence"] == "Low"
        assert leads[0]["dm_name"] == "Dr. Lopez"  # joined from drafts by phone
        assert leads[1]["confidence"] == "Medium"
        assert leads[1]["whatsapp_status"] == "confirmed"
        assert [s[0] for s in skipped] == [12, 21], skipped


def test_compile_leads_promotion_preferred():
    with tempfile.TemporaryDirectory() as tmp:
        slug = _synthetic_tierb(tmp)
        _write(os.path.join(tmp, slug + "-promotion.json"), {
            "city": slug, "count": 1, "batches": 1, "rows": [
                {"row": 10, "city": slug, "name": "Low One",
                 "website": "https://low1.example", "phone": "+526621111111",
                 "place_id": "p1", "score": 30, "whatsapp_status": "candidate",
                 "site_has_whatsapp": False, "dm_name": "Dr. Lopez"}]})
        leads, skipped = cvd.compile_leads(tmp, slug)
        rows = [r["row"] for r in leads]
        assert rows == [10, 20], rows
        assert leads[0]["whatsapp_status"] == "candidate"


def test_render_doc_is_ai_ready():
    with tempfile.TemporaryDirectory() as tmp:
        slug = _synthetic_tierb(tmp)
        leads, skipped = cvd.compile_leads(tmp, slug)
        doc = cvd.render_doc(slug, "2026-12-03", leads, skipped)
        # Lead data is inline, with working click-to-chat URLs.
        assert "Low One" in doc and "Med One" in doc
        assert "https://web.whatsapp.com/send?phone=526621111111" in doc
        assert "https://web.whatsapp.com/send?phone=526623333333" in doc
        # Mexican mobile re-check form is given.
        assert "+5216621111111" in doc
        # Real BrowserOS tool names from the official docs.
        for tool in ("navigate_page", "take_snapshot", "get_page_content",
                     "search_dom", "handle_dialog", "new_page", "list_pages"):
            assert tool in doc, tool
        # Hard rules travel with the doc.
        assert "Never send a message to anyone" in doc
        assert "WhatsApp Web is logged in" in doc
        assert "chrome://browseros/mcp" in doc
        # Removed / out-of-scope rows never appear.
        assert "Low Removed" not in doc
        assert "High One" not in doc
        # Counts and batches are right: 2 leads, 1 batch.
        assert "2 leads to check, 1 batches" in doc
        assert "### Batch 1 (2 leads)" in doc
        # Skipped rows are listed with reasons, not silently dropped.
        assert "Low No Phone" in doc and "no phone number" in doc


def test_render_doc_saves_results_as_it_goes():
    with tempfile.TemporaryDirectory() as tmp:
        slug = _synthetic_tierb(tmp)
        leads, skipped = cvd.compile_leads(tmp, slug)
        doc = cvd.render_doc(slug, "2026-12-03", leads, skipped)
        # The doc tells the agent to write each batch to disk before the next.
        assert "Save results to disk as you go" in doc
        assert "verification-results/testcity-verification-results-2026-12-03.md" in doc
        assert "BEFORE opening the first number of the" in doc
        assert "never from scratch" in doc
        assert "A batch is not done until its rows are in the file" in doc


def test_landline_ab_skipped_despite_confirmed_status():
    # Al Wakrah run, Dec 4, 2026: row 6191 reached the doc as "confirmed"
    # with a landline AB phone (gapcheck "confirmed" also matches share
    # buttons). An AB field labelled "(landline)" skips the row even when
    # the drafts join says confirmed.
    with tempfile.TemporaryDirectory() as tmp:
        slug = _synthetic_tierb(tmp)
        sheet = json.load(open(os.path.join(tmp, slug + "-sheet-rows.json")))
        sheet.append({"row": 23, "name": "Med Landline AB",
                      "website": "https://medland.example",
                      "ab": "Phone +97440178352 (landline)", "score": "65",
                      "z": "Medium 65"})
        _write(os.path.join(tmp, slug + "-sheet-rows.json"), sheet)
        drafts = json.load(open(os.path.join(tmp, slug + "-drafts.json")))
        drafts["rows"].append({"place_id": "p4", "phone": "+97440178352",
                               "whatsapp_status": "confirmed",
                               "dm_name": None})
        _write(os.path.join(tmp, slug + "-drafts.json"), drafts)
        leads, skipped = cvd.compile_leads(tmp, slug)
        assert [r["row"] for r in leads] == [10, 20], leads
        assert 23 in [s[0] for s in skipped], skipped
        assert "landline" in [s[2] for s in skipped if s[0] == 23][0]


def test_no_medium_flag():
    with tempfile.TemporaryDirectory() as tmp:
        slug = _synthetic_tierb(tmp)
        leads, _ = cvd.compile_leads(tmp, slug, include_medium=False)
        assert [r["row"] for r in leads] == [10]


TESTS = [test_digits_and_urls, test_mexican_mobile_form,
         test_parse_z_level, test_batches,
         test_compile_leads_low_fallback_and_remove,
         test_compile_leads_promotion_preferred,
         test_render_doc_is_ai_ready, test_render_doc_saves_results_as_it_goes,
         test_landline_ab_skipped_despite_confirmed_status,
         test_no_medium_flag]

if __name__ == "__main__":
    for t in TESTS:
        t()
        print("PASS %s" % t.__name__)
    print("%d/%d tests passed" % (len(TESTS), len(TESTS)))

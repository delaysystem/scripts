#!/usr/bin/env python3
"""Unit tests for compile_send_doc.py. Run: python3 test_compile_send_doc.py"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compile_send_doc as csd


def row(name="Alpha Salon", website="https://alpha.example/", location="Abu Dhabi, UAE",
        score="75", draft="Hi team at Alpha Salon, test draft. Maximo",
        status="Not Contacted", verified="Verified",
        whatsapp="WhatsApp +971554360146", phone="Phone +971554360146",
        channel="WhatsApp", notes=""):
    """One synthetic sheet row (A:AG layout, indices as in compile_send_doc)."""
    v = [""] * 33
    v[1] = name
    v[2] = website
    v[4] = location
    v[14] = score
    v[16] = draft
    v[19] = status
    v[21] = verified
    v[25] = notes
    v[27] = whatsapp
    v[28] = phone
    v[32] = channel
    return v


def test_phone_parse():
    assert csd.ab_phone("WhatsApp +971554360146") == "+971554360146"
    assert csd.ab_phone("Phone +971 55 436 0146") == "+971 55 436 0146"
    assert csd.ab_phone("") == ""
    assert csd.digits_only("+971 55 436 0146") == "971554360146"
    assert csd.e164("+971554360146") == "+971554360146"
    assert csd.click_to_chat_url("+971554360146") == (
        "https://web.whatsapp.com/send?phone=971554360146")


def test_phone_prefers_mobile_over_landline():
    # Two numbers in one field: the mobile wins, never the landline.
    assert csd.ab_phone("Phone 02 641 4400, mobile 056 540 4950") == "056 540 4950"
    assert csd.ab_phone("Phone +97126414400, mobile +971565404950") == "+971565404950"
    assert csd.ab_phone("WhatsApp +971554360146, Phone +97126414400") == "+971554360146"


def test_local_number_is_skipped():
    # A local number has no country code; the compiler never guesses it.
    leads, skipped = csd.compile_leads(
        [row(whatsapp="Phone 02 641 4400, mobile 056 540 4950", phone="")],
        "abu-dhabi")
    assert len(leads) == 0
    assert len(skipped) == 1
    assert "not in international format" in skipped[0][2]
    # The same row with an international mobile is send-ready, mobile picked.
    leads, skipped = csd.compile_leads(
        [row(whatsapp="Phone +97126414400, mobile +971565404950", phone="")],
        "abu-dhabi")
    assert len(leads) == 1
    assert csd.e164(leads[0]["phone"]) == "+971565404950"


def test_city_match():
    assert csd.slugify("Abu Dhabi") == "abu dhabi"
    assert csd.slugify("abu-dhabi") == "abu dhabi"
    leads, _ = csd.compile_leads([row()], "abu-dhabi")
    assert len(leads) == 1
    leads, _ = csd.compile_leads([row()], "Abu Dhabi")
    assert len(leads) == 1
    leads, skipped = csd.compile_leads([row()], "dubai")
    assert len(leads) == 0 and len(skipped) == 0  # wrong city: not even skipped


def test_compile_leads_filters():
    good = row()
    cases = [
        ("contacted", row(status="Contacted"), "status"),
        ("tier B", row(verified="Automated check only"), "verification"),
        ("sms channel", row(channel="SMS"), "channel"),
        ("xxxxx draft", row(draft="XXXXX"), "draft"),
        ("empty draft", row(draft=""), "draft"),
        ("no phone", row(whatsapp="", phone=""), "phone"),
        ("link draft", row(draft="Hi, see https://x.example/ for more. Maximo"), "link"),
        ("long draft", row(draft=" ".join(["word"] * 66)), "words"),
    ]
    rows = [good] + [c[1] for c in cases]
    leads, skipped = csd.compile_leads(rows, "abu-dhabi")
    assert len(leads) == 1 and leads[0]["row"] == 2
    # Only draft/phone problems are listed as skipped. Status, verification
    # and channel drops are out of scope entirely, not skipped entries.
    assert len(skipped) == 5
    reasons = " ".join(s[2] for s in skipped)
    assert "no draft" in reasons
    assert "link" in reasons
    assert "66 words" in reasons
    assert "no phone" in reasons


def test_phone_fallback_ac():
    # AB empty but AC has the number: still send-ready, AC is the fallback.
    leads, _ = csd.compile_leads([row(whatsapp="")], "abu-dhabi")
    assert len(leads) == 1
    assert csd.e164(leads[0]["phone"]) == "+971554360146"


def test_batches():
    leads = [{"row": i} for i in range(1, 32)]
    parts = csd.batches(leads)
    assert [len(p) for p in parts] == [15, 15, 1]


def test_render_doc_has_no_ai_agent_check():
    # Joe, Dec 4, 2026: the AI-agent check is REMOVED. A sent WhatsApp
    # message cannot be deleted anyway, so there is no pre-send check
    # and no DELETED result. The doc must not contain the rule at all.
    leads, _ = csd.compile_leads([row()], "abu-dhabi")
    doc = csd.render_doc("abu-dhabi", "2026-12-04", leads, [])
    assert "DELETE IF AN AI AGENT IS DETECTED" not in doc
    assert "DELETED AI AGENT" not in doc
    assert "Clear the draft from column Q" not in doc
    assert "AI agent detected" not in doc
    assert "check for an AI agent" not in doc.lower()
    assert "SENT / NOT ON WHATSAPP / FAILED" in doc
    assert "abu-dhabi-send-results-2026-12-04.md" in doc
    assert "Save results to disk as you go" in doc
    assert "A batch is not done until its rows are in the file" in doc
    assert "Send the draft exactly as written" in doc
    assert "never send twice to the same number" in doc.lower()


def test_high_tierb_included_without_live_check():  # Joe, Dec 5, 2026:
    # a High-confidence lead needs no live check: the script already
    # confirmed its number is on WhatsApp. V "Automated check only"
    # with Z starting "High" reaches the send doc.
    leads, _ = csd.compile_leads(
        [row(verified="Automated check only", notes="High 95")], "abu-dhabi")
    assert len(leads) == 1 and leads[0]["row"] == 2
    assert csd.confidence_band("High 95") == "High"
    assert csd.confidence_band("Medium 70") == "Medium"
    assert csd.confidence_band("Low 35") == "Low"
    assert csd.confidence_band("Promoted to Tier A by live check") == ""
    assert csd.confidence_band("") == ""


def test_medium_low_tierb_excluded_without_live_check():
    # A Medium or Low lead that was not live-checked stays out until
    # its check runs. A Tier B row with no band in Z also stays out.
    leads, _ = csd.compile_leads(
        [row(verified="Automated check only", notes="Medium 70")], "abu-dhabi")
    assert len(leads) == 0
    leads, _ = csd.compile_leads(
        [row(verified="Automated check only", notes="Low 35")], "abu-dhabi")
    assert len(leads) == 0
    leads, _ = csd.compile_leads(
        [row(verified="Automated check only", notes="")], "abu-dhabi")
    assert len(leads) == 0


def test_verified_low_included():  # A Low lead that passed the live
    # check (V Verified, Z the promotion note) reaches the doc.
    leads, _ = csd.compile_leads(
        [row(verified="Verified",
             notes="Promoted to Tier A by live WhatsApp Web check 2026-12-05: number confirmed on WhatsApp.")],
        "abu-dhabi")
    assert len(leads) == 1 and leads[0]["row"] == 2


def test_render_doc_has_video_followup():  # Joe, Dec 5, 2026: when a lead
    # replies YES, the runner sends the category clip from
    # /home/saul/Comprez/tenant-base/wa-videos/ with the caption below.
    # The section is baked into the compiler so a regenerate keeps it.
    leads, _ = csd.compile_leads([row()], "abu-dhabi")
    doc = csd.render_doc("abu-dhabi", "2026-12-05", leads, [])
    assert "When a lead replies YES (send the video)" in doc
    assert "/home/saul/Comprez/tenant-base/wa-videos/" in doc
    assert "Free, without compromise" in doc
    assert "Here's the clip. A customer messages after hours." in doc
    assert "Never send a video from the wrong category" in doc
    assert "VIDEO SENT" in doc


def test_render_doc_carries_draft_verbatim():
    draft = "Hi team at Alpha Salon, you do not have an AI assistant. Maximo"
    leads, _ = csd.compile_leads([row(draft=draft)], "abu-dhabi")
    doc = csd.render_doc("abu-dhabi", "2026-12-04", leads, [])
    assert draft in doc
    assert "https://web.whatsapp.com/send?phone=971554360146" in doc
    assert "| 2 | Alpha Salon |" in doc
    assert "1 leads to send, 1 batches" in doc


def test_render_doc_escapes_pipe_in_draft():
    draft = "Hi team, option A | option B. Maximo"
    leads, _ = csd.compile_leads([row(draft=draft)], "abu-dhabi")
    doc = csd.render_doc("abu-dhabi", "2026-12-04", leads, [])
    assert "option A \\| option B" in doc



def test_ab_phone_strips_trailing_label_paren():
    # The AB field "Phone +85228666289 (landline)" used to match
    # "+85228666289 (" because the regex allows parens. A phone number
    # ends with a digit.
    assert csd.ab_phone("Phone +85228666289 (landline)") == "+85228666289"


def test_is_landline_number():
    assert csd.is_landline_number("+85228666289")      # HK landline, starts 2
    assert csd.is_landline_number("+85231234567")      # HK landline, starts 3
    assert not csd.is_landline_number("+85268220909")  # HK mobile, starts 6
    assert not csd.is_landline_number("+85255331936")  # HK mobile, starts 5
    assert csd.is_landline_number("+6565344843")       # SG landline, starts 6
    assert not csd.is_landline_number("+6589525058")   # SG mobile, starts 8
    assert csd.is_landline_number("+97126414400")      # UAE landline, starts 2
    assert not csd.is_landline_number("+971554360146") # UAE mobile, starts 5
    assert csd.is_landline_number("+97444123456")      # Qatar landline, starts 4
    assert csd.is_landline_number("+97480012345")      # Qatar toll-free
    assert not csd.is_landline_number("+97455123456")  # Qatar mobile, starts 5
    assert csd.is_landline_number("+97317123456")      # Bahrain landline, starts 1
    assert not csd.is_landline_number("+97333123456")  # Bahrain mobile, starts 3
    assert not csd.is_landline_number("+525512345678") # Mexico, unknown: never guess


def _row(**kw):
    r = [""] * 33
    r[csd.COL_NAME] = kw.get("name", "Test Business")
    r[csd.COL_LOCATION] = kw.get("location", "Hong Kong")
    r[csd.COL_VERIFIED] = kw.get("verified", "Verified")
    r[csd.COL_CHANNEL] = kw.get("channel", "WhatsApp")
    r[csd.COL_STATUS] = kw.get("status", "Not Contacted")
    r[csd.COL_DRAFT] = kw.get("draft", "Hi team, test draft. Maximo")
    r[csd.COL_WHATSAPP] = kw.get("ab", "")
    r[csd.COL_PHONE] = kw.get("ac", "")
    return r


def test_landline_only_lead_skipped():
    leads, skipped = csd.compile_leads(
        [_row(ab="Phone +85228666289 (landline)")], "hong-kong")
    assert leads == []
    assert len(skipped) == 1 and "landline" in skipped[0][2]


def test_landline_in_ab_mobile_in_ac_uses_mobile():
    leads, skipped = csd.compile_leads(
        [_row(ab="Phone +85228666289 (landline)",
              ac="WhatsApp +85268220909")], "hong-kong")
    assert len(leads) == 1
    assert leads[0]["phone"] == "+85268220909"
    assert skipped == []

TESTS = [test_phone_parse, test_phone_prefers_mobile_over_landline,
         test_local_number_is_skipped, test_city_match, test_compile_leads_filters,
         test_phone_fallback_ac, test_batches,
         test_render_doc_has_no_ai_agent_check,
         test_high_tierb_included_without_live_check,
         test_medium_low_tierb_excluded_without_live_check,
         test_verified_low_included,
         test_render_doc_has_video_followup,
         test_render_doc_carries_draft_verbatim,
         test_render_doc_escapes_pipe_in_draft,
         test_ab_phone_strips_trailing_label_paren,
         test_is_landline_number,
         test_landline_only_lead_skipped,
         test_landline_in_ab_mobile_in_ac_uses_mobile]


def main():
    failed = 0
    for t in TESTS:
        try:
            t()
            print("PASS %s" % t.__name__)
        except AssertionError as e:
            failed += 1
            print("FAIL %s: %s" % (t.__name__, e))
    print("%d/%d tests passed" % (len(TESTS) - failed, len(TESTS)))
    return 1 if failed else 0



if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Unit tests for the Manama run fixes (Dec 4, 2026):
- harvest.city_matches accepts Manama's Arabic locality (المنامة) and rejects
  other cities' Arabic localities.
- Bahrain landline filter (whatsapp_finder / gapcheck / append): +973
  numbers starting with 1 are landlines; 3/6 are mobiles. Bahrain
  toll-free (800 XXXX / +973 800 XXXX) is treated as a landline.
- whatsapp_finder.normalize_phone never fabricates a country prefix for a
  digit string that already carries one (973...).
Run: python3 test_bahrain_landline.py
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from harvest import city_matches
from whatsapp_finder import (is_bahrain_landline, is_bahrain_tollfree,
                             normalize_phone)
from gapcheck import (is_bahrain_landline as gc_is_bahrain_landline,
                      is_bahrain_tollfree as gc_is_bahrain_tollfree,
                      extract_dm_name)
from append import _is_bahrain_landline, whatsapp_number_for_ab

fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


# Manama Arabic locality accepted; other Arabic cities rejected.
check("manama arabic locality", city_matches("Manama", "المنامة", "المنامة"), True)
check("manama latin locality", city_matches("Manama", "Manama", "Manama"), True)
check("doha arabic rejected for manama", city_matches("Manama", "الدوحة", "الدوحة"), False)
check("rayyan arabic rejected for manama", city_matches("Manama", "الريان", "الريان"), False)
check("wakrah arabic rejected for manama", city_matches("Manama", "الوكرة", "الوكرة"), False)
check("sharjah arabic rejected for manama", city_matches("Manama", "الشارقة", "الشارقة"), False)

# Bahrain landline: +973 1xxx xxxx and local 1xxxxxxx.
for fn in (is_bahrain_landline, gc_is_bahrain_landline, _is_bahrain_landline):
    check(f"{fn.__module__} +9731 landline", fn("+973 1712 3456"), True)
    check(f"{fn.__module__} local 1 landline", fn("17123456"), True)
    check(f"{fn.__module__} +9733 mobile", fn("+973 3312 3456"), False)
    check(f"{fn.__module__} +9736 mobile", fn("+973 6612 3456"), False)
    check(f"{fn.__module__} local 3 mobile", fn("33123456"), False)
    check(f"{fn.__module__} local 6 mobile", fn("66123456"), False)
    check(f"{fn.__module__} empty", fn(""), False)
    check(f"{fn.__module__} qatar mobile not bahrain landline", fn("+974 55123456"), False)

# Bahrain toll-free: 800 XXXX / +973 800 XXXX.
for fn in (is_bahrain_tollfree, gc_is_bahrain_tollfree, _is_bahrain_landline):
    check(f"{fn.__module__} +973800 tollfree", fn("+973 800 5566"), True)
    check(f"{fn.__module__} local 800 tollfree", fn("8005566"), True)
    check(f"{fn.__module__} mobile not tollfree", fn("+973 33123456"), False)

# normalize_phone: a 10-digit string starting with 973 is a short Bahrain
# number, not a local number missing its code; never prepend another prefix.
check("normalize 9738005566 empty", normalize_phone("+973 800 5566"), "")
check("normalize 97333123456 kept", normalize_phone("+973 3312 3456"), "97333123456")

# AB: a Bahrain landline Maps phone is labelled "Phone ... (landline)",
# never "WhatsApp ...", even when gapcheck said "confirmed".
ab, eff = whatsapp_number_for_ab("+973 1712 3456", "candidate", {})
check("ab bahrain landline label", ab, "Phone +973 1712 3456 (landline)")
check("ab bahrain landline status", eff, "landline")
ab, eff = whatsapp_number_for_ab("+973 3312 3456", "candidate", {})
check("ab bahrain mobile label", ab, "WhatsApp +973 3312 3456")
check("ab bahrain mobile status", eff, "candidate")

# Manama audit, Dec 4, 2026: the DM extractor greeted site-chrome words
# ("Hi Simplicity", "Hi Innovative", "Hi Enquiry"). All three are now
# blocklisted, so the extractor returns None for them.
check("dm Simplicity rejected",
      extract_dm_name("Contact Simplicity at Asteria Bahrain", "", ""), None)
check("dm Innovative rejected",
      extract_dm_name("Innovative design by Fermob Bahrain", "", ""), None)
check("dm Enquiry rejected",
      extract_dm_name("Contact Enquiry for reservations", "", ""), None)
check("dm real name still works",
      extract_dm_name("Meet Dr. Martinez at the clinic", "", ""), "Dr. Martinez")

# Manama run, Dec 4, 2026: a wa.me link carrying a landline number does
# NOT confirm WhatsApp. Three sites link a +973 1... landline on wa.me
# (American Mission Hospital, Tadawi, Oasis Handmade Carpet Center), and
# gapcheck + the finder both called them "confirmed". The finder, the
# gapcheck score/status, and the AB builder must all treat them as landline.
import whatsapp_finder as wf
from gapcheck import score as gc_score


def _finder_with_site(html):
    old = wf.fetch_html
    wf.fetch_html = lambda url: html
    try:
        return wf.find_for_lead({"name": "Test", "place_id": "x",
                                 "phone": "+973 1367 1367",
                                 "website": "https://example.com"})
    finally:
        wf.fetch_html = old


r = _finder_with_site('<a href="https://wa.me/97313671367">WhatsApp</a>')
check("finder wa.me landline -> landline", r["confidence"], "landline")
check("finder wa.me landline no number", r["whatsapp_e164"], "")
r = _finder_with_site('<a href="https://wa.me/97333123456">WhatsApp</a>')
check("finder wa.me mobile -> confirmed", r["confidence"], "confirmed")
check("finder wa.me mobile number", r["whatsapp_e164"], "+97333123456")


def _site(wa_number):
    return {"has_ai_chatbot": False, "broken": False, "thin": False,
            "strong_booking": False, "weak_booking": False,
            "us_facing": False, "has_whatsapp": True,
            "whatsapp_number": wa_number, "emails": []}


pts, gaps = gc_score({"website": "https://example.com", "vertical": "clinic",
                      "reviews": 0}, _site("97313671367"))
check("gapcheck wa.me landline no whatsapp points", pts, 60)
check("gapcheck wa.me landline gap", "landline_phone" in gaps, True)
pts, gaps = gc_score({"website": "https://example.com", "vertical": "clinic",
                      "reviews": 0}, _site("97333123456"))
check("gapcheck wa.me mobile whatsapp points", pts, 75)
check("gapcheck wa.me mobile no landline gap", "landline_phone" in gaps, False)

ab, eff = whatsapp_number_for_ab(
    "+973 1367 1367", "confirmed",
    {"confidence": "confirmed", "whatsapp_e164": "+973 1367 1367"})
check("ab wa.me landline label", ab, "Phone +973 1367 1367 (landline)")
check("ab wa.me landline status", eff, "landline")

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("\nALL PASS")

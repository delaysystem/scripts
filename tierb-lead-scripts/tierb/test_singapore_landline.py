#!/usr/bin/env python3
"""Unit tests for the Singapore ultra-marathon fixes (Dec 5, 2026):
- Singapore landline filter (gapcheck / whatsapp_finder / append): +65
  numbers starting with 6 are landlines; 8/9 are mobiles.
- append._KNOWN_CCS includes 65 so Singapore numbers are recognised as
  international and normalize_phone never fabricates a prefix for them.
- whatsapp_finder.find_for_lead: the landline check now also covers Hong
  Kong and Singapore (the Hong Kong fix missed this spot: a +852 2...
  landline came back "candidate"). normalize_phone returns a +65 number
  as-is instead of prepending a fake +521.
Run: python3 test_singapore_landline.py
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gapcheck import is_singapore_landline as gc_is_sg, is_landline_number as gc_is_landline, whatsapp_status_for
from whatsapp_finder import (is_singapore_landline as wf_is_sg,
                             is_landline_number as wf_is_landline,
                             find_for_lead, normalize_phone)
from append import _is_singapore_landline as ap_is_sg, _is_landline_number as ap_is_landline

fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


# Singapore mobiles: +65 8/9 + 7 digits (10 digits total)
for num in ("+6581234567", "+6591234567", "81234567", "91234567"):
    check(f"mobile {num} is not a landline (gapcheck)", gc_is_sg(num), False)
    check(f"mobile {num} is not a landline (finder)", wf_is_sg(num), False)
    check(f"mobile {num} is not a landline (append)", ap_is_sg(num), False)

# Singapore landlines: +65 6 + 7 digits
for num in ("+6561234567", "61234567"):
    check(f"landline {num} (gapcheck)", gc_is_sg(num), True)
    check(f"landline {num} (finder)", wf_is_sg(num), True)
    check(f"landline {num} (append)", ap_is_sg(num), True)

# Combined is_landline_number catches the Singapore landline, not the mobile.
check("combined landline +6561234567 (gapcheck)", gc_is_landline("+6561234567"), True)
check("combined mobile +6581234567 (gapcheck)", gc_is_landline("+6581234567"), False)
check("combined landline +6561234567 (finder)", wf_is_landline("+6561234567"), True)
check("combined landline +6561234567 (append)", ap_is_landline("+6561234567"), True)

# Other countries' filters still work through the combined check.
check("Hong Kong landline still caught (gapcheck)", gc_is_landline("+85221234567"), True)
check("UAE landline still caught (gapcheck)", gc_is_landline("+97161234567"), True)
check("Qatar landline still caught (gapcheck)", gc_is_landline("+97444123456"), True)
check("Bahrain landline still caught (gapcheck)", gc_is_landline("+97311234567"), True)

# whatsapp_status_for: a Singapore landline phone is "landline", not
# "candidate".
check("SG landline phone is landline status",
      whatsapp_status_for({"phone": "+6561234567", "site": {}}), "landline")
check("SG mobile phone is candidate status",
      whatsapp_status_for({"phone": "+6581234567", "site": {}}), "candidate")
check("wa.me link with SG mobile is confirmed",
      whatsapp_status_for({"phone": "+6581234567",
                           "site": {"has_whatsapp": True, "whatsapp_number": "6581234567"}}), "confirmed")
check("wa.me link with SG landline is landline, not confirmed",
      whatsapp_status_for({"phone": "+6561234567",
                           "site": {"has_whatsapp": True, "whatsapp_number": "6561234567"}}), "landline")

# find_for_lead: the landline check covers Hong Kong and Singapore now.
# Before this fix a +852 2... landline came back "candidate", and a +65
# mobile came back with a fabricated +521 number.
check("HK landline via finder is landline",
      find_for_lead({"name": "X", "phone": "+85221234567", "website": "", "place_id": "p1"})["confidence"],
      "landline")
check("SG landline via finder is landline",
      find_for_lead({"name": "X", "phone": "+6561234567", "website": "", "place_id": "p2"})["confidence"],
      "landline")
check("SG mobile via finder is candidate with the real digits",
      find_for_lead({"name": "X", "phone": "+6581234567", "website": "", "place_id": "p3"})["whatsapp_digits"],
      "6581234567")
check("normalize_phone returns a +65 number as-is",
      normalize_phone("+6581234567"), "6581234567")

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print("FAIL", f)
    sys.exit(1)
print(f"\nALL PASS ({len(fails)} failures)")

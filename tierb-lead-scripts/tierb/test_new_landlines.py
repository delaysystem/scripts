#!/usr/bin/env python3
"""Unit tests for the 19-city run landline filters (Dec 5, 2026):
- Australia (+61): mobiles start with 4, landlines with 2/3/7/8.
- UK (+44): mobiles start with 7, landlines with 1/2.
- New Zealand (+64): mobiles start with 2, landlines with 3/4/6/7/9.
- Malaysia (+60): mobiles start with 1, landlines with 3-9.
- South Africa (+27): mobiles start with 6/7/8, landlines with 1-5.
A landline cannot be on WhatsApp (or receive SMS), so it is never a
WhatsApp candidate: gapcheck, whatsapp_finder, and append all filter it.
normalize_phone returns a +64 number as-is (10 digits, a full NZ number)
and returns "" for a trunk-prefixed local number (a 10-digit string
starting with 0) instead of fabricating a fake US +1 number.
Run: python3 test_new_landlines.py
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gapcheck import (is_australia_landline as gc_is_au,
                      is_uk_landline as gc_is_uk,
                      is_newzealand_landline as gc_is_nz,
                      is_malaysia_landline as gc_is_my,
                      is_southafrica_landline as gc_is_za,
                      is_landline_number as gc_is_landline,
                      whatsapp_status_for)
from whatsapp_finder import (is_australia_landline as wf_is_au,
                             is_uk_landline as wf_is_uk,
                             is_newzealand_landline as wf_is_nz,
                             is_malaysia_landline as wf_is_my,
                             is_southafrica_landline as wf_is_za,
                             is_landline_number as wf_is_landline,
                             find_for_lead, normalize_phone)
from append import (_is_australia_landline as ap_is_au,
                    _is_uk_landline as ap_is_uk,
                    _is_newzealand_landline as ap_is_nz,
                    _is_malaysia_landline as ap_is_my,
                    _is_southafrica_landline as ap_is_za,
                    _is_landline_number as ap_is_landline)

fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


# (label, mobile numbers, landline numbers) per country.
CASES = [
    ("AU", gc_is_au, wf_is_au, ap_is_au,
     ("+61412345678", "0412345678"),
     ("+61212345678", "+61312345678", "+61712345678", "+61812345678",
      "0212345678", "0312345678")),
    ("UK", gc_is_uk, wf_is_uk, ap_is_uk,
     ("+447123456789", "07123456789"),
     ("+442071234567", "+441611234567", "02071234567", "01611234567")),
    ("NZ", gc_is_nz, wf_is_nz, ap_is_nz,
     ("+6421123456", "+64211234567", "021123456"),
     ("+6431234567", "+6491234567", "031234567", "091234567")),
    ("MY", gc_is_my, wf_is_my, ap_is_my,
     ("+60123456789", "0123456789"),
     ("+60312345678", "+6041234567", "0312345678")),
    ("ZA", gc_is_za, wf_is_za, ap_is_za,
     ("+27821234567", "+27601234567", "0821234567"),
     ("+27111234567", "+27211234567", "0111234567")),
]

for label, gc, wf, ap, mobiles, landlines in CASES:
    for num in mobiles:
        check(f"{label} mobile {num} not landline (gapcheck)", gc(num), False)
        check(f"{label} mobile {num} not landline (finder)", wf(num), False)
        check(f"{label} mobile {num} not landline (append)", ap(num), False)
    for num in landlines:
        check(f"{label} landline {num} (gapcheck)", gc(num), True)
        check(f"{label} landline {num} (finder)", wf(num), True)
        check(f"{label} landline {num} (append)", ap(num), True)

# Combined is_landline_number catches each new landline, not the mobiles.
for num in ("+61212345678", "+442071234567", "+6431234567", "+60312345678",
            "+27111234567"):
    check(f"combined landline {num} (gapcheck)", gc_is_landline(num), True)
    check(f"combined landline {num} (finder)", wf_is_landline(num), True)
    check(f"combined landline {num} (append)", ap_is_landline(num), True)
for num in ("+61412345678", "+447123456789", "+6421123456", "+60123456789",
            "+27821234567"):
    check(f"combined mobile {num} not landline (gapcheck)",
          gc_is_landline(num), False)

# Older countries' filters still work through the combined check.
check("SG landline still caught", gc_is_landline("+6561234567"), True)
check("HK landline still caught", gc_is_landline("+85221234567"), True)
check("Bahrain landline still caught", gc_is_landline("+97311234567"), True)

# whatsapp_status_for: a landline phone is "landline", a mobile is
# "candidate"; a wa.me link carrying a landline is "landline".
check("AU landline phone is landline status",
      whatsapp_status_for({"phone": "+61212345678", "site": {}}), "landline")
check("AU mobile phone is candidate status",
      whatsapp_status_for({"phone": "+61412345678", "site": {}}), "candidate")
check("UK landline phone is landline status",
      whatsapp_status_for({"phone": "+442071234567", "site": {}}), "landline")
check("NZ mobile phone is candidate status",
      whatsapp_status_for({"phone": "+6421123456", "site": {}}), "candidate")
check("wa.me link with AU landline is landline, not confirmed",
      whatsapp_status_for({"phone": "+61212345678",
                           "site": {"has_whatsapp": True,
                                    "whatsapp_number": "61212345678"}}),
      "landline")
check("wa.me link with ZA mobile is confirmed",
      whatsapp_status_for({"phone": "+27821234567",
                           "site": {"has_whatsapp": True,
                                    "whatsapp_number": "27821234567"}}),
      "confirmed")

# find_for_lead: landlines are "landline", mobiles are "candidate" with
# the real digits (no fabricated prefix).
check("AU landline via finder is landline",
      find_for_lead({"name": "X", "phone": "+61212345678", "website": "",
                     "place_id": "p1"})["confidence"], "landline")
check("MY landline via finder is landline",
      find_for_lead({"name": "X", "phone": "+60312345678", "website": "",
                     "place_id": "p2"})["confidence"], "landline")
check("UK mobile via finder is candidate with the real digits",
      find_for_lead({"name": "X", "phone": "+447123456789", "website": "",
                     "place_id": "p3"})["whatsapp_digits"], "447123456789")
check("NZ mobile via finder is candidate with the real digits",
      find_for_lead({"name": "X", "phone": "+6421123456", "website": "",
                     "place_id": "p4"})["whatsapp_digits"], "6421123456")
check("ZA mobile via finder is candidate with the real digits",
      find_for_lead({"name": "X", "phone": "+27821234567", "website": "",
                     "place_id": "p5"})["whatsapp_digits"], "27821234567")

# normalize_phone: a +64 number is returned as-is; a trunk-prefixed local
# number returns "" instead of a fabricated +1 number.
check("normalize_phone returns a +64 number as-is",
      normalize_phone("+6421123456"), "6421123456")
check("normalize_phone returns '' for AU local 0412345678",
      normalize_phone("0412345678"), "")
check("normalize_phone returns '' for ZA local 0821234567",
      normalize_phone("0821234567"), "")
check("normalize_phone still prepends 521 for a 10-digit MX number",
      normalize_phone("5512345678"), "5215512345678")

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print("FAIL", f)
    sys.exit(1)
print(f"\nALL PASS ({len(fails)} failures)")

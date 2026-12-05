#!/usr/bin/env python3
"""Unit tests for the Hong Kong ultra-marathon fixes (Dec 5, 2026):
- Hong Kong landline filter (gapcheck / whatsapp_finder / append): +852
  numbers starting with 2 or 3 are landlines; 5/6/9 are mobiles.
- append._KNOWN_CCS includes 852 so Hong Kong numbers are recognised as
  international and normalize_phone never fabricates a prefix for them.
Run: python3 test_hongkong_landline.py
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gapcheck import is_hongkong_landline as gc_is_hk, is_landline_number as gc_is_landline, whatsapp_status_for
from whatsapp_finder import is_hongkong_landline as wf_is_hk, is_landline_number as wf_is_landline
from append import _is_hongkong_landline as ap_is_hk, _is_landline_number as ap_is_landline

fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


# Hong Kong mobiles: +852 5/6/9 + 7 digits (11 digits total)
for num in ("+85251234567", "+85261234567", "+85291234567", "51234567", "61234567", "91234567"):
    check(f"mobile {num} is not a landline (gapcheck)", gc_is_hk(num), False)
    check(f"mobile {num} is not a landline (finder)", wf_is_hk(num), False)
    check(f"mobile {num} is not a landline (append)", ap_is_hk(num), False)

# Hong Kong landlines: +852 2/3 + 7 digits
for num in ("+85221234567", "+85231234567", "21234567", "31234567"):
    check(f"landline {num} (gapcheck)", gc_is_hk(num), True)
    check(f"landline {num} (finder)", wf_is_hk(num), True)
    check(f"landline {num} (append)", ap_is_hk(num), True)

# Combined is_landline_number catches the Hong Kong landline, not the mobile.
check("combined landline +85221234567 (gapcheck)", gc_is_landline("+85221234567"), True)
check("combined mobile +85291234567 (gapcheck)", gc_is_landline("+85291234567"), False)
check("combined landline +85231234567 (finder)", wf_is_landline("+85231234567"), True)
check("combined landline +85221234567 (append)", ap_is_landline("+85221234567"), True)

# Other countries' filters still work through the combined check.
check("UAE landline still caught (gapcheck)", gc_is_landline("+97161234567"), True)
check("Qatar landline still caught (gapcheck)", gc_is_landline("+97444123456"), True)
check("Bahrain landline still caught (gapcheck)", gc_is_landline("+97311234567"), True)

# whatsapp_status_for: a Hong Kong landline phone is "landline", not
# "candidate". The phone branch missed is_hongkong_landline until the
# Hong Kong run (Dec 5, 2026) caught it.
check("HK landline phone is landline status",
      whatsapp_status_for({"phone": "+85221234567", "site": {}}), "landline")
check("HK landline phone 3... is landline status",
      whatsapp_status_for({"phone": "+85231234567", "site": {}}), "landline")
check("HK mobile phone is candidate status",
      whatsapp_status_for({"phone": "+85291234567", "site": {}}), "candidate")
check("HK mobile phone 5... is candidate status",
      whatsapp_status_for({"phone": "+85251234567", "site": {}}), "candidate")
check("no phone is none status",
      whatsapp_status_for({"phone": "", "site": {}}), "none")
check("wa.me link with HK mobile is confirmed",
      whatsapp_status_for({"phone": "+85291234567",
                           "site": {"has_whatsapp": True, "whatsapp_number": "85291234567"}}), "confirmed")
check("wa.me link with HK landline is landline, not confirmed",
      whatsapp_status_for({"phone": "+85221234567",
                           "site": {"has_whatsapp": True, "whatsapp_number": "85221234567"}}), "landline")

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print("FAIL", f)
    sys.exit(1)
print(f"\nALL PASS ({len(fails)} failures)")

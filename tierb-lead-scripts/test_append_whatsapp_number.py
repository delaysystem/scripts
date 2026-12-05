#!/usr/bin/env python3
"""Unit tests for the Al Wakrah AB-number fixes (Dec 4, 2026):
- append.whatsapp_number_for_ab: the AB number comes from the
  whatsapp_finder result, not blindly from the Maps phone. A
  finder-confirmed wa.me number with a matching country code wins; a
  confirmed number from a different country code (mismatched site) is
  ignored; a landline Maps phone is labelled "Phone ... (landline)".
- whatsapp_finder.normalize_phone: never fabricate a country prefix for a
  digit string that already carries one (a Qatar toll-free +974 800 5566
  became a fake Mexican +52 1 number).
- whatsapp_finder / gapcheck is_qatar_tollfree: a Qatar 800 number is not
  a mobile, so find_for_lead reports it as landline.
Run: python3 test_append_whatsapp_number.py
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from append import whatsapp_number_for_ab
from whatsapp_finder import (find_for_lead, is_qatar_landline,
                             is_qatar_tollfree, normalize_phone)
from gapcheck import is_qatar_tollfree as gc_is_qatar_tollfree

fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


# --- append.whatsapp_number_for_ab: the 8 Al Wakrah AB cases ---
# (a) finder-confirmed wa.me number with a matching +974 code wins over
# the landline Maps phone. CORRECTION Dec 4, 2026 (Manama run): the
# Nokhba wa.me number +974 4413 9000 is itself a Qatar landline (fixed
# lines begin with 4), so it does NOT win: a wa.me link carrying a
# landline number never confirms WhatsApp. AB is the landline Maps phone.
check("nokhba wa.me is a landline, not whatsapp",
      whatsapp_number_for_ab("+97444468444", "confirmed",
                             {"confidence": "confirmed",
                              "whatsapp_e164": "+97444139000"}),
      ("Phone +97444468444 (landline)", "landline"))
check("khater wa.me wins",
      whatsapp_number_for_ab("+97444131572", "confirmed",
                             {"confidence": "confirmed",
                              "whatsapp_e164": "+97470272006"}),
      ("WhatsApp +97470272006", "confirmed"))
check("kings dental wa.me wins over mobile maps phone",
      whatsapp_number_for_ab("+97477715911", "confirmed",
                             {"confidence": "confirmed",
                              "whatsapp_e164": "+97431026780"}),
      ("WhatsApp +97431026780", "confirmed"))
# (b) finder says landline and found no wa.me number: landline label, even
# though gapcheck said "confirmed" (its has_whatsapp matches share buttons).
check("kimshealth landline label",
      whatsapp_number_for_ab("+97440207100", "confirmed",
                             {"confidence": "landline", "whatsapp_e164": ""}),
      ("Phone +97440207100 (landline)", "landline"))
# (c) finder-confirmed number from a DIFFERENT country code (mismatched
# site: +506 Costa Rica wa.me on a Qatar lead) is ignored; the landline
# Maps phone is labelled as a landline.
check("family polyclinic +506 ignored",
      whatsapp_number_for_ab("+97444113556", "confirmed",
                             {"confidence": "confirmed",
                              "whatsapp_e164": "+50655793"}),
      ("Phone +97444113556 (landline)", "landline"))
# (d) malformed finder number with no usable country code is ignored too:
# the +7466997897 wa.me link has no valid country code, so the landline
# Maps phone is labelled as a landline.
check("harfey malformed wa.me ignored",
      whatsapp_number_for_ab("+97440178352", "confirmed",
                             {"confidence": "confirmed",
                              "whatsapp_e164": "+7466997897"}),
      ("Phone +97440178352 (landline)", "landline"))
# (e) no finder result: old behaviour is unchanged.
check("no finder, candidate mobile",
      whatsapp_number_for_ab("+97455123456", "candidate", {}),
      ("WhatsApp +97455123456", "candidate"))
check("no finder, gapcheck landline",
      whatsapp_number_for_ab("+97444123456", "landline", {}),
      ("Phone +97444123456 (landline)", "landline"))
check("no finder, landline maps phone",
      whatsapp_number_for_ab("+97444123456", "confirmed", {}),
      ("Phone +97444123456 (landline)", "landline"))
check("no phone at all",
      whatsapp_number_for_ab("", "none", {}),
      ("", "none"))

# --- whatsapp_finder.normalize_phone: no fabricated country prefix ---
check("qatar toll-free not mexican",
      normalize_phone("+9748005566"), "")
check("qatar mobile untouched",
      normalize_phone("+97455123456"), "97455123456")
check("mexico local still works",
      normalize_phone("5512345678"), "5215512345678")

# --- is_qatar_tollfree (both modules) ---
for fn in (is_qatar_tollfree, gc_is_qatar_tollfree):
    check(f"{fn.__module__} +974800 toll-free", fn("+9748005566"), True)
    check(f"{fn.__module__} local 800 toll-free", fn("8005566"), True)
    check(f"{fn.__module__} mobile not toll-free", fn("+97455123456"), False)
    check(f"{fn.__module__} landline not toll-free", fn("+97444123456"), False)

# --- find_for_lead: toll-free number is landline, never a candidate ---
got = find_for_lead({"name": "Medfort She Clinics", "place_id": "x",
                     "phone": "+9748005566", "website": ""})
check("medfort finder landline", got["confidence"], "landline")
check("medfort finder no wa number", got["whatsapp_e164"], "")
got = find_for_lead({"name": "KIMSHEALTH", "place_id": "y",
                     "phone": "+97440207100", "website": ""})
check("kimshealth finder landline", got["confidence"], "landline")

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("\nALL PASS")

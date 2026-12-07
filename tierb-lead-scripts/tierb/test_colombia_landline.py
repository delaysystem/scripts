#!/usr/bin/env python3
"""Unit tests for the Colombia ultra-marathon fixes (Dec 6, 2026):
- harvest.normalize_country maps "Colombia" to "CO" (the Toronto bug:
  local-search returns country code "CO", so the full name kept 0 results).
- Colombia landline filter (gapcheck / whatsapp_finder / append /
  compile_send_doc): +57 + 10 digits; mobiles start with 3 (300-359),
  landlines start with 60 (601 Bogota, 602 Cali, 604 Medellin, 605
  Barranquilla/Cartagena, 606, 607, 608) + 7 digits.
- append._KNOWN_CCS includes 57 so a finder-confirmed +57 wa.me number is
  recognised as international and trusted in whatsapp_number_for_ab.
Run: python3 test_colombia_landline.py
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from harvest import normalize_country
from gapcheck import is_colombia_landline as gc_is_co, is_landline_number as gc_is_landline, whatsapp_status_for
from whatsapp_finder import is_colombia_landline as wf_is_co, is_landline_number as wf_is_landline, find_for_lead, normalize_phone
from append import (_is_colombia_landline as ap_is_co,
                    _is_landline_number as ap_is_landline,
                    _country_code, whatsapp_number_for_ab)
from compile_send_doc import is_landline_number as csd_is_landline

fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


# Country alias: "Colombia" must map to "CO", like "Canada" -> "CA".
check('normalize_country("Colombia")', normalize_country("Colombia"), "CO")
check('normalize_country("colombia")', normalize_country("colombia"), "CO")
check('normalize_country("CO") passes through', normalize_country("CO"), "CO")
check('normalize_country("Canada") still CA', normalize_country("Canada"), "CA")

# Colombian mobiles: +57 3xx + 7 digits (12 digits total), local 10-digit 3...
for num in ("+573001234567", "+573101234567", "+573591234567", "3001234567", "3101234567"):
    check(f"mobile {num} is not a landline (gapcheck)", gc_is_co(num), False)
    check(f"mobile {num} is not a landline (finder)", wf_is_co(num), False)
    check(f"mobile {num} is not a landline (append)", ap_is_co(num), False)
    check(f"mobile {num} is not a landline (send doc)", csd_is_landline(num), False)

# Colombian landlines: +57 60x + 7 digits, local 10-digit 60...
for num in ("+576011234567", "+576021234567", "+576041234567", "+576051234567",
            "+576061234567", "+576071234567", "+576081234567", "6011234567", "6041234567"):
    check(f"landline {num} (gapcheck)", gc_is_co(num), True)
    check(f"landline {num} (finder)", wf_is_co(num), True)
    check(f"landline {num} (append)", ap_is_co(num), True)
    check(f"landline {num} (send doc)", csd_is_landline(num), True)

# Combined is_landline_number catches the Colombia landline, not the mobile.
check("combined landline +576011234567 (gapcheck)", gc_is_landline("+576011234567"), True)
check("combined mobile +573001234567 (gapcheck)", gc_is_landline("+573001234567"), False)
check("combined landline +576041234567 (finder)", wf_is_landline("+576041234567"), True)
check("combined landline +576011234567 (append)", ap_is_landline("+576011234567"), True)

# Other countries' filters still work through the combined check.
check("UAE landline still caught (gapcheck)", gc_is_landline("+97161234567"), True)
check("HK landline still caught (gapcheck)", gc_is_landline("+85221234567"), True)
check("SG landline still caught (finder)", wf_is_landline("+6561234567"), True)

# whatsapp_status_for: a Colombia landline phone is "landline", not
# "candidate"; a mobile is "candidate".
check("CO landline phone is landline status",
      whatsapp_status_for({"phone": "+576011234567", "site": {}}), "landline")
check("CO landline phone 604 is landline status",
      whatsapp_status_for({"phone": "+576041234567", "site": {}}), "landline")
check("CO mobile phone is candidate status",
      whatsapp_status_for({"phone": "+573001234567", "site": {}}), "candidate")
check("wa.me link with CO mobile is confirmed",
      whatsapp_status_for({"phone": "+573001234567",
                           "site": {"has_whatsapp": True, "whatsapp_number": "573001234567"}}), "confirmed")
check("wa.me link with CO landline is landline, not confirmed",
      whatsapp_status_for({"phone": "+576011234567",
                           "site": {"has_whatsapp": True, "whatsapp_number": "576011234567"}}), "landline")

# find_for_lead: a Colombia landline is "landline" with no wa.me URL;
# a mobile is "candidate" with the real +57 digits (never a fake +521).
check("CO landline via finder is landline",
      find_for_lead({"name": "X", "phone": "+576011234567", "website": "",
                     "place_id": "p1"})["confidence"], "landline")
check("CO mobile via finder is candidate with the real digits",
      find_for_lead({"name": "X", "phone": "+573001234567", "website": "",
                     "place_id": "p2"})["whatsapp_digits"], "573001234567")

# normalize_phone: a +57 number is returned as-is.
check("normalize_phone returns a +57 mobile as-is",
      normalize_phone("+573001234567"), "573001234567")
check("normalize_phone returns a +57 landline as-is",
      normalize_phone("+576011234567"), "576011234567")

# append: 57 is a known calling code, so a finder-confirmed +57 wa.me
# number is trusted as the WhatsApp number in column AB.
check("_country_code finds 57", _country_code("573001234567"), "57")
check("finder-confirmed +57 number wins in AB",
      whatsapp_number_for_ab("+573001234567", "candidate",
                             {"confidence": "confirmed",
                              "whatsapp_e164": "+57 300 123 4567"})[0],
      "WhatsApp +57 300 123 4567")
check("CO landline Maps phone is labelled as a landline in AB",
      whatsapp_number_for_ab("+576011234567", "landline", {})[0],
      "Phone +576011234567 (landline)")

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print("FAIL", f)
    sys.exit(1)
print(f"\nALL PASS ({len(fails)} failures)")

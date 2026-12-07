#!/usr/bin/env python3
"""Find WhatsApp numbers for leads.

Sources, in confidence order:
  1. CONFIRMED: a wa.me / api.whatsapp.com link on the business's own website.
     The number in that link is the business's own WhatsApp number.
  2. CANDIDATE: the phone from Maps/CRM, normalized to WhatsApp E.164.
     Mexico mobiles use +52 1 + 10 digits; US/CA use +1 + 10 digits.
     Unconfirmed: the phone may be a landline or a non-WhatsApp mobile.
  3. NONE: no phone and no wa.me link on the site.

What does NOT work: fetching wa.me/<number> with a script. The wa.me page is a JS shell
that is identical for valid and invalid numbers (verified Dec 2, 2026: a real lead number
and a fake number both returned status 200 with the same 222KB shell; validity is decided
client-side). A scripted fetch cannot tell them apart. Confirmation needs a real browser
(WhatsApp Web / wa.me in Chrome) or a per-number API check right before sending.
(Composio has a 2Chat "check if number is on WhatsApp" tool, but it needs a paid 2Chat
account and a new connection, and it is explicitly not for bulk list verification.)

Usage: python3 whatsapp_finder.py --in leads.json --out whatsapp.json [--workers N]
Input JSON: {"rows": [...]} or {"candidates": [...]} or {"top": [...]}, each row with
name, phone, website, place_id. Output: per-lead phone, whatsapp_e164, confidence,
source, wa_me_url, plus a summary.
"""
import argparse, json, re, sys
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import requests
except ImportError:
    requests = None

WA_RE = re.compile(r"(?:wa\.me/|api\.whatsapp\.com/send\?phone=|whatsapp\.com/send\?phone=)(\d{7,15})")

# UAE landline filter. A UAE landline number cannot be on WhatsApp, so it is
# not a WhatsApp candidate. UAE mobile numbers start with 5 after the country
# code (+971 5x) or with 05 in local form. Landlines use area codes 2 (Abu
# Dhabi), 3 (Al Ain), 4 (Dubai), 6 (Sharjah/Ajman/UAQ), 7 (RAK), 9 (Fujairah).
# Verified Dec 2, 2026: four Sharjah +971 6 numbers were checked on WhatsApp
# Web and none was on WhatsApp; the +971 5 numbers were. Added Dec 2, 2026
# (Joe: "add that quick filter").
def is_uae_landline(phone):
    """True if the phone is a UAE landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("971") and len(d) == 11:
        return d[3] != "5"
    if d.startswith("0") and len(d) == 9:
        return d[1] != "5"
    return False

# Qatar toll-free numbers are 800 XXXX (7 digits) / +974 800 XXXX. A
# toll-free number is not a mobile and cannot be on WhatsApp, so it is
# treated like a landline. Added Dec 4, 2026 (Al Wakrah run: Medfort She
# Clinics' only phone is +974 800 5566).
def is_qatar_tollfree(phone):
    """True if the phone is a Qatar toll-free number, not a mobile."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("974800") and len(d) == 10:
        return True
    if len(d) == 7 and d.startswith("800"):
        return True
    return False


# Qatar landline filter. Qatar numbers are +974 + 8 digits. Mobiles start
# with 5, 6, or 7; landlines start with 4. A Qatar landline cannot be on
# WhatsApp, so it is not a WhatsApp candidate. Added Dec 4, 2026 (Doha run).
def is_qatar_landline(phone):
    """True if the phone is a Qatar landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("974") and len(d) == 11:
        return d[3] == "4"
    if len(d) == 8 and d[0] in "4567":
        return d[0] == "4"
    return False

# Bahrain landline filter. Bahrain numbers are +973 + 8 digits. Mobiles
# start with 3 or 6; landlines start with 1. A Bahrain landline cannot be
# on WhatsApp, so it is not a WhatsApp candidate. Added Dec 4, 2026
# (Manama run).
def is_bahrain_landline(phone):
    """True if the phone is a Bahrain landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("973") and len(d) == 11:
        return d[3] == "1"
    if len(d) == 8 and d[0] in "136":
        return d[0] == "1"
    return False


# Bahrain toll-free numbers are 800 XXXX (7 digits) / +973 800 XXXX. A
# toll-free number is not a mobile and cannot be on WhatsApp, so it is
# treated like a landline. Added Dec 4, 2026 (Manama run).
def is_bahrain_tollfree(phone):
    """True if the phone is a Bahrain toll-free number, not a mobile."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("973800") and len(d) == 10:
        return True
    if len(d) == 7 and d.startswith("800"):
        return True
    return False
# Hong Kong landline filter. Hong Kong numbers are +852 + 8 digits. Mobiles
# start with 5, 6, or 9; landlines start with 2 or 3. A Hong Kong landline
# cannot be on WhatsApp, so it is not a WhatsApp candidate. Added Dec 5,
# 2026 (Hong Kong ultra-marathon).
def is_hongkong_landline(phone):
    """True if the phone is a Hong Kong landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("852") and len(d) == 11:
        return d[3] in "23"
    if len(d) == 8 and d[0] in "23569":
        return d[0] in "23"
    return False
# Singapore landline filter. Singapore numbers are +65 + 8 digits. Mobiles
# start with 8 or 9; landlines start with 6. A Singapore landline
# cannot be on WhatsApp, so it is not a WhatsApp candidate. Added Dec 5,
# 2026 (Singapore ultra-marathon).
def is_singapore_landline(phone):
    """True if the phone is a Singapore landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("65") and len(d) == 10:
        return d[2] == "6"
    if len(d) == 8 and d[0] in "689":
        return d[0] == "6"
    return False

# Australia landline filter. Australian numbers are +61 + 9 digits. Mobiles
# start with 4 (04xx xxx xxx); landlines use area codes 2 (NSW/ACT), 3
# (VIC/TAS), 7 (QLD), 8 (SA/WA/NT). A landline cannot be on WhatsApp, so it
# is not a WhatsApp candidate. Added Dec 5, 2026 (19-city run).
def is_australia_landline(phone):
    """True if the phone is an Australian landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("61") and len(d) == 11:
        return d[2] in "2378"
    if len(d) == 10 and d[0] == "0" and d[1] in "23478":
        return d[1] in "2378"
    return False


# UK landline filter. UK numbers are +44 + 10 digits. Mobiles start with 7
# (07xxx); landlines use area codes 1 (01xxx) and 2 (02x, London and other
# major cities). A landline cannot be on WhatsApp, so it is not a WhatsApp
# candidate. Added Dec 5, 2026 (19-city run).
def is_uk_landline(phone):
    """True if the phone is a UK landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("44") and len(d) == 12:
        return d[2] in "12"
    if len(d) == 11 and d[0] == "0" and d[1] in "127":
        return d[1] in "12"
    return False


# New Zealand landline filter. NZ numbers are +64 + 8 or 9 digits. Mobiles
# start with 2 (02x); landlines use area codes 3, 4, 6, 7, 9. A landline
# cannot be on WhatsApp, so it is not a WhatsApp candidate. Added Dec 5,
# 2026 (19-city run).
def is_newzealand_landline(phone):
    """True if the phone is a New Zealand landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("64") and len(d) in (10, 11):
        return d[2] in "34679"
    if len(d) in (9, 10) and d[0] == "0" and d[1] in "234679":
        return d[1] in "34679"
    return False


# Malaysia landline filter. Malaysian numbers are +60 + 9 or 10 digits.
# Mobiles start with 1 (01x); landlines use area codes 3, 4, 5, 6, 7, 8,
# 9. A landline cannot be on WhatsApp, so it is not a WhatsApp candidate.
# Added Dec 5, 2026 (19-city run).
def is_malaysia_landline(phone):
    """True if the phone is a Malaysian landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("60") and len(d) in (10, 11, 12):
        return d[2] in "3456789"
    if len(d) in (9, 10, 11) and d[0] == "0" and d[1] in "13456789":
        return d[1] in "3456789"
    return False


# South Africa landline filter. South African numbers are +27 + 9 digits.
# Mobiles start with 6, 7, or 8 (06x/07x/08x); landlines use area codes 1,
# 2, 3, 4, 5. A landline cannot be on WhatsApp, so it is not a WhatsApp
# candidate. Added Dec 5, 2026 (19-city run).
def is_southafrica_landline(phone):
    """True if the phone is a South African landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("27") and len(d) == 11:
        return d[2] in "12345"
    if len(d) == 10 and d[0] == "0" and d[1] in "12345678":
        return d[1] in "12345"
    return False

# Colombia landline filter. Colombian numbers are +57 + 10 digits. Mobiles
# start with 3 (300-359); landlines start with 60 (601 Bogota, 602 Cali,
# 604 Medellin, 605 Barranquilla/Cartagena, 606, 607, 608) + 7 digits. A
# landline cannot be on WhatsApp, so it is not a WhatsApp candidate.
# Added Dec 6, 2026 (Bogota ultra-marathon).
def is_colombia_landline(phone):
    """True if the phone is a Colombian landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("57") and len(d) == 12:
        return d[2:4] == "60"
    if len(d) == 10 and d.startswith("60"):
        return True
    return False

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml"}

def is_landline_number(digits):
    """True if a digit string is a landline (or toll-free) number in any
    country the pipeline filters (UAE, Qatar, Bahrain, Hong Kong, Singapore,
    Australia, UK, New Zealand, Malaysia, South Africa, Colombia). A wa.me link that
    carries such a number does NOT confirm WhatsApp. Added Dec 4, 2026
    (Manama run: three sites link a +973 1... landline on wa.me)."""
    d = re.sub(r"\D", "", digits or "")
    if not d:
        return False
    return (is_uae_landline(d) or is_qatar_landline(d)
            or is_qatar_tollfree(d) or is_bahrain_landline(d)
            or is_bahrain_tollfree(d) or is_hongkong_landline(d)
            or is_singapore_landline(d) or is_australia_landline(d)
            or is_uk_landline(d) or is_newzealand_landline(d)
            or is_malaysia_landline(d) or is_southafrica_landline(d)
            or is_colombia_landline(d))


def normalize_phone(phone, country="MX"):
    """Return WhatsApp digits (no +) for a raw phone, or '' if unusable.
    Mexico: +52 1 + 10 digits (the 1 is the mobile marker). US/CA: +1 + 10 digits."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return ""
    if d.startswith("52") and len(d) == 12:
        return "521" + d[2:]          # 52 + 10 digits -> 521 + 10 digits
    if d.startswith("521") and len(d) == 13:
        return d                       # already MX mobile form
    if d.startswith("1") and len(d) == 11:
        return d                       # US/CA
    if len(d) == 10:
        # A 10-digit string that already starts with a calling code (974
        # Qatar, 971 UAE) is a short number for that country, e.g. a
        # toll-free number, not a local number missing its code: never
        # prepend another country's prefix. Added Dec 4, 2026 (Al Wakrah
        # run: +974 800 5566, a Qatar toll-free number, became a fake
        # Mexican +52 1 number).
        if d.startswith(("974", "971", "973")):
            return ""
        # Singapore +65 is also 10 digits (65 + 8 digits) and IS a full
        # international number: return it as-is, never prepend a prefix.
        # Without this a +65 mobile became a fake Mexican +521 number.
        # Added Dec 5, 2026 (Singapore run).
        if d.startswith("65"):
            return d
        # New Zealand +64 is also 10 digits (64 + 8 digits) and IS a full
        # international number: return it as-is. Added Dec 5, 2026
        # (19-city run).
        if d.startswith("64"):
            return d
        # A 10-digit string starting with 0 is a trunk-prefixed local
        # number (Australia 04/02, South Africa 06/01, New Zealand 02/03,
        # Malaysia 01/03). It is not a US number (US numbers never start
        # with 0), so prepending "1" would fabricate a fake US number.
        # Return "" instead: the finder cannot know the country code.
        # Added Dec 5, 2026 (19-city run).
        if d.startswith("0"):
            return ""
        return ("521" if country in ("MX", "Mexico") else "1") + d
    return d

def e164(digits):
    if not digits:
        return ""
    if digits.startswith("521"):
        return "+52 1 " + digits[3:]
    if digits.startswith("52"):
        return "+52 " + digits[2:]
    if digits.startswith("1"):
        return "+1 " + digits[1:]
    return "+" + digits

def fetch_html(url):
    if not url or requests is None:
        return ""
    try:
        r = requests.get(url, headers=HEADERS, timeout=12, allow_redirects=True)
        if r.status_code == 200:
            return r.text
    except Exception:
        pass
    return ""

def find_for_lead(lead):
    name = lead.get("name_clean") or lead.get("name", "")
    phone = lead.get("phone", "")
    website = lead.get("website", "")
    wa_digits = ""
    source = ""
    if website:
        html = fetch_html(website)
        found = sorted(set(WA_RE.findall(html)))
        if found:
            wa_digits = found[0]
            source = "website wa.me link"
    if wa_digits:
        # A wa.me link that carries a landline number does NOT confirm
        # WhatsApp: the number cannot be on WhatsApp. Added Dec 4, 2026
        # (Manama run: three sites link a +973 1... landline on wa.me).
        if is_landline_number(wa_digits):
            return {"name": name, "place_id": lead.get("place_id", ""), "phone": phone,
                    "website": website, "whatsapp_e164": "", "whatsapp_digits": "",
                    "confidence": "landline",
                    "source": "wa.me link carries a landline number, not on WhatsApp",
                    "wa_me_url": ""}
        return {"name": name, "place_id": lead.get("place_id", ""), "phone": phone,
                "website": website, "whatsapp_e164": e164(wa_digits),
                "whatsapp_digits": wa_digits, "confidence": "confirmed",
                "source": source, "wa_me_url": f"https://wa.me/{wa_digits}"}
    # A UAE/Qatar/Bahrain/Hong Kong/Singapore/Colombia landline (or Qatar/Bahrain
    # toll-free number) is not a WhatsApp number, so it is not a
    # candidate. It is recorded as "landline" with no WhatsApp number, so
    # nothing downstream treats it as a WhatsApp contact path. Checked
    # before normalize_phone: a toll-free number normalizes to ""
    # (unusable), so the check must not depend on cand. Hong Kong and
    # Singapore were missing here until the Singapore run (Dec 5, 2026)
    # caught it: a +852 2... landline was wrongly "candidate".
    if (is_uae_landline(phone) or is_qatar_landline(phone)
            or is_qatar_tollfree(phone) or is_bahrain_landline(phone)
            or is_bahrain_tollfree(phone) or is_hongkong_landline(phone)
            or is_singapore_landline(phone) or is_australia_landline(phone)
            or is_uk_landline(phone) or is_newzealand_landline(phone)
            or is_malaysia_landline(phone) or is_southafrica_landline(phone)
            or is_colombia_landline(phone)):
        return {"name": name, "place_id": lead.get("place_id", ""), "phone": phone,
                "website": website, "whatsapp_e164": "", "whatsapp_digits": "",
                "confidence": "landline",
                "source": "landline number, not on WhatsApp",
                "wa_me_url": ""}
    cand = normalize_phone(phone)
    if cand:
        return {"name": name, "place_id": lead.get("place_id", ""), "phone": phone,
                "website": website, "whatsapp_e164": e164(cand),
                "whatsapp_digits": cand, "confidence": "candidate",
                "source": "Maps/CRM phone, unconfirmed",
                "wa_me_url": f"https://wa.me/{cand}"}
    return {"name": name, "place_id": lead.get("place_id", ""), "phone": phone,
            "website": website, "whatsapp_e164": "", "whatsapp_digits": "",
            "confidence": "none", "source": "no phone, no wa.me link on site", "wa_me_url": ""}

def load_rows(path):
    d = json.load(open(path))
    for key in ("rows", "candidates", "top"):
        if key in d and isinstance(d[key], list):
            return d[key]
    if isinstance(d, list):
        return d
    return []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=10)
    args = ap.parse_args()
    leads = load_rows(args.inp)
    print(f"finding WhatsApp numbers for {len(leads)} leads ({args.workers} workers)")
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(find_for_lead, l): l for l in leads}
        for fut in as_completed(futs):
            results.append(fut.result())
    # keep input order
    order = {l.get("place_id", ""): i for i, l in enumerate(leads)}
    results.sort(key=lambda r: order.get(r["place_id"], 9999))
    from collections import Counter
    conf = Counter(r["confidence"] for r in results)
    print("confidence:", dict(conf))
    json.dump({"count": len(results), "confidence": dict(conf), "results": results},
              open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"-> {args.out}")

if __name__ == "__main__":
    main()

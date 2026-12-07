#!/usr/bin/env python3
"""Tier B append: dedupe draft rows against the CRM, build 33-col rows, append, verify.

Dedupe keys: normalized company name + city, website host, phone digits.
Rows are Tier B: V says "Automated check only", never "Verified". WhatsApp numbers are
unconfirmed until a live check; Z says so (and records the WhatsApp status:
confirmed / candidate / none). Column G carries the decision-maker name when the
gap check found one. A lead whose site already runs an AI chatbot gets no draft
and is skipped from the append, not pitched as if it had no agent.
AE chance uses the sheet formula (Border Clinic branch = 7 for this cohort).
Follow-up drafts (Touch #2, Touch #3) live in the drafts file, not the sheet:
the sheet has one Q column, so the follow-ups are generated alongside Touch #1
and stored in the drafts JSON for the send step to use.

Usage: python3 append.py --in drafts.json --crm crm-existing.json --out appended.json
  crm-existing.json: {"names": [...], "websites": [...], "phones": [...]} (normalized sets)
"""
import argparse, json, re, subprocess, sys
from datetime import date, timedelta

SHEET = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
CLI = "/opt/hatch/bin/hatch_gws_cli"

def first_free_row():
    """Find the first empty sheet row by reading column A (ranks)."""
    r = subprocess.run([CLI, "sheets", "spreadsheets", "values", "get",
                        "--params", json.dumps({"spreadsheetId": SHEET, "range": "Leads CRM!A:A"})],
                       capture_output=True, text=True)
    vals = json.loads(r.stdout).get("values", [])
    last = 0
    for i, v in enumerate(vals, start=1):
        if v and str(v[0]).strip():
            last = i
    return last + 1

FIRST_ROW = None  # set in main() from first_free_row()

INDUSTRY = {
    "dental": "Dental Clinic", "medspa": "MedSpa / Aesthetic", "veterinary": "Veterinary Clinic",
    "auto": "Auto Repair", "salon": "Hair Salon / Beauty", "restaurant": "Restaurant",
    "clinic": "Medical Clinic", "home": "Home Services", "legal": "Legal Services",
    "fitness": "Fitness / Gym",
}
PLATFORM = "Sharjah WhatsApp (Google Maps Ultra-Marathon)"
# Run dates derive from --date (default: today). They were hardcoded to
# Dec 2, 2026, so a Dec 3 run would have stamped the wrong discovery date,
# follow-up date, and AD stamp on every row. Fixed Dec 3, 2026 (Abu Dhabi run).
_TODAY = date.today()
DISC = _TODAY.isoformat()
FU = (_TODAY + timedelta(days=3)).isoformat()
RUN_LABEL = _TODAY.strftime("%b %-d, %Y")
AD = f"ultra-marathon v1 - tier B Sharjah ({DISC})"
# City/location/channel, set from --city/--location/--channel in main().
# Before Dec 2, 2026 these were hardcoded to Sharjah and had to be edited by
# hand before each new city run (a source of errors across a multi-city run).
# Now the runner passes them on the command line; the defaults keep the
# Sharjah values so an old invocation without the flags still works.
CITY = "Sharjah"
LOCATION = "Sharjah, UAE"
CHANNEL = "whatsapp"

AE_FORMULA = ('=MIN(9,5; IFS(REGEXMATCH(D{ROW}&" "&F{ROW}; "(?i)Vibe-Coded"); 8,5; '
    'REGEXMATCH(D{ROW}&" "&F{ROW}; "(?i)Urgent Fix|Post-BFCM"); 8; '
    'OR(REGEXMATCH(F{ROW}&""; "(?i)Flowremote|FreelanceRadar|Three.js"); '
    'REGEXMATCH(D{ROW}&" "&F{ROW}; "(?i)Bounty|make.fun"); '
    'AND(REGEXMATCH(D{ROW}&" "&F{ROW}; "(?i)Webflow|Framer"); '
    'NOT(REGEXMATCH(D{ROW}&" "&F{ROW}; "(?i)Creative Full-Time")))); 7,5; '
    'OR(REGEXMATCH(F{ROW}&""; "(?i)Border Clinic|San Diego|Sharjah|Reddit"); '
    'REGEXMATCH(D{ROW}&" "&F{ROW}; "(?i)Creative Full-Time")); 7; '
    'OR(REGEXMATCH(F{ROW}&""; "(?i)Q4 Funded|HN|Hacker News"); '
    'REGEXMATCH(D{ROW}&" "&F{ROW}; "(?i)Shopify|Awwwards|WebGL|3D|Motion")); 6,5; '
    'REGEXMATCH(D{ROW}&" "&F{ROW}; "(?i)Agency|Studio|Clutch|DesignRush|GoodFirms|Sortlist|Branding"); 5,5; '
    'REGEXMATCH(F{ROW}&""; "(?i)Remotive|Wellfound|Torre|We Work Remotely|Himalayas|Remote OK|YC Work|Working Nomads"); 4; '
    'AND(REGEXMATCH(D{ROW}&""; "(?i)Dental|Dentist|Implant|Med Spa|MedSpa|Aesthet|Plastic|Surgery|Skin|Law|CPA|Roof|HVAC|Plumb|Ceramic|PPF|Detail"); '
    'OR(NOT(REGEXMATCH(E{ROW}&""; "(?i)Mexico|Spain|Colombia|Chile|Argentina|Peru|Costa Rica|Mexicali|Guadalajara|Monterrey|Puebla|CDMX|Madrid|Barcelona|Bogot|Santiago|Lima|Tijuana")); '
    'REGEXMATCH(E{ROW}&""; "(?i)Algodones"))); 5,5; '
    'REGEXMATCH(D{ROW}&""; "(?i)Dental|Dentist|Implant|Med Spa|MedSpa|Aesthet|Plastic|Surgery|Skin|Law|CPA|Roof|HVAC|Plumb|Ceramic|PPF|Detail"); 4; '
    'TRUE; 2) + IF(N(O{ROW})>=90; 0,5; 0))')

def norm_name(s):
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for w in ["the", "de", "la", "el", "los", "las", "clinic", "clinica", "dental", "spa"]:
        s = re.sub(rf"\b{w}\b", "", s)
    return re.sub(r"\s+", " ", s).strip()

def norm_host(url):
    m = re.search(r"https?://([^/]+)", (url or "").lower())
    if not m:
        return ""
    h = m.group(1)
    return h[4:] if h.startswith("www.") else h

def norm_phone(p):
    d = re.sub(r"\D", "", p or "")
    return d[-10:] if len(d) >= 10 else d

def set_run_date(run_date):
    """Set DISC (discovery date), FU (follow-up, +3 days), AD stamp, and the
    human-readable label from a YYYY-MM-DD run date. Used by main() (--date)
    and by the unit test."""
    global DISC, FU, AD, RUN_LABEL
    d = date.fromisoformat(run_date)
    DISC = d.isoformat()
    FU = (d + timedelta(days=3)).isoformat()
    RUN_LABEL = d.strftime("%b %-d, %Y")
    AD = f"ultra-marathon v1 - tier B {CITY} ({DISC})"


def _digits(s):
    return re.sub(r"\D", "", s or "")


def _is_qatar_landline(phone):
    """True for a Qatar landline: +974 + 8 digits starting with 4, or a
    local 8-digit number starting with 4. Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("974") and len(d) == 11 and d[3] == "4") or \
        (len(d) == 8 and d.startswith("4"))


def _is_bahrain_landline(phone):
    """True for a Bahrain landline: +973 + 8 digits starting with 1, or a
    local 8-digit number starting with 1. Bahrain toll-free (800 XXXX /
    +973 800 XXXX) is treated the same. Added Dec 4, 2026 (Manama run).
    Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    if (d.startswith("973800") and len(d) == 10) or \
            (len(d) == 7 and d.startswith("800")):
        return True
    return (d.startswith("973") and len(d) == 11 and d[3] == "1") or \
        (len(d) == 8 and d.startswith("1"))


def _is_hongkong_landline(phone):
    """True for a Hong Kong landline: +852 + 8 digits starting with 2 or 3,
    or a local 8-digit number starting with 2 or 3. Mobiles start with 5, 6,
    or 9. Added Dec 5, 2026 (Hong Kong ultra-marathon).
    Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("852") and len(d) == 11 and d[3] in "23") or \
        (len(d) == 8 and d[0] in "23")


def _is_singapore_landline(phone):
    """True for a Singapore landline: +65 + 8 digits starting with 6,
    or a local 8-digit number starting with 6. Mobiles start with 8 or 9.
    Added Dec 5, 2026 (Singapore ultra-marathon).
    Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("65") and len(d) == 10 and d[2] == "6") or \
        (len(d) == 8 and d[0] == "6")


def _is_australia_landline(phone):
    """True for an Australian landline: +61 + 9 digits starting with 2/3/7/8,
    or a local 10-digit number starting with 02/03/07/08. Mobiles start with
    4. Added Dec 5, 2026 (19-city run). Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("61") and len(d) == 11 and d[2] in "2378") or \
        (len(d) == 10 and d[0] == "0" and d[1] in "2378")


def _is_uk_landline(phone):
    """True for a UK landline: +44 + 10 digits starting with 1 or 2, or a
    local 11-digit number starting with 01 or 02. Mobiles start with 7.
    Added Dec 5, 2026 (19-city run). Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("44") and len(d) == 12 and d[2] in "12") or \
        (len(d) == 11 and d[0] == "0" and d[1] in "12")


def _is_newzealand_landline(phone):
    """True for a New Zealand landline: +64 + 8 or 9 digits starting with
    3/4/6/7/9, or a local 9-10 digit number starting with 03/04/06/07/09.
    Mobiles start with 2. Added Dec 5, 2026 (19-city run).
    Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("64") and len(d) in (10, 11) and d[2] in "34679") or \
        (len(d) in (9, 10) and d[0] == "0" and d[1] in "34679")


def _is_malaysia_landline(phone):
    """True for a Malaysian landline: +60 + 9 or 10 digits starting with
    3/4/5/6/7/8/9, or a local 9-11 digit number starting with 03-09.
    Mobiles start with 1. Added Dec 5, 2026 (19-city run).
    Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("60") and len(d) in (10, 11, 12) and d[2] in "3456789") or \
        (len(d) in (9, 10, 11) and d[0] == "0" and d[1] in "3456789")


def _is_southafrica_landline(phone):
    """True for a South African landline: +27 + 9 digits starting with
    1/2/3/4/5, or a local 10-digit number starting with 01/02/03/04/05.
    Mobiles start with 6/7/8. Added Dec 5, 2026 (19-city run).
    Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("27") and len(d) == 11 and d[2] in "12345") or \
        (len(d) == 10 and d[0] == "0" and d[1] in "12345")


def _is_colombia_landline(phone):
    """True for a Colombian landline: +57 + 10 digits starting with 60
    (601 Bogota, 602 Cali, 604 Medellin, 605 Barranquilla/Cartagena, 606,
    607, 608), or a local 10-digit number starting with 60. Mobiles start
    with 3 (300-359). Added Dec 6, 2026 (Bogota ultra-marathon).
    Mirrors gapcheck/whatsapp_finder."""
    d = _digits(phone)
    return (d.startswith("57") and len(d) == 12 and d[2:4] == "60") or \
        (len(d) == 10 and d.startswith("60"))


def _is_landline_number(digits):
    """True if a digit string is a landline (or toll-free) number in any
    country the pipeline filters (UAE, Qatar, Bahrain, Hong Kong, Singapore,
    Australia, UK, New Zealand, Malaysia, South Africa, Colombia). Defense in depth
    for whatsapp_number_for_ab: a finder-confirmed wa.me number that is
    itself a landline must never be labelled 'WhatsApp ...'. Added
    Dec 4, 2026 (Manama run: three sites link a +973 1... landline
    on wa.me)."""
    d = _digits(digits)
    if not d:
        return False
    if (len(d) == 7 and d.startswith("800")) or \
            (d.startswith(("971800", "974800", "973800")) and len(d) == 10):
        return True
    return (_is_qatar_landline(d) or _is_uae_landline(d)
            or _is_bahrain_landline(d) or _is_hongkong_landline(d)
            or _is_singapore_landline(d) or _is_australia_landline(d)
            or _is_uk_landline(d) or _is_newzealand_landline(d)
            or _is_malaysia_landline(d) or _is_southafrica_landline(d)
            or _is_colombia_landline(d))


def _is_uae_landline(phone):
    """True for a UAE landline: +971 + 9 digits starting with 2/3/4/6/7/9,
    or a local 9-digit number starting with one of those."""
    d = _digits(phone)
    return (d.startswith("971") and len(d) == 12 and d[3] in "234679") or \
        (len(d) == 9 and d[0] in "234679")


_KNOWN_CCS = ("974", "971", "966", "965", "968", "973", "962", "961", "852", "65",
              "234", "254", "52", "57", "44", "33", "49", "31", "34", "61",
              "91", "63", "62", "81", "82", "55", "27", "20", "1")


def _country_code(digits):
    """Calling code of an international digit string, or None when unknown."""
    for cc in _KNOWN_CCS:
        if digits.startswith(cc):
            return cc
    return None


def whatsapp_number_for_ab(phone, wa_status, finder):
    """Return (ab_text, effective_wa_status) for column AB.

    finder is the whatsapp_finder result for this lead ({} when the finder
    was not run or has no record for the lead). Added Dec 4, 2026 (Al
    Wakrah run): append.py used to build AB from the Maps phone plus
    gapcheck's whatsapp_status and never consulted the finder, so a lead
    whose site has a wa.me link (gapcheck "confirmed") got its Maps phone
    labelled "WhatsApp ..." even when that phone is a Qatar landline
    (+974 4...) and the site's real wa.me number is a different number.
    - A finder-confirmed wa.me number whose country code matches the Maps
      phone's wins: it is the business's real WhatsApp number.
    - A finder-confirmed number from a DIFFERENT country code (a wa.me link
      from a mismatched site, e.g. +506 on a Qatar lead) is ignored.
    - A landline Maps phone with no usable confirmed number is labelled
      "Phone ... (landline)", never "WhatsApp ...".
    """
    fconf = (finder or {}).get("confidence", "")
    fe164 = (finder or {}).get("whatsapp_e164", "")
    fdig = _digits(fe164)
    pdig = _digits(phone)
    if fconf == "confirmed" and fdig:
        # A finder-confirmed number that is itself a landline (a site
        # linking its landline on wa.me) is never a WhatsApp number.
        # Added Dec 4, 2026 (Manama run: Tadawi, +973 1367 1367).
        if _is_landline_number(fdig):
            return (f"Phone {phone} (landline)", "landline") if phone else ("", "landline")
        pcc = _country_code(pdig)
        fcc = _country_code(fdig)
        # The finder number is trusted only when its country code is known
        # and matches the Maps phone's (or the Maps phone has no known
        # code). An unrecognized code (a malformed wa.me link, or a number
        # from a mismatched site's country) is never trusted.
        if fcc is not None and (pcc is None or pcc == fcc):
            return f"WhatsApp {fe164}", "confirmed"
        # Unknown or different country code: the wa.me link came from a
        # mismatched site or is malformed. Ignore it; fall through to the
        # landline/candidate logic.
    if fconf == "landline" or wa_status == "landline":
        return (f"Phone {phone} (landline)", "landline") if phone else ("", "landline")
    if phone and (_is_qatar_landline(phone) or _is_uae_landline(phone) or _is_bahrain_landline(phone) or _is_hongkong_landline(phone) or _is_singapore_landline(phone) or _is_australia_landline(phone) or _is_uk_landline(phone) or _is_newzealand_landline(phone) or _is_malaysia_landline(phone) or _is_southafrica_landline(phone) or _is_colombia_landline(phone)):
        return f"Phone {phone} (landline)", "landline"
    if phone:
        return f"WhatsApp {phone}", wa_status
    return "", wa_status


def build_row(r, sheet_row):
    site = r.get("site", {}) or {}
    vertical = r.get("vertical", "clinic")
    gaps = r.get("gaps", [])
    rating = r.get("rating")
    reviews = r.get("reviews")
    rating_txt = f"{rating}* / {reviews} reviews" if rating and reviews else "rating not listed"
    fetch = site.get("fetch", "none")
    need_map = {
        "ai_agent_gap": "No AI agent; the business has no AI assistant answering questions, cancelling in natural language, or sending reminders",
        "no_website": "No website and no AI agent; clients write by phone/WhatsApp and the business has no AI assistant",
        "broken_site": "Website broken or placeholder; no AI agent",
        "thin_site": "Website thin/outdated; no AI agent",
        "no_english_us": "Site Spanish-only; no AI agent answering in English for US clients",
    }
    need = "; ".join(need_map[g] for g in gaps if g in need_map) or "No AI agent; messages go unanswered after hours"
    evidence = (f"Automated Tier B check {RUN_LABEL}: {rating_txt}. Website {r.get('website') or 'none'} "
                f"(fetch: {fetch}). Strong booking calendar: {'yes' if site.get('strong_booking') else 'no'}. "
                f"AI chat widget: {'yes' if site.get('has_chat') else 'no'}. "
                f"AI chatbot already on site: {'yes' if site.get('has_ai_chatbot') else 'no'}. "
                f"WhatsApp link on site: {'yes' if site.get('has_whatsapp') else 'no'}. "
                f"Public email: {', '.join(site.get('emails', [])) or 'none found'}.")
    if r.get("services"):
        # The specific services found on the site, so the draft's offer names
        # what they actually offer instead of the generic word "services".
        svc = ", ".join(s[0] for s in r["services"])
        evidence += f" Services on site: {svc}."
    if site.get("stale_year"):
        evidence += f" Latest copyright year found: {site['stale_year']}."
    phone = r.get("phone", "")
    emails = site.get("emails", [])
    social = ", ".join(site.get("social", []))
    website = r.get("website") or r.get("maps_url") or ""
    score = min(95, int(r.get("score", 0)))
    priority = "High" if score >= 80 else ("Medium" if score >= 65 else "Low")
    # The channel is the draft's channel (WhatsApp for MX/UAE, SMS for US/CA/GB/AU/IE/NZ),
    # not the phone's presence: a lead with a phone but an SMS channel still gets SMS.
    raw_channel = (r.get("draft_channel") or ("whatsapp" if phone else ("email" if emails else "whatsapp"))).lower()
    channel = {"whatsapp": "WhatsApp", "sms": "SMS", "email": "Email"}.get(raw_channel, "WhatsApp")
    # WhatsApp status: confirmed means a wa.me link was found on the site;
    # candidate means a phone exists but no wa.me link, so whether the number is
    # on WhatsApp is unproven. Tier A must confirm a candidate number before
    # anything is sent to it.
    wa_status = r.get("whatsapp_status", "candidate" if phone else "none")
    # The AB number and the effective status come from
    # whatsapp_number_for_ab, which consults the finder result attached by
    # main(): a finder-confirmed wa.me number wins over the Maps phone, and
    # a landline Maps phone is labelled "Phone ... (landline)" even when
    # gapcheck said "confirmed" (its has_whatsapp also matches share
    # buttons). Added Dec 4, 2026 (Al Wakrah run: 8 appended rows carried a
    # landline Maps phone, or the wrong number, labelled "WhatsApp ...").
    alt, wa_status = whatsapp_number_for_ab(phone, wa_status, r.get("_finder"))
    notes = (f"Tier B (ultra-marathon pilot): gap found by scripted website check {RUN_LABEL}, "
             f"not a live browser visit. WhatsApp number {wa_status}; verify live before sending. "
             f"Fetch: {fetch}. English ratio: {site.get('english_ratio')}. "
             f"A/B variant: {r.get('draft_variant', 'A')}.")
    all_alt = "; ".join(x for x in [f"Phone {phone}" if phone else "",
                                     f"Email {emails[0]}" if emails else "",
                                     f"Social: {social}" if social else ""] if x)
    # Column G is the decision-maker name, when the gap check found one on the
    # site or in the listing. Added Dec 2, 2026 (critique fix).
    return [str(sheet_row + 10), r.get("name_clean") or r.get("name", ""), website, INDUSTRY.get(vertical, vertical),
            LOCATION, PLATFORM, r.get("dm_name", "") or "", "", emails[0] if emails else "", "",
            need, evidence,
            "24/7 AI agent on WhatsApp (answers questions, cancels, reminds, books)" if CHANNEL == "whatsapp" else "24/7 AI agent on SMS (answers questions, cancels, reminds, books)",
            "$2,000", str(score), priority, r.get("draft", ""),
            ", ".join(x for x in [website, r.get("maps_url", "")] if x),
            DISC, "Not Contacted", FU, "Automated check only", "Automated check",
            "Automated check", "Automated check", notes, DISC, alt, all_alt, AD,
            AE_FORMULA.replace("{ROW}", str(sheet_row)), DISC, channel]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--crm", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--city", default="Sharjah",
                    help="city name, e.g. Mexicali (sets PLATFORM, AD, and the AE formula city)")
    ap.add_argument("--location", default="Sharjah, UAE",
                    help="location text for column E, e.g. 'Mexicali, Mexico'")
    ap.add_argument("--channel", choices=["whatsapp", "sms"], default="whatsapp",
                    help="outreach channel for this city (WhatsApp for MX/UAE, SMS for US)")
    ap.add_argument("--date", default=date.today().isoformat(),
                    help="run date YYYY-MM-DD; sets discovery date, follow-up (+3 days), AD stamp (default: today)")
    ap.add_argument("--whatsapp", default=None,
                    help="whatsapp_finder output JSON; when given, the AB number "
                         "uses the finder-confirmed wa.me number and a landline "
                         "Maps phone is labelled as a landline (Al Wakrah fix, "
                         "Dec 4, 2026)")
    args = ap.parse_args()
    # Set the city-specific constants from the flags, so a multi-city run does
    # not need a hand edit of this file per city. Added Dec 2, 2026 for the
    # 20-city Mexico ultra-marathon.
    global PLATFORM, AD, CITY, LOCATION, CHANNEL, AE_FORMULA
    CITY = args.city
    LOCATION = args.location
    CHANNEL = args.channel
    set_run_date(args.date)
    chan_label = "WhatsApp" if CHANNEL == "whatsapp" else "SMS"
    PLATFORM = f"{CITY} {chan_label} (Google Maps Ultra-Marathon)"
    AE_FORMULA = AE_FORMULA.replace("Sharjah", CITY)
    data = json.load(open(args.inp))
    crm = json.load(open(args.crm))
    # Attach whatsapp_finder results (by place_id) so build_row can use the
    # finder-confirmed wa.me number for AB, and upgrade each row's status to
    # the effective one (a finder landline makes the existing landline skip
    # rule apply even when gapcheck said "confirmed"). Added Dec 4, 2026
    # (Al Wakrah run).
    finder_by_pid = {}
    if args.whatsapp:
        for fr in json.load(open(args.whatsapp)).get("results", []):
            finder_by_pid[fr.get("place_id", "")] = fr
        for r in data["rows"]:
            r["_finder"] = finder_by_pid.get(r.get("place_id", ""), {})
            _ab, _eff = whatsapp_number_for_ab(
                r.get("phone", ""),
                r.get("whatsapp_status", "candidate" if r.get("phone") else "none"),
                r["_finder"])
            r["whatsapp_status"] = _eff
    FIRST_ROW = first_free_row()
    print(f"first free sheet row: {FIRST_ROW}")
    names = set(crm.get("names", []))
    hosts = set(crm.get("websites", []))
    phones = set(crm.get("phones", []))
    rows, skipped = [], []
    # Intra-batch dedupe: the CRM check above only catches businesses already in
    # the sheet. Two candidates in the SAME run can share a phone or a website
    # (Sharjah audit, Dec 2, 2026: "Sharjah Orthodontist" and "Dr. Srinivasa R
    # Bogavilli" shared a phone; "Imanco" and "Imanco Trading" shared a website),
    # and both would be appended. Track what this batch already kept.
    # A shared platform host (facebook.com, instagram.com) is NOT a duplicate:
    # different businesses on the same platform have different pages, so platform
    # hosts are excluded from the website dedupe (San Diego audit, Dec 2, 2026).
    PLATFORM_HOSTS = {"facebook.com", "instagram.com", "linkedin.com", "x.com",
                      "twitter.com", "youtube.com", "tiktok.com", "yelp.com"}
    batch_phones, batch_hosts = set(), set()
    for r in data["rows"]:
        # A lead whose site already runs an AI chatbot gets no standard draft
        # (the pitch would be false). It is skipped from the append, not
        # pitched as if it had no agent. Added Dec 2, 2026 (critique fix).
        if r.get("draft_gap") == "has_ai_chatbot" or not r.get("draft"):
            skipped.append((r.get("name"), "already has an AI chatbot, no draft")); continue
        key_name = norm_name(r.get("name", ""))
        host = norm_host(r.get("website", ""))
        ph = norm_phone(r.get("phone", ""))
        if key_name and key_name in names:
            skipped.append((r.get("name"), "name in CRM")); continue
        if host and host in hosts and host not in PLATFORM_HOSTS:
            skipped.append((r.get("name"), "website in CRM")); continue
        if ph and ph in phones:
            skipped.append((r.get("name"), "phone in CRM")); continue
        if ph and ph in batch_phones:
            skipped.append((r.get("name"), "phone already in this batch")); continue
        if host and host in batch_hosts and host not in PLATFORM_HOSTS:
            skipped.append((r.get("name"), "website already in this batch")); continue
        if not r.get("phone") and not (r.get("site", {}).get("emails")):
            skipped.append((r.get("name"), "no contact path")); continue
        # A UAE landline is not a WhatsApp number, so a lead whose only phone
        # is a landline has no WhatsApp contact path. Skip it unless it has an
        # email (then the email is the contact path). Added Dec 2, 2026
        # (landline filter; the four Sharjah landline rows were removed the
        # same day after WhatsApp Web confirmed they are not on WhatsApp).
        if r.get("whatsapp_status") == "landline" and not (r.get("site", {}).get("emails")):
            skipped.append((r.get("name"), "landline phone only, no WhatsApp contact path")); continue
        if ph:
            batch_phones.add(ph)
        if host and host not in PLATFORM_HOSTS:
            batch_hosts.add(host)
        rows.append(r)
    print(f"dedupe: {len(data['rows'])} -> {len(rows)} kept, {len(skipped)} skipped")
    for name, why in skipped[:20]:
        print(f"  skip: {name} ({why})")
    sheet_rows = []
    for i, r in enumerate(rows):
        sheet_rows.append(build_row(r, FIRST_ROW + i))
    body = {"values": sheet_rows}
    CHUNK = 25
    for start in range(0, len(sheet_rows), CHUNK):
        chunk = sheet_rows[start:start + CHUNK]
        cmd = [CLI, "sheets", "spreadsheets", "values", "append",
               "--params", json.dumps({"spreadsheetId": SHEET, "range": "Leads CRM!A:AG",
                                       "valueInputOption": "USER_ENTERED"}),
               "--json", json.dumps({"values": chunk})]
        res = subprocess.run(cmd, capture_output=True, text=True)
        print(f"append chunk {start}-{start + len(chunk) - 1} rc=", res.returncode)
        print(res.stdout[:400])
        print(res.stderr[:300])
        if res.returncode != 0:
            print("APPEND FAILED at chunk", start, "rows not fully written"); sys.exit(1)
    # read-back verification
    last = FIRST_ROW + len(sheet_rows) - 1
    cmd2 = [CLI, "sheets", "spreadsheets", "values", "get",
            "--params", json.dumps({"spreadsheetId": SHEET,
                                    "range": f"Leads CRM!A{FIRST_ROW}:B{last}"})]
    res2 = subprocess.run(cmd2, capture_output=True, text=True)
    d2 = json.loads(res2.stdout)
    got = d2.get("values", [])
    print(f"read-back: {len(got)} rows in A{FIRST_ROW}:B{last} (expected {len(sheet_rows)})")
    assert len(got) == len(sheet_rows), "row count mismatch after append"
    json.dump({"first_row": FIRST_ROW, "last_row": last, "count": len(sheet_rows),
               "skipped": skipped, "ranks": [FIRST_ROW + i + 10 for i in range(len(sheet_rows))]},
              open(args.out, "w"), indent=1)
    print(f"appended rows {FIRST_ROW}-{last} (ranks {FIRST_ROW+10}-{last+10}) -> {args.out}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Mechanical audit for a Tier B city run (19-city run, Dec 5, 2026).

Checks every appended sheet row for the hard rules that used to need a
full manual read, and writes findings to {slug}-audit-rows.json:
- duplicates: same phone digits in AB, same website host, same normalized name
- non-SMBs: blocklist keywords in name/industry (hotel/cinema chains, mall,
  market, court, government, landmark, event)
- junk names: name is the city, ends with a building/street word, contains an
  address phrase, too short (<3 chars), dangling punctuation
- draft errors: >65 words, contains a link, contains "verified", contains
  "nobody"/"nadie", contains "WhatsApp" in an SMS-channel draft (a
  WhatsApp-channel draft legitimately says it), contains Spanish-only
  words in an English draft (a "Hola" draft is Spanish by design),
  "a appointment"
- DM name: a chrome/generic word (from gapcheck.CHROME_WORDS) or a
  business-type word, not a person's name
- vertical mismatch: the name contains a strong vertical keyword that
  contradicts the industry column

Usage: python3 audit_city.py --sheet-rows {slug}-sheet-rows.json --city {City} --out {slug}-audit-rows.json
The output lists remove[] and fix[] findings with row numbers and reasons.
Applying the findings to the sheet is a separate step (apply-audit script).
"""
import argparse
import ast
import json
import re
import sys
from collections import Counter, defaultdict
from urllib.parse import urlparse

sys.path.insert(0, __file__.rsplit("/", 1)[0])


def load_chrome_words():
    """Read the CHROME_WORDS set out of gapcheck.py's source (it is a local
    inside the DM extractor, not a module-level name). Strips # comments,
    then literal-evals the set so the audit stays in sync with gapcheck."""
    src = open(__file__.rsplit("/", 1)[0] + "/gapcheck.py").read()
    m = re.search(r"CHROME_WORDS = \{(.*?)\}", src, re.S)
    if not m:
        return set()
    body = "\n".join(
        line.split("#", 1)[0] for line in m.group(1).splitlines())
    try:
        return {w.lower() for w in ast.literal_eval("{" + body + "}")}
    except Exception:
        return set()


CHROME_WORDS = load_chrome_words()

NON_SMB = [
    "holiday inn", "ibis", "marriott", "hilton", "hyatt", "best western",
    "hampton", "motel 6", "super 8", "days inn", "ramada", "comfort inn",
    "sheraton", "westin", "courtyard", "fairfield", "residence inn",
    "pullman", "accor", "sofitel", "novotel", "mercure", "swissotel",
    "movenpick", "rotana", "millennium hotel", "premier inn", "travelodge",
    "cinepolis", "cinemex", "cineplex", "cineworld", "amc theatres",
    "regal cinemas", "cinemark", "odeon", "vue cinema",
    "monument", "tourist attraction", "customs", "consulate", "embassy",
    "municipal", "government", "ministry", "court", "tribunal",
    "mall", "souq", "souk", "shopping centre", "shopping center",
    "market", "triennial", "biennale", "expo", "exhibition",
    "fingerprint", "public health", "wwics",
    "hotel", "hostel", "resort", "casino", "nightclub",
]

BUILDING_WORDS = ("building", "tower", "street", "road", "avenue", "floor")
# Aligned with harvest.py JUNK_NAME_ENDINGS: "centre"/"center" is a normal
# UK business suffix ("London Dental Centre"), not a junk ending.
ADDRESS_PHRASES = ("building near", "near ", "opposite ", "next to ",
                   "behind ", "above ", "unit ", "suite ")

VERTICAL_KEYWORDS = [
    ("restaurant", ("restaurant", "cafe", "coffee", "pizza", "burger",
                    "bakery", "bistro", "diner", "eatery", "food")),
    ("dental", ("dental", "dentist", "orthodont", "implant", "endodont")),
    ("salon", ("salon", "barber", "nail", "beauty", "hair")),
    ("medspa", ("med spa", "medspa", "aesthetic", "botox", "laser")),
    ("veterinary", ("veterinary", "vet", "animal hospital")),
    ("clinic", ("clinic", "physio", "chiropract", "podiatr", "ent")),
    ("auto", ("auto", "garage", "mechanic", "car repair", "detailing")),
    ("legal", ("lawyer", "solicitor", "attorney", "law firm", "legal")),
    ("fitness", ("gym", "fitness", "yoga", "pilates", "crossfit")),
    ("home", ("plumb", "roof", "hvac", "electrician", "heating")),
]
# Matched with word boundaries (see _has_vertical): a substring match
# misfires ("ent" inside "Embankment", "Covent"). "hair transplant" is a
# medical procedure, not a salon: it is handled by the transplant check
# in the vertical loop, not by the "hair" keyword.

SPANISH_WORDS = ("hola", "usted", "gracias", "usted,", "clínica", "estética",
                 "peluquería", "abogado", "gracias", "buenos")


def norm_name(n):
    # Unicode-aware: \w keeps letters from any script (Arabic business
    # names normalize to their Arabic text, not to ""). The ASCII-only
    # [^a-z0-9] pattern stripped every Arabic letter, so a real Arabic
    # name normalized to "" and was wrongly flagged as a junk name
    # (Manama audit, Dec 5, 2026: three Arabic clinic/spa/lawyer names).
    return re.sub(r"[^\w]+", " ", (n or "").lower()).strip()


def host_of(url):
    try:
        h = urlparse(url or "").netloc.lower()
        return h[4:] if h.startswith("www.") else h
    except Exception:
        return ""


def phone_digits(ab):
    d = re.sub(r"\D", "", ab or "")
    # AB is "WhatsApp +44..." or "Phone +44... (landline)"; take the trailing
    # digits after the last space-separated token that looks like a number.
    m = re.findall(r"\+?[\d][\d\s\-()]{6,}", ab or "")
    if m:
        return re.sub(r"\D", "", m[-1])
    return d


def word_count(draft):
    return len((draft or "").split())


def _has_vertical(name, keywords):
    """True if any keyword matches as a whole word (or word start for the
    multi-word ones). A plain substring match misfires: "ent" is inside
    "Embankment" and "Covent", "vet" is inside "veteran". "ent" is
    matched as a WHOLE word only: a prefix match fires on "Enterprises"
    ("Al Premji Enterprises Ltd" is not a clinic, Vancouver audit,
    Dec 5, 2026), while a whole-word match still catches a real ENT
    clinic ("Calgary ENT Consultants")."""
    hay = " " + re.sub(r"[^a-z0-9]+", " ", (name or "").lower()) + " "
    for kw in keywords:
        if " " in kw:
            if f" {kw} " in hay:
                return True
        elif kw == "ent":
            if re.search(r"\bent\b", hay):
                return True
        elif re.search(rf"\b{re.escape(kw)}", hay):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet-rows", required=True)
    ap.add_argument("--city", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    rows = json.load(open(args.sheet_rows))
    city = args.city.lower()
    removes = []
    fixes = []

    def remove(row, reason):
        removes.append({"row": row["row"], "name": row["name"],
                        "reason": reason})

    def fix(row, kind, detail):
        fixes.append({"row": row["row"], "name": row["name"],
                      "kind": kind, "detail": detail})

    # Duplicates within the batch.
    by_phone = defaultdict(list)
    by_host = defaultdict(list)
    by_name = defaultdict(list)
    for r in rows:
        p = phone_digits(r.get("ab", ""))
        if p:
            by_phone[p].append(r)
        h = host_of(r.get("website", ""))
        # Platform hosts are NOT duplicates: different businesses on the
        # same platform have different pages. Matches append.py's
        # PLATFORM_HOSTS. Fixed Dec 5, 2026 (KL audit): two different
        # businesses with different TikTok profiles (Bengkel cat kereta
        # @mmgaragekl and Drone Shop drone.shop.kl) were flagged as a
        # duplicate because they share the host tiktok.com. The exclusion
        # list only had facebook.com, instagram.com, yelp.com.
        if h and h not in ("facebook.com", "instagram.com", "linkedin.com",
                           "x.com", "twitter.com", "youtube.com",
                           "tiktok.com", "yelp.com"):
            by_host[h].append(r)
        n = norm_name(r.get("name", ""))
        if n:
            by_name[n].append(r)
    for p, rs in by_phone.items():
        if len(rs) > 1:
            for r in rs[1:]:
                remove(r, f"duplicate phone {p} (also row {rs[0]['row']})")
    for h, rs in by_host.items():
        if len(rs) > 1:
            for r in rs[1:]:
                remove(r, f"duplicate website host {h} (also row {rs[0]['row']})")
    for n, rs in by_name.items():
        if len(rs) > 1:
            for r in rs[1:]:
                remove(r, f"duplicate name '{n}' (also row {rs[0]['row']})")

    removed_rows = {r["row"] for r in removes}

    for r in rows:
        if r["row"] in removed_rows:
            continue
        name = r.get("name", "")
        lname = name.lower()
        industry = (r.get("industry", "") or "").lower()
        draft = r.get("draft", "") or ""
        # Non-SMBs.
        for kw in NON_SMB:
            if kw in lname or kw in industry:
                remove(r, f"non-SMB keyword '{kw}'")
                break
        if r["row"] in {x["row"] for x in removes}:
            continue
        # Junk names.
        if norm_name(name) == city or norm_name(name) == "":
            remove(r, "junk name: city name or empty")
        elif (lname.rstrip().endswith(BUILDING_WORDS)
              and len(name.split()) <= 3
              and "off-road" not in lname and "off road" not in lname):
            # "Off-Road" is a business descriptor (an off-road vehicle
            # shop), not a street name. "North Shore Off-Road" is a real
            # business; the "road" in "off-road" must not trigger this.
            remove(r, f"junk name: ends with a building/street word: '{name}'")
        elif any(p in lname for p in ADDRESS_PHRASES):
            remove(r, f"junk name: address phrase in name: '{name}'")
        elif len(name.strip()) < 3:
            remove(r, f"junk name: too short: '{name}'")
        elif re.search(r"[\(\-,]$", name.strip()):
            fix(r, "name", f"dangling punctuation in name: '{name}'")
        # Draft errors.
        if draft:
            wc = word_count(draft)
            if wc > 65:
                fix(r, "draft", f"draft is {wc} words, over 65")
            if "http" in draft or "www." in draft:
                fix(r, "draft", "draft contains a link")
            if "verif" in draft.lower():
                fix(r, "draft", "draft contains 'verified'")
            if "nobody" in draft.lower() or "nadie" in draft.lower():
                fix(r, "draft", "draft contains 'nobody'/'nadie'")
            # "WhatsApp" is only an error in an SMS-channel draft: a
            # WhatsApp-channel draft legitimately says "en su WhatsApp" /
            # "on your WhatsApp". The sheet row's channel (column AG)
            # decides; an empty channel keeps the old behaviour (flag).
            # Fixed Dec 6, 2026 (Bogota run: every Spanish WhatsApp draft
            # was wrongly flagged as an SMS error).
            if "whatsapp" in draft.lower() and (r.get("channel", "") or "").strip().lower() != "whatsapp":
                fix(r, "draft", "SMS draft mentions WhatsApp")
            if "a appointment" in draft.lower():
                fix(r, "draft", "draft says 'a appointment'")
            # Spanish words are only an error in an English draft: a
            # Spanish draft ("Hola ...") is Spanish by design. The greeting
            # decides the draft language (the template always opens "Hola"
            # in Spanish, "Hi" in English). Fixed Dec 6, 2026 (Bogota run:
            # all 364 Spanish drafts were wrongly flagged as English
            # drafts containing Spanish words).
            _draft_words = set(re.findall(r"[a-záéíóúñ]+", draft.lower()))
            if (not draft.lstrip().lower().startswith("hola")
                    and any(w.strip(",") in _draft_words for w in SPANISH_WORDS)):
                fix(r, "draft", "English draft contains Spanish words")
        # DM name: a chrome/generic word, not a person's name. Strip a
        # leading "Dr." first: "Dr." is a title, and "dr" is in the chrome
        # set, so checking the first word flags every "Dr. <Name>".
        dm = (r.get("dm_name", "") or "").strip()
        if dm:
            parts = dm.split()
            if parts and parts[0].rstrip(".").lower() == "dr":
                parts = parts[1:]
            first = parts[0].strip(",.").lower() if parts else ""
            if first and first in CHROME_WORDS:
                fix(r, "dm", f"junk DM name '{dm}' (chrome word)")
            elif first in ("the", "a", "an"):
                fix(r, "dm", f"suspicious DM name '{dm}'")
        # A government website is not an SMB (a council site, a public
        # park, a government service). The name rarely says so.
        host = host_of(r.get("website", ""))
        if host and (host.endswith(".gov.uk") or host.endswith(".gov")
                     or host.endswith(".gov.au") or host.endswith(".gov.za")
                     or ".gov." in host):
            remove(r, f"government website {host}, not an SMB")
            continue
        # Vertical mismatch: name keyword contradicts the industry column.
        # "hair transplant" is a medical procedure, not a salon.
        lname_words = norm_name(name)
        for vert, kws in VERTICAL_KEYWORDS:
            if vert == "salon" and "transplant" in lname_words:
                continue
            if _has_vertical(name, kws):
                if vert not in industry and industry not in ("", vert):
                    fix(r, "vertical",
                        f"name suggests '{vert}' but industry is "
                        f"'{r.get('industry', '')}'")
                break

    out = {"city": args.city, "rows_audited": len(rows),
           "remove": removes, "fix": fixes,
           "counts": {"remove": len(removes), "fix": len(fixes)}}
    json.dump(out, open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"audited {len(rows)} rows: {len(removes)} remove, {len(fixes)} fix -> {args.out}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Tier B harvest, channel A: bulk place discovery via local-search (scriptable,
no Google Maps API quota).

This is ONE of several harvest channels (see ultra-marathon-mode.md, Sources).
The other channels are browser Google Maps (maps_browser_brief.md, scroll-and-
capture in a real browser), the Places connector, and Google web search. All
channels write the same shared candidate format; merge_harvest.py combines them
into one list for gapcheck.py.

Usage:
  python3 harvest.py --city Tijuana --location "Tijuana, Baja California, Mexico" --out candidates.json

One local-search call per vertical (up to 6 query variants each). Dedupes by
place_id, keeps only results in the target city/country, and saves raw candidates.
Reusable for any city: pass --city/--location and edit VERTICALS if needed.
"""
import argparse, json, re, subprocess, sys, unicodedata

VERTICALS = {
    "dental": ["dentists in {city}", "dentistas en {city}", "dental clinic {city}", "orthodontist {city}"],
    "medspa": ["med spa {city}", "medical spa {city}", "clinica estetica {city}", "aesthetic clinic {city}"],
    "veterinary": ["veterinarians in {city}", "veterinarias en {city}", "veterinary clinic {city}"],
    "auto": ["auto repair {city}", "taller mecanico {city}", "car detailing {city}", "auto body shop {city}"],
    "salon": ["hair salon {city}", "salon de belleza {city}", "barber shop {city}", "nail salon {city}"],
    "restaurant": ["restaurants in {city}", "restaurantes en {city}", "cafe {city}"],
    "clinic": ["medical clinic {city}", "clinica medica {city}", "physiotherapy {city}", "fisioterapia {city}", "chiropractor {city}"],
    "home": ["roofing {city}", "plumbing {city}", "plomero {city}", "hvac {city}", "electrician {city}"],
    "legal": ["immigration lawyer {city}", "abogado {city}", "notario {city}", "law firm {city}"],
    "fitness": ["gym {city}", "gimnasio {city}", "yoga studio {city}", "pilates {city}"],
}

# Non-Latin names for cities whose Maps locality/region come back in the local
# script (Arabic for the UAE). The city filter accepts the Latin name or the
# local-script name. A locality/region in a non-Latin script that does NOT match
# the target city's alias is REJECTED: it is a different city in its own script
# (Dubai دبي and Ajman عجمان both leaked into the Sharjah harvest when the filter
# accepted any non-Latin locality). Add an alias here before harvesting a city
# whose locality comes back non-Latin.
# Added Dec 2, 2026: Sharjah local-search returns locality "الشارقة", which the
# old Latin-only filter rejected, so the whole Sharjah harvest came back empty.
CITY_ALIASES = {
    "sharjah": ["الشارقة"],
    "dubai": ["دبي"],
    "abu dhabi": ["أبوظبي", "ابوظبي"],
    "doha": ["الدوحة"],
    "al rayyan": ["الريان"],
    "al wakrah": ["الوكرة"],
    "manama": ["المنامة"],
    "muharraq": ["المحرق"],
    "riffa": ["الرفاع"],
}

def _fold(s):
    """Strip accents and lowercase: 'Juárez' -> 'juarez', 'Cancún' -> 'cancun'.
    Added Dec 3, 2026: an unaccented --city (Juarez, Leon, Queretaro, Merida,
    Cancun) returned 0 matches because the Maps locality carries the accent.
    Both sides are folded so either spelling matches."""
    nfkd = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()

def city_matches(city, locality, region):
    """True when the result is in the target city. Accepts an empty locality,
    or the city name (Latin or local-script alias) in locality/region. A
    non-Latin locality that is not the target city's alias is a different
    city and is rejected."""
    hay = _fold(f"{locality} {region}")
    if not hay.strip():
        return True
    if _fold(city) in hay:
        return True
    for alias in CITY_ALIASES.get(city.lower(), []):
        if alias in hay:
            return True
    return False

# Non-SMBs that slip in from broad place queries and must be dropped before the
# gap check. Added Dec 2, 2026 after Holiday Inn, Ibis, Cinepolis, a monument,
# and a customs office reached the Tijuana pilot. Expanded Dec 2, 2026 after the
# Sharjah audit found a Pullman hotel, a mall, a souq, a Sharia court, an
# architecture triennial, an immigration fingerprint centre, and a WWICS branch
# in the appended rows. Matches name or description.
BLOCKLIST = [
    "holiday inn", "ibis", "marriott", "hilton", "hyatt", "best western",
    "hampton", "motel 6", "super 8", "days inn", "ramada", "comfort inn",
    "quality inn", "la quinta", "doubletree", "sheraton", "westin",
    "courtyard", "fairfield", "residence inn", "aloft", "embassy suites",
    "red roof", "travelodge", "econo lodge", "howard johnson", "clarion",
    "sleep inn", "candlewood", "staybridge", "crowne plaza",
    "intercontinental", "kimpton", "indigo",
    "pullman", "accor", "sofitel", "novotel", "mercure", "swissotel",
    "movenpick", "rotana", "millennium hotel",
    "cinepolis", "cinemex", "cineplex", "cineworld", "amc theatres",
    "regal cinemas", "cinemark",
    "monument", "monumento", "tourist attraction",
    "customs", "aduana", "garita", "consulate", "consulado", "embassy",
    "embajada", "municipal", "ayuntamiento", "government", "gobierno",
    "mall", "souq", "souk", "shopping centre", "shopping center",
    "market", "court", "tribunal", "triennial", "biennale", "expo",
    "exhibition", "fingerprint", "public health", "ministry",
    "wwics",
]

def is_blocked(name, description):
    hay = f"{name} {description}".lower()
    return any(b in hay for b in BLOCKLIST)

# Names that are not a business at all. A candidate whose name is just the city,
# ends with a building/street word, or contains an address-fragment phrase is
# dropped before the gap check. The ending-word check is deliberate: "Sharjah
# Tower" and "Wadea Bin Amr Street" are places, but "Main Street Cafe" and
# "Al Majaz Tower Restaurant" are businesses and must not be blocked.
# Added Dec 2, 2026 after the Sharjah audit found rows named just "Sharjah"
# and "Al waseem Building Near" in the appended rows.
JUNK_NAME_ENDINGS = ("building", "tower", "street", "road", "avenue", "floor")
JUNK_NAME_PHRASES = ("building near", "near ", "opposite ", "next to ", "behind ")

def is_junk_name(name, city):
    """True when the name is not a business: just the city name, ending with a
    building/street word, or containing an address-fragment phrase."""
    n = re.sub(r"[^a-z0-9 ]", " ", (name or "").lower())
    n = re.sub(r"\s+", " ", n).strip()
    if not n:
        return True
    if _fold(n) == _fold(city):
        return True
    words = n.split()
    if words and words[-1] in JUNK_NAME_ENDINGS:
        return True
    for p in JUNK_NAME_PHRASES:
        if p in n:
            return True
    return False

def run_search(queries, location):
    cmd = ["/opt/hatch/bin/local-search", "--location", location, "--search-type", "discovery"]
    for q in queries[:6]:
        cmd += ["--query", q]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(f"  local-search failed rc={r.returncode}: {r.stderr[:300]}", file=sys.stderr)
        return []
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        print("  local-search returned non-JSON", file=sys.stderr)
        return []
    return d.get("results", [])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", required=True)
    ap.add_argument("--location", required=True, help="e.g. 'Tijuana, Baja California, Mexico'")
    ap.add_argument("--country", default="MX")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    seen = {}
    per_vertical = {}
    for vertical, templates in VERTICALS.items():
        queries = [t.format(city=args.city) for t in templates]
        print(f"[{vertical}] queries: {queries}")
        results = run_search(queries, args.location)
        print(f"[{vertical}] returned {len(results)} places")
        kept = 0
        for res in results:
            pid = str(res.get("place_id", ""))
            if not pid or pid in seen:
                continue
            addr = res.get("address", {}) or {}
            if (addr.get("country", "") or "").upper() != args.country.upper():
                continue
            if not city_matches(args.city, addr.get("locality", "") or "",
                                addr.get("region", "") or ""):
                continue
            if is_blocked(res.get("name", ""), res.get("description", "")):
                continue
            if is_junk_name(res.get("name", ""), args.city):
                continue
            seen[pid] = {
                "place_id": pid,
                "vertical": vertical,
                "name": res.get("name", ""),
                "address": addr,
                "phone": res.get("phone_number", ""),
                "website": res.get("website", ""),
                "description": res.get("description", ""),
                "latitude": res.get("latitude"),
                "longitude": res.get("longitude"),
                "maps_url": (res.get("links") or [{}])[0].get("url", "") if res.get("links") else "",
            }
            kept += 1
        per_vertical[vertical] = kept
        print(f"[{vertical}] kept {kept} new")
    out = {"city": args.city, "location": args.location,
           "per_vertical": per_vertical, "candidates": list(seen.values())}
    json.dump(out, open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"TOTAL unique candidates: {len(seen)} -> {args.out}")

if __name__ == "__main__":
    main()

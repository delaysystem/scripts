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

One local-search call per 6 queries, batched per vertical. Each vertical runs
its broad templates plus up to --max-specific (default 12) specific-type
queries from smb_types.py (the 450 specific SMB types, added Dec 5, 2026),
rotated by --type-offset so a multi-city run covers all of them. Dedupes by
place_id, keeps only results in the target city/country, and saves raw candidates.
Reusable for any city: pass --city/--location and edit VERTICALS if needed.
"""
import argparse, json, re, subprocess, sys, time, unicodedata

# The 450 specific SMB types (smb_types.py, added Dec 5, 2026, Joe: "add the
# 451 types" - the real count is 450; the 451st was a "2026." line in one
# file's header). Each maps to a parent broad vertical. The specific types are
# the harvest queries: a specific type finds businesses the broad query misses.
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from smb_types import VERTICAL_QUERIES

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
    # New broad verticals (Dec 5, 2026) for the specific types that fit none
    # of the original 10. Each gets broad templates plus its specific types.
    "professional": ["accountant {city}", "real estate agent {city}", "insurance agent {city}", "financial advisor {city}", "marketing agency {city}", "business consultant {city}"],
    "education": ["tutoring {city}", "driving school {city}", "music school {city}", "language school {city}", "coding bootcamp {city}"],
    "pet": ["pet grooming {city}", "pet boarding {city}", "dog trainer {city}", "pet daycare {city}"],
    "hospitality": ["bed and breakfast {city}", "hostel {city}", "tour operator {city}", "brewery {city}", "winery {city}"],
    "retail": ["bridal shop {city}", "jeweler {city}", "florist {city}", "tailor {city}", "computer repair {city}"],
    "events": ["wedding venue {city}", "event planner {city}", "photographer {city}", "banquet hall {city}", "funeral home {city}"],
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
    # Penang, Dec 5, 2026: local-search returns Penang businesses with a
    # town locality (George Town, Jelutong, ...) and region code "PNG"
    # (Pulau Pinang), never the string "Penang", so city_matches rejected
    # 2,832 of 2,833 returned places and the harvest kept 1 candidate.
    "penang": ["pulau pinang", "png"],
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

# Country names to ISO codes. local-search returns address.country as the
# ISO code ("CA", "AU", "GB"), but --country is easy to pass as a full name
# ("Canada"); a name that does not match the ISO code rejects every result
# (Toronto, Dec 5, 2026: --country Canada kept 0 of 2,832 places because
# the country field is "CA"). normalize_country maps a full name to its
# code and passes a 2-letter code through unchanged, so either form works.
COUNTRY_ALIASES = {
    "mexico": "MX", "canada": "CA", "united states": "US", "usa": "US",
    "us": "US", "united kingdom": "GB", "uk": "GB", "great britain": "GB",
    "australia": "AU", "bahrain": "BH", "new zealand": "NZ",
    "malaysia": "MY", "south africa": "ZA", "united arab emirates": "AE",
    "uae": "AE", "qatar": "QA", "hong kong": "HK", "singapore": "SG",
    "spain": "ES", "france": "FR", "germany": "DE", "netherlands": "NL",
    "ireland": "IE", "colombia": "CO",
}


def normalize_country(country):
    """Return the ISO code for a --country value: a full name ("Canada")
    maps to its code ("CA"); "UK" maps to "GB"; a 2-letter code passes
    through unchanged."""
    c = (country or "").strip()
    alias = COUNTRY_ALIASES.get(c.lower())
    if alias:
        return alias
    return c.upper()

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

def run_search(queries, location, retries=1):
    """One local-search call with up to 6 queries. Returns the results list.

    Added Dec 5, 2026 (Sydney run): local-search 429s when the 520-query
    harvest fires ~87 calls in ~35s with no pacing, so 11 verticals came
    back empty. On a 429 the call backs off 60s and retries once; the
    batched caller also paces 2s between chunks (mode doc failure
    handling: back off, slow to 1 request per 2 seconds, resume)."""
    cmd = ["/opt/hatch/bin/local-search", "--location", location, "--search-type", "discovery"]
    for q in queries[:6]:
        cmd += ["--query", q]
    for attempt in range(retries + 1):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            if "429" in (r.stderr or "") and attempt < retries:
                print("  local-search 429, backing off 60s and retrying", file=sys.stderr)
                time.sleep(60)
                continue
            print(f"  local-search failed rc={r.returncode}: {r.stderr[:300]}", file=sys.stderr)
            return []
        try:
            d = json.loads(r.stdout)
        except json.JSONDecodeError:
            print("  local-search returned non-JSON", file=sys.stderr)
            return []
        return d.get("results", [])
    return []

def run_search_batched(queries, location):
    """All queries for one vertical, in chunks of 6 (one local-search call per
    chunk). Added Dec 5, 2026: a vertical now carries its broad templates PLUS
    its specific-type queries (up to ~77 for home), far more than 6, so the
    queries are batched and the results merged. A failed chunk is skipped, not
    fatal: the other chunks still run."""
    out = []
    for i in range(0, len(queries), 6):
        chunk = queries[i:i + 6]
        out.extend(run_search(chunk, location))
        if i + 6 < len(queries):
            time.sleep(2)  # pace to 1 request per ~2s; see run_search
    return out

def assemble_queries(vertical, city, max_specific, type_offset=0):
    """Broad templates plus specific-type queries for one vertical.

    max_specific 0 means ALL specific types for the vertical; a positive
    number caps the slice, rotated by type_offset so a multi-city run
    covers all of them.
    """
    queries = [t.format(city=city) for t in VERTICALS[vertical]]
    specific = VERTICAL_QUERIES.get(vertical, [])
    if specific:
        start = type_offset % len(specific)
        ordered = specific[start:] + specific[:start]
        limit = max_specific if max_specific > 0 else len(ordered)
        queries += [t.format(city=city) for t in ordered[:limit]]
    return queries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", required=True)
    ap.add_argument("--location", required=True, help="e.g. 'Tijuana, Baja California, Mexico'")
    ap.add_argument("--country", default="MX")
    ap.add_argument("--out", required=True)
    # Specific-type queries per vertical, added Dec 5, 2026. A vertical can
    # carry up to 77 specific types (home); querying all of them every city
    # is ~13 local-search calls for that vertical alone. --max-specific caps
    # how many specific types are queried per vertical per city; 0 means
    # ALL specific types (default, raised Dec 5 per Joe: "do 4"). Pass a
    # positive number plus --type-offset to rotate a slice so a multi-city
    # run covers all of them (pass city_index * max_specific). The broad
    # templates always run.
    ap.add_argument("--max-specific", type=int, default=0,
                    help="specific-type queries per vertical per city (0 = all, default 0)")
    ap.add_argument("--type-offset", type=int, default=0,
                    help="rotate the specific-type slice (default 0)")
    args = ap.parse_args()
    # Normalize --country to its ISO code ("Canada" -> "CA"): local-search
    # returns address.country as the code, and a name rejects every result.
    args.country = normalize_country(args.country)

    seen = {}
    per_vertical = {}
    for vertical, templates in VERTICALS.items():
        queries = assemble_queries(vertical, args.city, args.max_specific, args.type_offset)
        print(f"[{vertical}] queries: {len(queries)} ({len(templates)} broad + {len(queries) - len(templates)} specific)")
        results = run_search_batched(queries, args.location)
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

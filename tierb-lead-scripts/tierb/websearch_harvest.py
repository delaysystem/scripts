#!/usr/bin/env python3
"""Tier B web-search harvest: convert browser.search results to the shared candidate format.

Channel D. `browser.search` (the agent's web search tool) finds businesses
that `local-search` (channel A) misses, especially small businesses with a
website but a thin Maps presence. This script takes a JSON file of search
results and writes a candidates file in the shared format, so
merge_harvest.py can combine it with the local-search harvest and dedupe
across channels.

Input format: a JSON list (or {"results": [...]}) of dicts, each with:
  - title or name: the business name (search result title, often "Name - City")
  - url or website: the result URL
  - snippet or description: the search snippet (phone numbers are pulled from it)
  - phone (optional): a phone number if the caller already extracted one
  - address / locality (optional)

Output: {"city", "location", "candidates": [...]} in the harvest.py shape,
each candidate with source_channel "web_search" and place_id "" (web search
returns no place_id, so merge_harvest.py dedupes these by normalised name +
phone digits, else name + website host).

Rules:
  - The title is cleaned: a trailing " - City" / " | City" / " in City" is cut.
  - The URL is kept as website unless it is a known aggregator/directory
    (yelp, tripadvisor, google maps, yellowpages, foursquare, zomato); those
    results are skipped, since the listing page is not the business.
  - A Facebook or Instagram URL is kept as the website: for many small
    businesses it is their only web presence, and local-search does the same.
  - Phone is extracted from the snippet with an international-format regex;
    a plain local number is kept only when the caller passes --country-code.
  - Results with neither a phone nor a website are skipped: with no contact
    path the lead cannot be worked.

Usage:
  python3 websearch_harvest.py --in websearch-doha-dental.json --city Doha \\
      --location "Doha, Qatar" --country QA --country-code +974 --out websearch-doha-dental-candidates.json
"""
import argparse, json, re, sys

AGGREGATORS = ("yelp.", "tripadvisor.", "google.com/maps", "maps.google.",
               "yellowpages.", "foursquare.", "zomato.", "trustpilot.",
               "bbb.org", "angi.com", "thumbtack.com", "houzz.com")

PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")

def clean_name(title, city):
    name = (title or "").strip()
    for sep in (" - ", " | ", " \u2013 ", " \u2014 "):
        if sep in name:
            name = name.split(sep)[0].strip()
    m = re.search(rf"\s+in\s+{re.escape(city)}\s*$", name, re.I)
    if m:
        name = name[:m.start()].strip()
    return name

def extract_phone(snippet, country_code):
    for m in PHONE_RE.finditer(snippet or ""):
        raw = m.group(0).strip()
        digits = re.sub(r"\D", "", raw)
        if raw.startswith("+") and len(digits) >= 8:
            return "+" + digits
        if country_code and len(digits) >= 7:
            return country_code + digits.lstrip("0")
    return ""

def is_aggregator(url):
    u = (url or "").lower()
    return any(a in u for a in AGGREGATORS)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--city", required=True)
    ap.add_argument("--location", required=True)
    ap.add_argument("--country", default="MX")
    ap.add_argument("--country-code", default="",
                    help="e.g. +52, used to qualify a local-format phone from a snippet")
    ap.add_argument("--vertical", default="",
                    help="vertical to tag these candidates with (default: inferred empty)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    data = json.load(open(args.inp))
    results = data if isinstance(data, list) else data.get("results", []) or data.get("rows", []) or []
    cands, skipped_agg, skipped_nocontact = [], 0, 0
    for r in results:
        url = r.get("url") or r.get("website") or ""
        if is_aggregator(url):
            skipped_agg += 1
            continue
        name = clean_name(r.get("title") or r.get("name") or "", args.city)
        if not name:
            continue
        phone = r.get("phone") or extract_phone(r.get("snippet") or r.get("description") or "", args.country_code)
        website = url if url.startswith("http") else ""
        if not phone and not website:
            skipped_nocontact += 1
            continue
        addr = r.get("address") or {}
        if isinstance(addr, str):
            addr = {"street_address": addr}
        cands.append({
            "place_id": "",
            "vertical": args.vertical or r.get("vertical", ""),
            "name": name,
            "address": {"country": args.country, "locality": args.city,
                        "street_address": addr.get("street_address", "") if isinstance(addr, dict) else ""},
            "phone": phone,
            "website": website,
            "description": r.get("snippet") or r.get("description") or "",
            "latitude": r.get("latitude"),
            "longitude": r.get("longitude"),
            "maps_url": "",
            "source_channel": "web_search",
        })
    out = {"city": args.city, "location": args.location, "candidates": cands}
    json.dump(out, open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"[websearch] {len(results)} results -> {len(cands)} candidates "
          f"({skipped_agg} aggregator, {skipped_nocontact} no contact) -> {args.out}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Tier B top-up harvest: neighborhood-level queries to find candidates the city-wide
pass missed. Reuses harvest.py's VERTICALS but scopes queries to neighborhoods.

Usage: python3 topup.py --city Tijuana --location "Tijuana, Baja California, Mexico" \
         --exclude tijuana-candidates.json --out tijuana-topup-candidates.json
"""
import argparse, json, subprocess, sys
from harvest import VERTICALS, run_search

NEIGHBORHOODS = ["Zona Rio", "Playas de Tijuana", "Otay", "La Mesa",
                 "Sanchez Taboada", "El Florido", "Chapultepec", "Hipodromo"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", required=True)
    ap.add_argument("--location", required=True)
    ap.add_argument("--country", default="MX")
    ap.add_argument("--exclude", required=True, help="candidates file whose place_ids to skip")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    seen = set()
    try:
        prev = json.load(open(args.exclude))
        seen = {c["place_id"] for c in prev["candidates"]}
    except FileNotFoundError:
        pass
    new = {}
    per_vertical = {}
    for vertical, templates in VERTICALS.items():
        kept = 0
        for nb in NEIGHBORHOODS:
            queries = [t.format(city=f"{nb} {args.city}") for t in templates[:2]]
            results = run_search(queries, args.location)
            for res in results:
                pid = str(res.get("place_id", ""))
                if not pid or pid in seen or pid in new:
                    continue
                addr = res.get("address", {}) or {}
                if (addr.get("country", "") or "").upper() != args.country.upper():
                    continue
                loc = (addr.get("locality", "") or "")
                if args.city.lower() not in loc.lower() and loc:
                    continue
                new[pid] = {
                    "place_id": pid, "vertical": vertical, "name": res.get("name", ""),
                    "address": addr, "phone": res.get("phone_number", ""),
                    "website": res.get("website", ""), "description": res.get("description", ""),
                    "latitude": res.get("latitude"), "longitude": res.get("longitude"),
                    "maps_url": (res.get("links") or [{}])[0].get("url", "") if res.get("links") else "",
                }
                kept += 1
        per_vertical[vertical] = kept
        print(f"[{vertical}] new {kept}")
    out = {"city": args.city, "location": args.location, "per_vertical": per_vertical,
           "candidates": list(new.values())}
    json.dump(out, open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"TOTAL new top-up candidates: {len(new)} -> {args.out}")

if __name__ == "__main__":
    main()

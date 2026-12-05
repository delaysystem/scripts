#!/usr/bin/env python3
"""Tier B Places enrichment: fill gaps in harvested candidates via `places details`.

Channel C. `local-search` (channel A) sometimes returns a business with no
phone number, no review count, or no closure status. This script takes a
harvest.py candidates file, looks up every candidate that is missing a phone
(or has no rating) by its place_id through `/opt/hatch/bin/places details
--summary`, and fills in:

  - phone: details.phone_numbers.e164_number (fallback display_number)
  - rating_avg / rating_count: details.rating.avg_rating / num_rating
    (gapcheck scores 100+ reviews +10, 50+ +5)
  - permanently_closed / temporarily_closed: details flags, so the pipeline
    can drop closed businesses instead of drafting to them

Candidates with no place_id cannot be enriched and are passed through
unchanged. Nothing already present is overwritten. The enriched file keeps
the harvest.py shape (city, location, per_vertical, candidates) plus the
new fields on each enriched candidate, and source_channel "places" is added
to the list of channels that contributed to that candidate.

Usage:
  python3 places_enrich.py --in harvest-tijuana.json --out harvest-tijuana-enriched.json
"""
import argparse, json, re, subprocess, sys

PLACES_CLI = "/opt/hatch/bin/places"
BATCH = 20

def run_details(place_ids):
    """Call `places details --summary` for a batch of place_ids; return the parsed map."""
    cmd = [PLACES_CLI, "details"] + place_ids + ["--summary"]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        print(f"[places_enrich] details failed for batch of {len(place_ids)}: {out.stderr.strip()[:200]}", file=sys.stderr)
        return {}
    try:
        d = json.loads(out.stdout)
    except json.JSONDecodeError:
        print(f"[places_enrich] details returned non-JSON for batch of {len(place_ids)}", file=sys.stderr)
        return {}
    d.pop("_meta", None)
    return d

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    data = json.load(open(args.inp))
    cands = data.get("candidates", []) if isinstance(data, dict) else data
    need = [c for c in cands if c.get("place_id") and (not c.get("phone") or c.get("rating_count") is None)]
    print(f"[places_enrich] {len(cands)} candidates, {len(need)} need enrichment")

    filled_phone = filled_rating = flagged_closed = 0
    for i in range(0, len(need), BATCH):
        batch = need[i:i + BATCH]
        ids = [c["place_id"] for c in batch]
        details = run_details(ids)
        for c in batch:
            rec = details.get(c["place_id"]) or details.get(str(c["place_id"]))
            if not rec:
                continue
            d = rec.get("details", rec)
            if not c.get("phone"):
                nums = d.get("phone_numbers") or {}
                phone = nums.get("e164_number") or nums.get("display_number") or ""
                if phone:
                    c["phone"] = phone
                    filled_phone += 1
            rating = d.get("rating") or {}
            if c.get("rating_count") is None and rating.get("num_rating") is not None:
                c["rating_avg"] = rating.get("avg_rating")
                c["rating_count"] = rating.get("num_rating")
                filled_rating += 1
            if d.get("is_permanently_closed") or d.get("is_temporarily_closed"):
                c["closed"] = True
                flagged_closed += 1
            ch = c.get("source_channel")
            if ch is None:
                c["source_channel"] = ["places"]
            elif isinstance(ch, str) and ch != "places":
                c["source_channel"] = [ch, "places"]
            elif isinstance(ch, list) and "places" not in ch:
                ch.append("places")

    if isinstance(data, dict):
        data["candidates"] = cands
        data["places_enriched"] = {"need": len(need), "filled_phone": filled_phone,
                                   "filled_rating": filled_rating, "flagged_closed": flagged_closed}
        json.dump(data, open(args.out, "w"), ensure_ascii=False, indent=1)
    else:
        json.dump(cands, open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"[places_enrich] filled phone {filled_phone}, filled rating {filled_rating}, "
          f"flagged closed {flagged_closed} -> {args.out}")

if __name__ == "__main__":
    main()

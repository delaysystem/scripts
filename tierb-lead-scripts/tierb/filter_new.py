#!/usr/bin/env python3
"""Filter a candidates file to only leads NOT already in the CRM.

Used for top-up re-harvests (London, Vancouver, Dec 5, 2026): a re-harvest
covers all 16 verticals, so the 5 already-covered verticals return mostly
the same businesses. Without filtering, gapcheck's top 400 would be
crowded with duplicates that append.py then skips, and the top-up would
yield far fewer than 200 new leads. Filtering first means the top 400
are all new leads.

Dedupe keys match append.py exactly: normalized company name, website
host (excluding platform hosts), phone digits (last 10).

Usage: python3 filter_new.py --in candidates.json --crm crm-existing-19city.json --out candidates-new.json
"""
import argparse, json, re, sys

sys.path.insert(0, '.')
from append import norm_name, norm_host, norm_phone

# Same set as append.py main() (line 426): platform hosts are not a
# duplicate signal, since many businesses share one (e.g. two different
# TikTok profiles both on tiktok.com). Defined here because append.py
# only defines it inside main(), not at module level.
PLATFORM_HOSTS = {"facebook.com", "instagram.com", "linkedin.com", "x.com",
                  "twitter.com", "youtube.com", "tiktok.com", "yelp.com"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--crm", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    d = json.load(open(args.inp))
    rows = d.get("candidates", d.get("rows", []))
    crm = json.load(open(args.crm))
    names = set(crm.get("names", []))
    hosts = set(crm.get("websites", []))
    phones = set(crm.get("phones", []))

    kept = []
    dropped = {"name": 0, "website": 0, "phone": 0}
    for r in rows:
        key_name = norm_name(r.get("name", ""))
        host = norm_host(r.get("website", ""))
        ph = norm_phone(r.get("phone", ""))
        if key_name and key_name in names:
            dropped["name"] += 1
            continue
        if host and host in hosts and host not in PLATFORM_HOSTS:
            dropped["website"] += 1
            continue
        if ph and ph in phones:
            dropped["phone"] += 1
            continue
        kept.append(r)

    json.dump({"candidates": kept}, open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"filter_new: {len(rows)} in, {len(kept)} kept, dropped {dropped} -> {args.out}")

if __name__ == "__main__":
    main()

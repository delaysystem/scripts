#!/usr/bin/env python3
"""Tier B harvest merge: combine candidate lists from several channels into one.

Channels (each writes the shared candidate format):
  - local-search: harvest.py output (source_channel "local_search")
  - browser_maps: a browser task following maps_browser_brief.md
    (source_channel "browser_maps")
  - places: a Places-connector export (source_channel "places")
  - web_search: a Google web search export (source_channel "web_search")

Dedupe across channels: by place_id when present, else by (normalised name,
phone digits), else by (normalised name, website host). When two channels find
the same business, fields are merged: a missing phone, website, or maps_url is
filled from the duplicate, and source_channel becomes a list of the channels
that found it. The blocklist from harvest.py is applied to every channel.

Usage:
  python3 merge_harvest.py --in harvest-tijuana.json browser-maps-tijuana-dental.json \
      --city Tijuana --country MX --out candidates.json
"""
import argparse, json, re, sys

sys.path.insert(0, ".")
from harvest import BLOCKLIST, city_matches, is_blocked, normalize_country  # noqa: E402

def norm_name(s):
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for w in ["the", "de", "la", "el", "los", "las"]:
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

def load(path):
    d = json.load(open(path))
    if isinstance(d, list):
        return d
    for key in ("candidates", "results", "top", "rows"):
        if key in d and isinstance(d[key], list):
            return d[key]
    return []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", nargs="+", required=True)
    ap.add_argument("--city", required=True)
    ap.add_argument("--country", default="MX")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    by_id, by_name_phone, by_name_host = {}, {}, {}
    merged, per_channel = [], {}
    for path in args.inp:
        cands = load(path)
        for c in cands:
            # source_channel is a list when re-merging an already-merged
            # file (the merge itself stores a list). Normalize to a list
            # of channels so the per-channel count and the dedupe branch
            # below never see an unhashable value (Dec 4, 2026).
            ch_raw = c.get("source_channel", "unknown")
            channels = ch_raw if isinstance(ch_raw, list) else [ch_raw]
            for ch in channels:
                per_channel[ch] = per_channel.get(ch, 0) + 1
            if is_blocked(c.get("name", ""), c.get("description", "")):
                continue
            addr = c.get("address", {}) or {}
            if isinstance(addr, str):
                addr = {"formatted": addr}
            country = (addr.get("country", "") or "").upper()
            # Normalize the --country flag the same way harvest.py does:
            # a full name ("Malaysia") must match the ISO code ("MY") in
            # the data. Without this, --country Malaysia collapses the
            # merge to 0 rows (Malaysia run, Dec 5, 2026). Fixed Dec 5, 2026.
            want = normalize_country(args.country)
            if country and country != want:
                continue
            # City filter: use harvest.city_matches, not a naive substring
            # check. The old check required the Latin city name inside the
            # locality, so it rejected every result whose locality came back
            # in Arabic ("أبوظبي") or as a neighborhood ("Al Reem Island"),
            # collapsing a 773-candidate Abu Dhabi merge to 1 row (Dec 3,
            # 2026). city_matches accepts the Latin name, the Arabic alias,
            # and an empty locality, and rejects another city in any script.
            if not city_matches(args.city, addr.get("locality", "") or "",
                                addr.get("region", "") or ""):
                continue
            pid = str(c.get("place_id", "") or "")
            name = norm_name(c.get("name", ""))
            ph = norm_phone(c.get("phone", ""))
            host = norm_host(c.get("website", ""))
            # Dedupe order: place_id, then name+phone, then name+website host.
            # A bare name alone is too loose to dedupe on (many businesses share one).
            existing = None
            if pid and pid in by_id:
                existing = by_id[pid]
            elif name and ph and (name, ph) in by_name_phone:
                existing = by_name_phone[(name, ph)]
            elif name and host and (name, host) in by_name_host:
                existing = by_name_host[(name, host)]
            if existing is None:
                rec = {
                    "place_id": pid,
                    "vertical": c.get("vertical", ""),
                    "name": c.get("name", ""),
                    "address": addr,
                    "phone": c.get("phone", ""),
                    "website": c.get("website", ""),
                    "description": c.get("description", ""),
                    "latitude": c.get("latitude"),
                    "longitude": c.get("longitude"),
                    "maps_url": c.get("maps_url", ""),
                    "rating": c.get("rating"),
                    "reviews": c.get("reviews"),
                    "source_channel": list(channels),
                }
                merged.append(rec)
                if pid:
                    by_id[pid] = rec
                if name and ph:
                    by_name_phone[(name, ph)] = rec
                if name and host:
                    by_name_host[(name, host)] = rec
            else:
                # Fill missing fields from the duplicate; record the extra channel.
                for f in ("phone", "website", "maps_url", "description"):
                    if not existing.get(f) and c.get(f):
                        existing[f] = c[f]
                if existing.get("rating") is None and c.get("rating") is not None:
                    existing["rating"] = c["rating"]
                    existing["reviews"] = c.get("reviews")
                for ch in channels:
                    if ch not in existing["source_channel"]:
                        existing["source_channel"].append(ch)
                if pid and not existing.get("place_id"):
                    existing["place_id"] = pid
                    by_id[pid] = existing
                if name and ph and (name, ph) not in by_name_phone:
                    by_name_phone[(name, ph)] = existing
                if name and host and (name, host) not in by_name_host:
                    by_name_host[(name, host)] = existing
    out = {"city": args.city, "per_channel": per_channel,
           "candidates": merged}
    json.dump(out, open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"merged {sum(per_channel.values())} candidates from {per_channel} "
          f"-> {len(merged)} unique -> {args.out}")

if __name__ == "__main__":
    main()

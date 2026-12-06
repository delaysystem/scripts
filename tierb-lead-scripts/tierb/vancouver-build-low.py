#!/usr/bin/env python3
"""Build vancouver-low.json from the appended Low rows (sheet Z note), minus
the audit-removed rows (status Invalid). Joins the drafts file by phone or
name+host for place_id, whatsapp_status, dm_name. Format matches the
Mexico/Singapore {slug}-low.json files the verification doc compiler reads:
{city, count, rows: [{row, city, name, website, phone, place_id, score,
whatsapp_status, site_has_whatsapp, dm_name}]}.
"""
import json
import re


def digits(s):
    return re.sub(r"\D", "", s or "")


def norm_name(s):
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_host(url):
    m = re.search(r"https?://([^/]+)", (url or "").lower())
    if not m:
        return ""
    h = m.group(1)
    return h[4:] if h.startswith("www.") else h


def main():
    drafts = json.load(open("vancouver-drafts.json"))["rows"]
    by_phone = {}
    by_name_host = {}
    for r in drafts:
        d = digits(r.get("phone"))
        if d:
            by_phone[d] = r
        by_name_host[(norm_name(r.get("name")), norm_host(r.get("website")))] = r

    sheet = json.load(open("vancouver-sheet-rows.json"))
    low = []
    unmatched = []
    for r in sheet:
        if (r.get("status") or "") == "Invalid":
            continue
        m = re.match(r"Low (\d+)", r.get("z", "") or "")
        if not m:
            continue
        phone = (r.get("ab", "") or "").replace("WhatsApp ", "").strip()
        info = by_phone.get(digits(phone)) or by_name_host.get(
            (norm_name(r.get("name")), norm_host(r.get("website"))))
        if not info:
            unmatched.append((r["row"], r["name"]))
            continue
        low.append({
            "row": r["row"],
            "city": "vancouver",
            "name": r["name"],
            "website": r.get("website", ""),
            "phone": phone,
            "place_id": info.get("place_id", ""),
            "score": int(m.group(1)),
            "whatsapp_status": info.get("whatsapp_status", "candidate"),
            "site_has_whatsapp": bool((info.get("site") or {}).get("has_whatsapp")),
            "dm_name": info.get("dm_name"),
        })
    low.sort(key=lambda x: x["row"])
    print(f"Low rows (appended, minus audit removes): {len(low)}")
    if unmatched:
        print(f"WARNING: {len(unmatched)} Low rows unmatched: {unmatched[:5]}")
    json.dump({"city": "Vancouver", "count": len(low), "rows": low},
              open("vancouver-low.json", "w"), ensure_ascii=False, indent=1)
    print("wrote vancouver-low.json")


if __name__ == "__main__":
    main()

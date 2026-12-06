#!/usr/bin/env python3
"""Write confidence to column Z for one city's appended rows, matched by place_id.

The sheet has no place_id column, so the mapping is reconstructed by replaying
append.py's dedupe loop exactly (same order, same checks) over the drafts file:
the kept drafts, in order, are the appended sheet rows starting at first_row.
Each kept draft's place_id is looked up in the confidence file (row_id), and
"{Level} {score}" (e.g. "High 90") is written to column Z. Verified by read-back.

The replay must apply the same finder effective-status upgrade append.py
applies (Dec 4, 2026, Al Wakrah fix): append.py rewrites each row's
whatsapp_status to the effective one from whatsapp_number_for_ab() using
the finder result, so a row gapcheck called "confirmed" whose finder result
is "landline" is skipped by the landline rule. Without the upgrade the
replay keeps those rows, the counts diverge, and the downstream batch
dedupe shifts too (Singapore run, Dec 5, 2026: 4 finder-landline rows
kept by the replay, 1 row lost to batch dedupe, net mismatch 352 vs 349).
Pass the finder file with --whatsapp; it is required.

Usage: python3 write-confidence.py --drafts {slug}-drafts.json --confidence {slug}-confidence.json --appended {slug}-appended.json --crm {slug}-crm-existing.json --whatsapp {slug}-whatsapp.json
"""
import argparse, json, re, subprocess, sys

SHEET = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
CLI = "/opt/hatch/bin/hatch_gws_cli"
PLATFORM_HOSTS = {"facebook.com", "instagram.com", "linkedin.com", "x.com",
                  "twitter.com", "youtube.com", "tiktok.com", "yelp.com"}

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

def replay_kept(rows, crm, finder_by_pid=None):
    """Replay append.py's dedupe loop over draft rows; return the kept rows.

    Applies append.py's finder effective-status upgrade first (when a
    finder map is given): each row's whatsapp_status is rewritten via
    whatsapp_number_for_ab(), so a finder landline makes the landline
    skip apply even when gapcheck said "confirmed". Without this the
    replay diverges from append.py (Singapore run, Dec 5, 2026).
    """
    from append import whatsapp_number_for_ab
    if finder_by_pid is not None:
        for r in rows:
            _ab, _eff = whatsapp_number_for_ab(
                r.get("phone", ""),
                r.get("whatsapp_status", "candidate" if r.get("phone") else "none"),
                finder_by_pid.get(r.get("place_id", ""), {}))
            r["whatsapp_status"] = _eff
    names = set(crm.get("names", []))
    hosts = set(crm.get("websites", []))
    phones = set(crm.get("phones", []))
    batch_phones, batch_hosts = set(), set()
    kept = []
    for r in rows:
        if r.get("draft_gap") == "has_ai_chatbot" or not r.get("draft"):
            continue
        key_name = norm_name(r.get("name", ""))
        host = norm_host(r.get("website", ""))
        ph = norm_phone(r.get("phone", ""))
        if key_name and key_name in names:
            continue
        if host and host in hosts and host not in PLATFORM_HOSTS:
            continue
        if ph and ph in phones:
            continue
        if ph and ph in batch_phones:
            continue
        if host and host in batch_hosts and host not in PLATFORM_HOSTS:
            continue
        if not r.get("phone") and not (r.get("site", {}).get("emails")):
            continue
        if r.get("whatsapp_status") == "landline" and not (r.get("site", {}).get("emails")):
            continue
        if ph:
            batch_phones.add(ph)
        if host and host not in PLATFORM_HOSTS:
            batch_hosts.add(host)
        kept.append(r)
    return kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drafts", required=True)
    ap.add_argument("--confidence", required=True)
    ap.add_argument("--appended", required=True)
    ap.add_argument("--crm", required=True)
    ap.add_argument("--whatsapp", required=True,
                    help="whatsapp_finder output JSON; required so the replay "
                         "applies the same effective-status upgrade append.py "
                         "applies (a finder landline upgrades the row to landline)")
    args = ap.parse_args()
    data = json.load(open(args.drafts))
    crm = json.load(open(args.crm))
    conf = json.load(open(args.confidence))
    app = json.load(open(args.appended))
    first_row = app["first_row"]
    # Confidence by place_id (row_id).
    by_pid = {r["row_id"]: r for r in conf["rows"]}
    # Apply append.py's finder effective-status upgrade before replaying
    # the dedupe, so the replay matches append.py exactly. append.py
    # rewrites each row's whatsapp_status via whatsapp_number_for_ab()
    # using the finder result; a finder landline makes the landline skip
    # apply even when gapcheck said "confirmed".
    finder_by_pid = {fr.get("place_id", ""): fr
                     for fr in json.load(open(args.whatsapp)).get("results", [])}
    kept = replay_kept(data["rows"], crm, finder_by_pid)
    print(f"replayed dedupe: {len(kept)} kept (appended count was {app['count']})")
    if len(kept) != app["count"]:
        print("MISMATCH: replayed kept count != appended count. Aborting Z write.")
        sys.exit(1)
    # Build the Z values, matched by place_id.
    values = []
    missing = []
    for i, r in enumerate(kept):
        pid = r.get("place_id", "")
        c = by_pid.get(pid)
        if not c:
            missing.append((r.get("name"), pid))
            values.append("")
            continue
        values.append(f"{c['confidence']} {c['confidence_score']}")
    if missing:
        print(f"WARNING: {len(missing)} kept rows have no confidence entry: {missing[:5]}")
    # Write Z in one batchUpdate.
    data_payload = {"valueInputOption": "RAW", "data": [
        {"range": f"Leads CRM!Z{first_row + i}", "values": [[v]]}
        for i, v in enumerate(values)
    ]}
    res = subprocess.run([CLI, "sheets", "spreadsheets", "values", "batchUpdate",
                          "--params", json.dumps({"spreadsheetId": SHEET}),
                          "--json", json.dumps(data_payload)],
                         capture_output=True, text=True)
    d = json.loads(res.stdout)
    n = sum(r.get("updatedCells", 0) for r in d.get("responses", []))
    print(f"Z write: {n} cells updated (expected {len(values)})")
    if n != len(values):
        print("Z WRITE MISMATCH. Aborting.")
        sys.exit(1)
    # Read-back verification.
    res2 = subprocess.run([CLI, "sheets", "spreadsheets", "values", "get",
                           "--params", json.dumps({"spreadsheetId": SHEET,
                                                   "range": f"Leads CRM!Z{first_row}:Z{first_row + len(values) - 1}"})],
                          capture_output=True, text=True)
    got = [v[0] if v else "" for v in json.loads(res2.stdout).get("values", [])]
    bad = [(first_row + i, want, g) for i, (want, g) in enumerate(zip(values, got)) if want != g]
    print(f"read-back: {len(got)} rows, {len(bad)} mismatches")
    if bad:
        print("MISMATCHES:", bad[:5])
        sys.exit(1)
    from collections import Counter
    print("Z distribution:", dict(Counter(values)))
    print("Z write verified.")

if __name__ == "__main__":
    main()

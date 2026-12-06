#!/usr/bin/env python3
"""Fix junk DM names found by the Singapore audit (Dec 5, 2026).

The DM extractor greeted chrome/role/generic words on 41 kept rows
("Hi Professional", "Hi Dr. Prof", "Hi Dr. Invisible", "Hi Events",
...). The words are now in gapcheck.py's CHROME_WORDS blocklist so no
future draft greets them. This script clears the DM on those rows and
regenerates the draft with the team greeting, writing Q and G to the
sheet and updating singapore-drafts.json. Runs after
singapore-apply-audit.py (which already corrected verticals); it reads
the current drafts file, so corrected verticals are kept.

Writes go in ONE batchUpdate (RAW), then the touched rows are read
back in chunks and verified.
"""

import json
import subprocess
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from draft import build, build_followup

SHEET = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
CLI = "/opt/hatch/bin/hatch_gws_cli"

# sheet row -> junk DM name that was greeted (from singapore-dm-fixes.json).
DM_FIXES = {
    6944: "Professional", 6969: "Dr. Prof", 6972: "Dr. Invisible",
    6979: "Dr. Yi", 6981: "Lens", 6983: "Dr. Director",
    6989: "Dr. Conditions", 6998: "Dr. Clients", 7000: "Submit",
    7014: "Dr. Foot", 7021: "Driving", 7023: "Information",
    7039: "Close", 7043: "Dr. Special", 7046: "Appointments",
    7052: "Dr. Veterinarian", 7058: "Dr. Clinical", 7063: "Gleneagles",
    7103: "Dr. Ratio", 7113: "Overview", 7123: "Dr. Magnum",
    7124: "Dr. Heinriechettesson", 7136: "Dr. Angel", 7171: "Industrial",
    7174: "Divorce", 7177: "Previous", 7190: "Guarantee",
    7200: "Creator", 7206: "November", 7208: "Dr. Mallick",
    7211: "Information", 7220: "As", 7232: "Singapore",
    7236: "Order", 7246: "Products", 7254: "Dr. Bentley",
    7257: "Describe", 7267: "Client", 7270: "Booking",
    7273: "Scroll", 7286: "Singapore",
}


def main():
    sheet_rows = {r["row"]: r for r in json.load(open("singapore-sheet-rows.json"))["rows"]}
    d = json.load(open("singapore-drafts.json"))
    # Match by website (unique among appended rows). The drafts file may
    # already hold the audit's regenerated draft (vertical fix) or the
    # original; either way it still greets the junk DM. Verify that.
    by_site = {}
    for i, r in enumerate(d["rows"]):
        site = r.get("website")
        if site:
            by_site.setdefault(site, []).append(i)
    data = []
    fixed = []
    for row, junk in sorted(DM_FIXES.items()):
        site = sheet_rows[row]["website"]
        cands = by_site.get(site, [])
        assert len(cands) == 1, (row, site, f"{len(cands)} draft matches")
        idx = cands[0]
        crow = dict(d["rows"][idx])
        assert crow.get("dm_name") == junk, (row, crow.get("dm_name"), junk)
        assert crow.get("draft", "").startswith(f"Hi {junk},"), (row, crow.get("draft", "")[:50])
        crow["dm_name"] = ""
        variant = crow.get("draft_variant", "A")
        draft, dlang, gap = build(crow, channel="whatsapp", variant=variant, lang="en")
        assert draft and len(draft.split()) < 65, (row, draft)
        assert gap != "has_ai_chatbot", row
        assert dlang == "en", (row, dlang)
        assert not draft.startswith(f"Hi {junk},"), (row, draft[:60])
        t2, l2 = build_followup(crow, 2, channel="whatsapp", lang="en", variant=variant)
        t3, l3 = build_followup(crow, 3, channel="whatsapp", lang="en", variant=variant)
        d["rows"][idx].update({
            "dm_name": "",
            "draft": draft, "draft_lang": dlang,
            "draft_words": len(draft.split()),
            "draft_touch2": t2, "draft_touch3": t3,
        })
        fixed.append((row, junk, draft))
        print(f"row {row}: cleared DM {junk!r} ({dlang}, {len(draft.split())} words): {draft[:70]}...")
        data.append({"range": f"Leads CRM!Q{row}", "values": [[draft]]})
        data.append({"range": f"Leads CRM!G{row}", "values": [[""]]})

    json.dump(d, open("singapore-drafts.json", "w"), ensure_ascii=False, indent=1)

    payload = {"valueInputOption": "RAW", "data": data}
    res = subprocess.run([CLI, "sheets", "spreadsheets", "values", "batchUpdate",
                          "--params", json.dumps({"spreadsheetId": SHEET}),
                          "--json", json.dumps(payload)],
                         capture_output=True, text=True)
    out = json.loads(res.stdout)
    n = sum(r.get("updatedCells", 0) for r in out.get("responses", []))
    print(f"batchUpdate: {n} cells updated (expected {len(data)})")
    assert n == len(data), out

    # Read-back: re-read the touched rows' G and Q in chunks (a batchGet
    # with hundreds of ranges returns empty values; chunked values.get
    # works). The Singapore audit script hit that batchGet limit.
    mismatches = 0
    want_q = {row: draft for row, _, draft in fixed}
    for lo in range(6943, 7292, 100):
        hi = min(lo + 99, 7291)
        res = subprocess.run([CLI, "sheets", "spreadsheets", "values", "get",
                              "--params", json.dumps({"spreadsheetId": SHEET,
                                                      "range": f"Leads CRM!G{lo}:Q{hi}"})],
                             capture_output=True, text=True)
        vals = json.loads(res.stdout).get("values", [])
        for i, r in enumerate(vals):
            row = lo + i
            if row not in want_q:
                continue
            r = (r + [""] * 11)[:11]  # G:Q = 11 cols
            g, q = r[0], r[10]
            if g != "" or q != want_q[row]:
                print(f"MISMATCH row {row}: G={g!r} Q match={q == want_q[row]}")
                mismatches += 1
    print(f"read-back: {len(fixed)} rows fixed, {mismatches} mismatches")
    assert mismatches == 0
    print(f"DM fix applied: {len(fixed)} rows.")


if __name__ == "__main__":
    main()

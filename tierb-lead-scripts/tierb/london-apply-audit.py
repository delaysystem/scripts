#!/usr/bin/env python3
"""Apply the London audit in session (Dec 5, 2026, 19-city run).

REMOVES (2): mark T "Invalid", write the reason in Z (keeping the old
confidence note after it), clear Q. Rows are NOT deleted.
  - 7324 Victoria Embankment Gardens: a public park, website is
    westminster.gov.uk (government), not an SMB.
  - 7478 VisitLondonHotels: a hotel booking site/aggregator, not an SMB.
FIXES: misclassified verticals corrected with regenerated drafts
(aesthetics/laser clinics were "clinic", a physiotherapy clinic was
"medspa"), and junk DM names cleared with the draft regenerated on the
team greeting ("Hi Sign", "Hi Mobile", "Hi London", "Hi Click",
"Hi Selection", "Hi Direction", "Hi Keep", "Hi Members", "Hi Let",
"Hi Dr. Medispa"). The words are now in gapcheck.py's CHROME_WORDS
blocklist so no future draft greets them. Regenerated drafts are written
to the sheet (Q, plus D/G when changed) AND back into london-drafts.json.
The mechanical audit found no other issues (all drafts English, SMS,
under 65 words, no links, no "verified", no "nobody").

Writes go in ONE batchUpdate (RAW), then every touched cell is read back
and verified.
"""

import json
import subprocess
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from draft import build, build_followup

SHEET = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
CLI = "/opt/hatch/bin/hatch_gws_cli"

REMOVES = {
    7324: "public park (Victoria Embankment Gardens), website is westminster.gov.uk (government), not an SMB",
    7478: "hotel booking site/aggregator (VisitLondonHotels), not a target SMB",
}

# row -> overrides applied to the drafts-file row before regenerating.
# "vertical" changes the industry (D); "dm_name": "" clears a junk DM.
# name/vertical override the business name / industry; G/Q/D updated.
DRAFT_FIXES = {
    7321: {"vertical": "medspa"},
    7326: {"vertical": "clinic"},
    7329: {"dm_name": ""},
    7336: {"dm_name": ""},
    7343: {"dm_name": ""},
    7346: {"vertical": "medspa"},
    7349: {"dm_name": ""},
    7355: {"vertical": "medspa", "dm_name": ""},
    7396: {"vertical": "medspa"},
    7397: {"dm_name": ""},
    7402: {"dm_name": ""},
    7403: {"dm_name": ""},
    7414: {"dm_name": ""},
    7415: {"vertical": "medspa"},
    7421: {"dm_name": ""},
    7432: {"dm_name": ""},
}

# Junk DM name each DM-fix row greeted (used to verify the fix landed).
DM_JUNK = {
    7329: "Sign", 7336: "Mobile", 7343: "London", 7349: "Click",
    7355: "Selection", 7397: "Direction", 7402: "Keep", 7403: "Mobile",
    7414: "Members", 7421: "Dr. Medispa", 7432: "Let",
}

INDUSTRY = {
    "dental": "Dental Clinic", "medspa": "MedSpa / Aesthetic",
    "veterinary": "Veterinary Clinic", "auto": "Auto Repair",
    "salon": "Hair Salon / Beauty", "restaurant": "Restaurant",
    "clinic": "Medical Clinic", "home": "Home Services",
    "legal": "Legal Services", "fitness": "Fitness / Gym",
}


def main():
    sheet_rows = {r["row"]: r for r in json.load(open("london-sheet-rows.json"))}
    d = json.load(open("london-drafts.json"))
    data = []

    # --- Removes ---
    for row, reason in sorted(REMOVES.items()):
        old_z = sheet_rows[row].get("z", "")
        data.append({"range": f"Leads CRM!T{row}", "values": [["Invalid"]]})
        data.append({"range": f"Leads CRM!Z{row}",
                     "values": [[f"Audit 2026-12-05: {reason} (was {old_z})"]]})
        data.append({"range": f"Leads CRM!Q{row}", "values": [[""]]})

    # --- Draft regenerations (sheet + drafts JSON) ---
    for row, overrides in sorted(DRAFT_FIXES.items()):
        # Match the drafts-file row by draft text AND website (or name when
        # the website is empty, row 7421), so an identical draft on another
        # row cannot be picked up by mistake.
        site = sheet_rows[row]["website"]
        name = sheet_rows[row]["name"]
        cands = [i for i, r in enumerate(d["rows"])
                 if r.get("draft") == sheet_rows[row]["draft"]
                 and (r.get("website") == site if site
                      else r.get("name") == name)]
        assert len(cands) == 1, (row, f"{len(cands)} draft matches")
        idx = cands[0]
        crow = dict(d["rows"][idx])
        crow.update(overrides)
        variant = crow.get("draft_variant", "A")
        draft, dlang, gap = build(crow, channel="sms", variant=variant, lang="en")
        assert draft and len(draft.split()) < 65, (row, draft)
        assert gap != "has_ai_chatbot", row
        assert dlang == "en", (row, dlang)
        junk = DM_JUNK.get(row)
        if junk:
            assert not draft.startswith(f"Hi {junk},"), (row, draft[:60])
        t2, l2 = build_followup(crow, 2, channel="sms", lang="en", variant=variant)
        t3, l3 = build_followup(crow, 3, channel="sms", lang="en", variant=variant)
        d["rows"][idx].update({
            "name": crow.get("name", d["rows"][idx].get("name")),
            "vertical": crow.get("vertical", d["rows"][idx].get("vertical")),
            "dm_name": crow.get("dm_name"),
            "draft": draft, "draft_lang": dlang,
            "draft_words": len(draft.split()),
            "draft_touch2": t2, "draft_touch3": t3,
        })
        print(f"row {row}: regenerated draft ({dlang}, {len(draft.split())} words): {draft[:80]}...")
        data.append({"range": f"Leads CRM!Q{row}", "values": [[draft]]})
        data.append({"range": f"Leads CRM!G{row}",
                     "values": [[crow.get("dm_name") or ""]]})
        if "vertical" in overrides:
            data.append({"range": f"Leads CRM!D{row}",
                         "values": [[INDUSTRY[overrides["vertical"]]]]})

    json.dump(d, open("london-drafts.json", "w"), ensure_ascii=False, indent=1)

    # --- One batchUpdate ---
    payload = {"valueInputOption": "RAW", "data": data}
    res = subprocess.run([CLI, "sheets", "spreadsheets", "values", "batchUpdate",
                          "--params", json.dumps({"spreadsheetId": SHEET}),
                          "--json", json.dumps(payload)],
                         capture_output=True, text=True)
    out = json.loads(res.stdout)
    n = sum(r.get("updatedCells", 0) for r in out.get("responses", []))
    print(f"batchUpdate: {n} cells updated (expected {len(data)})")
    assert n == len(data), out

    # --- Read-back verification (chunked values.get over B:Z) ---
    touched = sorted(set(list(REMOVES) + list(DRAFT_FIXES)))
    vals = {}
    for lo in range(7318, 7479, 100):
        hi = min(lo + 99, 7478)
        res = subprocess.run([CLI, "sheets", "spreadsheets", "values", "get",
                              "--params", json.dumps({"spreadsheetId": SHEET,
                                                      "range": f"Leads CRM!B{lo}:Z{hi}"})],
                             capture_output=True, text=True)
        rows_vals = json.loads(res.stdout).get("values", [])
        for i, r in enumerate(rows_vals):
            row = lo + i
            if row not in touched:
                continue
            r = (r + [""] * 25)[:25]  # B:Z = 25 cols
            vals[row] = {"B": r[0], "D": r[2], "G": r[5], "Q": r[15],
                         "T": r[18], "Z": r[24]}
    mismatches = 0
    for row in touched:
        if row in REMOVES:
            t = vals.get(row, {}).get("T", "")
            q = vals.get(row, {}).get("Q", "")
            z = vals.get(row, {}).get("Z", "")
            if t != "Invalid" or q != "" or not z.startswith("Audit 2026-12-05:"):
                print(f"MISMATCH row {row}: T={t!r} Q={q!r} Z={z[:60]!r}")
                mismatches += 1
        if row in DRAFT_FIXES:
            ov = DRAFT_FIXES[row]
            if "vertical" in ov:
                dd = vals.get(row, {}).get("D", "")
                if dd != INDUSTRY[ov["vertical"]]:
                    print(f"MISMATCH row {row}: D={dd!r} want {INDUSTRY[ov['vertical']]!r}")
                    mismatches += 1
            if "dm_name" in ov:
                g = vals.get(row, {}).get("G", "")
                if g != "":
                    print(f"MISMATCH row {row}: G={g!r} want ''")
                    mismatches += 1
            q = vals.get(row, {}).get("Q", "")
            if not q or len(q.split()) > 65:
                print(f"MISMATCH row {row}: Q missing or too long ({len(q.split())} words)")
                mismatches += 1
    print(f"read-back: {len(touched)} rows checked, {mismatches} mismatches")
    assert mismatches == 0
    print("London audit applied and verified.")


if __name__ == "__main__":
    main()

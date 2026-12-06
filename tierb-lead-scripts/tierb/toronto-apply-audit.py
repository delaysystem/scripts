#!/usr/bin/env python3
"""Apply the Toronto audit in session (Dec 5, 2026, 19-city run).

REMOVES (4): mark T "Invalid", write the reason in Z (keeping the old
confidence note after it), clear Q. Rows are NOT deleted.
  - 7723 Toronto Equal Employment: website is eeoc.gov (US government),
    not an SMB.
  - 7729 Toronto: junk name, just the city name.
  - 7748 Executive Hotel, 7766 SoHo Hotel: hotels, not target SMBs.
FIXES: misclassified verticals corrected with regenerated drafts
(a physiotherapy clinic was "medspa", two laser clinics were
"Medical Clinic" / "Hair Salon"), names with dangling punctuation
restored ("Spare Fob -", "AnchorsBook -", "Anxiety Healing -",
"Drivezee Driving School-", "Desiree Caceres Ramirez, RMT-"), and junk
DM names cleared with the draft regenerated on the team greeting (37
rows: "Dr. Unit", "Dr. Chiropractor", "Evolve", "Plan", "Homepage",
"Toronto", "Veterinary", "Dr. Rehab", "Canadian", "Masterclasses",
"Dr. Montreal", "Help", "Dr. Kanata", "Oakville", "Testimonials",
"Offers", "Teeth", "Dr. Facial", "Work", "Top", "Dr. Dentistry", "Up",
"Dr. Owner", "If", "Dr. Neuroscientist", "Confidentiality", "Featured",
"Guides", "Dr. Practice", "Gate", "Estimate", "Project", "Dr. Anti",
"Consortia"). The words are now in gapcheck.py's CHROME_WORDS blocklist
so no future draft greets them. Regenerated drafts are written to the
sheet (Q, plus B/D/G when changed) AND back into toronto-drafts.json.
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
    7723: "website is eeoc.gov (US government, Equal Employment Opportunity Commission), not an SMB",
    7729: "junk name, just the city name (Toronto)",
    7748: "hotel (Executive Hotel), not a target SMB",
    7766: "hotel (SoHo Hotel), not a target SMB",
}

# row -> overrides applied to the drafts-file row before regenerating.
# "vertical" changes the industry (D); "name" restores a truncated name
# (B); "dm_name": "" clears a junk DM (G). Q always updated.
DRAFT_FIXES = {
    7484: {"name": "Spare Fob"},
    7497: {"dm_name": ""},
    7503: {"dm_name": ""},
    7505: {"dm_name": ""},
    7518: {"dm_name": ""},
    7529: {"dm_name": ""},
    7535: {"name": "AnchorsBook"},
    7536: {"dm_name": ""},
    7543: {"vertical": "clinic"},
    7546: {"dm_name": ""},
    7553: {"dm_name": ""},
    7554: {"dm_name": ""},
    7563: {"dm_name": ""},
    7580: {"dm_name": ""},
    7587: {"dm_name": ""},
    7590: {"name": "Anxiety Healing"},
    7603: {"dm_name": ""},
    7614: {"dm_name": ""},
    7615: {"vertical": "medspa"},
    7616: {"dm_name": ""},
    7617: {"dm_name": ""},
    7623: {"dm_name": ""},
    7631: {"vertical": "medspa"},
    7632: {"dm_name": ""},
    7638: {"dm_name": ""},
    7663: {"dm_name": ""},
    7668: {"dm_name": ""},
    7683: {"dm_name": ""},
    7722: {"dm_name": ""},
    7732: {"dm_name": ""},
    7746: {"dm_name": ""},
    7751: {"dm_name": ""},
    7754: {"dm_name": ""},
    7759: {"name": "Drivezee Driving School"},
    7770: {"dm_name": ""},
    7778: {"name": "Desiree Caceres Ramirez, RMT"},
    7783: {"dm_name": ""},
    7785: {"dm_name": ""},
    7788: {"dm_name": ""},
    7790: {"dm_name": ""},
    7795: {"dm_name": ""},
    7800: {"dm_name": ""},
    7804: {"dm_name": ""},
    7813: {"dm_name": ""},
    7830: {"dm_name": ""},
}

# Junk DM name each DM-fix row greeted (used to verify the fix landed).
DM_JUNK = {
    7497: "Dr. Unit", 7503: "Dr. Chiropractor", 7505: "Evolve",
    7518: "Plan", 7529: "Homepage", 7536: "Toronto",
    7546: "Dr. Unit", 7553: "Veterinary", 7554: "Dr. Rehab",
    7563: "Canadian", 7580: "Masterclasses", 7587: "Toronto",
    7603: "Dr. Montreal", 7614: "Help", 7616: "Dr. Kanata",
    7617: "Oakville", 7623: "Testimonials", 7632: "Offers",
    7638: "Teeth", 7663: "Dr. Facial", 7668: "Work", 7683: "Top",
    7722: "Dr. Dentistry", 7732: "Up", 7746: "Dr. Owner",
    7751: "If", 7754: "Dr. Neuroscientist", 7770: "Confidentiality",
    7783: "Featured", 7785: "Guides", 7788: "Dr. Practice",
    7790: "Toronto", 7795: "Gate", 7800: "Estimate",
    7804: "Project", 7813: "Dr. Anti", 7830: "Consortia",
}

INDUSTRY = {
    "dental": "Dental Clinic", "medspa": "MedSpa / Aesthetic",
    "veterinary": "Veterinary Clinic", "auto": "Auto Repair",
    "salon": "Hair Salon / Beauty", "restaurant": "Restaurant",
    "clinic": "Medical Clinic", "home": "Home Services",
    "legal": "Legal Services", "fitness": "Fitness / Gym",
}


def main():
    sheet_rows = {r["row"]: r for r in json.load(open("toronto-sheet-rows.json"))}
    d = json.load(open("toronto-drafts.json"))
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
        # the website is empty), so an identical draft on another row cannot
        # be picked up by mistake.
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
        print(f"row {row}: regenerated draft ({dlang}, {len(draft.split())} words): {draft[:70]}...")
        data.append({"range": f"Leads CRM!Q{row}", "values": [[draft]]})
        data.append({"range": f"Leads CRM!G{row}",
                     "values": [[crow.get("dm_name") or ""]]})
        if "name" in overrides:
            data.append({"range": f"Leads CRM!B{row}", "values": [[overrides["name"]]]})
        if "vertical" in overrides:
            data.append({"range": f"Leads CRM!D{row}",
                         "values": [[INDUSTRY[overrides["vertical"]]]]})

    json.dump(d, open("toronto-drafts.json", "w"), ensure_ascii=False, indent=1)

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
    for lo in range(7479, 7852, 100):
        hi = min(lo + 99, 7851)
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
            if "name" in ov:
                b = vals.get(row, {}).get("B", "")
                if b != ov["name"]:
                    print(f"MISMATCH row {row}: B={b!r} want {ov['name']!r}")
                    mismatches += 1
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
    print("Toronto audit applied and verified.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Apply the Bahrain audit in session (Dec 5, 2026, 19-city run).

Covers Manama (rows 7852-8052), Muharraq (8053-8259), Riffa (8260-8309).
REMOVES (3): mark T "Invalid", write the reason in Z (keeping the old
confidence note after it), clear Q. Rows are NOT deleted.
  - 7873 Coral Bay Hotel (Manama): hotel, not a target SMB.
  - 8251 T (Muharraq): junk name, a single letter.
  - 8263 Sheikhan Al Farsi Center (Riffa): website is social.gov.bh
    (government), not an SMB.
FIXES: one misclassified vertical (8066 Rich Coco Hair Shop was "retail",
corrected to "Hair Salon / Beauty"), one name with dangling punctuation
(7910 "Alam Al Nas Tires," -> "Alam Al Nas Tires"), and 8 junk DM names
cleared with the draft regenerated on the team greeting ("Dr. Urology",
"Every", "Dr. Healthcare", "Facilities", "Dr. Eye", "Art", "Late",
"Social"). The words are now in gapcheck.py's CHROME_WORDS blocklist so
no future draft greets them. Regenerated drafts are written to the sheet
(Q, plus B/D/G when changed) AND back into the city drafts file.
The mechanical audit found no other issues (all drafts English, SMS,
under 65 words, no links, no "verified", no "nobody"). The three Arabic
business names the first audit pass wrongly flagged as junk (a
non-Latin name normalized to "" under the ASCII-only pattern) are kept;
audit_city.py norm_name is now Unicode-aware.

Writes go in ONE batchUpdate per city (RAW), then every touched cell is
read back and verified.
"""

import json
import subprocess
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from draft import build, build_followup

SHEET = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
CLI = "/opt/hatch/bin/hatch_gws_cli"

# city slug -> (first row, last row, removes, draft fixes, junk DMs)
CITIES = {
    "manama": (7852, 8052,
               {7873: "hotel (Coral Bay Hotel), not a target SMB"},
               {7857: {"dm_name": ""}, 7868: {"dm_name": ""},
                7869: {"dm_name": ""}, 7910: {"name": "Alam Al Nas Tires"},
                7912: {"dm_name": ""}, 7921: {"dm_name": ""},
                7959: {"dm_name": ""}},
               {7857: "Dr. Urology", 7868: "Every",
                7869: "Dr. Healthcare", 7912: "Facilities",
                7921: "Dr. Eye", 7959: "Art"}),
    "muharraq": (8053, 8259,
                 {8251: "junk name, a single letter (T)"},
                 {8066: {"vertical": "salon"}, 8067: {"dm_name": ""},
                  8197: {"dm_name": ""}},
                 {8067: "Late", 8197: "Social"}),
    "riffa": (8260, 8309,
              {8263: "website is social.gov.bh (government), not an SMB"},
              {}, {}),
}

INDUSTRY = {
    "dental": "Dental Clinic", "medspa": "MedSpa / Aesthetic",
    "veterinary": "Veterinary Clinic", "auto": "Auto Repair",
    "salon": "Hair Salon / Beauty", "restaurant": "Restaurant",
    "clinic": "Medical Clinic", "home": "Home Services",
    "legal": "Legal Services", "fitness": "Fitness / Gym",
}


def apply_city(slug, first, last, removes, fixes, junk_dms):
    sheet_rows = {r["row"]: r for r in json.load(open(f"{slug}-sheet-rows.json"))}
    d = json.load(open(f"{slug}-drafts.json"))
    data = []

    for row, reason in sorted(removes.items()):
        old_z = sheet_rows[row].get("z", "")
        data.append({"range": f"Leads CRM!T{row}", "values": [["Invalid"]]})
        data.append({"range": f"Leads CRM!Z{row}",
                     "values": [[f"Audit 2026-12-05: {reason} (was {old_z})"]]})
        data.append({"range": f"Leads CRM!Q{row}", "values": [[""]]})

    for row, overrides in sorted(fixes.items()):
        # Match the drafts-file row by draft text AND website (or by draft
        # text AND name_clean when the website is empty). The sheet name is
        # the clean_name, so match against name_clean, not name: row 7921
        # "Dr Mohamed Shaker Eye" is name_clean of drafts-file
        # "Dr Mohamed Shaker Eye clinic". Matching on name alone fails.
        site = sheet_rows[row]["website"]
        name = sheet_rows[row]["name"]
        cands = [i for i, r in enumerate(d["rows"])
                 if r.get("draft") == sheet_rows[row]["draft"]
                 and (r.get("website") == site if site
                      else r.get("name_clean") == name
                      or r.get("name") == name)]
        assert len(cands) == 1, (slug, row, f"{len(cands)} draft matches")
        idx = cands[0]
        crow = dict(d["rows"][idx])
        crow.update(overrides)
        variant = crow.get("draft_variant", "A")
        draft, dlang, gap = build(crow, channel="sms", variant=variant, lang="en")
        assert draft and len(draft.split()) < 65, (slug, row, draft)
        assert gap != "has_ai_chatbot", (slug, row)
        assert dlang == "en", (slug, row, dlang)
        junk = junk_dms.get(row)
        if junk:
            assert not draft.startswith(f"Hi {junk},"), (slug, row, draft[:60])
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
        print(f"{slug} row {row}: regenerated draft ({dlang}, {len(draft.split())} words): {draft[:70]}...")
        data.append({"range": f"Leads CRM!Q{row}", "values": [[draft]]})
        data.append({"range": f"Leads CRM!G{row}",
                     "values": [[crow.get("dm_name") or ""]]})
        if "name" in overrides:
            data.append({"range": f"Leads CRM!B{row}", "values": [[overrides["name"]]]})
        if "vertical" in overrides:
            data.append({"range": f"Leads CRM!D{row}",
                         "values": [[INDUSTRY[overrides["vertical"]]]]})

    json.dump(d, open(f"{slug}-drafts.json", "w"), ensure_ascii=False, indent=1)

    payload = {"valueInputOption": "RAW", "data": data}
    res = subprocess.run([CLI, "sheets", "spreadsheets", "values", "batchUpdate",
                          "--params", json.dumps({"spreadsheetId": SHEET}),
                          "--json", json.dumps(payload)],
                         capture_output=True, text=True)
    out = json.loads(res.stdout)
    n = sum(r.get("updatedCells", 0) for r in out.get("responses", []))
    print(f"{slug} batchUpdate: {n} cells updated (expected {len(data)})")
    assert n == len(data), out

    touched = sorted(set(list(removes) + list(fixes)))
    vals = {}
    for lo in range(first, last + 1, 100):
        hi = min(lo + 99, last)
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
        if row in removes:
            t = vals.get(row, {}).get("T", "")
            q = vals.get(row, {}).get("Q", "")
            z = vals.get(row, {}).get("Z", "")
            if t != "Invalid" or q != "" or not z.startswith("Audit 2026-12-05:"):
                print(f"MISMATCH {slug} row {row}: T={t!r} Q={q!r} Z={z[:60]!r}")
                mismatches += 1
        if row in fixes:
            ov = fixes[row]
            if "name" in ov:
                b = vals.get(row, {}).get("B", "")
                if b != ov["name"]:
                    print(f"MISMATCH {slug} row {row}: B={b!r} want {ov['name']!r}")
                    mismatches += 1
            if "vertical" in ov:
                dd = vals.get(row, {}).get("D", "")
                if dd != INDUSTRY[ov["vertical"]]:
                    print(f"MISMATCH {slug} row {row}: D={dd!r} want {INDUSTRY[ov['vertical']]!r}")
                    mismatches += 1
            if "dm_name" in ov:
                g = vals.get(row, {}).get("G", "")
                if g != "":
                    print(f"MISMATCH {slug} row {row}: G={g!r} want ''")
                    mismatches += 1
            q = vals.get(row, {}).get("Q", "")
            if not q or len(q.split()) > 65:
                print(f"MISMATCH {slug} row {row}: Q missing or too long ({len(q.split())} words)")
                mismatches += 1
    print(f"{slug} read-back: {len(touched)} rows checked, {mismatches} mismatches")
    assert mismatches == 0
    print(f"{slug} audit applied and verified.")


def main():
    for slug, (first, last, removes, fixes, junk_dms) in CITIES.items():
        apply_city(slug, first, last, removes, fixes, junk_dms)


if __name__ == "__main__":
    main()

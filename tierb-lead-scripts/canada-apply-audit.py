#!/usr/bin/env python3
"""Apply the Vancouver and Calgary audit in session (Dec 5, 2026, 19-city run).

Covers Vancouver (rows 8310-8578) and Calgary (8579-8949).
REMOVES (3): mark T "Invalid", write the reason in Z (keeping the old
confidence note after it), clear Q. Rows are NOT deleted.
  - 8534 Vancouver Pressure Washing: duplicate name (also row 8413).
  - 8662 Wicked Hostels: hostel, not a target SMB.
  - 8751 Delta Hotels: hotel, not a target SMB.
FIXES: misclassified verticals corrected with regenerated drafts,
one name with dangling punctuation restored ("Tire Doctors -" ->
"Tire Doctors"), and junk DM names cleared with the draft regenerated
on the team greeting (47 rows across both cities). The words are now in
gapcheck.py's CHROME_WORDS blocklist so no future draft greets them.
Regenerated drafts are written to the sheet (Q, plus B/D/G when changed)
AND back into the city drafts file.
The mechanical audit found no other issues (all drafts English, SMS,
under 65 words, no links, no "verified", no "nobody").
NOT fixed (audit false positives, kept as-is):
  - 8332 Hasson and Wong Hair: a hair TRANSPLANT clinic (Hasson and
    Wong are transplant surgeons), so "Medical Clinic" is correct, not
    a salon. The "hair" keyword flags it as a salon.
  - 8624 Clarity Laser Vision: a laser EYE surgery clinic (LASIK), so
    "Medical Clinic" is correct, not a medspa. The "laser" keyword
    flags it as a medspa.
  - 8382 North Shore Off-Road: a real off-road vehicle shop; the "road"
    in "off-road" is not a street name. The audit script now excludes
    "off-road"/"off road" from the junk-name rule.
  - 8541 Al Premji Enterprises Ltd: "Enterprises" is not a clinic.
    The audit script now matches "ent" as a whole word only.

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
    "vancouver": (8310, 8578,
                  {8534: "duplicate name 'vancouver pressure washing' (also row 8413)"},
                  {8310: {"dm_name": ""}, 8313: {"dm_name": ""},
                   8324: {"dm_name": ""}, 8326: {"dm_name": ""},
                   8329: {"dm_name": ""}, 8333: {"dm_name": ""},
                   8340: {"vertical": "medspa"}, 8350: {"vertical": "medspa"},
                   8352: {"vertical": "salon"}, 8355: {"dm_name": ""},
                   8357: {"dm_name": ""},
                   8362: {"dm_name": "", "vertical": "clinic"},
                   8363: {"vertical": "clinic"}, 8375: {"dm_name": ""},
                   8378: {"dm_name": ""}, 8391: {"dm_name": ""},
                   8392: {"dm_name": ""}, 8407: {"vertical": "medspa"},
                   8411: {"dm_name": ""}, 8414: {"dm_name": ""},
                   8420: {"dm_name": ""}, 8423: {"dm_name": ""},
                   8437: {"dm_name": ""}, 8443: {"dm_name": ""},
                   8452: {"dm_name": ""}, 8467: {"dm_name": ""},
                   8476: {"vertical": "medspa"}, 8481: {"dm_name": ""},
                   8482: {"vertical": "clinic"}, 8492: {"dm_name": ""},
                   8497: {"dm_name": ""}, 8500: {"dm_name": ""},
                   8502: {"dm_name": ""}, 8503: {"dm_name": ""}},
                  {8310: "Dr. Fotona", 8313: "Cart", 8324: "Slide",
                   8326: "Enquiries", 8329: "Dr. Homeowner", 8333: "Travel",
                   8355: "Dr. Meet", 8357: "Dr. Vancouver",
                   8362: "Dr. Why", 8375: "Dr. Upon", 8378: "Vancouver",
                   8391: "Concept", 8392: "Appstore", 8411: "Vancouver",
                   8414: "Reach", 8420: "Dr. Inc", 8423: "Vancouver",
                   8437: "Dr. Vancouver", 8443: "Linkedin",
                   8452: "Vancouver", 8467: "Media",
                   8481: "Dr. Chinese", 8492: "Dr. Service",
                   8497: "Laser", 8500: "Spec", 8502: "Dr. Suite",
                   8503: "Polestar"}),
    "calgary": (8579, 8949,
                {8662: "hostel (Wicked Hostels), not a target SMB",
                 8751: "hotel (Delta Hotels), not a target SMB"},
                {8581: {"dm_name": ""}, 8597: {"dm_name": ""},
                 8608: {"dm_name": ""}, 8616: {"dm_name": ""},
                 8629: {"dm_name": "", "vertical": "medspa"},
                 8632: {"dm_name": ""}, 8633: {"name": "Tire Doctors"},
                 8648: {"dm_name": ""}, 8696: {"vertical": "medspa"},
                 8698: {"dm_name": ""}, 8718: {"dm_name": ""},
                 8722: {"dm_name": ""}, 8725: {"vertical": "clinic"},
                 8737: {"dm_name": ""}, 8744: {"dm_name": ""},
                 8783: {"dm_name": ""}, 8805: {"dm_name": ""},
                 8824: {"vertical": "clinic"}, 8828: {"dm_name": ""},
                 8851: {"dm_name": ""}, 8852: {"dm_name": ""},
                 8858: {"dm_name": ""}, 8888: {"dm_name": ""},
                 8907: {"dm_name": ""}},
                {8581: "Jobs", 8597: "Sign", 8608: "Calgary",
                 8616: "Testimonials", 8629: "Dr. Joke", 8632: "Send",
                 8648: "Start", 8698: "Calgary", 8718: "Victoria",
                 8722: "Instagram", 8737: "Most", 8744: "Memberships",
                 8783: "Dr. Vancouver", 8805: "Area", 8828: "Focus",
                 8851: "Is", 8852: "Canada", 8858: "Method",
                 8888: "Inquire", 8907: "Shopping"}),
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

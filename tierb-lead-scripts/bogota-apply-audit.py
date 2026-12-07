#!/usr/bin/env python3
"""Apply the Bogota audit (Dec 6, 2026).

Bogota: 8 remove (1 duplicate name, 5 government websites, 1 hostel,
1 US-government site), 4 fix (2 verticals to medspa, 1 vertical to events,
1 dangling comma in a name). One audit suggestion was OVERRIDDEN on
evidence: row 13702 Laser Shots is a laser tag center (verified by web
search: "Laser Shots is a laser tag center in Nuevo Campin"), not a
medspa -- the audit's "laser" keyword misfires on it. It goes to events,
not medspa. Row 13774 Muse Medical Laser is a laser hair removal service
(verified by web search), so medspa stands. Row 13592 Clinica Estetica
Laser is an aesthetic laser clinic, so medspa stands.

Draft matching follows wellington-apply-audit.py: match by the exact draft
text plus website (or name_clean when the website is empty), with the
AB-phone tiebreaker for byte-identical drafts. The script is NOT
idempotent (it matches drafts by old text): run once.
"""
import json
import subprocess
import sys

sys.path.insert(0, '.')
from draft import build, build_followup

SHEET = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
CLI = "/opt/hatch/bin/hatch_gws_cli"
SLUG = "bogota"
FIRST = 13559
LAST = 13922
DATE = "2026-12-06"

INDUSTRY = {
    "dental": "Dental Clinic", "medspa": "MedSpa / Aesthetic",
    "veterinary": "Veterinary Clinic", "auto": "Auto Repair",
    "salon": "Hair Salon / Beauty", "restaurant": "Restaurant",
    "clinic": "Medical Clinic", "home": "Home Services",
    "legal": "Legal Services", "fitness": "Fitness / Gym",
    "professional": "professional", "education": "education",
    "pet": "pet", "hospitality": "hospitality", "retail": "retail",
    "events": "events",
}

REMOVES = {
    13903: "duplicate name 'fisioterapia bogota' (also row 13590)",
    13570: "government website jbb.gov.co, not an SMB",
    13585: "government website cinematecadebogota.gov.co, not an SMB",
    13622: "non-SMB keyword 'hostel'",
    13629: "government website idrd.gov.co, not an SMB",
    13727: "government website escuelajudicial.ramajudicial.gov.co, not an SMB",
    13740: "government website banrep.gov.co, not an SMB",
    13847: "government website educationusa.state.gov, not an SMB",
}

FIXES = {
    13592: {"vertical": "medspa"},  # Clinica Estetica Laser, was clinic
    13702: {"vertical": "events"},  # Laser Shots, laser tag center, was clinic (audit said medspa; wrong)
    13774: {"vertical": "medspa"},  # Muse Medical Laser, laser hair removal, was clinic
    13669: {"name": "Pérgolas, Marquesinas, Domos"},  # was 'Pérgolas, Marquesinas, Domos,'
}


def main():
    sheet_rows = {r["row"]: r for r in json.load(open(f"{SLUG}-sheet-rows.json"))}
    d = json.load(open(f"{SLUG}-drafts.json"))
    data = []

    for row, reason in sorted(REMOVES.items()):
        old_z = sheet_rows[row].get("z", "")
        data.append({"range": f"Leads CRM!T{row}", "values": [["Invalid"]]})
        data.append({"range": f"Leads CRM!Z{row}",
                     "values": [[f"Audit {DATE}: {reason} (was {old_z})"]]})
        data.append({"range": f"Leads CRM!Q{row}", "values": [[""]]})

    for row, overrides in sorted(FIXES.items()):
        site = sheet_rows[row]["website"]
        name = sheet_rows[row]["name"]
        cands = [i for i, r in enumerate(d["rows"])
                 if r.get("draft") == sheet_rows[row]["draft"]
                 and (r.get("website") == site if site
                      else r.get("name_clean") == name
                      or r.get("name") == name)]
        if len(cands) > 1:
            cands = [i for i in cands
                     if d["rows"][i].get("name_clean") == name
                     or d["rows"][i].get("name") == name]
        if len(cands) > 1:
            import re as _re
            ab_digits = _re.sub(r"\D", "", sheet_rows[row].get("ab", ""))
            cands = [i for i in cands
                     if _re.sub(r"\D", "", d["rows"][i].get("phone", ""))[-10:] == ab_digits[-10:]]
        assert len(cands) == 1, (SLUG, row, f"{len(cands)} draft matches")
        idx = cands[0]
        crow = dict(d["rows"][idx])
        crow.update(overrides)
        variant = crow.get("draft_variant", "A")
        draft, dlang, gap = build(crow, channel="whatsapp", variant=variant, lang="es")
        assert draft and len(draft.split()) < 65, (SLUG, row, draft)
        assert gap != "has_ai_chatbot", (SLUG, row)
        assert dlang == "es", (SLUG, row, dlang)
        t2, l2 = build_followup(crow, 2, channel="whatsapp", lang="es", variant=variant)
        t3, l3 = build_followup(crow, 3, channel="whatsapp", lang="es", variant=variant)
        d["rows"][idx].update({
            "name": crow.get("name", d["rows"][idx].get("name")),
            "vertical": crow.get("vertical", d["rows"][idx].get("vertical")),
            "dm_name": crow.get("dm_name"),
            "draft": draft, "draft_lang": dlang,
            "draft_words": len(draft.split()),
            "draft_touch2": t2, "draft_touch3": t3,
        })
        print(f"{SLUG} row {row}: regenerated draft ({dlang}, {len(draft.split())} words): {draft[:70]}...")
        data.append({"range": f"Leads CRM!Q{row}", "values": [[draft]]})
        data.append({"range": f"Leads CRM!G{row}",
                     "values": [[crow.get("dm_name") or ""]]})
        if "name" in overrides:
            data.append({"range": f"Leads CRM!B{row}", "values": [[overrides["name"]]]})
        if "vertical" in overrides:
            data.append({"range": f"Leads CRM!D{row}",
                         "values": [[INDUSTRY[overrides["vertical"]]]]})

    json.dump(d, open(f"{SLUG}-drafts.json", "w"), ensure_ascii=False, indent=1)

    payload = {"valueInputOption": "RAW", "data": data}
    res = subprocess.run([CLI, "sheets", "spreadsheets", "values", "batchUpdate",
                          "--params", json.dumps({"spreadsheetId": SHEET}),
                          "--json", json.dumps(payload)],
                         capture_output=True, text=True)
    out = json.loads(res.stdout)
    n = sum(r.get("updatedCells", 0) for r in out.get("responses", []))
    print(f"{SLUG} batchUpdate: {n} cells updated (expected {len(data)})")
    assert n == len(data), out

    touched = sorted(set(list(REMOVES) + list(FIXES)))
    vals = {}
    for lo in range(FIRST, LAST + 1, 100):
        hi = min(lo + 99, LAST)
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
            if t != "Invalid" or q != "" or not z.startswith(f"Audit {DATE}:"):
                print(f"MISMATCH {SLUG} row {row}: T={t!r} Q={q!r} Z={z[:60]!r}")
                mismatches += 1
        else:
            q = vals.get(row, {}).get("Q", "")
            if not q or len(q.split()) >= 65:
                print(f"MISMATCH {SLUG} row {row}: bad Q ({len(q.split()) if q else 0} words)")
                mismatches += 1
            if not q.startswith("Hola"):
                print(f"MISMATCH {SLUG} row {row}: draft not Spanish: {q[:40]!r}")
                mismatches += 1
            if "vertical" in FIXES[row]:
                want_d = INDUSTRY[FIXES[row]["vertical"]]
                if vals.get(row, {}).get("D", "") != want_d:
                    print(f"MISMATCH {SLUG} row {row}: D={vals.get(row, {}).get('D', '')!r} want {want_d!r}")
                    mismatches += 1
            if "name" in FIXES[row]:
                if vals.get(row, {}).get("B", "") != FIXES[row]["name"]:
                    print(f"MISMATCH {SLUG} row {row}: B={vals.get(row, {}).get('B', '')!r}")
                    mismatches += 1
    print(f"{SLUG} apply-audit read-back: {mismatches} mismatches")
    assert mismatches == 0, "read-back mismatches"
    print(f"{SLUG} apply-audit verified.")


if __name__ == "__main__":
    main()

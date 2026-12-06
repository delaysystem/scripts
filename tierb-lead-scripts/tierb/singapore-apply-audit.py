#!/usr/bin/env python3
"""Apply the Singapore audit in session (Dec 5, 2026).

REMOVES (30): mark T "Invalid", write the reason in Z (keeping the old
confidence note after it), clear Q. Rows are NOT deleted.
FIXES: misclassified verticals corrected with regenerated drafts, and
truncated names restored (6947 Brow Beauty, 6987 Cedar Endocrine Clinic,
7282 Singapore TV Repair). Regenerated drafts are written to the sheet
(Q, plus B/D/G when changed) AND back into singapore-drafts.json, so the
verification doc stays consistent.
The mechanical audit found 0 issues (all drafts English, WhatsApp, under
65 words, no links, no "verified", no "nobody", no "classs", no
"45-second"). The two "Singapore Photographer" rows are two DIFFERENT
businesses (different websites and phones), both kept.
Kept-but-flagged for Joe: see FLAGGED_KEPT below.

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
    6951: "doctor profile page at Thomson Medical (thomsonmedical.com/find-an-expert), not the business's own site",
    6965: "hotel (PARKROYAL COLLECTION Marina Bay, Pan Pacific group)",
    6978: "B2B SAP reseller (IVC Global Solutions), not a target vertical",
    7001: "association/society (Singapore Film Society), not a business",
    7002: "website is a WordPress blog, not the business's own site (Nail Boulevard)",
    7028: "travel agency (Chan Brothers Travel)",
    7034: "hotel (Summer View Hotel)",
    7067: "doctor team page at Asia Digestive (asiadigestive.sg/our-team), not the business's own site",
    7084: "website (ariclim.com, a real estate advisor) does not match the business name (Success Overseas)",
    7089: "chain (Mr Bean soy milk chain, many outlets)",
    7104: "members' club/association (Singapore Recreation Club), not a target SMB",
    7127: "global brand (Invisalign, Align Technology), not a local SMB",
    7128: "doctor team page at TP Dental (tpdental.com.sg/team), not the business's own site",
    7133: "chain (Autobacs auto parts chain)",
    7145: "chain (MindChamps group)",
    7151: "doctor profile page at Icon Cancer Centre (iconcancercentre.sg/doctors), not the business's own site",
    7157: "luggage storage platform/aggregator (radicalstorage.com), travel service, not a target vertical",
    7179: "directory/database (Singapore Property Agent Database), not a business",
    7189: "global luxury brand (Chanel)",
    7196: "charity thrift shop (New2U, scwo.org.sg)",
    7197: "large staffing firm (PERSOL Singapore)",
    7207: "cemetery (Marang Cemetery), not a target vertical",
    7209: "public hot spring attraction, website is Wikipedia (Sembawang Hot Spring)",
    7212: "B2B tactical/emergency medical solutions supplier (Novatech Resources), not a clinic",
    7218: "chain (PS.Cafe, multiple outlets)",
    7237: "association (Singapore Physiotherapy Association), not a business",
    7241: "charity-run centre (Lions Prostheses Centre, lpc.org.sg)",
    7245: "medical wound-care products company (Remedir/HeraDerm), B2B, not a clinic",
    7263: "tourist attraction (Singapore Cable Car)",
    7287: "chain (Ya Kun Kaya Toast, large kaya toast chain)",
}

# row -> overrides applied to the drafts-file row before regenerating.
# name/vertical override the business name / industry; G/Q/B/D updated.
DRAFT_FIXES = {
    6944: {"vertical": "home"},
    6947: {"name": "Brow Beauty"},
    6969: {"vertical": "restaurant"},
    6979: {"vertical": "auto"},
    6987: {"name": "Cedar Endocrine Clinic"},
    6989: {"vertical": "clinic"},
    7017: {"vertical": "clinic"},
    7021: {"vertical": "education"},
    7022: {"vertical": "fitness"},
    7027: {"vertical": "professional"},
    7038: {"vertical": "retail"},
    7044: {"vertical": "hospitality"},
    7045: {"vertical": "pet"},
    7047: {"vertical": "professional"},
    7053: {"vertical": "hospitality"},
    7061: {"vertical": "legal"},
    7062: {"vertical": "clinic"},
    7063: {"vertical": "clinic"},
    7068: {"vertical": "clinic"},
    7072: {"vertical": "home"},
    7090: {"vertical": "retail"},
    7092: {"vertical": "education"},
    7093: {"vertical": "clinic"},
    7094: {"vertical": "pet"},
    7100: {"vertical": "professional"},
    7117: {"vertical": "clinic"},
    7120: {"vertical": "pet"},
    7122: {"vertical": "professional"},
    7125: {"vertical": "home"},
    7129: {"vertical": "fitness"},
    7134: {"vertical": "retail"},
    7135: {"vertical": "home"},
    7136: {"vertical": "dental"},
    7138: {"vertical": "retail"},
    7143: {"vertical": "education"},
    7148: {"vertical": "clinic"},
    7162: {"vertical": "restaurant"},
    7165: {"vertical": "retail"},
    7166: {"vertical": "professional"},
    7170: {"vertical": "retail"},
    7171: {"vertical": "professional"},
    7175: {"vertical": "professional"},
    7178: {"vertical": "professional"},
    7194: {"vertical": "hospitality"},
    7208: {"vertical": "retail"},
    7213: {"vertical": "education"},
    7220: {"vertical": "retail"},
    7221: {"vertical": "salon"},
    7222: {"vertical": "retail"},
    7223: {"vertical": "clinic"},
    7224: {"vertical": "home"},
    7225: {"vertical": "education"},
    7227: {"vertical": "retail"},
    7228: {"vertical": "home"},
    7242: {"vertical": "retail"},
    7246: {"vertical": "hospitality"},
    7249: {"vertical": "medspa"},
    7269: {"vertical": "hospitality"},
    7270: {"vertical": "salon"},
    7271: {"vertical": "professional"},
    7272: {"vertical": "medspa"},
    7282: {"name": "Singapore TV Repair"},
    7286: {"vertical": "retail"},
}

INDUSTRY = {
    "dental": "Dental Clinic", "medspa": "MedSpa / Aesthetic",
    "veterinary": "Veterinary Clinic", "auto": "Auto Repair",
    "salon": "Hair Salon / Beauty", "restaurant": "Restaurant",
    "clinic": "Medical Clinic", "home": "Home Services",
    "legal": "Legal Services", "fitness": "Fitness / Gym",
    "professional": "professional", "education": "education",
    "pet": "pet", "hospitality": "hospitality",
    "retail": "retail", "events": "events",
}

FLAGGED_KEPT = {
    6950: "funeral home (Confidence Funeral Services), kept: funeral homes are a listed type (events)",
    6961: "funeral home (Singapore Funeral Services), kept: listed type (events)",
    6986: "doctor's own practice site (Kieron Lim, gastroenterologist), kept as clinic; name is a person",
    7068: "doctor's own practice site (Dr Chia Chung King, gastroenterologist), kept as clinic; name is a person",
    7149: "doctor's own practice site (Philip Eng Respiratory), kept as clinic; name is a person",
    7152: "fertility clinic in a large medical group (Thomson Fertility Centre), kept as clinic facility",
    7275: "pet cremation (Pet Cremators SG), kept: pet cremation is a listed type (pet)",
    7290: "funeral home (Singapore Funeral Solutions), kept: listed type (events)",
    7026: "generic name (Singapore Photographer), kept: distinct business from row 7124 (different site and phone)",
    7124: "generic name (Singapore Photographer), kept: distinct business from row 7026 (different site and phone)",
    7277: "boutique lodging (KINN Habitat), kept: hospitality/lodging is a listed vertical, independent not a chain",
    7280: "guesthouse (K2 Guesthouse), kept: hospitality/lodging is a listed vertical",
}


def main():
    sheet_rows = {r["row"]: r for r in json.load(open("singapore-sheet-rows.json"))["rows"]}
    d = json.load(open("singapore-drafts.json"))
    data = []

    # --- Removes ---
    for row, reason in sorted(REMOVES.items()):
        old_z = sheet_rows[row].get("notes", "")
        data.append({"range": f"Leads CRM!T{row}", "values": [["Invalid"]]})
        data.append({"range": f"Leads CRM!Z{row}",
                     "values": [[f"Audit 2026-12-05: {reason} (was {old_z})"]]})
        data.append({"range": f"Leads CRM!Q{row}", "values": [[""]]})

    # --- Draft regenerations (sheet + drafts JSON) ---
    for row, overrides in sorted(DRAFT_FIXES.items()):
        # Match the drafts-file row by draft text AND website, so an
        # identical draft on another row cannot be picked up by mistake.
        cands = [i for i, r in enumerate(d["rows"])
                 if r.get("draft") == sheet_rows[row]["draft"]
                 and r.get("website") == sheet_rows[row]["website"]]
        assert len(cands) == 1, (row, f"{len(cands)} draft matches")
        idx = cands[0]
        crow = dict(d["rows"][idx])
        crow.update(overrides)
        variant = crow.get("draft_variant", "A")
        draft, dlang, gap = build(crow, channel="whatsapp", variant=variant, lang="en")
        assert draft and len(draft.split()) < 65, (row, draft)
        assert gap != "has_ai_chatbot", row
        assert dlang == "en", (row, dlang)
        t2, l2 = build_followup(crow, 2, channel="whatsapp", lang="en", variant=variant)
        t3, l3 = build_followup(crow, 3, channel="whatsapp", lang="en", variant=variant)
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
        if "name" in overrides:
            data.append({"range": f"Leads CRM!B{row}", "values": [[overrides["name"]]]})
        if "vertical" in overrides:
            data.append({"range": f"Leads CRM!D{row}",
                         "values": [[INDUSTRY[overrides["vertical"]]]]})

    json.dump(d, open("singapore-drafts.json", "w"), ensure_ascii=False, indent=1)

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

    # --- Read-back verification ---
    # NOTE Dec 5, 2026: the original read-back used one batchGet with 558
    # ranges; it returned empty values for every range even though the
    # writes had landed (verified by spot-check). batchGet cannot be
    # trusted at that size. Chunked values.get over B:Z works.
    touched = sorted(set(list(REMOVES) + list(DRAFT_FIXES)))
    vals = {}
    for lo in range(6943, 7292, 100):
        hi = min(lo + 99, 7291)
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
            q = vals.get(row, {}).get("Q", "")
            if not q or len(q.split()) >= 65:
                print(f"MISMATCH row {row}: Q missing or 65+ words")
                mismatches += 1
    print(f"read-back: {len(touched)} rows touched, {mismatches} mismatches")
    assert mismatches == 0
    print(f"Audit applied: {len(REMOVES)} removed, {len(DRAFT_FIXES)} drafts regenerated.")
    print(f"Good rows after audit: {349 - len(REMOVES)}")


if __name__ == "__main__":
    main()

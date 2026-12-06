#!/usr/bin/env python3
"""Build vancouver-sheet-rows.json from the appended sheet range (rows 8310-8578).

Reads columns B:AG in one call, keeps the audit fields. Prints only counts.
"""
import json
import subprocess

SHEET = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
CLI = "/opt/hatch/bin/hatch_gws_cli"
FIRST = 8310
LAST = 8578


def main():
    r = subprocess.run([CLI, "sheets", "spreadsheets", "values", "get",
                        "--params", json.dumps({
                            "spreadsheetId": SHEET,
                            "range": f"Leads CRM!B{FIRST}:AG{LAST}"})],
                       capture_output=True, text=True)
    vals = json.loads(r.stdout).get("values", [])
    print(f"fetched {len(vals)} rows (expected {LAST - FIRST + 1})")
    rows = []
    for i, v in enumerate(vals):
        def col(idx):
            return v[idx] if idx < len(v) else ""
        rows.append({
            "row": FIRST + i,
            "name": col(0),
            "website": col(1),
            "industry": col(2),
            "location": col(3),
            "dm_name": col(5),
            "score": col(13),
            "priority": col(14),
            "draft": col(15),
            "status": col(18),
            "verification": col(20),
            "z": col(24),
            "ab": col(26),
            "channel": col(32),
        })
    json.dump(rows, open("vancouver-sheet-rows.json", "w"),
              ensure_ascii=False, indent=1)
    print(f"wrote {len(rows)} sheet rows -> vancouver-sheet-rows.json")


if __name__ == "__main__":
    main()

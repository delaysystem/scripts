#!/usr/bin/env python3
"""Verify the Singapore audit writes (Dec 5, 2026) by direct re-read.

Reads Leads CRM!B6943:Z7291 in chunks and checks every touched row
against the audit lists (REMOVES / DRAFT_FIXES from
singapore-apply-audit.py) and the current singapore-drafts.json (which
carries the DM fix). The audit script's original batchGet read-back
returned empty values at 558 ranges; chunked values.get works.
"""

import json
import subprocess
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import importlib.util
_spec = importlib.util.spec_from_file_location(
    "singapore_apply_audit", "singapore-apply-audit.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
REMOVES, DRAFT_FIXES, INDUSTRY = _mod.REMOVES, _mod.DRAFT_FIXES, _mod.INDUSTRY

SHEET = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
CLI = "/opt/hatch/bin/hatch_gws_cli"


def main():
    d = json.load(open("singapore-drafts.json"))
    by_site = {}
    for r in d["rows"]:
        if r.get("website"):
            by_site.setdefault(r["website"], []).append(r)

    sheet_rows = {r["row"]: r for r in json.load(open("singapore-sheet-rows.json"))["rows"]}
    mismatches = []
    checked = 0
    for lo in range(6943, 7292, 100):
        hi = min(lo + 99, 7291)
        res = subprocess.run([CLI, "sheets", "spreadsheets", "values", "get",
                              "--params", json.dumps({"spreadsheetId": SHEET,
                                                      "range": f"Leads CRM!B{lo}:Z{hi}"})],
                             capture_output=True, text=True)
        vals = json.loads(res.stdout).get("values", [])
        for i, r in enumerate(vals):
            row = lo + i
            r = (r + [""] * 25)[:25]  # B:Z = 25 cols
            b, dd, g, q, t, z = r[0], r[2], r[5], r[15], r[18], r[24]
            if row in REMOVES:
                checked += 1
                if t != "Invalid" or q != "" or not z.startswith("Audit 2026-12-05:"):
                    mismatches.append((row, "remove", f"T={t!r} Q={q!r} Z={z[:50]!r}"))
                continue
            if row in DRAFT_FIXES or row in sheet_rows:
                checked += 1
                ov = DRAFT_FIXES.get(row, {})
                if "name" in ov and b != ov["name"]:
                    mismatches.append((row, "name", f"B={b!r} want {ov['name']!r}"))
                if "vertical" in ov and dd != INDUSTRY[ov["vertical"]]:
                    mismatches.append((row, "vertical", f"D={dd!r} want {INDUSTRY[ov['vertical']]!r}"))
                # Q must equal the current drafts-file draft (post DM fix).
                site = sheet_rows[row]["website"]
                cands = by_site.get(site, [])
                if len(cands) == 1:
                    want_q = cands[0].get("draft", "")
                    if q != want_q:
                        mismatches.append((row, "draft", f"Q differs from drafts file (len {len(q.split()) if q else 0} vs {len(want_q.split()) if want_q else 0})"))
                if t != "Not Contacted":
                    mismatches.append((row, "status", f"T={t!r}"))
                if q and len(q.split()) >= 65:
                    mismatches.append((row, "words", f"Q {len(q.split())} words"))
                if not q:
                    mismatches.append((row, "empty", "Q is empty on a kept row"))
    print(f"verified {checked} rows, {len(mismatches)} mismatches")
    for m in mismatches[:30]:
        print("  MISMATCH", m)
    assert not mismatches, f"{len(mismatches)} mismatches"
    good = 349 - len(REMOVES)
    print(f"Audit verified: {len(REMOVES)} removed, {good} good rows after audit.")


if __name__ == "__main__":
    main()

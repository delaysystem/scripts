#!/usr/bin/env python3
"""Unit tests for the audit_city.py channel/language gating (Dec 6, 2026,
Bogota run): a WhatsApp-channel draft that says "en su WhatsApp" is not an
SMS error, and a Spanish ("Hola") draft containing Spanish words is not an
English draft containing Spanish words. Both checks still fire where they
should: an SMS-channel draft mentioning WhatsApp, and an English ("Hi")
draft containing Spanish words.
Run: python3 test_audit_city_channel.py
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def row(n, draft, channel):
    return {"row": 1000 + n, "name": f"Test Business {n}", "website": "",
            "industry": "Dental Clinic", "location": "Bogotá, Colombia",
            "dm_name": "", "score": "80", "priority": "High",
            "draft": draft, "status": "Not Contacted",
            "verification": "Automated check only", "z": "", "ab": "",
            "channel": channel}


def run_audit(rows):
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, "rows.json")
        out = os.path.join(td, "audit.json")
        json.dump(rows, open(inp, "w"), ensure_ascii=False)
        r = subprocess.run([sys.executable, os.path.join(HERE, "audit_city.py"),
                            "--sheet-rows", inp, "--city", "Bogota",
                            "--out", out], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return json.load(open(out))


fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


ES_WA = ("Hola equipo de Test, no tienen asistente de IA en su WhatsApp. "
         "Soy Maximo, ingeniero en Mexicali. Maximo")
EN_SMS_WA = ("Hi team at Test, no AI assistant answering your texts. "
             "I build you an AI assistant on WhatsApp. Maximo")
EN_SMS_ES_WORDS = ("Hi team at Test, no AI assistant. I build you one, "
                   "gracias. Maximo")
ES_WA_LINK = ES_WA + " http://example.com"

# 1. Spanish WhatsApp draft: neither false positive fires.
a = run_audit([row(1, ES_WA, "WhatsApp")])
check("Spanish WhatsApp draft has no draft fixes",
      [f for f in a["fix"] if f["row"] == 1001], [])

# 2. SMS draft mentioning WhatsApp still flags.
a = run_audit([row(2, EN_SMS_WA, "SMS")])
check("SMS draft mentioning WhatsApp flags",
      [f["detail"] for f in a["fix"] if f["row"] == 1002],
      ["SMS draft mentions WhatsApp"])

# 3. English draft with Spanish words still flags.
a = run_audit([row(3, EN_SMS_ES_WORDS, "SMS")])
check("English draft with Spanish words flags",
      [f["detail"] for f in a["fix"] if f["row"] == 1003],
      ["English draft contains Spanish words"])

# 4. Real errors in a Spanish WhatsApp draft still flag (link).
a = run_audit([row(4, ES_WA_LINK, "WhatsApp")])
check("Spanish WhatsApp draft with a link still flags",
      [f["detail"] for f in a["fix"] if f["row"] == 1004],
      ["draft contains a link"])

# 5. Empty channel keeps the old behaviour (WhatsApp mention flags).
a = run_audit([row(5, EN_SMS_WA, "")])
check("empty channel still flags WhatsApp mention",
      [f["detail"] for f in a["fix"] if f["row"] == 1005],
      ["SMS draft mentions WhatsApp"])

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print("FAIL", f)
    sys.exit(1)
print(f"\nALL PASS ({len(fails)} failures)")

#!/usr/bin/env python3
"""Bogota language fix (Dec 6, 2026): regenerate every English draft in
bogota-drafts.json in Spanish. Colombia drafts are Spanish, period: a site
with a measurably English ratio still gets a Spanish draft. draft.py's
default_lang lets an English-ratio site draft English, so this step
regenerates those rows with build(..., lang="es") -- the same mechanism
the Abu Dhabi language-fix step used (lang="en" there). Run before append.
Usage: python3 bogota-language-fix.py
"""
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from draft import build, build_followup

PATH = "bogota-drafts.json"

data = json.load(open(PATH))
rows = data["rows"]
fixed = []
for r in rows:
    if r.get("draft_lang") == "en" and r.get("draft"):
        draft, lang, gap = build(r, channel=r.get("draft_channel") or "whatsapp",
                                 variant=r.get("draft_variant", "A"), lang="es")
        assert lang == "es", lang
        t2, _ = build_followup(r, 2, channel=r.get("draft_channel") or "whatsapp", lang="es")
        t3, _ = build_followup(r, 3, channel=r.get("draft_channel") or "whatsapp", lang="es")
        assert len(draft.split()) < 65, (r["name"], len(draft.split()))
        assert len(t2.split()) < 65 and len(t3.split()) < 65, r["name"]
        r["draft"] = draft
        r["draft_lang"] = lang
        r["draft_gap"] = gap
        r["draft_words"] = len(draft.split())
        r["draft_touch2"] = t2
        r["draft_touch3"] = t3
        r["draft_touch2_words"] = len(t2.split())
        r["draft_touch3_words"] = len(t3.split())
        fixed.append(r["name"])

json.dump(data, open(PATH, "w"), ensure_ascii=False, indent=1)
print(f"regenerated {len(fixed)} English drafts in Spanish:")
for n in fixed:
    print(" -", n)
from collections import Counter
print("langs now:", Counter(r.get("draft_lang") for r in rows))

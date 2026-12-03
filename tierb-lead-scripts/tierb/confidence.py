#!/usr/bin/env python3
"""Tier B confidence: how likely is this Tier B lead's gap real, and therefore worth
a live-browser check to promote to Tier A?

Score 0-100, from the scripted evidence only:
  Site observation (0-40):
    site fetched OK with substantial text (>=500 chars): 40
    site fetched OK but thin: 25
    no website at all: 40. The absence is certain, and for a Maps+WhatsApp-only business
      the website is irrelevant: their real channel is WhatsApp, which is scored separately.
      No website is not a penalty (Joe, Dec 2, 2026).
    site fetch failed (blocked/error): 5, the gap is a guess
  Gap evidence (0-25):
    fetched site shows no AI chat widget (no AI agent): 25
    fetched site shows a chat widget (widget is not an AI agent, gap still likely): 10
    site already runs an AI chatbot: -30 (the gap is likely false)
    no website (no site means no AI agent, absence is certain): 25
    fetch failed: 0
  Contact reachability (0-25):
    WhatsApp CONFIRMED from the site's own wa.me link: 25
    phone present (WhatsApp unconfirmed): 15
    email only: 10
  Business substance (0-10):
    rated 4.0+ with 10+ reviews: 10
    rated: 5
  Actionability (0-10, added Dec 2, 2026):
    decision-maker name found: 5
    50+ reviews (message-volume proxy): 5
  The score is clamped to 0-100.

Levels: High 80+, Medium 50-79, Low below 50.
Promotion order (Joe, Dec 2, 2026): Low first, then Medium, then High. Tier A exists
to get real data, so it goes where the data is thinnest: the fetch-failed leads are the
only ones the script could not see at all, and the live check is the only source of
truth for them. A promotion is a live browser check that confirms the gap and the
WhatsApp number; if confirmed, the row becomes Tier A (V becomes Verified).

Usage: python3 confidence.py --leads leads.json --records drafts1.json drafts2.json ...
         --whatsapp whatsapp.json --out confidence.json
  --leads: rows with name, website, phone, and a row id (place_id or sheet row).
  --records: gapcheck/draft JSON files with full candidate data (site, rating, reviews).
  --whatsapp: whatsapp_finder.py output. Matched by place_id, else by name+phone.
"""
import argparse, json, re, sys

def norm_name(s):
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for w in ["the", "de", "la", "el", "los", "las", "clinic", "clinica", "dental", "spa"]:
        s = re.sub(rf"\b{w}\b", "", s)
    return re.sub(r"\s+", " ", s).strip()

def norm_host(url):
    m = re.search(r"https?://([^/]+)", (url or "").lower())
    if not m:
        return ""
    h = m.group(1)
    return h[4:] if h.startswith("www.") else h

def norm_phone(p):
    d = re.sub(r"\D", "", p or "")
    return d[-10:] if len(d) >= 10 else d

def load_rows(path):
    d = json.load(open(path))
    for key in ("rows", "candidates", "top", "results"):
        if key in d and isinstance(d[key], list):
            return d[key]
    if isinstance(d, list):
        return d
    return []

def confidence(lead, rec, wa):
    site = (rec or {}).get("site", {}) or {}
    rating = (rec or {}).get("rating")
    reviews = (rec or {}).get("reviews") or 0
    score = 0
    reasons = []
    fetch = site.get("fetch", "none")
    if fetch == "ok":
        if site.get("text_len", 0) >= 500:
            score += 40; reasons.append("site fetched, substantial content")
        else:
            score += 25; reasons.append("site fetched but thin")
    elif fetch == "no_url":
        score += 40; reasons.append("no website (Maps+WhatsApp-only, absence is certain)")
    else:
        score += 5; reasons.append("site fetch failed, gap is inferred")
    if fetch == "ok":
        if site.get("has_ai_chatbot"):
            # The site already runs an AI chatbot, so the gap is likely false.
            # Penalize hard: this lead should not be promoted on the AI-agent gap.
            score -= 30; reasons.append("site already runs an AI chatbot, gap likely false")
        elif not site.get("has_chat"):
            score += 25; reasons.append("no AI chat widget seen, no AI agent")
        else:
            score += 10; reasons.append("chat widget present, but a widget is not an AI agent")
    elif fetch == "no_url":
        score += 25; reasons.append("no website means no AI agent")
    else:
        reasons.append("no gap evidence (fetch failed)")
    wa_conf = (wa or {}).get("confidence", "")
    if wa_conf == "confirmed":
        score += 25; reasons.append("WhatsApp confirmed from site link")
    elif lead.get("phone"):
        score += 15; reasons.append("phone present, WhatsApp unconfirmed")
    elif site.get("emails"):
        score += 10; reasons.append("email only")
    else:
        reasons.append("no contact path")
    if rating and rating >= 4.0 and reviews >= 10:
        score += 10; reasons.append("rated 4.0+ with 10+ reviews")
    elif rating:
        score += 5; reasons.append("rated")
    # Added Dec 2, 2026 (critique fix): a named decision-maker makes the lead
    # more actionable, and a high review count is a proxy for how many inbound
    # messages the business gets (the business that actually needs an agent).
    if site.get("dm_name") or (rec or {}).get("dm_name"):
        score += 5; reasons.append("decision-maker name found")
    if reviews >= 50:
        score += 5; reasons.append("50+ reviews, high message volume")
    score = max(0, min(100, score))
    level = "High" if score >= 80 else ("Medium" if score >= 50 else "Low")
    return score, level, reasons

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--leads", required=True)
    ap.add_argument("--records", nargs="+", required=True)
    ap.add_argument("--whatsapp", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    # Build record lookup from the full candidate files.
    by_key = {}
    for path in args.records:
        for rec in load_rows(path):
            name = norm_name(rec.get("name_clean") or rec.get("name", ""))
            host = norm_host(rec.get("website", ""))
            ph = norm_phone(rec.get("phone", ""))
            for key in {(name, host), (name, ph), (name, "")}:
                by_key.setdefault(key, rec)
    wa_rows = load_rows(args.whatsapp)
    wa_by_id = {r.get("place_id", ""): r for r in wa_rows}
    wa_by_name = {}
    for r in wa_rows:
        wa_by_name.setdefault((norm_name(r.get("name", "")), norm_phone(r.get("phone", ""))), r)

    leads = load_rows(args.leads)
    out = []
    for lead in leads:
        name = norm_name(lead.get("name", ""))
        host = norm_host(lead.get("website", ""))
        ph = norm_phone(lead.get("phone", ""))
        rec = (by_key.get((name, host)) or by_key.get((name, ph)) or by_key.get((name, "")))
        wa = (wa_by_id.get(lead.get("place_id", "")) or
              wa_by_name.get((name, ph)))
        score, level, reasons = confidence(lead, rec, wa)
        out.append({"row_id": lead.get("place_id", ""), "name": lead.get("name", ""),
                    "website": lead.get("website", ""), "phone": lead.get("phone", ""),
                    "confidence_score": score, "confidence": level,
                    "reasons": reasons,
                    "whatsapp": (wa or {}).get("whatsapp_e164", ""),
                    "whatsapp_confidence": (wa or {}).get("confidence", "")})
    from collections import Counter
    dist = Counter(o["confidence"] for o in out)
    print("confidence distribution:", dict(dist))
    print("score range:", min(o["confidence_score"] for o in out), "-", max(o["confidence_score"] for o in out))
    json.dump({"count": len(out), "distribution": dict(dist), "rows": out},
              open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"-> {args.out}")

if __name__ == "__main__":
    main()

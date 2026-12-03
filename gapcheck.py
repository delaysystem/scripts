#!/usr/bin/env python3
"""Tier B gap check: fetch each candidate's website and extract maximum quality info.

Checks per lead:
  - booking: strong (Calendly/Booksy/Fresha/Square/Acuity/Setmore/Vagaro) vs weak text only.
    Booking is CONTEXT for the draft, not a gap: a business with online booking still
    has no AI agent (Joe, Dec 2), so booking never scores and never disqualifies.
  - AI chat: Intercom/Drift/Tidio/Crisp/Tawk/Zendesk/HubSpot chat widget, "chatbot".
    No AI chat widget means no AI agent: that is the gap.
  - WhatsApp: wa.me / api.whatsapp.com links
  - email: public mailto addresses found on the site
  - social: Instagram / Facebook profile links
  - English: ratio of English vs Spanish stopwords in visible text; US-facing signals
  - broken/thin: HTTP error, placeholder text, very short content, stale copyright year
  - rating/review count: from `places details --summary` (batched)

Scoring (100% AI agent, Joe Dec 2): the ONLY gap is "no AI agent". A booking form
books; it does not answer questions, send reminders, or cancel in natural language,
and a live-chat widget is not an AI agent. "No booking" is not a gap and scores
nothing. The AI-agent gap is the baseline for every Tier B lead (the script cannot
prove a site runs an AI agent; only the Tier A live check can disprove it), so every
lead carries it. The score ranks leads by the gap plus reachability and substance.
  ai_agent_gap (baseline, every lead): +40
  no_website: +15
  broken_or_thin site: +10
  no_english_for_us_facing: +10
  WhatsApp CONFIRMED (wa.me link on the site): +15
  phone present (WhatsApp unconfirmed): +5
  has_public_email: +5
  rating >= 4.5 and reviews >= 20: +15
  rating >= 4.0 and reviews >= 10: +10
  (rating terms are tiebreaks only, never written into drafts)

Usage: python3 gapcheck.py --in candidates.json --out scored.json --top N
"""
import argparse, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import requests
except ImportError:
    requests = None

STRONG_BOOKING = ["calendly", "booksy", "fresha", "square.site/appointments",
                  "acuityscheduling", "setmore", "vagaro", "bookedin", "schedulicity",
                  "app.squareup.com/appointments", "online-booking", "onlinebooking"]
WEAK_BOOKING = ["book now", "book an appointment", "book online", "reservar",
                "agenda una cita", "reserva en linea", "reserva en línea", "book a visit"]
CHAT_SIGNALS = ["intercom", "drift.com", "tidio", "crisp.chat", "tawk.to",
                "livechat", "chatbot", "zendesk", "hubspot", "messenger.com",
                "smartsupp", "jivochat", "purechat"]
PLACEHOLDER = ["under construction", "coming soon", "lorem ipsum", "sitio en construccion",
               "sitio en construcción", "proximamente", "próximamente", "page not found",
               "404 not found", "error 404", "domain for sale", "this domain"]
EN_STOP = set("the and of to a in is you that it he was for on are as with his they i at be this have from or one had by word but not what all were we when your can said there use an each which she do how their if will up other about out many then them these so some her would make like him into time has look two more write go see number no way could people my than first water been call who oil its now find long down day did get come made may part".split())
ES_STOP = set("de la que el en y a los del se las por un para con no una su al lo como mas pero sus le ya o esto mi que qué sin sobre también me hasta hay donde quien desde todo nos durante uno les ni contra eso ante ellos e esto mi antes algunos que yo otro otras otra él tanto esa estos mucho quienes nada muchos cual sea entonces tiempo".split())
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
YEAR_RE = re.compile(r"(?:©|copyright|\(c\)|20)(\d{2})", re.I)

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml"}

def visible_text(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", html).strip()

def check_site(url):
    out = {"fetch": "none", "status": None, "strong_booking": False, "weak_booking": False,
           "has_chat": False, "has_whatsapp": False, "emails": [], "social": [],
           "english_ratio": None, "us_facing": False, "broken": False, "thin": False,
           "stale_year": None, "text_len": 0, "error": ""}
    if not url:
        out["fetch"] = "no_url"
        return out
    if requests is None:
        out["error"] = "requests not installed"
        return out
    try:
        r = requests.get(url, headers=HEADERS, timeout=12, allow_redirects=True)
        out["status"] = r.status_code
        out["fetch"] = "ok" if r.status_code == 200 else f"http_{r.status_code}"
        if r.status_code != 200:
            out["broken"] = True
            return out
        html = r.text
        low = html.lower()
        text = visible_text(html)
        out["text_len"] = len(text)
        out["strong_booking"] = any(s in low for s in STRONG_BOOKING)
        out["weak_booking"] = any(s in low for s in WEAK_BOOKING)
        out["has_chat"] = any(s in low for s in CHAT_SIGNALS)
        out["has_whatsapp"] = ("wa.me" in low) or ("api.whatsapp.com" in low)
        out["emails"] = sorted(set(e.lower() for e in EMAIL_RE.findall(html)
                                    if not e.lower().endswith((".png", ".jpg", ".gif", ".webp"))))[:3]
        if "instagram.com/" in low:
            out["social"].append("instagram")
        if "facebook.com/" in low:
            out["social"].append("facebook")
        words = re.findall(r"[a-záéíóúñ]+", text.lower())
        en = sum(1 for w in words if w in EN_STOP)
        es = sum(1 for w in words if w in ES_STOP)
        if en + es >= 10:
            out["english_ratio"] = round(en / (en + es), 2)
        out["us_facing"] = any(s in low for s in ["san diego", "us patients", "u.s. patients",
                                                   "cross-border", "medical tourism", "english spoken",
                                                   "we speak english", "accept us insurance"])
        if any(s in low for s in PLACEHOLDER):
            out["broken"] = True
        if len(text) < 500:
            out["thin"] = True
        years = [int(m.group(1)) for m in YEAR_RE.finditer(html)]
        full_years = [2000 + y for y in years if 0 <= y <= 99]
        if full_years:
            out["stale_year"] = max(full_years)
        return out
    except Exception as e:
        out["fetch"] = "error"
        out["error"] = str(e)[:120]
        out["broken"] = True
        return out

# Name keywords that reclassify a lead's vertical. The harvest assigns a vertical
# by discovery query, but a business can match several queries and get the wrong
# one (a salon found by an auto query, a restaurant found by a dental query).
# The name is the ground truth: if it clearly names a different vertical, the
# vertical is corrected before scoring, so the draft uses the right noun and the
# right question set. Checked in order; the first match wins. Only the listed
# keywords trigger a change; a name with no keyword keeps its query vertical.
# Added Dec 2, 2026 after the Sharjah audit found 13 misclassified rows, 5 with
# a wrong draft noun ("book the visit" for a restaurant, "book the visit" for a
# salon). "centre"/"center" alone is NOT a clinic keyword: "Jawaher Center" and
# "Everyday Center" are not clinics. "spa" alone is NOT a medspa keyword: it
# appears in salon names too.
VERTICAL_KEYWORDS = [
    ("restaurant", ["restaurant", "cafe", "coffee", "bakery", "bakes", "steak house",
                    "pizzeria", "burger", "food", "kitchen", "diner", "eatery",
                    "canteen", "cafeteria"]),
    ("salon", ["salon", "saloon", "barber", "beauty", "nail", "henna", "ladies"]),
    ("dental", ["dental", "dentist", "orthodont"]),
    ("veterinary", ["vet", "veterinary", "pet", "animal"]),
    ("clinic", ["clinic", "medical", "polyclinic", "doctor"]),
    ("medspa", ["medspa", "med spa", "aesthetic"]),
    ("legal", ["advocate", "legal", "law", "attorney", "lawyer"]),
    ("auto", ["auto", "car", "motor", "garage"]),
    ("home", ["plumb", "electric", "hvac", "roof", "air condition", "sanitary",
              "hardware", "refrigeration"]),
    ("fitness", ["gym", "yoga", "fitness", "pilates", "crossfit"]),
]

def reclassify_vertical(name, current):
    """Correct the vertical from the business name. Returns (vertical, changed).
    A name keyword for a different vertical overrides the query vertical."""
    low = (name or "").lower()
    for vertical, keywords in VERTICAL_KEYWORDS:
        if any(k in low for k in keywords):
            return vertical, (vertical != current)
    return current, False

def score(c, s):
    pts = 0
    gaps = []
    # The AI-agent gap is the baseline for EVERY Tier B lead. The script cannot
    # prove a site runs an AI agent, so every lead carries the gap. Only the Tier A
    # live check can disprove it (the business already runs an AI agent). A booking
    # form or a live-chat widget does NOT remove the gap (Joe, Dec 2): a booking
    # form books, it does not answer questions, send reminders, or cancel in
    # natural language, and a live-chat widget is not an AI agent.
    pts += 40
    gaps.append("ai_agent_gap")
    if not c.get("website"):
        pts += 15
        gaps.append("no_website")
    else:
        if s["broken"] or s["thin"]:
            pts += 10
            gaps.append("broken_site" if s["broken"] else "thin_site")
        if s.get("us_facing") and (s.get("english_ratio") or 1) < 0.4:
            pts += 10
            gaps.append("no_english_us")
    if s["has_whatsapp"]:
        pts += 15
    elif c.get("phone"):
        pts += 5
    if s["emails"]:
        pts += 5
    return pts, gaps

def enrich_ratings(cands):
    """Batch `places details --summary` for rating/review count. Best effort."""
    ids = [c["place_id"] for c in cands]
    out = {}
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        try:
            r = subprocess.run(["/opt/hatch/bin/places", "details"] + chunk + ["--summary"],
                               capture_output=True, text=True, timeout=120)
            d = json.loads(r.stdout)
            for pid, rec in d.items():
                if pid == "_meta":
                    continue
                det = rec.get("details", {}) if isinstance(rec, dict) else {}
                rating = det.get("rating", {}) or {}
                out[pid] = {"rating": rating.get("avg_rating"), "reviews": rating.get("num_rating")}
        except Exception as e:
            print(f"  places details chunk failed: {e}", file=sys.stderr)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=200)
    ap.add_argument("--workers", type=int, default=10)
    args = ap.parse_args()
    data = json.load(open(args.inp))
    cands = data["candidates"]
    print(f"gap-checking {len(cands)} candidates ({args.workers} workers)")
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(check_site, c.get("website", "")): c for c in cands}
        for fut in as_completed(futs):
            c = futs[fut]
            c["site"] = fut.result()
    print("enriching ratings via places details")
    ratings = enrich_ratings(cands)
    for c in cands:
        r = ratings.get(c["place_id"], {})
        c["rating"] = r.get("rating")
        c["reviews"] = r.get("reviews")
        # Correct the vertical from the business name before scoring: the
        # harvest assigns it by discovery query, which misclassifies businesses
        # that match several queries. The corrected vertical flows to the draft
        # (noun + questions) and to the CRM industry column.
        new_vertical, changed = reclassify_vertical(c.get("name", ""), c.get("vertical", ""))
        if changed:
            c["vertical"] = new_vertical
        # Booking is draft context only (names the booking they already have when
        # present), never a gap and never a disqualifier.
        c["has_booking"] = bool(c["site"].get("strong_booking") or c["site"].get("weak_booking"))
        pts, gaps = score(c, c["site"])
        if c.get("rating") and c["rating"] >= 4.5 and (c.get("reviews") or 0) >= 20:
            pts += 15
        elif c.get("rating") and c["rating"] >= 4.0 and (c.get("reviews") or 0) >= 10:
            pts += 10
        c["score"] = pts
        c["gaps"] = gaps
    cands.sort(key=lambda c: (-c["score"], -(c.get("reviews") or 0), -(c.get("rating") or 0)))
    kept = [c for c in cands if c["gaps"] or c.get("phone") or c.get("website")]
    top = kept[: args.top]
    json.dump({"city": data.get("city"), "total": len(cands), "kept": len(kept),
               "top": top, "all": cands},
              open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"scored {len(cands)}, kept {len(kept)}, top {len(top)} -> {args.out}")
    from collections import Counter
    print("gap mix (top):", Counter(g for c in top for g in c["gaps"]))

if __name__ == "__main__":
    main()

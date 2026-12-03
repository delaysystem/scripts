#!/usr/bin/env python3
"""Tier B drafts: AI-agent pitch only, built from clear templates with the lead's own gap.

TEMPLATE (Joe, Dec 2, 2026): every draft has exactly five parts, in this order.
The problem is always "no AI agent", never "nobody answers" (that mixes the human
staff with the AI agent and confuses the reader). The offer always connects Maximo
to the agent with "I build you" (Yo le construyo / Le construyo), never a bare
"an agent exists". The offer names the GENERAL questions the agent answers
(hours, menu, location, directions for restaurants; hours, location, services,
prices for other verticals), so the reader does not think the agent is only for
reservations or bookings: it is general.
  1. Greeting: "Hola equipo de {name}," / "Hi team at {name},"
  2. Problem: the business has no AI assistant.
       has booking: "su sitio agenda {noun}s, pero no tienen asistente de IA."
       needs agent: "no tienen asistente de IA {channel}."
       no website: same as needs agent.
  3. Identity + Offer: Maximo builds the agent, and what it does.
       "Soy Maximo, ingeniero en Mexicali. Le construyo un asistente de IA que
       atiende 24 horas, responde sobre {questions}, cancela en lenguaje natural,
       manda recordatorios y agenda {object} al momento."
  4. CTA: "¿Le mando un clip de 45 segundos donde el asistente agenda una
     {noun}?" / "Want me to send a 45-second clip of the assistant booking a {noun}?"
  5. Sign-off: "Maximo"

Channel (Joe, Dec 2, 2026): the channel is the one the business's customers
actually use. Mexico gets WhatsApp ("on your WhatsApp" / "en su WhatsApp").
The US and other English-speaking countries get SMS ("answering your texts" /
"respondiendo sus mensajes de texto"), because US businesses do not use
WhatsApp. The channel is inferred from the lead's country (US/CA/GB/AU/IE/NZ
get SMS, MX gets WhatsApp) unless --channel overrides it.

Rules baked in (Doc v6 + Dec 2 additions): pitch the AI agent, never a website fix;
100% AI agent (Joe, Dec 2): "no booking" is not a gap and never appears in a draft.
Spanish drafts in polite usted form; no flattery, no stat numbers, no leftover
lines, no links, no 'verified', no placeholders, no staff names; clear CTA that
names what the clip shows; DMs under 65 words; sign-off Maximo.

Gap sentences are vertical-aware (cita / mesa / visita). Language: English when the
site is mostly English or US-facing, Spanish otherwise (Tijuana default). When the
site could not be read, the lead's country decides: Spanish-speaking countries get
Spanish, every other country gets English (so an Arabic site in Sharjah gets
English, never Spanish).

Usage: python3 draft.py --in scored.json --out drafts.json [--channel whatsapp|sms]
"""
import argparse, json, re

# booking noun per vertical: (spanish noun, english noun, spanish result, english result)
NOUNS = {
    "dental": ("cita", "visit", "la cita agendada", "the visit booked"),
    "medspa": ("cita", "visit", "la cita agendada", "the visit booked"),
    "veterinary": ("cita", "visit", "la cita agendada", "the visit booked"),
    "auto": ("cita", "appointment", "la cita agendada", "the appointment booked"),
    "salon": ("cita", "appointment", "la cita agendada", "the appointment booked"),
    "restaurant": ("mesa", "table", "la mesa reservada", "the table reserved"),
    "clinic": ("cita", "visit", "la cita agendada", "the visit booked"),
    "home": ("visita", "visit", "la visita agendada", "the visit booked"),
    "legal": ("cita", "consultation", "la cita agendada", "the consultation booked"),
    "fitness": ("cita", "session", "la cita agendada", "the session booked"),
}

# Problem line per lead. The problem is always "no AI agent", never "nobody
# answers": the human staff not answering is not the point, the missing AI agent
# is. Two variants, chosen by whether the site already has online booking
# (has_booking from gapcheck.py):
#   has booking: name the booking they have, then state they have no AI agent.
#   needs agent: state they have no AI assistant on the channel.
# The channel is a placeholder: WhatsApp for Mexico, SMS (texts) for the US and
# other English-speaking countries (Joe, Dec 2, 2026: US businesses do not use
# WhatsApp, they use SMS). The has_booking variant is channel-neutral.
PROBLEM_ES = {
    "has_booking": "su sitio agenda {noun}s, pero no tienen asistente de IA.",
    "needs_agent": "no tienen asistente de IA {channel}.",
    "no_website": "no tienen asistente de IA {channel}.",
}
PROBLEM_EN = {
    "has_booking": "your site books {noun}s, but you don't have an AI assistant.",
    "needs_agent": "you don't have an AI assistant {channel}.",
    "no_website": "you don't have an AI assistant {channel}.",
}
# Channel phrase per channel. WhatsApp is the default (Mexico). SMS is for the
# US and other English-speaking countries, where businesses do not use WhatsApp.
CHANNEL_ES = {
    "whatsapp": "en su WhatsApp",
    "sms": "respondiendo sus mensajes de texto",
}
CHANNEL_EN = {
    "whatsapp": "on your WhatsApp",
    "sms": "answering your texts",
}
# Countries whose leads get Spanish drafts when the site could not be read
# (no website, fetch failed, or too little English/Spanish text to measure).
# Every other country defaults to English: the draft only supports English and
# Spanish, and English is the business language everywhere else. In particular
# a UAE lead (Sharjah) must never get a Spanish draft just because its site is
# in Arabic and has too few English/Spanish words to measure (Dec 2, 2026).
SPANISH_COUNTRIES = ("MX", "MEXICO", "ES", "SPAIN", "AR", "ARGENTINA", "CO",
    "COLOMBIA", "CL", "CHILE", "PE", "PERU", "VE", "VENEZUELA", "EC", "ECUADOR",
    "BO", "BOLIVIA", "PY", "PARAGUAY", "UY", "URUGUAY", "CU", "CUBA", "DO",
    "DOMINICAN REPUBLIC", "GT", "GUATEMALA", "HN", "HONDURAS", "SV",
    "EL SALVADOR", "NI", "NICARAGUA", "CR", "COSTA RICA", "PA", "PANAMA",
    "PR", "PUERTO RICO")
# Countries whose leads get SMS drafts (businesses there do not use WhatsApp).
SMS_COUNTRIES = ("US", "USA", "CA", "CANADA", "GB", "UK", "AU", "IE", "NZ")

def pick_channel(c):
    """Channel for a lead: explicit c['channel'] wins, else inferred from the
    lead's country (US/CA/GB/AU/IE/NZ get SMS, MX and the rest get WhatsApp)."""
    ch = (c.get("channel") or "").lower()
    if ch in ("whatsapp", "sms"):
        return ch
    country = ((c.get("address", {}) or {}).get("country", "") or "").upper()
    return "sms" if country in SMS_COUNTRIES else "whatsapp"

# General questions the agent answers, per vertical. Named in the offer so the
# reader does not think the agent is only for reservations or bookings: it is
# general (Joe, Dec 2). Restaurants get hours, menu, location, directions;
# every other vertical gets hours, location, services, prices.
QUESTIONS_ES = {
    "restaurant": "horarios, menú, ubicación y cómo llegar",
}
QUESTIONS_EN = {
    "restaurant": "hours, menu, location, directions",
}
DEFAULT_QUESTIONS_ES = "horarios, ubicación, servicios y precios"
DEFAULT_QUESTIONS_EN = "hours, location, services, prices"

# Offer line. Always "I build you" (Le construyo): Maximo is the builder, the
# agent does not just exist. Lists what the agent does: answers 24 hours, answers
# the general questions, cancels in natural language, sends reminders, books.
# English drops the "and" before the last list item to stay under 65 words.
OFFER_ES = ("Soy Maximo, ingeniero en Mexicali. Le construyo un asistente de IA que "
            "atiende 24 horas, responde sobre {questions}, cancela en lenguaje natural, "
            "manda recordatorios y agenda {object} al momento.")
OFFER_EN = ("I am Maximo, an engineer in Mexicali. I build you an AI assistant that "
            "works 24/7, answers {questions}, cancels in natural language, sends "
            "reminders, books {object} on the spot.")

def pick_gap(c):
    """Problem variant: has_booking when the site already books, needs_agent otherwise.
    A missing website uses the needs_agent problem (no AI assistant on WhatsApp).
    Returns the variant key, which is also recorded as draft_gap."""
    if not c.get("website"):
        return "no_website"
    if c.get("has_booking"):
        return "has_booking"
    return "needs_agent"

def clean_name(name):
    """Maps names are sometimes keyword-stuffed ('Dentista en Tijuana Dentista: ... midentistatj.com ...'
    or 'DentarteTj | Dentista en Tijuana'). Keep the part before the first colon, pipe, or URL,
    at most 4 words, and never end on a dangling preposition or punctuation.
    A trailing '(' or '-' comes from the 4-word cap cutting a name like
    'Hair corner salon (Main Branch' or 'Kaara Saaram Restaurant - Al Majaz'
    (Sharjah audit, Dec 2, 2026)."""
    n = (name or "")
    for sep in [":", "|", "http"]:
        n = n.split(sep)[0]
    n = n.strip()
    words = n.split()
    # Drop a leading article so the 4-word cap keeps the real name, not "The ... San".
    while words and words[0].lower() in ("the", "el", "la", "los", "las"):
        words = words[1:]
    if len(words) > 4:
        words = words[:4]
    while words and words[-1].lower() in ("de", "la", "el", "en", "y", "a", "del", "los", "las", "&", "and"):
        words = words[:-1]
    # Strip a trailing dangling punctuation mark left by the cap ("(", "-", ",", ".").
    while words and words[-1] in ("(", ")", "-", ",", ".", "–", "—"):
        words = words[:-1]
    return " ".join(words) or name

def build(c, channel=None):
    vertical = c.get("vertical", "clinic")
    noun_es, noun_en, result_es, result_en = NOUNS.get(vertical, NOUNS["clinic"])
    questions_es = QUESTIONS_ES.get(vertical, DEFAULT_QUESTIONS_ES)
    questions_en = QUESTIONS_EN.get(vertical, DEFAULT_QUESTIONS_EN)
    obj_es = "la " + noun_es
    obj_en = "the " + noun_en
    # English article for the CTA noun: "an appointment" (vowel), "a table" (consonant).
    art_en = "an" if noun_en[:1].lower() in "aeiou" else "a"
    # Channel: explicit argument wins, else pick_channel() infers it from the
    # lead (explicit c['channel'] field, else the country). WhatsApp for Mexico,
    # SMS for the US and other English-speaking countries.
    ch = channel or pick_channel(c)
    channel_es = CHANNEL_ES.get(ch, CHANNEL_ES["whatsapp"])
    channel_en = CHANNEL_EN.get(ch, CHANNEL_EN["whatsapp"])
    gap_key = pick_gap(c)
    site = c.get("site", {}) or {}
    # Language: use the site's English ratio when the site was read. When the
    # site could not be read (no website, fetch failed, or too little
    # English/Spanish text to measure, e.g. an Arabic site), fall back to the
    # lead's country: Spanish-speaking countries get Spanish, every other
    # country gets English. A non-Spanish lead must never get a Spanish draft
    # just because its site was unreadable (San Diego, Dec 2, 2026: 104 of 200
    # drafts were wrongly Spanish for this reason before the fix; Sharjah
    # Arabic sites would hit the same bug).
    er = site.get("english_ratio")
    if er is not None:
        english = er >= 0.5
    else:
        country = ((c.get("address", {}) or {}).get("country", "") or "").upper()
        english = country not in SPANISH_COUNTRIES
    name = clean_name(c.get("name", "").strip())
    def render(nm):
        if english:
            return (f"Hi team at {nm}, {PROBLEM_EN[gap_key].format(noun=noun_en, channel=channel_en)} "
                    f"{OFFER_EN.format(questions=questions_en, object=obj_en)} "
                    f"Want me to send a 45-second clip of the assistant booking {art_en} {noun_en}? Maximo")
        return (f"Hola equipo de {nm}, {PROBLEM_ES[gap_key].format(noun=noun_es, channel=channel_es)} "
                f"{OFFER_ES.format(questions=questions_es, object=obj_es)} "
                f"¿Le mando un clip de 45 segundos donde el asistente agenda una {noun_es}? Maximo")
    draft = render(name)
    # Hard guard: never ship a draft at 65+ words. Shorten the name, then drop "equipo de".
    # After trimming, strip a trailing "&"/"and"/preposition so the greeting never
    # ends on a dangling word ("Downtown Nail &", "San Diego Periodontics &").
    def trim_name(nm):
        words = nm.split()
        while words and words[-1].lower() in ("de", "la", "el", "en", "y", "a", "del", "los", "las", "&", "and"):
            words = words[:-1]
        return " ".join(words) or nm
    while len(draft.split()) >= 65 and len(name.split()) > 1:
        name = trim_name(" ".join(name.split()[:-1]))
        draft = render(name)
    if len(draft.split()) >= 65:
        draft = draft.replace("Hola equipo de ", "Hola ").replace("Hi team at ", "Hi ")
    c["name_clean"] = name
    return draft, ("en" if english else "es"), gap_key

def check(draft):
    problems = []
    words = draft.split()
    if len(words) >= 65:
        problems.append(f"too long: {len(words)} words")
    if re.search(r"\b(Te|Tu|tú|tu)\b", draft) and "usted" not in draft.lower():
        # 'tu'/'Te' is informal; usted drafts must not use it
        if re.search(r"\bTe\b|\btu\b|\btú\b", draft):
            problems.append("informal tu/Te found")
    for bad in ["verified", "verificado", "http", "Subject:", "[", "]"]:
        if bad in draft:
            problems.append(f"contains {bad!r}")
    if "clip de 45 segundos donde" not in draft and "45-second clip of" not in draft:
        problems.append("CTA does not name what the clip shows")
    return problems

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--channel", choices=["whatsapp", "sms"], default=None,
                    help="force the channel for all leads; default infers it per lead (country)")
    args = ap.parse_args()
    data = json.load(open(args.inp))
    rows = []
    bad = 0
    for c in data["top"]:
        draft, lang, gap_key = build(c, channel=args.channel)
        problems = check(draft)
        if problems:
            bad += 1
            print(f"  PROBLEM {c['name']}: {problems}")
        c["draft"] = draft
        c["draft_lang"] = lang
        c["draft_gap"] = gap_key
        c["draft_words"] = len(draft.split())
        c["draft_channel"] = args.channel or pick_channel(c)
        rows.append(c)
    json.dump({"city": data.get("city"), "count": len(rows), "rows": rows},
              open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"drafted {len(rows)} ({bad} with problems) -> {args.out}")
    import collections
    print("langs:", collections.Counter(r["draft_lang"] for r in rows))
    print("channels:", collections.Counter(r["draft_channel"] for r in rows))
    print("word counts: max", max(r["draft_words"] for r in rows), "min", min(r["draft_words"] for r in rows))

if __name__ == "__main__":
    main()

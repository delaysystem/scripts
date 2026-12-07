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
  1. Greeting: "Hola equipo de {name}," / "Hi team at {name}," (or "Hola {dm}," /
     "Hi {dm}," when a decision-maker name was found on the site).
  2. Problem: the business has no AI assistant.
       has booking: "su sitio agenda {noun}s, pero no tienen asistente de IA."
       needs agent: "no tienen asistente de IA {channel}."
       no website: same as needs agent.
  3. Identity + Offer: Maximo builds the agent, and what it does.
       "Soy Maximo, ingeniero en Mexicali. Le construyo un asistente de IA que
       atiende 24 horas, responde sobre {questions}, cancela en lenguaje natural,
       manda recordatorios y agenda {object} al momento."
       The {questions} name the SPECIFIC services the business lists on its site
       (e.g. "implants, whitening") instead of the generic word "services",
       when the gap check found them.
  4. CTA: "¿Le mando un clip de 50 segundos donde el asistente agenda una
     {noun}?" / "Want me to send a 50 second clip of the assistant booking a {noun}?"
     Variant B (A/B test): "Responda SÍ y le mando un clip..." / "Reply YES and
     I'll send a 50 second clip...".
  5. Sign-off: "Maximo"

Follow-ups (Dec 2, 2026): Touch #2 (3 days after Touch #1) and Touch #3
(7 days after Touch #2) are generated at the same time as Touch #1, so the
sequence exists before anything sends. A single first message is not enough:
most outreach replies come on the second or third touch.

A site that already runs an AI chatbot gets NO standard draft (the pitch would
be false). It is flagged as has_ai_chatbot and kept in the output with an empty
draft, so it can be handled separately, not pitched as if it had no agent.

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
    # New verticals (Dec 5, 2026) for the 450 specific types.
    "professional": ("cita", "consultation", "la cita agendada", "the consultation booked"),
    "education": ("clase", "class", "la clase agendada", "the class booked"),
    "pet": ("cita", "appointment", "la cita agendada", "the appointment booked"),
    "hospitality": ("reserva", "booking", "la reserva hecha", "the booking made"),
    "retail": ("cita", "appointment", "la cita agendada", "the appointment booked"),
    "events": ("reserva", "booking", "la reserva hecha", "the booking made"),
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


def plural_en(noun):
    """English plural of a booking noun. Nouns ending in 's' take 'es'
    (class -> classes), not a bare 's' (classs). Added Dec 5, 2026: the
    Hong Kong audit caught 'your site books classs' on education drafts."""
    return noun + "es" if noun.endswith("s") else noun + "s"


PROBLEM_EN = {
    "has_booking": "your site books {noun_plural}, but you don't have an AI assistant.",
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

def default_lang(c, site):
    """Draft language when no explicit lang is passed. A non-Spanish country
    always gets English: a low English ratio there means a third-language
    site (e.g. Arabic in the UAE), not a Spanish one. A Spanish-speaking
    country gets Spanish unless the site is measurably English (ratio >= 0.5).
    (Sharjah, Dec 4, 2026: Al Noor Advocates, AE, english_ratio 0.01, drafted
    Spanish before this fix because the ratio branch ignored the country.)"""
    country = ((c.get("address", {}) or {}).get("country", "") or "").upper()
    if country not in SPANISH_COUNTRIES:
        return "en"
    er = (site or {}).get("english_ratio")
    return "en" if (er is not None and er >= 0.5) else "es"


def pick_gap(c):
    """Problem variant: has_booking when the site already books, needs_agent otherwise.
    A missing website uses the needs_agent problem (no AI assistant on WhatsApp).
    Returns the variant key, which is also recorded as draft_gap."""
    if not c.get("website"):
        return "no_website"
    if c.get("has_booking"):
        return "has_booking"
    return "needs_agent"

# Words a business name must never end on after the 4-word cap or the
# 65-word trim cuts it ("Donna Beauty Saloon by", "Khalifa Al Khateri for").
# Spanish prepositions were there since Dec 2; English ones added Dec 4,
# 2026 (Sharjah run 2 audit: clean_name's docstring promised "never end on
# a dangling preposition" but only stripped Spanish ones).
DANGLING_WORDS = ("de", "la", "el", "en", "y", "a", "del", "los", "las", "&", "and",
                  "by", "for", "of", "with", "at", "in", "on", "to")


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
    # Drop a leading token with no letters or digits (a Maps badge like the
    # checkmark in "✅ Singapore TV Repair"). Added Dec 5, 2026 (Singapore
    # run: the badge reached the sheet name and the draft greeting).
    while words and not any(c.isalnum() for c in words[0]):
        words = words[1:]
    if len(words) > 4:
        words = words[:4]
    while words and words[-1].lower() in DANGLING_WORDS:
        words = words[:-1]
    # Strip a trailing dangling punctuation mark left by the cap ("(", "-",
    # ",", ".", "@"). A cut can also leave a word like "(Main" (an opening
    # paren attached to the next word); that fragment is dropped too.
    # "@" added Dec 5, 2026 (Singapore run: "Cedar Endocrine Clinic @"
    # kept a dangling @ from "... @ Orchard Mount Elizabeth Hospital").
    while words and (words[-1] in ("(", ")", "-", ",", ".", "–", "—", "@") or words[-1].startswith("(")):
        words = words[:-1]
    return " ".join(words) or name

# Words that are never a person's name: platform names and website UI labels
# that the harvest can scrape into dm_name by mistake. Dec 5, 2026 (Hong Kong
# send): "Google" (the platform name), "Cart", "Enter", "Like" (button labels)
# and "Hong" (first word of "Hong Kong Canine") all reached drafts as
# greetings ("Hi Google,"). A DM name whose tokens hit this list, or that is a
# prefix of the business name, is treated as no DM name, so the draft falls
# back to "Hi team at {name},". A false rejection only costs the personal
# greeting; a false acceptance ships an embarrassing one.
DM_NAME_BLOCKLIST = {
    "google", "facebook", "instagram", "whatsapp", "twitter", "linkedin",
    "youtube", "tiktok", "yelp", "tripadvisor", "maps", "map",
    "cart", "checkout", "shop", "store", "menu", "home", "search",
    "login", "signin", "sign", "register", "subscribe", "follow",
    "enter", "like", "share", "book", "booking", "call", "email",
    "contact", "about", "services", "more", "next", "back", "close",
    "open", "closed", "view", "all", "new", "skip", "accept", "cookies",
    "privacy", "terms", "directions", "reviews", "photos", "videos",
    "website", "online", "welcome", "hello", "hi",
}

def valid_dm_name(dm, business_name=""):
    """True when dm is a plausible decision-maker name. Rejects blocklist
    tokens and a name that is just the start of the business name (a scrape
    fragment, e.g. "Hong" or "Hong Kong" from "Hong Kong Canine")."""
    if not dm or not str(dm).strip():
        return False
    dm = str(dm).strip()
    tokens = [t.lower().strip(",.") for t in dm.split()]
    if any(t in DM_NAME_BLOCKLIST for t in tokens):
        return False
    bn = str(business_name or "").strip().lower()
    if bn and bn.startswith(dm.lower()):
        return False
    return True

def build(c, channel=None, variant="A", lang=None):
    """Build one draft. lang forces the draft language ("en"/"es"); when None
    the language follows the site's English ratio, then the country fallback.
    Added Dec 3, 2026 (Abu Dhabi run): the language-fix step regenerates a
    non-English draft in an English run by calling build(row, lang="en")."""
    vertical = c.get("vertical", "clinic")
    noun_es, noun_en, result_es, result_en = NOUNS.get(vertical, NOUNS["clinic"])
    # Specific services: if the gap check found services the business lists on
    # its site, name them in the offer instead of the generic word "services".
    # "hours, location, services, prices" becomes "hours, location, implants,
    # whitening, prices" (or the Spanish equivalent). Restaurants keep the
    # standard questions (the menu is already specific). Added Dec 2, 2026
    # (critique fix: drafts were a mail merge with no specific detail).
    services = c.get("services", []) or []
    if services and vertical != "restaurant":
        svc_en = ", ".join(s[0] for s in services)
        svc_es = ", ".join(s[1] for s in services)
        questions_es = f"horarios, ubicación, {svc_es} y precios"
        questions_en = f"hours, location, {svc_en}, prices"
    else:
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
    # A site that already runs an AI chatbot makes the standard pitch wrong
    # ("you don't have an AI assistant" is false). Do not generate the standard
    # draft; flag it so the lead is handled separately (a replacement pitch or a
    # drop), not pitched as if it had no agent. Added Dec 2, 2026 (critique fix).
    if site.get("has_ai_chatbot"):
        forced = lang if lang in ("en", "es") else default_lang(c, site)
        return "", forced, "has_ai_chatbot"
    # Language: an explicit lang wins (language-fix step). Otherwise use the
    # site's English ratio when the site was read and the country is
    # Spanish-speaking; a non-Spanish country always gets English (a low
    # ratio there means a third-language site, e.g. Arabic, not Spanish).
    # When the site could not be read (no website, fetch failed, or too
    # little English/Spanish text to measure), fall back to the lead's
    # country: Spanish-speaking countries get Spanish, every other country
    # gets English. A non-Spanish lead must never get a Spanish draft just
    # because its site was unreadable (San Diego, Dec 2, 2026: 104 of 200
    # drafts were wrongly Spanish for this reason before the fix; Sharjah
    # Arabic sites would hit the same bug).
    if lang in ("en", "es"):
        english = (lang == "en")
    else:
        english = default_lang(c, site) == "en"
    name = clean_name(c.get("name", "").strip())
    # Greeting: a named decision-maker gets a personal greeting ("Hi Dr. Lopez,",
    # "Hola Sarah,"); otherwise the standard team greeting. Added Dec 2, 2026
    # (critique fix: every draft opened "Hi team at" because no DM was found).
    dm = c.get("dm_name")
    # A scraped word is not a person (Dec 5, 2026: "Google", "Cart", "Enter",
    # "Like", "Hong" all reached drafts as greetings). Fall back to the team
    # greeting when the DM name fails the check.
    if not valid_dm_name(dm, name):
        dm = None
    def greeting_en(nm):
        return f"Hi {dm}," if dm else f"Hi team at {nm},"
    def greeting_es(nm):
        return f"Hola {dm}," if dm else f"Hola equipo de {nm},"
    # CTA variants (A/B test, Dec 2, 2026): A is the current clip offer; B is a
    # "reply YES" CTA, a clearer low-friction action. The variant is assigned
    # by the caller (alternating by index) and recorded as draft_variant, so
    # replies can be compared by variant.
    def cta_en():
        if variant == "B":
            # Variant B is a statement ("Reply YES and I'll send..."), not a
            # question, so it ends with a period (Joe, Dec 4, 2026: the
            # question mark is not necessary). Variant A stays a question.
            return f"Reply YES and I'll send a 50 second clip of the assistant booking {art_en} {noun_en}."
        return f"Want me to send a 50 second clip of the assistant booking {art_en} {noun_en}?"
    def cta_es():
        if variant == "B":
            return f"Responda SÍ y le mando un clip de 50 segundos donde el asistente agenda una {noun_es}."
        return f"¿Le mando un clip de 50 segundos donde el asistente agenda una {noun_es}?"
    def render(nm):
        if english:
            return (f"{greeting_en(nm)} {PROBLEM_EN[gap_key].format(noun=noun_en, noun_plural=plural_en(noun_en), channel=channel_en)} "
                    f"{OFFER_EN.format(questions=questions_en, object=obj_en)} "
                    f"{cta_en()} Maximo")
        return (f"{greeting_es(nm)} {PROBLEM_ES[gap_key].format(noun=noun_es, channel=channel_es)} "
                f"{OFFER_ES.format(questions=questions_es, object=obj_es)} "
                f"{cta_es()} Maximo")
    draft = render(name)
    # Hard guard: never ship a draft at 65+ words. First drop "equipo de" /
    # "team at" (saves 2 words and keeps the business name); only then shorten
    # the name. After trimming, strip a trailing "&"/"and"/preposition so the
    # greeting never ends on a dangling word ("Downtown Nail &", "San Diego
    # Periodontics &").
    # The name trim only helps when the name is actually IN the draft. When
    # the greeting uses a decision-maker name ("Hola Dr. Rodriguez,") the
    # business name never appears, so trimming it cannot shorten the draft:
    # the old loop chopped the name word by word down to one word and still
    # returned a 65-word draft, and the chopped name reached the CRM as
    # name_clean (Cartagena run, Dec 7, 2026: "Cartagena English Speaking
    # Dentist" became "Cartagena"). Stop trimming when the name is not in
    # the draft; the caller skips the still-long draft instead.
    def trim_name(nm):
        words = nm.split()
        while words and words[-1].lower() in DANGLING_WORDS:
            words = words[:-1]
        return " ".join(words) or nm
    if len(draft.split()) >= 65:
        draft = draft.replace("Hola equipo de ", "Hola ").replace("Hi team at ", "Hi ")
    while len(draft.split()) >= 65 and len(name.split()) > 1 and name in draft:
        name = trim_name(" ".join(name.split()[:-1]))
        draft = render(name)
        if len(draft.split()) >= 65:
            draft = draft.replace("Hola equipo de ", "Hola ").replace("Hi team at ", "Hi ")
    c["name_clean"] = name
    return draft, ("en" if english else "es"), gap_key

def build_followup(c, touch, channel=None, lang=None, variant="A"):
    """Follow-up drafts (Touch #2 and Touch #3). A single first message is not
    enough: most outreach replies come on the second or third touch, so the
    system generates the follow-ups at the same time as Touch #1. They follow
    the same rules (under 65 words, no links, no 'verified', clear CTA, sign-off
    Maximo) and reuse the lead's noun, channel, and language. Touch #2 goes 3
    days after Touch #1; Touch #3 goes 7 days after Touch #2. Added Dec 2, 2026
    (critique fix: the system generated one draft per lead and had no follow-up).
    Returns (draft, lang)."""
    vertical = c.get("vertical", "clinic")
    noun_es, noun_en, result_es, result_en = NOUNS.get(vertical, NOUNS["clinic"])
    art_en = "an" if noun_en[:1].lower() in "aeiou" else "a"
    ch = channel or pick_channel(c)
    # Channel phrases for the follow-ups. Touch #2 says "for your WhatsApp" /
    # "para su WhatsApp" (WhatsApp) or "for your texts" / "para sus mensajes de
    # texto" (SMS). Touch #3 says "on your WhatsApp" / "en su WhatsApp" or
    # "answering your texts" / "respondiendo sus mensajes de texto".
    T2_CHANNEL_EN = {"whatsapp": "for your WhatsApp", "sms": "for your texts"}
    T2_CHANNEL_ES = {"whatsapp": "para su WhatsApp", "sms": "para sus mensajes de texto"}
    T3_CHANNEL_EN = {"whatsapp": "on your WhatsApp", "sms": "answering your texts"}
    T3_CHANNEL_ES = {"whatsapp": "en su WhatsApp", "sms": "respondiendo sus mensajes de texto"}
    t2_ch_en = T2_CHANNEL_EN.get(ch, T2_CHANNEL_EN["whatsapp"])
    t2_ch_es = T2_CHANNEL_ES.get(ch, T2_CHANNEL_ES["whatsapp"])
    t3_ch_en = T3_CHANNEL_EN.get(ch, T3_CHANNEL_EN["whatsapp"])
    t3_ch_es = T3_CHANNEL_ES.get(ch, T3_CHANNEL_ES["whatsapp"])
    name = clean_name(c.get("name", "").strip())
    dm = c.get("dm_name")
    if not valid_dm_name(dm, name):
        dm = None
    if lang is None:
        lang = c.get("draft_lang", "en")
    english = (lang == "en")
    if touch == 2:
        if english:
            greet = f"Hi {dm}," if dm else f"Hi team at {name},"
            return (f"{greet} I wrote about an AI assistant {t2_ch_en}. It answers "
                    f"questions, cancels bookings, and sends reminders, 24/7. Want me to send a "
                    f"50 second clip of it booking {art_en} {noun_en}? Maximo", "en")
        greet = f"Hola {dm}," if dm else f"Hola equipo de {name},"
        return (f"{greet} le escribí sobre un asistente de IA {t2_ch_es}. Responde "
                f"preguntas, cancela citas y manda recordatorios, 24 horas. ¿Le mando un clip "
                f"de 50 segundos donde el asistente agenda una {noun_es}? Maximo", "es")
    # Touch #3: the final check-in. Names the clip in the CTA so the reader
    # knows exactly what they get.
    if english:
        greet = f"Hi {dm}," if dm else f"Hi team at {name},"
        return (f"{greet} last note on this. An AI assistant {t3_ch_en} would answer "
                f"questions and book {plural_en(noun_en)} while you work. If that is useful, reply and "
                f"I'll send a 50 second clip of it booking {art_en} {noun_en}. Maximo", "en")
    greet = f"Hola {dm}," if dm else f"Hola equipo de {name},"
    return (f"{greet} última nota sobre esto. Un asistente de IA {t3_ch_es} respondería "
            f"preguntas y agendaría {noun_es}s mientras trabaja. Si le sirve, responda y le "
            f"mando un clip de 50 segundos donde el asistente agenda una {noun_es}. Maximo", "es")

def check(draft):
    problems = []
    words = draft.split()
    if len(words) >= 65:
        problems.append(f"too long: {len(words)} words")
    if re.search(r"\b(Te|Tu|tú|tu)\b", draft) and "usted" not in draft.lower():
        # 'tu'/'Te' is informal; usted drafts must not use it. But this
        # check must only run on SPANISH drafts: "Te" is also a Maori word
        # in New Zealand business names ("Te Oka", "Te Kupenga",
        # "Te Omanga", "Te Toka"), and flagging it as informal Spanish in
        # an English draft is a false positive. A draft is Spanish when it
        # starts with "Hola" or contains a Spanish marker. Fixed Dec 5,
        # 2026 (NZ run: 5 correct English drafts flagged).
        is_spanish = (draft.startswith("Hola")
                      or "clip de 50 segundos" in draft
                      or "usted" in draft.lower())
        if is_spanish and re.search(r"\bTe\b|\btu\b|\btú\b", draft):
            problems.append("informal tu/Te found")
    for bad in ["verified", "verificado", "http", "Subject:", "[", "]"]:
        if bad in draft:
            problems.append(f"contains {bad!r}")
    if "clip de 50 segundos donde" not in draft and "50 second clip of" not in draft:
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
    skipped_chatbot = 0
    skipped_long = 0
    for i, c in enumerate(data["top"]):
        # A/B variant: alternate A/B by index so each batch is split evenly and
        # replies can be compared by variant. Recorded as draft_variant.
        variant = "A" if i % 2 == 0 else "B"
        draft, lang, gap_key = build(c, channel=args.channel, variant=variant)
        if gap_key == "has_ai_chatbot":
            # The site already runs an AI chatbot, so the standard pitch is
            # wrong. No draft is generated; the lead is kept in the output with
            # the flag so it can be handled separately, not pitched as if it
            # had no agent.
            skipped_chatbot += 1
            c["draft"] = ""
            c["draft_lang"] = lang
            c["draft_gap"] = gap_key
            c["draft_words"] = 0
            c["draft_channel"] = args.channel or pick_channel(c)
            c["draft_variant"] = variant
            c["draft_touch2"] = ""
            c["draft_touch3"] = ""
            rows.append(c)
            continue
        problems = check(draft)
        # Hard rule: a draft at 65+ words must NEVER reach the CRM. build()
        # trims the name, but a long business name or a long offer can still
        # leave it over the limit. The old code flagged it and wrote it anyway
        # (7 rows reached the CRM in the Dec 2 Mexico run). Skip the row and
        # log it so it can be hand-drafted, never appended. Fixed Dec 3, 2026.
        if any(p.startswith("too long") for p in problems):
            skipped_long += 1
            print(f"  SKIP {c['name']}: draft still {len(draft.split())} words after trimming; not written")
            continue
        if problems:
            bad += 1
            print(f"  PROBLEM {c['name']}: {problems}")
        c["draft"] = draft
        c["draft_lang"] = lang
        c["draft_gap"] = gap_key
        c["draft_words"] = len(draft.split())
        c["draft_channel"] = args.channel or pick_channel(c)
        c["draft_variant"] = variant
        # Follow-up drafts, generated at the same time as Touch #1 so the
        # sequence exists before anything sends.
        t2, _ = build_followup(c, 2, channel=c["draft_channel"], lang=lang)
        t3, _ = build_followup(c, 3, channel=c["draft_channel"], lang=lang)
        c["draft_touch2"] = t2
        c["draft_touch3"] = t3
        c["draft_touch2_words"] = len(t2.split())
        c["draft_touch3_words"] = len(t3.split())
        rows.append(c)
    json.dump({"city": data.get("city"), "count": len(rows), "rows": rows},
              open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"drafted {len(rows)} ({bad} with problems, {skipped_chatbot} skipped: already has an AI chatbot, {skipped_long} skipped: still 65+ words) -> {args.out}")
    import collections
    print("langs:", collections.Counter(r["draft_lang"] for r in rows))
    print("channels:", collections.Counter(r["draft_channel"] for r in rows))
    print("variants:", collections.Counter(r["draft_variant"] for r in rows))
    print("word counts: max", max(r["draft_words"] for r in rows), "min", min(r["draft_words"] for r in rows))

if __name__ == "__main__":
    main()

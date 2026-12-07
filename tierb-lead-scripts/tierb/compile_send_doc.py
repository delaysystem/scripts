#!/usr/bin/env python3
"""Compile the BrowserOS WhatsApp send doc (AI-ready).

After Tier A promotion, the verified WhatsApp leads are send-ready but
nothing sends without Joe's go on the exact text for the exact person.
This script compiles one self-contained Markdown doc per city from the
CRM sheet. The doc is the handoff an agent follows to send each
WhatsApp message with the draft in column Q, through the BrowserOS MCP
(or Joe's Chrome as a fallback): it explains how to connect the
BrowserOS MCP server, which tools to use, the exact send procedure per
lead, and the report format to return. It also carries the video
follow-up: when a lead replies YES, the runner finds the clip whose
category fits the business in /home/saul/Comprez/tenant-base/wa-videos/
and sends it with the caption in the doc. The doc carries the lead list
inline, so the agent needs no other file.

There is NO AI-agent check in this doc (Joe, Dec 4, 2026). An earlier
version checked each business's website for an AI agent before sending
and deleted the lead when one was found; that check was removed
because a sent WhatsApp message cannot be deleted anyway, so a
post-send check cannot undo the pitch. The drafts were written only
for leads with no AI agent at gap-check time, and the send runs on
that. If a business has grown an AI agent since, the reply will show
it, and that is a follow-up decision, not a send-time check.

Scope: send-ready WhatsApp leads. A lead reaches this doc when all of
these hold in the CRM sheet:
  - column V is "Verified" (live WhatsApp Web check confirmed the
    number), OR column V is "Automated check only" with column Z
    starting with "High" (Joe, Dec 5, 2026: a High-confidence lead
    needs no live check, the script already confirmed its number is
    on WhatsApp). A Low or Medium lead that was not live-checked
    stays out until its check runs.
  - column AG is "WhatsApp"
  - column T is "Not Contacted"
  - column Q holds a real draft (not empty, not XXXXX)
  - column AB (fallback AC) holds a phone number
  - the row is not in the closer assignment ledger
    (~/workspace/upwork-closers/assignments.json): a lead assigned to
    an Upwork closer belongs to that rep alone and never reaches a
    send doc (Joe, Dec 6, 2026). The ledger is the single source of
    truth for who owns which lead; the compiler checks it on every
    run, so a rep's lead can never come back through Joe's queue.
  - column E (Location) matches the --city argument
  - the draft is 65 words or fewer and contains no link

Rules enforced by the compiler, not by the reader:
  - A draft containing a link (http / www.) is skipped: WhatsApp
    drafts never carry links. A draft over 65 words is skipped: the
    five-part template is under 65 words by construction.
  - Rows are deduped by CRM sheet row and sorted by sheet row
    ascending, so batches are stable.
  - Batches are 15 leads, the same batch size the Tier A promotion runs.

Anti-spam system (Joe, Dec 5, 2026): WhatsApp bans numbers that send
many identical messages fast, and this account was already signed out
once for spam after 48 rapid sends. So the compiler enforces, before
any doc is written:
  - Exact-duplicate drafts are blocked: two rows with byte-identical
    draft text (the Dec 2 batch left 106 rows sharing 31 identical
    texts) keep only the first row; the rest are skipped.
  - Duplicate recipients are blocked: two rows with the same phone
    number keep only the first; the rest are skipped.
  - Spam-trigger drafts are blocked: a draft with a link, with "!!!"
    or two or more "!", or with a URL shortener (bit.ly, tinyurl,
    t.co, goo.gl) is skipped.
  - Same-template drafts are SPREAD, not deleted: drafts that share
    a skeleton (same body once the greeting, the business name and
    the sign-off are stripped) are capped at 3 per batch, so no
    single burst of 15 sends is mostly identical text. The batch
    builder distributes them across batches; no lead is dropped
    for sharing a skeleton.
  The generated doc then tells the runner the pacing that keeps the
  number alive: a random 60-90 second delay between sends, a 10
  minute cool-down between batches, at most 50 sends per day, and a
  circuit breaker that stops the run on 3 consecutive failures or 5
  NOT ON WHATSAPP in one batch. The doc carries the anti-spam stats
  so Joe can see what was blocked and how spread out the batches are.

Usage:
  python3 compile_send_doc.py --city abu-dhabi
  python3 compile_send_doc.py --city "Abu Dhabi" --date 2026-12-04

Output: send-docs/{slug}-send-{YYYY-MM-DD}.md

The CRM sheet is read live through the Sheets CLI
(/opt/hatch/bin/hatch_gws_cli); the script needs no local per-city
files. BrowserOS facts in the doc template come from the official docs
(docs.browseros.com, MCP Clients page, read Dec 3, 2026): the built-in
MCP server listens on 127.0.0.1, the port is shown on the
chrome://browseros/mcp settings page (the docs use 9239 in examples).
If BrowserOS changes a tool name, update DOC_TEMPLATE below and the
unit test, not the doc by hand: every doc is generated, never
hand-edited.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from datetime import date

BATCH_SIZE = 15
MAX_DRAFT_WORDS = 65

# Anti-spam system (Joe, Dec 5, 2026). See the module docstring.
MAX_SAME_SKELETON_PER_BATCH = 3   # same-template drafts per batch
MIN_SEND_DELAY_S = 60             # randomized delay between sends
MAX_SEND_DELAY_S = 90
BATCH_COOLDOWN_MIN = 10           # cool-down between batches
MAX_SENDS_PER_DAY = 50            # per WhatsApp number, per day
MAX_CONSEC_FAILURES = 3           # circuit breaker: consecutive FAILED
MAX_NOT_ON_WHATSAPP_PER_BATCH = 5 # circuit breaker: per batch

URL_SHORTENERS = ("bit.ly", "tinyurl", "t.co", "goo.gl", "ow.ly",
                  "is.gd", "buff.ly", "rebrand.ly")

SHEET_ID = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
SHEETS_CLI = "/opt/hatch/bin/hatch_gws_cli"
LEDGER_PATH = os.path.join(os.path.expanduser("~"), "workspace",
                           "upwork-closers", "assignments.json")

# Column indices (0-based) in the Leads CRM tab, range A:AG.
COL_NAME = 1       # B Company
COL_WEBSITE = 2    # C Website
COL_LOCATION = 4   # E Location
COL_SCORE = 14     # O Lead Score
COL_DRAFT = 16     # Q Personalized Outreach Message
COL_STATUS = 19    # T Contact Status
COL_VERIFIED = 21  # V Verification Status
COL_NOTES = 25     # Z Verification Notes ("High 95" / "Medium 70" / "Low 35" for Tier B)
COL_WHATSAPP = 27  # AB Alternative Contact ("WhatsApp +971...")
COL_PHONE = 28     # AC All Alternative Contacts ("Phone +971...")
COL_CHANNEL = 32   # AG Messaging Channel


def digits_only(phone):
    """Normalize a phone to digits only, e.g. '+971 55 436 0146' -> '971554360146'."""
    if not phone:
        return ""
    return re.sub(r"\D", "", str(phone))


def e164(phone):
    """Display form: '+' + digits, or '' when there is no number."""
    d = digits_only(phone)
    return "+" + d if d else ""


def click_to_chat_url(phone):
    """WhatsApp Web click-to-chat URL for a number (digits only, no '+')."""
    d = digits_only(phone)
    return "https://web.whatsapp.com/send?phone=" + d if d else ""


def ab_phone(field):
    """Best phone out of a sheet AB/AC field like 'WhatsApp +971554360146'.

    A field can hold several numbers ("Phone 02 641 4400, mobile 056 540
    4950"). The mobile / WhatsApp number wins over a plain phone number,
    and a landline loses to both: the send goes to the mobile, never to
    a landline. Returns the raw match (caller checks the format).
    """
    if not field:
        return ""
    text = str(field)
    matches = list(re.finditer(r"\+?[\d][\d\s\-()]{7,}", text))
    if not matches:
        return ""

    def priority(m):
        before = text[max(0, m.start() - 20):m.start()].lower()
        if "mobile" in before or "whatsapp" in before:
            return 0
        if "phone" in before:
            return 1
        if "landline" in before:
            return 3
        return 2

    best = min(matches, key=lambda m: (priority(m), m.start()))
    # The match can run past the number into a label, e.g. the AB field
    # "Phone +85228666289 (landline)" matches "+85228666289 (". A phone
    # number ends with a digit, so strip any trailing non-digits.
    return re.sub(r"\D+$", "", best.group(0))


def is_landline_number(phone):
    """True when `phone` matches a known landline pattern for our
    WhatsApp countries. A landline cannot receive WhatsApp messages,
    so a lead whose only number is a landline never reaches a send
    doc. Prefixes from the pipeline landline filters (gapcheck.py):
    Hong Kong +852 2/3, Singapore +65 6, UAE +971 2/3/4/6/7/9,
    Qatar +974 4 (and 800 toll-free), Bahrain +973 1 (and 800),
    Colombia +57 60 (601 Bogota, 602 Cali, 604 Medellin, 605
    Barranquilla/Cartagena, 606, 607, 608).
    Unknown countries return False: never guess a landline.
    """
    d = digits_only(phone)
    if d.startswith("57") and len(d) > 3 and d[2:4] == "60":
        return True
    if len(d) == 10 and d.startswith("60"):
        return True
    if d.startswith("852") and len(d) > 3 and d[3] in "23":
        return True
    if d.startswith("65") and len(d) > 2 and d[2] == "6":
        return True
    if d.startswith("971") and len(d) > 3 and d[3] in "234679":
        return True
    if d.startswith("974") and (d[3:6] == "800" or (len(d) > 3 and d[3] == "4")):
        return True
    if d.startswith("973") and (d[3:6] == "800" or (len(d) > 3 and d[3] == "1")):
        return True
    return False


def slugify(text):
    """Normalize a city for matching: 'Abu Dhabi' and 'abu-dhabi' agree.
    Accents fold too: 'Bogotá' matches 'bogota'. Without the fold the
    location check drops every row of an accented city: 'bogota' is not
    a substring of 'bogotá, colombia'. Fixed Dec 6, 2026 (Bogota run:
    compile_send_doc found zero send-ready leads)."""
    t = unicodedata.normalize("NFKD", str(text or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t.lower().replace("-", " ")).strip()


def location_city(location):
    """The city part of a Location value: 'Cali, Colombia' -> 'cali'.

    The city is the part before the first comma, compared exactly. A
    substring match is wrong here: 'cali' is a substring of 'mexicali',
    so the old check pulled every Mexicali row into the Cali send doc
    (Dec 7, 2026, Cali run: 517 leads instead of ~240). Fixed Dec 7, 2026.
    """
    return slugify(location).split(",")[0].strip()


def draft_word_count(draft):
    return len(str(draft or "").split())


def draft_has_link(draft):
    lowered = str(draft or "").lower()
    return "http" in lowered or "www." in lowered


def draft_text_key(draft):
    """Normalized exact-text key: collapse all whitespace to single
    spaces. Two drafts with the same key are byte-identical for
    sending purposes (the Dec 2 batch left 106 rows sharing 31
    identical texts)."""
    return " ".join(str(draft or "").split())


def draft_skeleton(draft, name=""):
    """Template skeleton of a draft: lowercase, greeting stripped,
    business name replaced, sign-off stripped, punctuation stripped,
    whitespace collapsed. Two drafts with the same skeleton are the
    same template with different names filled in. Used only to SPREAD
    same-template drafts across batches, never to delete a lead."""
    s = str(draft or "").lower()
    # Greeting: "hi <name>," / "hola <name>," up to the first comma.
    s = re.sub(r"^\s*(hi|hola)\b[^,]*,", "", s)
    if name:
        s = s.replace(str(name).lower(), " <business> ")
    s = re.sub(r"\bmaximo\s*$", "", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def draft_spam_flags(draft):
    """Spam-trigger flags in a draft, beyond the link check above.
    Returns a list of human-readable reasons (empty when clean).
    ALL-CAPS is deliberately not flagged: the template legitimately
    uses "Reply YES" and business names are often all caps."""
    flags = []
    text = str(draft or "")
    lowered = text.lower()
    if "!!!" in text or text.count("!") >= 2:
        flags.append("draft has repeated exclamation marks")
    for short in URL_SHORTENERS:
        if short in lowered:
            flags.append("draft contains a URL shortener (%s)" % short)
            break
    return flags


def fetch_sheet_rows(sheet_id=SHEET_ID):
    """Read the whole Leads CRM tab (A2:AG) through the Sheets CLI."""
    cmd = [SHEETS_CLI, "sheets", "spreadsheets", "values", "get",
           "--params", json.dumps({"spreadsheetId": sheet_id,
                                   "range": "Leads CRM!A2:AG"})]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("Sheets CLI failed (rc=%d): %s"
                           % (p.returncode, (p.stderr or p.stdout)[:500]))
    data = json.loads(p.stdout)
    return data.get("values", [])


def confidence_band(notes):
    """Confidence band from a CRM Z note: "High", "Medium", "Low", or "".

    Tier B rows carry the band in Z ("High 95", "Medium 70", "Low 35").
    Tier A rows carry the promotion note instead, so this returns "" for
    them; that is fine, because a Verified row qualifies on V alone.
    """
    m = re.match(r"\s*(High|Medium|Low)\b", str(notes or ""), re.IGNORECASE)
    return m.group(1).capitalize() if m else ""


def load_assigned_rows(path=LEDGER_PATH):
    """CRM rows already assigned to a closer, from the ledger.

    Returns {crm_row: assignment dict}. A missing ledger means
    nothing is assigned yet. A corrupt ledger is a hard error: failing
    silently would let a rep's lead back into a send doc.
    """
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError) as e:
        raise RuntimeError("assignment ledger unreadable (%s): %s"
                           % (path, e))
    out = {}
    for a in data.get("assignments", []):
        out[int(a["crm_row"])] = a
    return out


def compile_leads(rows, city, assigned=None):
    """Filter sheet rows to send-ready leads for `city`.

    Returns (leads, skipped). A lead is a dict with row, name, website,
    phone, draft, score. A skipped entry is (row, name, reason).

    `assigned` is the ledger mapping from load_assigned_rows: rows in
    it belong to a closer and are skipped with the rep named, so a
    rep's lead never reaches a send doc. None means no ledger check
    (callers that filter assignments themselves, like assign_leads.py,
    pass nothing and keep their own reporting).

    Send rule (Joe, Dec 5, 2026): a Low or Medium lead reaches the doc
    only when it passed the live WhatsApp check (V "Verified"). A High
    lead reaches the doc whether or not it was live-checked: the script
    already confirmed its number is on WhatsApp (wa.me link or
    confirmed number), so no live check is needed. A High lead that was
    live-checked has V "Verified" and Z the promotion note; a High lead
    that was not has V "Automated check only" and Z starting with
    "High". Both qualify. A Medium or Low lead that was not
    live-checked stays out until its check runs.
    """
    want = slugify(city)
    seen = set()
    seen_phones = set()      # anti-spam: one send per phone number
    seen_draft_texts = {}    # anti-spam: draft text key -> first row
    leads, skipped = [], []
    for i, v in enumerate(rows):
        row = i + 2  # range starts at sheet row 2
        if row in seen:
            continue
        seen.add(row)

        def g(j):
            return v[j] if len(v) > j else ""

        name = g(COL_NAME)
        location = g(COL_LOCATION)
        if location_city(location) != want:
            continue
        if assigned and row in assigned:
            # A rep owns this lead. It never reaches a send doc, so
            # Joe can never double-contact a business a closer is
            # already working. Named in the skipped table, not silent.
            a = assigned[row]
            skipped.append((row, name,
                            "assigned to closer %s on %s (assignment "
                            "ledger); a rep owns this lead, it never "
                            "reaches a send doc"
                            % (a.get("rep", "?"),
                               a.get("assigned_date", "?"))))
            continue
        verified = g(COL_VERIFIED)
        if verified == "Verified":
            pass  # live-checked: any band qualifies.
        elif verified == "Automated check only" and confidence_band(g(COL_NOTES)) == "High":
            pass  # High, not live-checked: the script already confirmed WhatsApp.
        else:
            continue  # Medium/Low not live-checked (or unknown status): needs the check first.
        if g(COL_CHANNEL) != "WhatsApp":
            continue
        if g(COL_STATUS) != "Not Contacted":
            continue
        draft = g(COL_DRAFT)
        if not draft or draft.strip() == "XXXXX":
            skipped.append((row, name, "no draft in column Q"))
            continue
        if draft_has_link(draft):
            skipped.append((row, name, "draft contains a link"))
            continue
        spam_flags = draft_spam_flags(draft)
        if spam_flags:
            skipped.append((row, name,
                            "anti-spam: " + "; ".join(spam_flags)))
            continue
        if draft_word_count(draft) > MAX_DRAFT_WORDS:
            skipped.append((row, name,
                            "draft is %d words (over %d)"
                            % (draft_word_count(draft), MAX_DRAFT_WORDS)))
            continue
        phone = ""
        any_phone = False
        for field in (g(COL_WHATSAPP), g(COL_PHONE)):
            p = ab_phone(field)
            if p:
                any_phone = True
                if not is_landline_number(p):
                    phone = p
                    break
        if not phone:
            # Every number in AB/AC is a landline (or there is none).
            # A landline cannot receive WhatsApp messages, so the lead
            # never reaches the doc. (Joe, Dec 5, 2026: 36 Hong Kong
            # landlines reached the send doc before this check.)
            if any_phone:
                skipped.append((row, name,
                                "no WhatsApp-capable number (landline only)"))
            else:
                skipped.append((row, name, "no phone number in AB/AC"))
            continue
        if len(digits_only(phone)) < 8:
            skipped.append((row, name, "no phone number in AB/AC"))
            continue
        if "+" not in phone:
            # A local number (e.g. "056 540 4950") has no country code.
            # The click-to-chat URL needs a full international number,
            # and the compiler never guesses the country code: the row
            # is skipped so a human can normalize AB first.
            skipped.append((row, name,
                            "phone not in international format (no + country code): %s"
                            % phone.strip()))
            continue
        # Anti-spam: one send per phone number. Two CRM rows sharing
        # a number (same business twice, or a shared line) keep only
        # the first; the rest never reach the doc.
        phone_key = digits_only(phone)
        if phone_key in seen_phones:
            skipped.append((row, name,
                            "anti-spam: same phone number as an earlier "
                            "lead in this doc (duplicate recipient)"))
            continue
        seen_phones.add(phone_key)
        # Anti-spam: byte-identical draft text. Two rows with the same
        # draft keep only the first; the rest are skipped. This is the
        # Dec 2 batch problem (106 rows sharing 31 identical texts).
        text_key = draft_text_key(draft)
        if text_key in seen_draft_texts:
            skipped.append((row, name,
                            "anti-spam: identical draft text to row %s "
                            "(duplicate draft, blocked)" % seen_draft_texts[text_key]))
            continue
        seen_draft_texts[text_key] = row
        leads.append({
            "row": row,
            "name": name,
            "website": g(COL_WEBSITE),
            "phone": phone,
            "draft": draft,
            "score": g(COL_SCORE),
            "skeleton": draft_skeleton(draft, name),
        })
    leads.sort(key=lambda r: r["row"])
    return leads, skipped


def batches(leads, size=BATCH_SIZE,
            max_same_skeleton=MAX_SAME_SKELETON_PER_BATCH):
    """Split leads into batches of `size`, in row order, with the
    anti-spam skeleton cap: at most `max_same_skeleton` drafts sharing
    one skeleton per batch. Same-template drafts are distributed
    across batches so no single burst of sends is mostly identical
    text; no lead is dropped for sharing a skeleton. A lead with no
    skeleton (e.g. a hand-built list in tests) never collides with
    another: it is treated as unique."""
    parts = []
    counts = []  # per-batch Counter of skeletons
    for lead in leads:
        skel = lead.get("skeleton") or ("__unique__%s" % lead.get("row"))
        placed = False
        for idx, part in enumerate(parts):
            if len(part) >= size:
                continue
            if counts[idx].get(skel, 0) >= max_same_skeleton:
                continue
            part.append(lead)
            counts[idx][skel] = counts[idx].get(skel, 0) + 1
            placed = True
            break
        if not placed:
            parts.append([lead])
            counts.append({skel: 1})
    return parts


DOC_TEMPLATE = """# WhatsApp send — {city} ({date})

AI-ready send doc. Generated automatically by
`compile_send_doc.py` from the CRM sheet on {date}. Do not hand-edit
this file: if a lead or a draft is wrong, fix the CRM row and
regenerate it.

## What this doc is

{total_n} WhatsApp leads from {city} are send-ready, not contacted,
and have a draft in column Q. Your job is to send each one its
WhatsApp message, with the draft exactly as written, through the
BrowserOS MCP, and report the result for each one. Nothing in this doc
sends a message to anyone not listed below, and nothing sends a draft
that is not in the table. The list holds Low and Medium leads that
passed the live WhatsApp check, plus High-confidence leads whether or
not they were live-checked: the script already confirmed a High
lead's number is on WhatsApp, so no live check is needed for those.

Counts: {total_n} leads to send, {batch_n} batches of up to 15,
{skipped_n} skipped (listed at the end). When a lead replies YES,
the video follow-up below says which clip to send and what caption
goes with it.

## Anti-spam system (read this before you send anything)

WhatsApp bans numbers that send many identical messages fast. This
account was already signed out once for spam after 48 rapid sends.
The compiler already blocked the worst of it, and the pacing below
keeps the number alive. Do not speed any of it up.

What the compiler already did for this doc:

- {dup_draft_n} leads blocked for byte-identical draft text (the same
  message twice is a spam signature; only the first row was kept).
- {dup_phone_n} leads blocked for sharing a phone number with another
  lead in this doc (one send per number, never two).
- {spam_flag_n} leads blocked for spam-trigger content (a link, a URL
  shortener, or repeated exclamation marks).
- {skeleton_n} distinct draft templates across {total_n} leads. The
  most common template appears {max_skeleton_n} times in the whole
  doc, and no batch holds more than {max_skeleton_per_batch_n} of it:
  same-template drafts are spread across batches, never bunched
  into one burst.

Pacing you must follow (these are hard rules, not suggestions):

- **Wait a RANDOM 60 to 90 seconds between sends.** Pick a fresh
  random delay each time; never send on a fixed rhythm. A fixed
  rhythm is itself a spam signal. This replaces the old "pause a
  few seconds".
- **Cool down 10 minutes between batches.** After the last send of a
  batch, wait 10 minutes before opening the first number of the
  next batch. Use the time to save the batch results to disk.
- **At most 50 sends per day from this WhatsApp number.** When you
  have sent 50, STOP for the day, even if batches remain. Save the
  results file and report where you stopped. Resume the next day
  from the next unsent batch.
- **Circuit breaker: stop the whole run** if 3 sends in a row FAIL,
  or if 5 leads in one batch come back NOT ON WHATSAPP, or if
  WhatsApp Web shows any warning, limit, or block. Report exactly
  where you stopped. Do not retry blindly, do not start a new batch
  to work around it.

## Prerequisites (do not skip)

1. **BrowserOS is installed and open** on the machine the agent runs
   on. The BrowserOS MCP server only listens on `127.0.0.1`, so the
   agent and the browser must be on the same computer. If the agent
   runs somewhere else, share the MCP port with Tailscale (`tailscale
   serve`) or a Cloudflare Tunnel first; the docs cover both.
2. **WhatsApp Web is logged in to Joe's WhatsApp Business account**
   inside BrowserOS. Open `https://web.whatsapp.com` and confirm the
   chat list loads. If it shows a QR code instead, STOP and report
   "WhatsApp Web is not logged in". Do not scan a code, do not log in
   as anyone else, do not proceed.
3. **The BrowserOS MCP server is on.** Open `chrome://browseros/mcp`
   in BrowserOS and note the port shown there. The official docs use
   `9239` in their examples; use the port YOUR settings page shows.
4. **Joe has approved this send.** This doc is the approved send list.
   It does not authorize any message outside it, any edit to a draft,
   or any send to a lead not listed below.

## Connect the BrowserOS MCP

Point your MCP client at the server on the same machine:

- MCP server URL: `http://127.0.0.1:<port>/mcp` (replace `<port>` with
  the port from `chrome://browseros/mcp`).
- Claude Code: `claude mcp add --transport http browseros http://127.0.0.1:<port>/mcp`
- Any other MCP client: add a server named `browseros` with that URL.

Check the connection before starting: call `list_pages` and confirm it
returns the open tabs. If it fails, the MCP server is not reachable;
fix the connection, do not start the sends.

Source: BrowserOS official docs, `docs.browseros.com`, MCP Clients
page (53 browser automation tools). Tool names below are the official
ones; if a tool is missing, your BrowserOS version is older than the
docs, update BrowserOS.

## Tools you will use

| Tool | What it does here |
| --- | --- |
| `navigate_page` | Open a URL in the current tab (the click-to-chat link, the business website) |
| `new_page` | Open a fresh tab when the current one misbehaves |
| `list_pages` | Confirm which tab is active, and that WhatsApp Web is still open |
| `take_snapshot` | Read the page as an accessibility tree; this is how you SEE the result (chat window open, message box, the sent message, an AI chat widget on the site) |
| `get_page_content` | Read the page as clean Markdown when the snapshot is unclear |
| `search_dom` | Search the page text for `AI assistant`, `chatbot`, `virtual assistant` |
| `handle_dialog` | Dismiss the "not on WhatsApp" dialog when it appears, so the next send starts clean |
| `take_screenshot` | Capture evidence only when a result is ambiguous; do not screenshot every lead |

Do NOT use BrowserOS's WhatsApp app integration for this job. It sends
through a different path with no per-lead check. Sending is browser-only,
through WhatsApp Web, one chat at a time, with the draft typed by hand
into the message box. Never paste a link into a message. Never press
Enter twice.

## Hard rules

- **Send the draft exactly as written.** No edits, no additions, no
  greeting of your own, no link, no price. The draft in the table is
  the message. If a draft reads wrong, stop that lead and report it;
  do not fix it yourself.
- **One lead at a time, in batch order.** Wait for each result before
  opening the next number. Wait a RANDOM 60 to 90 seconds between
  sends, cool down 10 minutes between batches, and never send more
  than 50 in one day (see the Anti-spam system above). Never rush
  a batch to finish it.
- **Never send to anyone not in this doc.** Never send twice to the same number. If a send fails, report FAILED with the reason and move on; do not retry the same lead in this run.
- **Stop instantly and report** if WhatsApp Web shows any warning,
  limit, block, or logs you out, or if a tab closes on its own. Do not
  retry blindly. Report exactly where you stopped and which leads are
  still unsent. The circuit breaker also stops the run on 3
  consecutive FAILED sends or 5 NOT ON WHATSAPP in one batch.
- **A sent message is confirmed only when it appears in the chat.**
  After pressing Enter, take a snapshot and confirm the draft text is
  visible as a sent message before moving on.

## Send procedure, per lead

For each lead, in order:

1. Before opening the lead, wait a RANDOM 60 to 90 seconds since the
   previous send (skip the wait before the very first send of the
   day). Pick a fresh random delay each time; never use a fixed
   interval. If this is the first lead of a new batch, the 10 minute
   batch cool-down replaces this wait.
2. Call `navigate_page` with the lead's click-to-chat URL:
   `https://web.whatsapp.com/send?phone=<digits>` (digits only, no `+`,
   already built for you in the table below).
3. Wait for the page to settle, then call `take_snapshot`.
   - If WhatsApp shows the number is not on WhatsApp, do NOT send.
     Record NOT ON WHATSAPP in the results file, write in column Z:
     `{date}: WhatsApp Web check: number no longer on WhatsApp. Stays Tier B.` Leave T and V untouched, and move on. If this is the 5th NOT ON WHATSAPP in this batch, STOP the whole run (circuit breaker) and report.
   - If a chat window opens, continue.
4. Click the message box, type the draft EXACTLY as written in the
   table (every word, every comma), and press Enter ONCE.
5. Call `take_snapshot` and confirm the draft text is visible as a
   sent message in the chat. If it is not visible, record FAILED with
   the reason and move on; do not press Enter again. If this is the
   3rd consecutive FAILED, STOP the whole run (circuit breaker) and
   report.
6. Save the result to the results file immediately (see below),
   before opening the next lead. Count the send toward the daily
   cap of 50: at 50 sends, STOP for the day and report where you
   stopped, even if batches remain.

## When a lead replies YES (send the video)

The first message offers a 50 second clip. When a lead replies YES
(or asks for the clip), send the video, not another text message.

1. Find the video that fits the business. Look in
   `/home/saul/Comprez/tenant-base/wa-videos/` and pick the video
   whose category matches the business (dental, salon, medspa,
   clinic, restaurant, auto, and so on). The business's category is
   in CRM column D (Industry). If no video fits the business's
   category, stop that lead and report it.
   Never send a video from the wrong category.
2. Attach the video to the same chat the first message went to and
   send it with this caption, exactly as written:

   > Here's the clip. A customer messages after hours. The assistant
   > answers in seconds, books the appointment, and moves it when
   > they reschedule. All on WhatsApp. Want me to customize it with
   > your hours, services, and prices? Free, without compromise.
   > Maximo

   The booking noun (appointment, visit, class, booking) follows the
   business's category, the same as the draft. Use "appointment"
   unless the business's category uses a different one.
3. Call `take_snapshot` and confirm the video appears as sent in the
   chat before moving on. Record VIDEO SENT with the date in the
   results file. The lead is already marked Contacted from the first
   message; a video send does not change its CRM status.

## Batches

{batch_tables}

## Save results to disk as you go (do not skip)

A session can drop at any time: a tab closes, a connection is lost,
the agent restarts. Results that live only in the chat are lost with
it. So save each batch to disk the moment it finishes, before starting
the next batch.

- Results file: `~/workspace/ss-lead-search/ultra-marathon/tierb/verification-results/{city}-send-results-{date}.md`
- After finishing a batch, immediately append that batch's result
  table to the results file (create the file with a one-line header on
  the first batch). Do this BEFORE opening the first number of the
  next batch. A batch is not done until its rows are in the file.
- The file is the record. If the session drops, the run resumes from
  the next unsent batch in the file, never from scratch, and a
  finished batch is never re-sent.
- At the end, return the full report from the file (paste its contents
  into the report below). The returned report and the file must agree.

## Report format (return this, exactly)

Return one table with every lead, in batch order (taken from the
results file above):

| Row | Business | Phone | Result | Note |
| --- | --- | --- | --- | --- |
| 5059 | Impala Salon | +971554360146 | SENT / NOT ON WHATSAPP / FAILED | The failure reason, or anything odd |

Result is exactly `SENT`, `NOT ON WHATSAPP`, or `FAILED`, nothing
else. Note carries the reason for a FAILED. End the report with a
one-line summary: `X SENT, Y NOT ON WHATSAPP, Z FAILED, N batches done`.

## CRM write-back (for the runner, after the report)

- A SENT row: T `Contacted`, AA `{date}`. Z untouched (it already
  says how the number was verified). Every write is verified by
  read-back before the next batch.
- A NOT ON WHATSAPP row: Z `{date}: WhatsApp Web check: number no longer on WhatsApp. Stays Tier B.` T and V untouched.
- A FAILED row: no CRM change in this run. Note the reason in the
  report; it is retried only on Joe's say-so.

## Skipped (not in the send list)

{skipped_table}

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, every SENT message was confirmed visible in its
chat, and no message was sent to anyone not in this doc. If you stopped
early, say exactly where, and which batch and lead is next. The next
run resumes from the results file, not from scratch.
"""


def escape_table_cell(text):
    """Escape pipes so a draft cannot break the Markdown table."""
    return str(text or "").replace("|", "\\|").replace("\n", " ")


def batch_table(batch_no, batch):
    lines = ["### Batch %d (%d leads)" % (batch_no, len(batch)), "",
             "| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Draft (send exactly as written) |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for i, r in enumerate(batch, 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r["row"], r["name"], e164(r["phone"]),
            click_to_chat_url(r["phone"]), r.get("website", ""),
            r.get("score", ""), escape_table_cell(r["draft"])))
    lines.append("")
    return "\n".join(lines)


def skipped_table(skipped):
    if not skipped:
        return "None. Every send-ready lead for this city is in the doc."
    lines = ["| CRM row | Business | Reason |",
             "| --- | --- | --- |"]
    for row, name, reason in skipped:
        lines.append("| %s | %s | %s |" % (row, name, reason))
    return "\n".join(lines)


def antispam_stats(leads, skipped, batch_size=BATCH_SIZE):
    """Anti-spam numbers for the doc: what the compiler blocked, and
    how spread out the batches are. Counts come from the skipped
    reasons and the lead skeletons; nothing here re-reads the sheet."""
    dup_draft = sum(1 for s in skipped if "identical draft text" in s[2])
    dup_phone = sum(1 for s in skipped if "same phone number" in s[2])
    spam_flag = sum(1 for s in skipped if s[2].startswith("anti-spam:"))
    skels = {}
    for lead in leads:
        sk = lead.get("skeleton") or ("__unique__%s" % lead.get("row"))
        skels[sk] = skels.get(sk, 0) + 1
    max_skel = max(skels.values()) if skels else 0
    parts = batches(leads, batch_size)
    max_per_batch = 0
    for part in parts:
        counts = {}
        for lead in part:
            sk = lead.get("skeleton") or ("__unique__%s" % lead.get("row"))
            counts[sk] = counts.get(sk, 0) + 1
        if counts:
            max_per_batch = max(max_per_batch, max(counts.values()))
    return {
        "dup_draft_n": dup_draft,
        "dup_phone_n": dup_phone,
        "spam_flag_n": spam_flag,
        "skeleton_n": len(skels),
        "max_skeleton_n": max_skel,
        "max_skeleton_per_batch_n": max_per_batch,
    }


def render_doc(city, run_date, leads, skipped, batch_size=BATCH_SIZE):
    parts = batches(leads, batch_size)
    batch_tables = "\n".join(batch_table(i, b) for i, b in enumerate(parts, 1))
    stats = antispam_stats(leads, skipped, batch_size)
    return DOC_TEMPLATE.format(
        city=city, date=run_date,
        total_n=len(leads), batch_n=len(parts), skipped_n=len(skipped),
        batch_tables=batch_tables,
        skipped_table=skipped_table(skipped),
        **stats,
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--city", required=True,
                    help="city, e.g. abu-dhabi or 'Abu Dhabi' (matches Location column)")
    ap.add_argument("--date", default=date.today().isoformat(),
                    help="run date YYYY-MM-DD (default: today)")
    ap.add_argument("--out-dir", default=None,
                    help="output dir (default: tierb/send-docs)")
    ap.add_argument("--sheet-id", default=SHEET_ID)
    ap.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    args = ap.parse_args(argv)

    slug = slugify(args.city).replace(" ", "-")
    rows = fetch_sheet_rows(args.sheet_id)
    assigned = load_assigned_rows()
    leads, skipped = compile_leads(rows, args.city, assigned)
    if not leads and not skipped:
        print("%s: no send-ready leads found" % args.city)
        return 1
    doc = render_doc(slug, args.date, leads, skipped, args.batch_size)
    out_dir = args.out_dir or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "send-docs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "%s-send-%s.md" % (slug, args.date))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)
    print("%s: %d leads to send, %d skipped, %d batches -> %s"
          % (slug, len(leads), len(skipped),
             len(batches(leads, args.batch_size)), out_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())

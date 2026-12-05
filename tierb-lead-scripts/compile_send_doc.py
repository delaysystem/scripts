#!/usr/bin/env python3
"""Compile the BrowserOS WhatsApp send doc (AI-ready).

After Tier A promotion, the verified WhatsApp leads are send-ready but
nothing sends without Joe's go on the exact text for the exact person.
This script compiles one self-contained Markdown doc per city from the
CRM sheet. The doc is the handoff an agent follows to send each
WhatsApp message with the draft in column Q, through the BrowserOS MCP
(or Joe's Chrome as a fallback): it explains how to connect the
BrowserOS MCP server, which tools to use, the exact send procedure per
lead, and the report format to return. The doc carries the lead list
inline, so the agent needs no other file.

The one rule that defines this doc (Joe, Dec 4, 2026): DELETE IF AN AI
AGENT IS DETECTED. Before sending to each lead, the agent checks the
business's website (and the WhatsApp chat) for an AI agent. If one is
found, the lead is deleted from the send queue: no message is sent, the
draft is cleared from column Q, and the reason is written in column Z.
The pitch is only ever "you have no AI agent"; offering it to a
business that already has one is false, so that lead never gets the
message. The CRM row itself is never deleted (rows are marked, not
removed).

Scope: Tier A WhatsApp leads only. A lead reaches this doc only when
all of these hold in the CRM sheet:
  - column V is "Verified" (live WhatsApp Web check confirmed the number)
  - column AG is "WhatsApp"
  - column T is "Not Contacted"
  - column Q holds a real draft (not empty, not XXXXX)
  - column AB (fallback AC) holds a phone number
  - column E (Location) matches the --city argument
  - the draft is 65 words or fewer and contains no link

Rules enforced by the compiler, not by the reader:
  - A draft containing a link (http / www.) is skipped: WhatsApp
    drafts never carry links. A draft over 65 words is skipped: the
    five-part template is under 65 words by construction.
  - Rows are deduped by CRM sheet row and sorted by sheet row
    ascending, so batches are stable.
  - Batches are 15 leads, the same batch size the Tier A promotion runs.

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
from datetime import date

BATCH_SIZE = 15
MAX_DRAFT_WORDS = 65

SHEET_ID = "1sUu_1yjpzI-uLkxX_FPbEU8doZZ4aGNP5bFfSOVjGlI"
SHEETS_CLI = "/opt/hatch/bin/hatch_gws_cli"

# Column indices (0-based) in the Leads CRM tab, range A:AG.
COL_NAME = 1       # B Company
COL_WEBSITE = 2    # C Website
COL_LOCATION = 4   # E Location
COL_SCORE = 14     # O Lead Score
COL_DRAFT = 16     # Q Personalized Outreach Message
COL_STATUS = 19    # T Contact Status
COL_VERIFIED = 21  # V Verification Status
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
    return best.group(0)


def slugify(text):
    """Normalize a city for matching: 'Abu Dhabi' and 'abu-dhabi' agree."""
    return re.sub(r"\s+", " ", str(text or "").lower().replace("-", " ")).strip()


def draft_word_count(draft):
    return len(str(draft or "").split())


def draft_has_link(draft):
    lowered = str(draft or "").lower()
    return "http" in lowered or "www." in lowered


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


def compile_leads(rows, city):
    """Filter sheet rows to send-ready leads for `city`.

    Returns (leads, skipped). A lead is a dict with row, name, website,
    phone, draft, score. A skipped entry is (row, name, reason).
    """
    want = slugify(city)
    seen = set()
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
        if want not in slugify(location):
            continue
        if g(COL_VERIFIED) != "Verified":
            continue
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
        if draft_word_count(draft) > MAX_DRAFT_WORDS:
            skipped.append((row, name,
                            "draft is %d words (over %d)"
                            % (draft_word_count(draft), MAX_DRAFT_WORDS)))
            continue
        phone = ab_phone(g(COL_WHATSAPP)) or ab_phone(g(COL_PHONE))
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
        leads.append({
            "row": row,
            "name": name,
            "website": g(COL_WEBSITE),
            "phone": phone,
            "draft": draft,
            "score": g(COL_SCORE),
        })
    leads.sort(key=lambda r: r["row"])
    return leads, skipped


def batches(leads, size=BATCH_SIZE):
    """Split leads into batches of `size`, in order."""
    return [leads[i:i + size] for i in range(0, len(leads), size)]


DOC_TEMPLATE = """# WhatsApp send — {city} ({date})

AI-ready send doc. Generated automatically by
`compile_send_doc.py` from the CRM sheet on {date}. Do not hand-edit
this file: if a lead or a draft is wrong, fix the CRM row and
regenerate it.

## What this doc is

{total_n} Tier A WhatsApp leads from {city} are verified, not
contacted, and have a draft in column Q. Your job is to send each one
its WhatsApp message, with the draft exactly as written, through the
BrowserOS MCP, and report the result for each one. Nothing in this doc
sends a message to anyone not listed below, and nothing sends a draft
that is not in the table.

Counts: {total_n} leads to send, {batch_n} batches of up to 15,
{skipped_n} skipped (listed at the end).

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
   or any send to a lead whose AI-agent check fails (see the delete
   rule below).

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
  opening the next number. Pause a few seconds between sends.
- **Never send to anyone not in this doc.** Never send twice to the same number. If a send fails, report FAILED with the reason and move on; do not retry the same lead in this run.
- **Stop instantly and report** if WhatsApp Web shows any warning,
  limit, block, or logs you out, or if a tab closes on its own. Do not
  retry blindly. Report exactly where you stopped and which leads are
  still unsent.
- **A sent message is confirmed only when it appears in the chat.**
  After pressing Enter, take a snapshot and confirm the draft text is
  visible as a sent message before moving on.

## THE AI-AGENT RULE — DELETE IF AN AI AGENT IS DETECTED (do not skip)

The whole pitch is "you have no AI agent". Offering it to a business
that already has one is false, so that lead never gets the message.
Before sending to each lead, check for an AI agent first:

1. Open the business's website from the table (use `navigate_page`,
   then `take_snapshot` or `get_page_content`).
2. Look for an AI agent: a chat widget that answers questions, an
   "AI assistant", "chatbot", "virtual assistant", or "AI agent" on
   the site, or an automated booking agent that answers and books.
   A plain contact form, a phone number, and a human live-chat widget
   that says an agent will reply are NOT an AI agent.
3. Open the WhatsApp chat with the click-to-chat link. If the chat
   shows an automated AI greeting or auto-replies as an AI agent,
   that counts too.

If an AI agent is detected, DELETE the lead from the send queue:

- **Do NOT send the message.** Not a shorter version, not later.
- **Clear the draft from column Q** (set the cell empty) so no later
  batch can send it.
- **Write in column Z:** `{date}: AI agent detected (website); draft deleted, not sent. Removed from send queue.` Replace `(website)` with `(WhatsApp)` when the detection came from the WhatsApp chat.
- **Record DELETE in the results file** with the reason, and move on
  to the next lead.
- The CRM row itself is never deleted. Rows are marked, not removed.
  Column T stays `Not Contacted` and column V stays `Verified`: the
  number is verified, the lead is simply no longer a fit.

A lead that was Tier A at verification time can grow an AI agent
afterwards. That is exactly what this check catches. When in doubt
whether something is an AI agent, treat it as one and DELETE: a
missed send costs one lead, a false pitch costs the relationship.

## Send procedure, per lead

For each lead, in order:

1. **Check for an AI agent** (the rule above). If detected, DELETE
   the lead and move on. Do not open the chat, do not type anything.
2. Call `navigate_page` with the lead's click-to-chat URL:
   `https://web.whatsapp.com/send?phone=<digits>` (digits only, no `+`,
   already built for you in the table below).
3. Wait for the page to settle, then call `take_snapshot`.
   - If WhatsApp shows the number is not on WhatsApp, do NOT send.
     Record NOT ON WHATSAPP in the results file, write in column Z: `{date}: WhatsApp Web check: number no longer on WhatsApp. Stays Tier B.` Leave T and V untouched, and move on.
   - If a chat window opens, continue.
4. Click the message box, type the draft EXACTLY as written in the
   table (every word, every comma), and press Enter ONCE.
5. Call `take_snapshot` and confirm the draft text is visible as a
   sent message in the chat. If it is not visible, record FAILED with
   the reason and move on; do not press Enter again.
6. Save the result to the results file immediately (see below),
   before opening the next lead.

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
| 5059 | Impala Salon | +971554360146 | SENT / DELETED AI AGENT / NOT ON WHATSAPP / FAILED | AI agent location, or the failure reason |

Result is exactly `SENT`, `DELETED AI AGENT`, `NOT ON WHATSAPP`, or
`FAILED`, nothing else. Note carries where the AI agent was found
(website or WhatsApp) for a DELETE, and the reason for a FAILED.
End the report with a one-line summary: `X SENT, Y DELETED AI AGENT,
Z NOT ON WHATSAPP, W FAILED, N batches done`.

## CRM write-back (for the runner, after the report)

- A SENT row: T `Contacted`, AA `{date}`. Z untouched (it already
  says how the number was verified). Every write is verified by
  read-back before the next batch.
- A DELETED AI AGENT row: Q cleared (empty), Z `{date}: AI agent
  detected (website); draft deleted, not sent. Removed from send
  queue.` (or `(WhatsApp)` when the detection came from the chat).
  T stays `Not Contacted`, V stays `Verified`.
- A NOT ON WHATSAPP row: Z `{date}: WhatsApp Web check: number no longer on WhatsApp. Stays Tier B.` T and V untouched.
- A FAILED row: no CRM change in this run. Note the reason in the
  report; it is retried only on Joe's say-so.

## Skipped (not in the send list)

{skipped_table}

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, every SENT message was confirmed visible in its
chat, and no message was sent to a lead with a detected AI agent or
to anyone not in this doc. If you stopped early, say exactly where,
and which batch and lead is next. The next run resumes from the
results file, not from scratch.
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


def render_doc(city, run_date, leads, skipped, batch_size=BATCH_SIZE):
    parts = batches(leads, batch_size)
    batch_tables = "\n".join(batch_table(i, b) for i, b in enumerate(parts, 1))
    return DOC_TEMPLATE.format(
        city=city, date=run_date,
        total_n=len(leads), batch_n=len(parts), skipped_n=len(skipped),
        batch_tables=batch_tables,
        skipped_table=skipped_table(skipped),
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
    leads, skipped = compile_leads(rows, args.city)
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

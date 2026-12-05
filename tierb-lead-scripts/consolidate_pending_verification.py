#!/usr/bin/env python3
"""Consolidate all pending WhatsApp verifications into one doc (Dec 5, 2026).

Joe: "create doc for all pending whatsapp verification". The pending set is
every lead in a verification doc with no results file yet:
  - Qatar/Bahrain (Dec 4 ultra-marathon): Doha 46, Al Rayyan 25, Al Wakrah 10,
    Manama 20, Muharraq 16, Riffa 10 = 127 leads, all unchecked.
  - Hermosillo (Dec 3): only Batch 3, the 11 Medium leads. Batches 1-2 (30 Low)
    were already resolved by the Dec 3 Mexico Tier A promotion (17 promoted,
    13 NOT ON WHATSAPP, verified in the CRM by read-back), so they are NOT
    included here. Including them would re-check finished work.

Total: 138 leads. Abu Dhabi and Sharjah run 2 are done (results files exist)
and are not included.

The script parses the source docs' batch tables (CRM row, business, phone,
click-to-chat, website, score, confidence, WhatsApp status, DM name) and
their Skipped tables, groups leads by city (Low first, then Medium, as in
the source docs), and writes one consolidated doc in the same format as
compile_verification_doc.py produces, with batches of 15 and the same
save-as-you-go results file. The results file is
verification-results/all-pending-verification-results-2026-12-05.md.

Usage:
  python3 consolidate_pending_verification.py --out verification-docs/all-pending-verification-2026-12-05.md
"""
import argparse, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = HERE + "/verification-docs"

SOURCES = [
    ("Doha", "doha-verification-2026-12-04.md", None),
    ("Al Rayyan", "al-rayyan-verification-2026-12-05.md", None),
    ("Al Wakrah", "al-wakrah-verification-2026-12-05.md", None),
    ("Manama", "manama-verification-2026-12-05.md", None),
    ("Muharraq", "muharraq-verification-2026-12-04.md", None),
    ("Riffa", "riffa-verification-2026-12-04.md", None),
    ("Hermosillo", "hermosillo-verification-2026-12-03.md", {3}),  # Batch 3 only: Medium, Low already resolved
]

TABLE_HEADER = "| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |"
TABLE_SEP = "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"

def parse_doc(path, only_batches=None):
    """Return (leads, skipped) from one verification doc.

    leads: list of dicts with the table columns, in doc order.
    skipped: list of (crm_row, business, reason) from the Skipped table.
    only_batches: a set of batch numbers to keep (None = all batches).
    """
    text = open(path).read()
    leads, skipped = [], []
    batch = None
    in_table = False
    in_skipped = False
    for line in text.splitlines():
        m = re.match(r"### Batch (\d+) \(", line)
        if m:
            batch = int(m.group(1))
            in_table = False
            in_skipped = False
            continue
        if line.startswith("## Skipped"):
            in_skipped = True
            in_table = False
            continue
        if line.startswith("## ") and not line.startswith("## Skipped"):
            in_skipped = False
        if line.strip() == TABLE_HEADER:
            in_table = True
            continue
        if line.strip() == TABLE_SEP:
            continue
        if line.startswith("| ") and in_table:
            if only_batches is not None and batch not in only_batches:
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 10 or not cells[1].isdigit():
                continue
            leads.append({
                "crm_row": cells[1], "business": cells[2], "phone": cells[3],
                "click_to_chat": cells[4], "website": cells[5], "score": cells[6],
                "confidence": cells[7], "wa_status": cells[8], "dm": cells[9],
            })
            continue
        if line.startswith("| ") and in_skipped:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 3 and cells[0].isdigit():
                skipped.append((cells[0], cells[1], cells[2]))
                continue
        if not line.startswith("|"):
            in_table = False
    return leads, skipped

HEADER = """# WhatsApp verification — ALL PENDING (2026-12-05)

AI-ready verification doc. Consolidated by `consolidate_pending_verification.py`
from every verification doc with no results file yet. Do not hand-edit this
file: if a lead or a step is wrong, fix the source doc and regenerate it.

## What this doc is

{low} Low-confidence leads and {med} Medium-confidence leads from the
Qatar and Bahrain ultra-marathon (Dec 4) and the Hermosillo Medium batch
(Dec 3) need a live WhatsApp check before any of them can promote to Tier A.
Your job is to check every number in the batches below on WhatsApp Web,
through the BrowserOS MCP, and report the result for each one. Nothing in
this doc sends a message. Verification only.

Counts: {total} leads to check, {nbatches} batches of up to 15,
{skipped} skipped (no usable number, listed at the end).

Per city: Doha {doha}, Al Rayyan {rayyan}, Al Wakrah {wakrah}, Manama {manama},
Muharraq {muharraq}, Riffa {riffa}, Hermosillo {hermosillo} (Medium only;
its 30 Low leads were already resolved by the Dec 3 Mexico Tier A promotion:
17 promoted, 13 NOT ON WHATSAPP).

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

## Connect the BrowserOS MCP

Point your MCP client at the server on the same machine:

- MCP server URL: `http://127.0.0.1:<port>/mcp` (replace `<port>` with
  the port from `chrome://browseros/mcp`).
- Claude Code: `claude mcp add --transport http browseros http://127.0.0.1:<port>/mcp`
- Any other MCP client: add a server named `browseros` with that URL.

Check the connection before starting: call `list_pages` and confirm it
returns the open tabs. If it fails, the MCP server is not reachable;
fix the connection, do not start the checks.

Source: BrowserOS official docs, `docs.browseros.com`, MCP Clients
page (53 browser automation tools). Tool names below are the official
ones; if a tool is missing, your BrowserOS version is older than the
docs, update BrowserOS.

## Tools you will use

| Tool | What it does here |
| --- | --- |
| `navigate_page` | Open a URL in the current tab (the click-to-chat link) |
| `new_page` | Open a fresh tab when the current one misbehaves |
| `list_pages` | Confirm which tab is active, and that WhatsApp Web is still open |
| `take_snapshot` | Read the page as an accessibility tree; this is how you SEE the result (chat window open, or the "not on WhatsApp" notice) |
| `get_page_content` | Read the page as clean Markdown when the snapshot is unclear |
| `search_dom` | Search the page text for `no está en WhatsApp` |
| `handle_dialog` | Dismiss the "not on WhatsApp" dialog when it appears, so the next check starts clean |
| `take_screenshot` | Capture evidence only when a result is ambiguous; do not screenshot every lead |

Do NOT use BrowserOS's WhatsApp app integration for this job. It can
send messages. Verification is browser-only, through WhatsApp Web, and
read-only. Never type in the message box. Never press Enter in a chat.

## Hard rules

- **Never send a message to anyone.** Opening a chat window is the
  check. Typing or sending is a failure of the whole run.
- **One number at a time, in batch order.** Wait for each result
  before opening the next number. Pause a few seconds between numbers.
- **Stop instantly and report** if WhatsApp Web shows any warning,
  limit, block, or logs you out, or if a tab closes on its own. Do not
  retry blindly. Report exactly where you stopped and which numbers
  are still unchecked.
- **A chat window opening is the verification signal.** A number with
  no business name shown still counts as VERIFIED when the chat window
  opens. A business account badge, a profile photo, or a catalog are
  supporting detail, not the test.
- **Record the business name WhatsApp shows** when it differs from the
  CRM name, and flag it in the report. The number is still VERIFIED;
  the name mismatch is a check-before-sending flag, not a failure.

## Verification procedure, per number

For each lead, in order:

1. Call `navigate_page` with the lead's click-to-chat URL:
   `https://web.whatsapp.com/send?phone=<digits>` (digits only, no `+`,
   already built for you in the table below).
2. Wait for the page to settle, then call `take_snapshot`.
3. Read the result:
   - **VERIFIED:** a chat window opens for the number (message box
     visible). Note the business name WhatsApp shows, if any.
   - **NOT ON WHATSAPP:** WhatsApp shows `El número +52 ... no está
     en WhatsApp` (or the same notice in the chat list). Dismiss the
     dialog with `handle_dialog` if it blocks the page.
4. If NOT ON WHATSAPP, re-check once with the mobile form:
   - Mexico only: insert a `1` after the `52` country code, so
     `+52 322 123 4567` becomes `+52 1 322 123 4567`, and open
     `https://web.whatsapp.com/send?phone=5213221234567`. The mobile
     form is given per lead in the table when it applies.
   - A number that fails in BOTH forms is NOT ON WHATSAPP. A number
     that opens in the mobile form is VERIFIED.
   - Non-Mexican numbers have no second form; one check decides.
5. Move to the next lead. Do not re-check a VERIFIED number.

## Batches

"""

FOOTER = """

## Save results to disk as you go (do not skip)

A session can drop at any time: a tab closes, a connection is lost,
the agent restarts. Results that live only in the chat are lost with
it. So save each batch to disk the moment it finishes, before starting
the next batch.

- Results file: `~/workspace/ss-lead-search/ultra-marathon/tierb/verification-results/all-pending-verification-results-2026-12-05.md`
- After finishing a batch, immediately append that batch's result
  table to the results file (create the file with a one-line header on
  the first batch). Do this BEFORE opening the first number of the
  next batch. A batch is not done until its rows are in the file.
- The file is the record. If the session drops, the run resumes from
  the next unchecked batch in the file, never from scratch, and a
  finished batch is never re-checked.
- At the end, return the full report from the file (paste its contents
  into the report below). The returned report and the file must agree.

## Report format (return this, exactly)

Return one table with every lead, in batch order (taken from the
results file above):

| Row | Business | Phone | Result | Note |
| --- | --- | --- | --- | --- |
| 4687 | Alpha salon | +526622124668 | VERIFIED / NOT ON WHATSAPP | WhatsApp name if different, area-code note, anything odd |

Result is exactly `VERIFIED` or `NOT ON WHATSAPP`, nothing else.
Note carries the business name WhatsApp shows when it differs from the
CRM name, and an area-code note when the number uses another city's
area code (for example a 55 Mexico City number on a Cabo San Lucas
lead). End the report with a one-line summary: `X VERIFIED, Y NOT ON
WHATSAPP, Z batches done`.

## CRM write-back (for the runner, not for this doc)

A VERIFIED row becomes Tier A: V `Verified`, W/X/Y `Yes`, Z `Promoted
to Tier A by live WhatsApp Web check 2026-12-05: number confirmed on
WhatsApp. No AI chatbot found by scripted gap check.` (plus any name or
area-code flag), AA `2026-12-05`, AB keeps the existing WhatsApp number.
A NOT ON WHATSAPP row stays Tier B: Z only, `{{Low|Medium}} {{score}}. WhatsApp
Web check 2026-12-05: number NOT on WhatsApp. Stays Tier B.` (V/W/X/Y/AA/AB
untouched). Every write is verified by read-back before the next batch.

## Skipped (no usable number, not checked)

{skipped_table}

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, and no message was sent to anyone. If you stopped
early, say exactly where, and which batch and lead is next. The next
run resumes from the results file, not from scratch.
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    all_leads, all_skipped, per_city = [], [], {}
    for city, fname, only in SOURCES:
        leads, skipped = parse_doc(os.path.join(DOCS, fname), only_batches=only)
        per_city[city] = len(leads)
        for lead in leads:
            lead["city"] = city
        all_leads.extend(leads)
        all_skipped.extend((city, r, b, reason) for r, b, reason in skipped)
        print(f"[{city}] {len(leads)} leads, {len(skipped)} skipped")

    low = sum(1 for l in all_leads if l["confidence"] == "Low")
    med = sum(1 for l in all_leads if l["confidence"] == "Medium")
    # Dedupe by CRM row (a lead must not appear twice); keep first occurrence.
    seen, deduped = set(), []
    for lead in all_leads:
        if lead["crm_row"] in seen:
            print(f"[warn] duplicate CRM row {lead['crm_row']} ({lead['business']}), kept first", file=sys.stderr)
            continue
        seen.add(lead["crm_row"])
        deduped.append(lead)
    all_leads = deduped

    batches = [all_leads[i:i + 15] for i in range(0, len(all_leads), 15)]
    header = HEADER.format(
        low=low, med=med, total=len(all_leads), nbatches=len(batches),
        skipped=len(all_skipped), doha=per_city["Doha"], rayyan=per_city["Al Rayyan"],
        wakrah=per_city["Al Wakrah"], manama=per_city["Manama"],
        muharraq=per_city["Muharraq"], riffa=per_city["Riffa"],
        hermosillo=per_city["Hermosillo"],
    )
    parts = [header]
    for bi, batch in enumerate(batches, 1):
        parts.append(f"### Batch {bi} ({len(batch)} leads)\n")
        parts.append(TABLE_HEADER)
        parts.append(TABLE_SEP)
        for i, lead in enumerate(batch, 1):
            parts.append("| {n} | {crm} | {biz} | {phone} | {ctc} | {web} | {score} | {conf} | {wa} | {dm} |".format(
                n=i, crm=lead["crm_row"], biz=lead["business"], phone=lead["phone"],
                ctc=lead["click_to_chat"], web=lead["website"], score=lead["score"],
                conf=lead["confidence"], wa=lead["wa_status"], dm=lead["dm"]))
        parts.append("")
    if all_skipped:
        rows = ["| CRM row | Business | Reason | City |", "| --- | --- | --- | --- |"]
        for city, r, b, reason in all_skipped:
            rows.append(f"| {r} | {b} | {reason} | {city} |")
        skipped_table = "\n".join(rows)
    else:
        skipped_table = "None."
    parts.append(FOOTER.format(skipped_table=skipped_table))
    open(args.out, "w").write("\n".join(parts))
    print(f"TOTAL {len(all_leads)} leads ({low} Low, {med} Medium), "
          f"{len(batches)} batches, {len(all_skipped)} skipped -> {args.out}")

if __name__ == "__main__":
    main()

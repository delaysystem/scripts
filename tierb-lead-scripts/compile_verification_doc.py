#!/usr/bin/env python3
"""Compile the BrowserOS WhatsApp verification doc (AI-ready).

After the Low and Medium confidence leads are gathered (confidence run,
append, audit), this script automatically compiles one self-contained
Markdown doc per city. The doc is the handoff an agent follows to verify
each number on WhatsApp Web through the BrowserOS MCP: it explains how to
connect the BrowserOS MCP server, which tools to use, the exact
verification procedure per number, and the report format to return. The
doc carries the lead list inline, so the agent needs no other file.

Scope (Joe, Dec 3, 2026): Low confidence (below 50) first, then Medium
(50-79). Promotion order is Low, then Medium, then High. High is NOT in
this doc; it promotes later, only when Joe asks or the next wave starts.

Sources, per city slug, all under tierb/:
  Low:    {slug}-promotion.json when it exists (already audit-cleaned,
          carries row, place_id, whatsapp_status, dm_name). Fallback:
          {slug}-low.json minus the audit remove rows.
  Medium: {slug}-sheet-rows.json rows whose Z note parses to Medium,
          minus the audit remove rows. Phone comes from the AB field.
          whatsapp_status and dm_name are joined from {slug}-drafts.json
          by normalized phone digits; unmatched rows default to
          candidate / no DM name.
  Remove: {slug}-audit-rows.json, remove[].row. A removed row never
          reaches the doc, even if it is still in a Low or Medium list.

Rules enforced by the compiler, not by the reader:
  - A lead with no phone is skipped (WhatsApp Web cannot check a number
    that does not exist) and counted as skipped.
  - A lead whose whatsapp_status is "landline" or "none" is skipped:
    a landline cannot be on WhatsApp, and "none" means no number at all.
  - Rows are deduped by CRM sheet row. Low comes before Medium. Each
    band is sorted by sheet row ascending, so batches are stable.
  - Batches are 15 leads, the same batch size the Tier A promotion runs.

Usage:
  python3 compile_verification_doc.py --city hermosillo
  python3 compile_verification_doc.py --city hermosillo --date 2026-12-03
  python3 compile_verification_doc.py --all --out-dir verification-docs
  python3 compile_verification_doc.py --city hermosillo --no-medium
        (Low only, for a Low-first wave)

Output: verification-docs/{slug}-verification-{YYYY-MM-DD}.md

BrowserOS facts in the doc template come from the official docs
(docs.browseros.com, MCP Clients page, read Dec 3, 2026): the built-in
MCP server listens on 127.0.0.1, the port is shown on the
chrome://browseros/mcp settings page (the docs use 9239 in examples),
and the browser automation tools are navigate_page, take_snapshot,
get_page_content, search_dom, handle_dialog, new_page, list_pages,
take_screenshot, and the rest of the 53-tool set. If BrowserOS changes
a tool name, update DOC_TEMPLATE below and the unit test, not the doc
by hand: every doc is generated, never hand-edited.
"""

import argparse
import json
import os
import re
import sys
from datetime import date

BATCH_SIZE = 15

# Confidence bands, from confidence.py: High 80+, Medium 50-79, Low <50.
LOW_MAX = 50
MEDIUM_MIN = 50
MEDIUM_MAX = 80

# whatsapp_status values that can never verify on WhatsApp Web.
UNVERIFIABLE_STATUS = {"landline", "none"}


def digits_only(phone):
    """Normalize a phone to digits only, e.g. '+52 1 662 123 0309' -> '5216621230309'."""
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


def mexican_mobile_form(phone):
    """The +52 1 re-check form for a Mexican number.

    WhatsApp displays verified Mexican mobiles as +52 1 + 10 digits, so a
    number that shows 'not on WhatsApp' in the +52 form must be re-checked
    with the 1 inserted after the country code. Returns '' when the number
    is not a 12-digit Mexican number (52 + 10 digits).
    """
    d = digits_only(phone)
    if d.startswith("52") and len(d) == 12:
        return "+521" + d[2:]
    return ""


def parse_z_level(z_note):
    """Parse a sheet Z note like 'Low 35' or 'Medium 70' into (level, score).

    Returns (None, None) when the note does not start with a level.
    """
    if not z_note:
        return None, None
    m = re.match(r"\s*(Low|Medium|High)\s+(\d+)", str(z_note))
    if not m:
        return None, None
    return m.group(1), int(m.group(2))


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def audit_remove_rows(tierb_dir, slug):
    """Sheet rows the audit marked Invalid for this city (never verify)."""
    path = os.path.join(tierb_dir, slug + "-audit-rows.json")
    if not os.path.exists(path):
        return set()
    data = load_json(path)
    return {r.get("row") for r in data.get("remove", []) if r.get("row") is not None}


def drafts_by_phone(tierb_dir, slug):
    """Map normalized phone digits -> {whatsapp_status, dm_name} from drafts."""
    path = os.path.join(tierb_dir, slug + "-drafts.json")
    out = {}
    if not os.path.exists(path):
        return out
    data = load_json(path)
    rows = data.get("rows", []) if isinstance(data, dict) else data
    for r in rows:
        d = digits_only(r.get("phone"))
        if d:
            out[d] = {
                "whatsapp_status": r.get("whatsapp_status") or "candidate",
                "dm_name": r.get("dm_name"),
            }
    return out


def ab_phone(ab_field):
    """Phone out of a sheet AB field like 'WhatsApp +526621271954'."""
    if not ab_field:
        return ""
    m = re.search(r"\+?[\d][\d\s\-()]{7,}", str(ab_field))
    return m.group(0) if m else ""


def build_low_list(tierb_dir, slug, remove_rows, drafts):
    """Low band: promotion.json when present, else low.json minus removes."""
    rows = []
    promo_path = os.path.join(tierb_dir, slug + "-promotion.json")
    if os.path.exists(promo_path):
        data = load_json(promo_path)
        for r in data.get("rows", []):
            if r.get("row") in remove_rows:
                continue
            rows.append({
                "row": r.get("row"),
                "name": r.get("name", ""),
                "website": r.get("website", ""),
                "phone": r.get("phone", ""),
                "score": r.get("score"),
                "confidence": "Low",
                "whatsapp_status": r.get("whatsapp_status") or "candidate",
                "dm_name": r.get("dm_name"),
            })
        return rows
    low_path = os.path.join(tierb_dir, slug + "-low.json")
    if not os.path.exists(low_path):
        return rows
    data = load_json(low_path)
    items = data.get("rows", data) if isinstance(data, dict) else data
    for r in items:
        if r.get("row") in remove_rows:
            continue
        info = drafts.get(digits_only(r.get("phone")), {})
        rows.append({
            "row": r.get("row"),
            "name": r.get("name", ""),
            "website": r.get("website", ""),
            "phone": r.get("phone", ""),
            "score": r.get("score"),
            "confidence": "Low",
            "whatsapp_status": info.get("whatsapp_status", "candidate"),
            "dm_name": info.get("dm_name"),
        })
    return rows


def build_medium_list(tierb_dir, slug, remove_rows, drafts):
    """Medium band: sheet rows whose Z note parses to Medium, minus removes."""
    rows = []
    path = os.path.join(tierb_dir, slug + "-sheet-rows.json")
    if not os.path.exists(path):
        return rows
    data = load_json(path)
    items = data.get("rows", data) if isinstance(data, dict) else data
    for r in items:
        if r.get("row") in remove_rows:
            continue
        level, conf_score = parse_z_level(r.get("z", ""))
        if level != "Medium":
            continue
        phone = ab_phone(r.get("ab", "")) or r.get("phone", "")
        info = drafts.get(digits_only(phone), {})
        rows.append({
            "row": r.get("row"),
            "name": r.get("name", ""),
            "website": r.get("website", ""),
            "phone": phone,
            "score": r.get("score"),
            "confidence": "Medium",
            "confidence_score": conf_score,
            "whatsapp_status": info.get("whatsapp_status", "candidate"),
            "dm_name": info.get("dm_name"),
        })
    return rows


def compile_leads(tierb_dir, slug, include_medium=True):
    """Return (leads, skipped) for one city. Leads are Low first, then Medium."""
    remove_rows = audit_remove_rows(tierb_dir, slug)
    drafts = drafts_by_phone(tierb_dir, slug)
    raw = build_low_list(tierb_dir, slug, remove_rows, drafts)
    if include_medium:
        raw += build_medium_list(tierb_dir, slug, remove_rows, drafts)
    seen = set()
    leads, skipped = [], []
    # An AB field labelled "(landline)" means the sheet's contact number is
    # a landline, whatever the drafts join says (gapcheck "confirmed" also
    # matches share buttons). Added Dec 4, 2026 (Al Wakrah run: row 6191
    # reached the doc as "confirmed" with a landline AB phone).
    ab_by_row = {}
    sheet_path = os.path.join(tierb_dir, slug + "-sheet-rows.json")
    if os.path.exists(sheet_path):
        sdata = load_json(sheet_path)
        sitems = sdata.get("rows", sdata) if isinstance(sdata, dict) else sdata
        for sr in sitems:
            ab_by_row[sr.get("row")] = sr.get("ab", "")
    for r in raw:
        row = r.get("row")
        if row is None or row in seen:
            continue
        seen.add(row)
        if "(landline)" in (ab_by_row.get(row) or ""):
            skipped.append((row, r.get("name", ""),
                            "AB is a landline number"))
            continue
        phone = r.get("phone") or ""
        if not digits_only(phone):
            skipped.append((row, r.get("name", ""), "no phone number"))
            continue
        if (r.get("whatsapp_status") or "candidate") in UNVERIFIABLE_STATUS:
            skipped.append((row, r.get("name", ""),
                            "whatsapp_status=%s" % r.get("whatsapp_status")))
            continue
        leads.append(r)
    order = {"Low": 0, "Medium": 1}
    leads.sort(key=lambda r: (order.get(r["confidence"], 9), r["row"]))
    return leads, skipped


def batches(leads, size=BATCH_SIZE):
    """Split leads into batches of `size`, in order."""
    return [leads[i:i + size] for i in range(0, len(leads), size)]


DOC_TEMPLATE = """# WhatsApp verification — {city} ({date})

AI-ready verification doc. Generated automatically by
`compile_verification_doc.py` from the Tier B run for {city} on {date}.
Do not hand-edit this file: if a lead or a step is wrong, fix the
pipeline data and regenerate it.

## What this doc is

{low_n} Low-confidence leads and {medium_n} Medium-confidence leads from
the {city} Tier B run need a live WhatsApp check before any of them can
promote to Tier A. Your job is to check every number in the batches
below on WhatsApp Web, through the BrowserOS MCP, and report the result
for each one. Nothing in this doc sends a message. Verification only.

Counts: {total_n} leads to check, {batch_n} batches of up to 15,
{skipped_n} skipped (no usable number, listed at the end).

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

{batch_tables}

## Save results to disk as you go (do not skip)

A session can drop at any time: a tab closes, a connection is lost,
the agent restarts. Results that live only in the chat are lost with
it. So save each batch to disk the moment it finishes, before starting
the next batch.

- Results file: `~/workspace/ss-lead-search/ultra-marathon/tierb/verification-results/{city}-verification-results-{date}.md`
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
to Tier A by live WhatsApp Web check {date}: number confirmed on
WhatsApp. No AI chatbot found by scripted gap check.` (plus any name or
area-code flag), AA `{date}`, AB keeps the existing WhatsApp number.
A NOT ON WHATSAPP row stays Tier B: Z only, `Low {{score}}. WhatsApp
Web check {date}: number NOT on WhatsApp. Stays Tier B.` (V/W/X/Y/AA/AB
untouched). Every write is verified by read-back before the next batch.

## Skipped (no usable number, not checked)

{skipped_table}

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, and no message was sent to anyone. If you stopped
early, say exactly where, and which batch and lead is next. The next
run resumes from the results file, not from scratch.
"""


def batch_table(batch_no, batch):
    lines = ["### Batch %d (%d leads)" % (batch_no, len(batch)), "",
             "| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for i, r in enumerate(batch, 1):
        phone = e164(r["phone"])
        url = click_to_chat_url(r["phone"])
        mobile = mexican_mobile_form(r["phone"])
        phone_cell = phone + (" (mobile form %s)" % mobile if mobile else "")
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r["row"], r["name"], phone_cell, url,
            r.get("website", ""), r.get("score", ""),
            r["confidence"], r.get("whatsapp_status", "candidate"),
            r.get("dm_name") or ""))
    lines.append("")
    return "\n".join(lines)


def skipped_table(skipped):
    if not skipped:
        return "None. Every lead in this doc has a usable number."
    lines = ["| CRM row | Business | Reason |",
             "| --- | --- | --- |"]
    for row, name, reason in skipped:
        lines.append("| %s | %s | %s |" % (row, name, reason))
    return "\n".join(lines)


def render_doc(city, run_date, leads, skipped, batch_size=BATCH_SIZE):
    low_n = sum(1 for r in leads if r["confidence"] == "Low")
    medium_n = sum(1 for r in leads if r["confidence"] == "Medium")
    parts = batches(leads, batch_size)
    batch_tables = "\n".join(batch_table(i, b) for i, b in enumerate(parts, 1))
    return DOC_TEMPLATE.format(
        city=city, date=run_date,
        low_n=low_n, medium_n=medium_n, total_n=len(leads),
        batch_n=len(parts), skipped_n=len(skipped),
        batch_tables=batch_tables,
        skipped_table=skipped_table(skipped),
    )


def city_slugs(tierb_dir):
    """All city slugs with a Low or Medium source file present."""
    slugs = set()
    for name in os.listdir(tierb_dir):
        if name.endswith("-low.json") or name.endswith("-promotion.json"):
            slugs.add(name.rsplit("-", 1)[0] if name.endswith("-low.json")
                      else name[:-len("-promotion.json")])
        elif name.endswith("-sheet-rows.json"):
            slugs.add(name[:-len("-sheet-rows.json")])
    return sorted(slugs)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--city", help="city slug, e.g. hermosillo")
    ap.add_argument("--all", action="store_true",
                    help="compile one doc per city found in tierb/")
    ap.add_argument("--date", default=date.today().isoformat(),
                    help="run date YYYY-MM-DD (default: today)")
    ap.add_argument("--out-dir", default=None,
                    help="output dir (default: tierb/verification-docs)")
    ap.add_argument("--tierb-dir", default=os.path.dirname(
        os.path.abspath(__file__)),
        help="tierb directory holding the per-city JSON files")
    ap.add_argument("--no-medium", action="store_true",
                    help="Low only, skip the Medium band")
    ap.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    args = ap.parse_args(argv)

    if bool(args.city) == bool(args.all):
        ap.error("give exactly one of --city or --all")
    tierb_dir = args.tierb_dir
    out_dir = args.out_dir or os.path.join(tierb_dir, "verification-docs")
    os.makedirs(out_dir, exist_ok=True)

    slugs = city_slugs(tierb_dir) if args.all else [args.city]
    written = []
    for slug in slugs:
        leads, skipped = compile_leads(tierb_dir, slug,
                                       include_medium=not args.no_medium)
        if not leads and not skipped:
            print("%s: no Low/Medium leads found, skipped" % slug)
            continue
        doc = render_doc(slug, args.date, leads, skipped, args.batch_size)
        out_path = os.path.join(
            out_dir, "%s-verification-%s.md" % (slug, args.date))
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(doc)
        low_n = sum(1 for r in leads if r["confidence"] == "Low")
        medium_n = sum(1 for r in leads if r["confidence"] == "Medium")
        print("%s: %d leads (%d Low, %d Medium, %d skipped, %d batches) -> %s"
              % (slug, len(leads), low_n, medium_n, len(skipped),
                 len(batches(leads, args.batch_size)), out_path))
        written.append(out_path)
    return 0 if written else 1


if __name__ == "__main__":
    sys.exit(main())

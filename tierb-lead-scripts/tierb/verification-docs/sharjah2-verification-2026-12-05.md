# WhatsApp verification — sharjah2 (2026-12-05)

AI-ready verification doc. Generated automatically by
`compile_verification_doc.py` from the Tier B run for sharjah2 on 2026-12-05.
Do not hand-edit this file: if a lead or a step is wrong, fix the
pipeline data and regenerate it.

## What this doc is

24 Low-confidence leads and 12 Medium-confidence leads from
the sharjah2 Tier B run need a live WhatsApp check before any of them can
promote to Tier A. Your job is to check every number in the batches
below on WhatsApp Web, through the BrowserOS MCP, and report the result
for each one. Nothing in this doc sends a message. Verification only.

Counts: 36 leads to check, 3 batches of up to 15,
0 skipped (no usable number, listed at the end).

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

### Batch 1 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5660 | Al Nahda Park Sharjah | +971554385238 | https://web.whatsapp.com/send?phone=971554385238 | www.moverspackersindubai.com | 35 | Low | candidate |  |
| 2 | 5680 | Europets Clinic | +971508606857 | https://web.whatsapp.com/send?phone=971508606857 | http://www.epc.vet/ | 30 | Low | candidate |  |
| 3 | 5681 | Morning Star Restaurant | +971506853619 | https://web.whatsapp.com/send?phone=971506853619 | http://www.facebook.com/MorningStarShj/ | 30 | Low | candidate |  |
| 4 | 5683 | Mr. Denamito Al Sharjah | +971567005570 | https://web.whatsapp.com/send?phone=971567005570 | https://www.instagram.com/mr.denamito/ | 20 | Low | candidate |  |
| 5 | 5694 | Dr Alaa Saleem | +971505302304 | https://web.whatsapp.com/send?phone=971505302304 | https://www.facebook.com/dralaasaleem/ | 25 | Low | candidate | Dr. Saleem |
| 6 | 5697 | Donna Beauty Saloon by Jean | +971555568011 | https://web.whatsapp.com/send?phone=971555568011 | https://www.facebook.com/share/1SDf8DKhnK/?mibextid=wwXIfr | 25 | Low | candidate |  |
| 7 | 5703 | Al Jawareh Veterinary Clinic | +971507374152 | https://web.whatsapp.com/send?phone=971507374152 | https://instagram.com/vetaljawareh | 20 | Low | candidate |  |
| 8 | 5704 | Spring Beauty | +971503488228 | https://web.whatsapp.com/send?phone=971503488228 | https://instagram.com/nails.dubai | 20 | Low | candidate |  |
| 9 | 5705 | Russian manicure best master | +971508986762 | https://web.whatsapp.com/send?phone=971508986762 | https://www.instagram.com/nailsart_uae | 20 | Low | candidate |  |
| 10 | 5712 | B.Laban Al Sharjah | +971553265599 | https://web.whatsapp.com/send?phone=971553265599 | https://www.facebook.com/share/1ExdbrJDYH/ | 20 | Low | candidate |  |
| 11 | 5719 | Everyday Car Wash | +971503581033 | https://web.whatsapp.com/send?phone=971503581033 | https://www.instagram.com/every_daycarwash/ | 20 | Low | candidate |  |
| 12 | 5730 | Dr Sudarshan Bhandary | +971552020914 | https://web.whatsapp.com/send?phone=971552020914 | https://sudarshanortho.com/ | 20 | Low | candidate |  |
| 13 | 5763 | Sir Al Saha Fitness | +971556157398 | https://web.whatsapp.com/send?phone=971556157398 | https://www.instagram.com/empower_ladiesfitness/ | 25 | Low | candidate |  |
| 14 | 5765 | Taqwa Printing | +971555831676 | https://web.whatsapp.com/send?phone=971555831676 | https://taqwaprinting.com/ | 20 | Low | candidate |  |
| 15 | 5793 | Female Personal Trainer Sharjah | +971528933058 | https://web.whatsapp.com/send?phone=971528933058 | https://www.instagram.com/itmilame | 20 | Low | candidate |  |

### Batch 2 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5805 | Al Iskandariah Fish Cooking | +971561299714 | https://web.whatsapp.com/send?phone=971561299714 | https://www.facebook.com/Al-Iskandariah-Fish-Cooking-%D8%A7%D9%84%D8%A7%D8%B3%D9%83%D9%86%D8%AF%D8%B1%D9%8A%D9%87-%D9%84%D8%B7%D9%87%D9%8A-%D8%A7%D9%84%D8%A7%D8%B3%D9%85%D8%A7%D9%83-109128411646898/ | 20 | Low | candidate |  |
| 2 | 5810 | SMG - Pest Control | +971565872244 | https://web.whatsapp.com/send?phone=971565872244 | https://www.smg.ae/ | 20 | Low | candidate |  |
| 3 | 5812 | Elfarady Swimming Academy | +971588263370 | https://web.whatsapp.com/send?phone=971588263370 | https://www.instagram.com/elfarady.uae/ | 20 | Low | candidate |  |
| 4 | 5814 | Sayoojya School Of Dance | +971567625686 | https://web.whatsapp.com/send?phone=971567625686 | http://facebook.com/Sayoojyaschoolofdance/ | 20 | Low | candidate |  |
| 5 | 5815 | Al Qaim Tent | +971503853575 | https://web.whatsapp.com/send?phone=971503853575 | https://x.com/AlQaimEve](https://x.com/AlQaimEve | 20 | Low | candidate |  |
| 6 | 5816 | Kickboxing Elwardaniyeh champions sharja | +971563661460 | https://web.whatsapp.com/send?phone=971563661460 | https://www.instagram.com/elwardaniyehchampionsclub/%20https://www.tiktok.com/@elwardaniyehchampions?_t=8n7M23MhERS&_r=1 | 20 | Low | candidate |  |
| 7 | 5819 | Pet Land Veterinary Clinic | +971502911365 | https://web.whatsapp.com/send?phone=971502911365 | http://www.petlandvetclinic.com/ | 20 | Low | candidate |  |
| 8 | 5820 | Pets Veterinary Clinic | +971542459957 | https://web.whatsapp.com/send?phone=971542459957 | https://codepen.io/liam2637/full/myEXovy | 20 | Low | candidate |  |
| 9 | 5823 | Afdal Veterinary Clinic | +971585606585 | https://web.whatsapp.com/send?phone=971585606585 | http://www.afdalvets.com/ | 20 | Low | candidate |  |
| 10 | 5627 | Blue Oasis Gifts | +971525647270 | https://web.whatsapp.com/send?phone=971525647270 | https://blueoasisgifts.com/ | 80 | Medium | confirmed |  |
| 11 | 5674 | VetPulse Veterinary عيادة بيطرية | +971558342626 | https://web.whatsapp.com/send?phone=971558342626 | https://vetspulse.com/ | 70 | Medium | confirmed |  |
| 12 | 5707 | The Heritage Palace | +971509705939 | https://web.whatsapp.com/send?phone=971509705939 | https://tapstarindia.com/c/the-heritage-palace | 60 | Medium | candidate |  |
| 13 | 5708 | Al Jazira Exchange Sharjah | +971504898957 | https://web.whatsapp.com/send?phone=971504898957 | http://www.jaziraexchange.com/ | 60 | Medium | candidate |  |
| 14 | 5748 | Omar Rashid Al Ghafir | +971586490121 | https://web.whatsapp.com/send?phone=971586490121 | http://www.alghafri.ae/ | 60 | Medium | candidate |  |
| 15 | 5750 | Khalifa Al Khateri for Advocacy and Legal Consultations | +971504490370 | https://web.whatsapp.com/send?phone=971504490370 | https://khalifaadv.com/ | 60 | Medium | candidate |  |

### Batch 3 (6 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5753 | Mohamed Gawesh for Legal | +971547130032 | https://web.whatsapp.com/send?phone=971547130032 | http://www.drxlawyer.com/ | 60 | Medium | candidate |  |
| 2 | 5755 | Fahad Bin Rashed Al | +971502030839 | https://web.whatsapp.com/send?phone=971502030839 | http://www.alserkallawyer.ae/ | 60 | Medium | candidate |  |
| 3 | 5757 | Svarna Immigration Services | +971585949179 | https://web.whatsapp.com/send?phone=971585949179 | https://www.svarnaimmigration.com/ | 60 | Medium | candidate |  |
| 4 | 5771 | Noura Couture Al Falaj | +971589940070 | https://web.whatsapp.com/send?phone=971589940070 | https://www.nouracouture.com/ | 55 | Medium | candidate |  |
| 5 | 5821 | Dream Planet Fashions Design | +971547196716 | https://web.whatsapp.com/send?phone=971547196716 | http://www.dp-fashions.com/ | 55 | Medium | candidate |  |
| 6 | 5822 | Al-Kawther Vet الكوثر للأدوية | +971506860879 | https://web.whatsapp.com/send?phone=971506860879 | https://al-kawther.shop/ | 55 | Medium | candidate |  |


## Save results to disk as you go (do not skip)

A session can drop at any time: a tab closes, a connection is lost,
the agent restarts. Results that live only in the chat are lost with
it. So save each batch to disk the moment it finishes, before starting
the next batch.

- Results file: `~/workspace/ss-lead-search/ultra-marathon/tierb/verification-results/sharjah2-verification-results-2026-12-05.md`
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
A NOT ON WHATSAPP row stays Tier B: Z only, `Low {score}. WhatsApp
Web check 2026-12-05: number NOT on WhatsApp. Stays Tier B.` (V/W/X/Y/AA/AB
untouched). Every write is verified by read-back before the next batch.

## Skipped (no usable number, not checked)

None. Every lead in this doc has a usable number.

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, and no message was sent to anyone. If you stopped
early, say exactly where, and which batch and lead is next. The next
run resumes from the results file, not from scratch.

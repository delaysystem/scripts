# WhatsApp verification — hermosillo (2026-12-03)

AI-ready verification doc. Generated automatically by
`compile_verification_doc.py` from the Tier B run for hermosillo on 2026-12-03.
Do not hand-edit this file: if a lead or a step is wrong, fix the
pipeline data and regenerate it.

## What this doc is

30 Low-confidence leads and 11 Medium-confidence leads from
the hermosillo Tier B run need a live WhatsApp check before any of them can
promote to Tier A. Your job is to check every number in the batches
below on WhatsApp Web, through the BrowserOS MCP, and report the result
for each one. Nothing in this doc sends a message. Verification only.

Counts: 41 leads to check, 3 batches of up to 15,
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
| 1 | 4687 | Alpha salon | +526622124668 (mobile form +5216622124668) | https://web.whatsapp.com/send?phone=526622124668 | http://www.facebook.com/ALPHASALONHERMOSILLO/ | 35 | Low | candidate |  |
| 2 | 4698 | VG Clinic & Spa | +526622916943 (mobile form +5216622916943) | https://web.whatsapp.com/send?phone=526622916943 | https://www.facebook.com/vgclinicspa | 30 | Low | candidate |  |
| 3 | 4706 | Health and Fitness Gym Hermosillo | +526622073043 (mobile form +5216622073043) | https://web.whatsapp.com/send?phone=526622073043 | https://www.facebook.com/HFGYM/ | 35 | Low | candidate |  |
| 4 | 4707 | Beauty Station Salon | +526624532318 (mobile form +5216624532318) | https://web.whatsapp.com/send?phone=526624532318 | http://www.facebook.com/beautystationsaloncentenario | 30 | Low | candidate |  |
| 5 | 4710 | Popusas y Quesadillas El Tony | +526624454787 (mobile form +5216624454787) | https://web.whatsapp.com/send?phone=526624454787 | https://www.facebook.com/895063560539373 | 30 | Low | candidate |  |
| 6 | 4711 | Abogados LEXIN Corporativo Jurídico | +526622578022 (mobile form +5216622578022) | https://web.whatsapp.com/send?phone=526622578022 | https://www.facebook.com/ABOGADOENHERMOSILLOSONORA/?locale=es_LA | 30 | Low | candidate |  |
| 7 | 4729 | Autentti Pilates | +526621230309 (mobile form +5216621230309) | https://web.whatsapp.com/send?phone=526621230309 | https://www.facebook.com/AutenttiPilates/ | 30 | Low | candidate |  |
| 8 | 4731 | Dental Complex | +526624505547 (mobile form +5216624505547) | https://web.whatsapp.com/send?phone=526624505547 | https://www.facebook.com/OrtodonciaEspecializadaHermosillo/ | 30 | Low | candidate | Dr. Tapia |
| 9 | 4738 | Innovando Odontología Hermosillo DR. AMAYA | +526621378921 (mobile form +5216621378921) | https://web.whatsapp.com/send?phone=526621378921 | https://www.facebook.com/profile.php?id=61564189467775&mibextid=LQQJ4d | 20 | Low | candidate |  |
| 10 | 4750 | Alphabelle | +526622919717 (mobile form +5216622919717) | https://web.whatsapp.com/send?phone=526622919717 | https://www.facebook.com/alphabellemx/?view_public_for=970256139832285 | 20 | Low | candidate |  |
| 11 | 4759 | Neurofix | +526622249627 (mobile form +5216622249627) | https://web.whatsapp.com/send?phone=526622249627 | https://www.facebook.com/profile.php?id=100057308505346 | 20 | Low | candidate |  |
| 12 | 4761 | Clinica SaludH | +526621588894 (mobile form +5216621588894) | https://web.whatsapp.com/send?phone=526621588894 | http://saludh.com.mx/ | 20 | Low | candidate |  |
| 13 | 4764 | High Performance Health Center Fisioterapia Hermosillo | +526621140948 (mobile form +5216621140948) | https://web.whatsapp.com/send?phone=526621140948 | https://www.facebook.com/hpfisioterapia | 20 | Low | candidate |  |
| 14 | 4781 | Todotechos | +526622155382 (mobile form +5216622155382) | https://web.whatsapp.com/send?phone=526622155382 | http://www.todotechos.com/ | 25 | Low | candidate |  |
| 15 | 4783 | Smile By Dr. Alejandro Carrillo | +526622182881 (mobile form +5216622182881) | https://web.whatsapp.com/send?phone=526622182881 | https://www.facebook.com/SmileByDrAlejandroCarrillo/ | 30 | Low | candidate | Dr. Yo |

### Batch 2 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 4787 | Huellitas Clinica Veterinaria Estetica y Acuario | +526622203300 (mobile form +5216622203300) | https://web.whatsapp.com/send?phone=526622203300 | https://www.facebook.com/HuellitasClinicaVeterinariaEstetica | 20 | Low | candidate |  |
| 2 | 4790 | Veterinaria Animal home | +526622120101 (mobile form +5216622120101) | https://web.whatsapp.com/send?phone=526622120101 | https://www.facebook.com/animalhome.vet | 20 | Low | candidate |  |
| 3 | 4791 | Check Up Pet | +526622294157 (mobile form +5216622294157) | https://web.whatsapp.com/send?phone=526622294157 | https://www.facebook.com/Check-Up-Pet-111254290430051/ | 20 | Low | candidate |  |
| 4 | 4800 | Taller Mecanico AMC | +526623591376 (mobile form +5216623591376) | https://web.whatsapp.com/send?phone=526623591376 | https://www.facebook.com/AMC-Hermosillo-570723213333451/ | 20 | Low | candidate |  |
| 5 | 4806 | Gila Auto Imagen | +526624274456 (mobile form +5216624274456) | https://web.whatsapp.com/send?phone=526624274456 | https://www.facebook.com/share/18c1LPfSCa/ | 20 | Low | candidate |  |
| 6 | 4823 | Laque Nails and Beauty Bar | +526623510543 (mobile form +5216623510543) | https://web.whatsapp.com/send?phone=526623510543 | https://www.facebook.com/profile.php?id=100089608771266&mibextid=ZbWKwL | 20 | Low | candidate |  |
| 7 | 4824 | Techos Y Paredes | +526622107050 (mobile form +5216622107050) | https://web.whatsapp.com/send?phone=526622107050 | http://techosyparedes.mx/ | 20 | Low | candidate |  |
| 8 | 4826 | Servicio de Plomería Santa Fe | +526621505231 (mobile form +5216621505231) | https://web.whatsapp.com/send?phone=526621505231 | http://www.facebook.com/profile.php?id=61552767815671 | 20 | Low | candidate |  |
| 9 | 4829 | Super Aires | +526622182000 (mobile form +5216622182000) | https://web.whatsapp.com/send?phone=526622182000 | https://www.facebook.com/superaires/ | 20 | Low | candidate |  |
| 10 | 4833 | Restaurant Elba Hermosillo - Blvd. Kino | +526622100058 (mobile form +5216622100058) | https://web.whatsapp.com/send?phone=526622100058 | https://www.facebook.com/551492038548347 | 25 | Low | candidate |  |
| 11 | 4835 | El Rinconcito | +526623722273 (mobile form +5216623722273) | https://web.whatsapp.com/send?phone=526623722273 | https://www.facebook.com/ElRinconcitoHmo/ | 25 | Low | candidate |  |
| 12 | 4836 | Bendita Patria Café | +526623124106 (mobile form +5216623124106) | https://web.whatsapp.com/send?phone=526623124106 | http://www.facebook.com/benditapatriacafe | 25 | Low | candidate |  |
| 13 | 4840 | Café Central Hermosillo | +526621950007 (mobile form +5216621950007) | https://web.whatsapp.com/send?phone=526621950007 | https://www.facebook.com/Caf%C3%A9-Central-Hermosillo-2264544070448697/ | 20 | Low | candidate |  |
| 14 | 4842 | Club de Nutricion Nidra | +526624243037 (mobile form +5216624243037) | https://web.whatsapp.com/send?phone=526624243037 | https://www.facebook.com/SNACKBARTT?mibextid=ZbWKwL | 20 | Low | candidate |  |
| 15 | 4843 | La ventanita azul | +526622994971 (mobile form +5216622994971) | https://web.whatsapp.com/send?phone=526622994971 | http://www.facebook.com/laventanitaazul/ | 20 | Low | candidate |  |

### Batch 3 (11 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 4689 | Dentista en Hermosillo | +526623800291 (mobile form +5216623800291) | https://web.whatsapp.com/send?phone=526623800291 | https://dreluani.com/ | 80 | Medium | confirmed | Dr. Ir |
| 2 | 4721 | Boulder Grid | +526623698663 (mobile form +5216623698663) | https://web.whatsapp.com/send?phone=526623698663 | https://bouldergrid.com/ | 65 | Medium | candidate |  |
| 3 | 4725 | Dr. Jaime Garcia Moreno | +526623014753 (mobile form +5216623014753) | https://web.whatsapp.com/send?phone=526623014753 | http://drjaimegarcia.com/ | 65 | Medium | candidate | Dr. Moreno |
| 4 | 4741 | Apaleados de Manina | +526621519589 (mobile form +5216621519589) | https://web.whatsapp.com/send?phone=526621519589 | https://www.instagram.com/losapaleadosdemanina | 60 | Medium | candidate |  |
| 5 | 4744 | Dental clinic Dentallis | +526621942338 (mobile form +5216621942338) | https://web.whatsapp.com/send?phone=526621942338 | https://www.instagram.com/clinicadentallis/ | 60 | Medium | candidate |  |
| 6 | 4755 | Dental Artistics | +526622170207 (mobile form +5216622170207) | https://web.whatsapp.com/send?phone=526622170207 | https://instagram.com/dental.artistics?igshid=MzRlODBiNWFlZA%3D%3D | 60 | Medium | candidate |  |
| 7 | 4772 | Notaria 4 Hermosillo | +526622620471 (mobile form +5216622620471) | https://web.whatsapp.com/send?phone=526622620471 | http://www.notariapublica4.mx/ | 60 | Medium | candidate |  |
| 8 | 4802 | Car Care Hermosillo | +526621372905 (mobile form +5216621372905) | https://web.whatsapp.com/send?phone=526621372905 | http://www.carcare.mx/ | 55 | Medium | candidate |  |
| 9 | 4821 | French Nails Bar | +526621406006 (mobile form +5216621406006) | https://web.whatsapp.com/send?phone=526621406006 | https://www.instagram.com/frenchnailsbar/ | 55 | Medium | candidate |  |
| 10 | 4828 | Corral Confort en Clima | +526622135999 (mobile form +5216622135999) | https://web.whatsapp.com/send?phone=526622135999 | http://www.york.com/ | 55 | Medium | candidate |  |
| 11 | 4841 | Duppe Café | +526623511545 (mobile form +5216623511545) | https://web.whatsapp.com/send?phone=526623511545 | http://instagram.com/duppecafe | 50 | Medium | candidate |  |


## Save results to disk as you go (do not skip)

A session can drop at any time: a tab closes, a connection is lost,
the agent restarts. Results that live only in the chat are lost with
it. So save each batch to disk the moment it finishes, before starting
the next batch.

- Results file: `~/workspace/ss-lead-search/ultra-marathon/tierb/verification-results/hermosillo-verification-results-2026-12-03.md`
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
to Tier A by live WhatsApp Web check 2026-12-03: number confirmed on
WhatsApp. No AI chatbot found by scripted gap check.` (plus any name or
area-code flag), AA `2026-12-03`, AB keeps the existing WhatsApp number.
A NOT ON WHATSAPP row stays Tier B: Z only, `Low {score}. WhatsApp
Web check 2026-12-03: number NOT on WhatsApp. Stays Tier B.` (V/W/X/Y/AA/AB
untouched). Every write is verified by read-back before the next batch.

## Skipped (no usable number, not checked)

None. Every lead in this doc has a usable number.

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, and no message was sent to anyone. If you stopped
early, say exactly where, and which batch and lead is next. The next
run resumes from the results file, not from scratch.

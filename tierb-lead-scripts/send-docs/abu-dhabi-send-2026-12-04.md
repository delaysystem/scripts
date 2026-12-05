# WhatsApp send — abu-dhabi (2026-12-04)

AI-ready send doc. Generated automatically by
`compile_send_doc.py` from the CRM sheet on 2026-12-04. Do not hand-edit
this file: if a lead or a draft is wrong, fix the CRM row and
regenerate it.

## What this doc is

91 Tier A WhatsApp leads from abu-dhabi are verified, not
contacted, and have a draft in column Q. Your job is to send each one
its WhatsApp message, with the draft exactly as written, through the
BrowserOS MCP, and report the result for each one. Nothing in this doc
sends a message to anyone not listed below, and nothing sends a draft
that is not in the table.

Counts: 91 leads to send, 7 batches of up to 15,
1 skipped (listed at the end).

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
- **Write in column Z:** `2026-12-04: AI agent detected (website); draft deleted, not sent. Removed from send queue.` Replace `(website)` with `(WhatsApp)` when the detection came from the WhatsApp chat.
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
     Record NOT ON WHATSAPP in the results file, write in column Z: `2026-12-04: WhatsApp Web check: number no longer on WhatsApp. Stays Tier B.` Leave T and V untouched, and move on.
   - If a chat window opens, continue.
4. Click the message box, type the draft EXACTLY as written in the
   table (every word, every comma), and press Enter ONCE.
5. Call `take_snapshot` and confirm the draft text is visible as a
   sent message in the chat. If it is not visible, record FAILED with
   the reason and move on; do not press Enter again.
6. Save the result to the results file immediately (see below),
   before opening the next lead.

## Batches

### Batch 1 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Draft (send exactly as written) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 4985 | Chocolala Al Muroor Abu | +97126506696 | https://web.whatsapp.com/send?phone=97126506696 | http://www.chocolala.ae/ | 85 | Hi team at Chocolala Al Muroor Abu, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, menu, location, directions, cancels in natural language, sends reminders, books the table on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a table? Maximo |
| 2 | 5034 | Okapi Travel and Tourism | +971502340807 | https://web.whatsapp.com/send?phone=971502340807 | https://www.okapitravelandtourism.com/ | 80 | Hi Okapi Travel and Tourism, your site books visits, but you don't have an AI assistant. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 3 | 5035 | Emirates Advocates and Legal | +971567769861 | https://web.whatsapp.com/send?phone=971567769861 | http://www.emiratesadvocates.com/ | 80 | Hi team at Emirates Advocates and Legal, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, consultation, divorce, prices, cancels in natural language, sends reminders, books the consultation on the spot. Want me to send a 45-second clip of the assistant booking a consultation? Maximo |
| 4 | 5053 | Bellebay Ladies Salon | +971544606675 | https://web.whatsapp.com/send?phone=971544606675 | https://bellebaysalon.my.canva.site/ | 80 | Hi team at Bellebay Ladies Salon, your site books appointments, but you don't have an AI assistant. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 5 | 5059 | Impala Salon | +971554360146 | https://web.whatsapp.com/send?phone=971554360146 | http://twitter.com/Impala_Salon# | 75 | Hi team at Impala Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 6 | 5073 | Nails Hair Master Ladies | +971561408662 | https://web.whatsapp.com/send?phone=971561408662 | https://www.nailshairmaster.com/ | 75 | Hi Nails Hair Master Ladies, your site books appointments, but you don't have an AI assistant. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, haircut, manicure, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 7 | 5081 | Appolonia Dentistry for Children | +9718007600 | https://web.whatsapp.com/send?phone=9718007600 | https://appolonia.ae/ | 75 | Hi Appolonia Dentistry for Children, your site books visits, but you don't have an AI assistant. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, orthodontics, braces, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 8 | 5100 | Ruqiya Mobile Phones Shop | +971545489199 | https://web.whatsapp.com/send?phone=971545489199 | https://www.facebook.com/Ruqiya.Mobile/ | 70 | Hi team at Ruqiya Mobile Phones Shop, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 9 | 5104 | Cold Comfort Buildings Maintenance | +971562455620 | https://web.whatsapp.com/send?phone=971562455620 | https://coldcomfort61.carrd.co/ | 70 | Hi team at Cold Comfort Buildings Maintenance, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, cleaning, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 10 | 5129 | Dr. Sahar Al Musleh | +971508180327 | https://web.whatsapp.com/send?phone=971508180327 | https://www.instagram.com/drsahar1/ | 65 | Hi Dr. Musleh, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 11 | 5131 | Abu Dhabi Rent Car | +971506434207 | https://web.whatsapp.com/send?phone=971506434207 | https://adrentcar.com/ | 65 | Hi team at Abu Dhabi Rent Car, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 12 | 5132 | Hazem Auto Repair | +971506216295 | https://web.whatsapp.com/send?phone=971506216295 | https://hazemautorepair.ae/ | 65 | Hi team at Hazem Auto Repair, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 13 | 5139 | Manama Opticals | +971562355227 | https://web.whatsapp.com/send?phone=971562355227 | https://www.instagram.com/manamaopticals?igsh=bTFwaWF2ZmFwMGl1&mibextid=LQQJ4d | 65 | Hi team at Manama Opticals, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 14 | 5147 | Waleed Alseiari For Legal | +971561660060 | https://web.whatsapp.com/send?phone=971561660060 | https://wks.ae/ | 65 | Hi team at Waleed Alseiari For Legal, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, consultation, prices, cancels in natural language, sends reminders, books the consultation on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a consultation? Maximo |
| 15 | 5154 | Mingyu Beauty Ladies Salon | +971564557563 | https://web.whatsapp.com/send?phone=971564557563 | https://www.facebook.com/ming.yu.98892 | 60 | Hi team at Mingyu Beauty Ladies Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |

### Batch 2 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Draft (send exactly as written) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5157 | Cool Time Salon | +971501387479 | https://web.whatsapp.com/send?phone=971501387479 | http://www.facebook.com/cootimesalon/ | 60 | Hi team at Cool Time Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 2 | 5158 | Castle Pets' Center | +971556225515 | https://web.whatsapp.com/send?phone=971556225515 | http://castlepetscenter.com/ | 60 | Hi team at Castle Pets' Center, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 3 | 5159 | Henna Artist in Abu | +971547687316 | https://web.whatsapp.com/send?phone=971547687316 | https://www.instagram.com/scribble_henna?igsh=eGMxYmltaHoxYXoy | 60 | Hi team at Henna Artist in Abu, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 4 | 5161 | Healthy Folks Medical Center | +971503842071 | https://web.whatsapp.com/send?phone=971503842071 | http://hfmc.ae/ | 60 | Hi team at Healthy Folks Medical Center, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 5 | 5162 | Al Dana Medical | +971585815600 | https://web.whatsapp.com/send?phone=971585815600 | http://www.indusdentalcenter.ae/ | 60 | Hi team at Al Dana Medical, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 6 | 5164 | ALEX VETERINARY Clinic | +971525230341 | https://web.whatsapp.com/send?phone=971525230341 | https://www.facebook.com/profile.php?id=61561326865111 | 60 | Hi team at ALEX VETERINARY Clinic, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 7 | 5165 | BeauTyka Beauty Salon | +971561681261 | https://web.whatsapp.com/send?phone=971561681261 | https://www.instagram.com/beautyka.uae/ | 60 | Hi team at BeauTyka Beauty Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 8 | 5167 | Abu Dhabi Mussafah Auto | +971559237500 | https://web.whatsapp.com/send?phone=971559237500 | https://www.facebook.com/share/17rCDw6gEp/ | 60 | Hi team at Abu Dhabi Mussafah Auto, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 9 | 5169 | Estilo Beauty Center | +971568859266 | https://web.whatsapp.com/send?phone=971568859266 | https://www.facebook.com/profile.php?id=61585204860077 | 60 | Hi team at Estilo Beauty Center, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 10 | 5171 | Riders Hub bicycles | +971542551360 | https://web.whatsapp.com/send?phone=971542551360 | https://www.instagram.com/riders_hub_bicycles?igsh=MXhmaWlnNHJzcWJ0aA%3D%3D | 60 | Hi team at Riders Hub bicycles, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 11 | 5179 | Glamour's Touch Ladies Salon | +971501819004 | https://web.whatsapp.com/send?phone=971501819004 | https://www.instagram.com/glamourstouchs?igsh=MXAxdmFkZnMwcjRraQ%3D%3D | 60 | Hi team at Glamour's Touch Ladies Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 12 | 5180 | Icon Clinic | +971501204012 | https://web.whatsapp.com/send?phone=971501204012 | https://www.iconclinic.ae/ | 60 | Hi team at Icon Clinic, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 13 | 5193 | Fakharah w Nar | +971521236006 | https://web.whatsapp.com/send?phone=971521236006 | https://instagram.com/fakharah_w_nar?igshid=YmMyMTA2M2Y%3D | 60 | Hi team at Fakharah w Nar, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 14 | 5194 | Samaha Legal Consultants | +971544422260 | https://web.whatsapp.com/send?phone=971544422260 | https://samaha-group.com/ | 60 | Hi team at Samaha Legal Consultants, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Want me to send a 45-second clip of the assistant booking a consultation? Maximo |
| 15 | 5195 | Istishara Legal Consultancy | +971505383823 | https://web.whatsapp.com/send?phone=971505383823 | https://istishara.ae/ | 60 | Hi team at Istishara Legal Consultancy, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a consultation? Maximo |

### Batch 3 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Draft (send exactly as written) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5196 | Aliaa Saeed Alebri Lawyers | +971561665333 | https://web.whatsapp.com/send?phone=971561665333 | http://asalawfirm.co/ | 60 | Hi team at Aliaa Saeed Alebri Lawyers, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Want me to send a 45-second clip of the assistant booking a consultation? Maximo |
| 2 | 5198 | Senora Ladies Gym | +971503141068 | https://web.whatsapp.com/send?phone=971503141068 | https://www.instagram.com/senora_fitness/ | 60 | Hi team at Senora Ladies Gym, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 3 | 5204 | Dr. Katarina Zivec | +971504571527 | https://web.whatsapp.com/send?phone=971504571527 | https://plasticsurgeryinabudhabi.com/ | 60 | Hi Dr. Zivec, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 4 | 5206 | Ann's Electrolysis Center | +971523439524 | https://web.whatsapp.com/send?phone=971523439524 | https://www.annselectrolysiscenter.com/ | 60 | Hi team at Ann's Electrolysis Center, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 5 | 5207 | Luxury Henna Abu Dhabi | +971562774679 | https://web.whatsapp.com/send?phone=971562774679 | https://www.instagram.com/__luxury_henna__ | 60 | Hi team at Luxury Henna Abu Dhabi, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 6 | 5208 | Natalia Beauty Center | +971529348622 | https://web.whatsapp.com/send?phone=971529348622 | https://www.facebook.com/profile.php?id=100095474620493 | 60 | Hi team at Natalia Beauty Center, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 7 | 5212 | Aqua Flora Animals Trading | +971501766759 | https://web.whatsapp.com/send?phone=971501766759 | https://www.facebook.com/share/1AyaoFgjLj/?mibextid=wwXIfr | 60 | Hi team at Aqua Flora Animals Trading, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 8 | 5213 | M&J Designcrafts | +971544879846 | https://web.whatsapp.com/send?phone=971544879846 | https://www.instagram.com/jn.signatureprints?igsh=MXg5Y3drcGhta2I0MA%3D%3D&utm_source=qr | 60 | Hi team at M&J Designcrafts, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 9 | 5214 | Biram | +971505050023 | https://web.whatsapp.com/send?phone=971505050023 | https://www.instagram.com/biram.ae?igsh=ZmdodG4zZHR2cTdy | 60 | Hi team at Biram, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 10 | 5219 | Elegant Edge Ladies Salon | +971507889407 | https://web.whatsapp.com/send?phone=971507889407 | https://www.instagram.com/elegantedgeladiessalon/ | 60 | Hi team at Elegant Edge Ladies Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 11 | 5226 | HealthHub | +971562011436 | https://web.whatsapp.com/send?phone=971562011436 | http://healthhub.ae/ | 60 | Hi team at HealthHub, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 12 | 5228 | Beauty Clinic | +971568707862 | https://web.whatsapp.com/send?phone=971568707862 | https://www.instagram.com/beauty_clinic_ad | 60 | Hi team at Beauty Clinic, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 13 | 5232 | Nawal Al Zaabi | +971502277704 | https://web.whatsapp.com/send?phone=971502277704 | https://nawalalzaabi.ae/ | 60 | Hi team at Nawal Al Zaabi, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a consultation? Maximo |
| 14 | 5233 | Fatema Hasan Alshehhi Advocates | +971522222824 | https://web.whatsapp.com/send?phone=971522222824 | https://fhsadvo.com/ | 60 | Hi team at Fatema Hasan Alshehhi Advocates, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Want me to send a 45-second clip of the assistant booking a consultation? Maximo |
| 15 | 5234 | Laila AlJneibi Lawyers | +971506697033 | https://web.whatsapp.com/send?phone=971506697033 | http://www.ljlawyers.ae/ | 60 | Hi team at Laila AlJneibi Lawyers, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a consultation? Maximo |

### Batch 4 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Draft (send exactly as written) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5236 | Anisah Mohammed Nasser Law | +971507411717 | https://web.whatsapp.com/send?phone=971507411717 | http://www.amn-law.com/ | 60 | Hi team at Anisah Mohammed Nasser Law, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a consultation? Maximo |
| 2 | 5240 | Abdulhakim Al Khaleeji Advocates | +971559592233 | https://web.whatsapp.com/send?phone=971559592233 | https://khlaifilawyer.com/lawyer/authentication/login | 60 | Hi team at Abdulhakim Al Khaleeji Advocates, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a consultation? Maximo |
| 3 | 5243 | Alanoud Mohamed Saleh AlBriki | +971502368383 | https://web.whatsapp.com/send?phone=971502368383 | https://alanoud.ae/ar/ | 60 | Hi team at Alanoud Mohamed Saleh AlBriki, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the consultation on the spot. Want me to send a 45-second clip of the assistant booking a consultation? Maximo |
| 4 | 5250 | Pro Handsome Mens Salon | +971567833966 | https://web.whatsapp.com/send?phone=971567833966 | https://www.facebook.com/profile.php?id=61559076329793&mibextid=ZbWKwL | 60 | Hi team at Pro Handsome Mens Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 5 | 5251 | Verge Clinic Dental | +971558807788 | https://web.whatsapp.com/send?phone=971558807788 | https://www.thevergeclinic.com/ | 60 | Hi team at Verge Clinic Dental, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 6 | 5252 | Different Aesthetic Clinic | +971585192533 | https://web.whatsapp.com/send?phone=971585192533 | https://n1313175.alteg.io/ | 60 | Hi team at Different Aesthetic Clinic, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 7 | 5253 | Level Up Russian beauty | +971509398820 | https://web.whatsapp.com/send?phone=971509398820 | https://www.instagram.com/levelup__abudhabi/ | 60 | Hi team at Level Up Russian beauty, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 8 | 5255 | Saal Style Beauty Salon | +971503148000 | https://web.whatsapp.com/send?phone=971503148000 | https://www.instagram.com/saalstyle?igsh=MXVlaGhpMjUyemhuYg%3D%3D&igsi=MXVlaGhpMjUyemhuYg%3D%3D | 60 | Hi team at Saal Style Beauty Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 9 | 5256 | Eyelash Extensions | +971545122559 | https://web.whatsapp.com/send?phone=971545122559 | https://instagram.com/lashesdonaa?r=nametag | 60 | Hi team at Eyelash Extensions, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 10 | 5257 | Hair Space | +971565415541 | https://web.whatsapp.com/send?phone=971565415541 | https://www.instagram.com/hair_spacesalon?igsh=cTI3aWdyMmJvMGFp | 60 | Hi team at Hair Space, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 11 | 5258 | Excellent Ladies Salon | +971548883008 | https://web.whatsapp.com/send?phone=971548883008 | https://www.instagram.com/excellent_ladies_salon_ad?igsh=M3Q0OWt6ZzlkY3px | 60 | Hi team at Excellent Ladies Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 12 | 5267 | Hairaholic salon | +971502492327 | https://web.whatsapp.com/send?phone=971502492327 | http://www.hairaholic.net/ | 55 | Hi team at Hairaholic salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 13 | 5273 | Al khalidiya vet clinic | +971553897593 | https://web.whatsapp.com/send?phone=971553897593 | https://www.petfriendsgroups.com/index.html | 55 | Hi team at Al khalidiya vet clinic, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 14 | 5277 | Road Prince Car Battery | +971503949390 | https://web.whatsapp.com/send?phone=971503949390 | https://www.roadprincecarbattery.com/ | 55 | Hi team at Road Prince Car Battery, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 15 | 5288 | Arab Veavers Carpet | +971504409415 | https://web.whatsapp.com/send?phone=971504409415 | http://www.instgram.com/arabweaverscarpet | 55 | Hi team at Arab Veavers Carpet, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |

### Batch 5 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Draft (send exactly as written) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5293 | Hulk Gym هولك جيم | +971501341924 | https://web.whatsapp.com/send?phone=971501341924 | http://hulk-gym.com/ | 55 | Hi team at Hulk Gym هولك جيم, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the session on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a session? Maximo |
| 2 | 5300 | Car Recovery Abu Dhabi | +971568654875 | https://web.whatsapp.com/send?phone=971568654875 | https://carrecoveryabudhabi.online/ | 55 | Hi team at Car Recovery Abu Dhabi, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 3 | 5312 | Oh My Grill | +971502202304 | https://web.whatsapp.com/send?phone=971502202304 | https://www.google.com/maps/place/Oh+My+Grill/@24.4714928,54.3450443,17z/data=!3m1!4b1!4m6!3m5!1s0x3e5e67c460680179:0x79c3df6060fdbac4!8m2!3d24.4714928!4d54.3476192!16s%2Fg%2F11tjl93zfc?entry=ttu | 55 | Hi team at Oh My Grill, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, menu, location, directions, cancels in natural language, sends reminders, books the table on the spot. Want me to send a 45-second clip of the assistant booking a table? Maximo |
| 4 | 5315 | Mammu Tea | +971559955734 | https://web.whatsapp.com/send?phone=971559955734 | https://www.facebook.com/profile.php?id=100057491288632&mibextid=LQQJ4d | 55 | Hi team at Mammu Tea, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, menu, location, directions, cancels in natural language, sends reminders, books the table on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a table? Maximo |
| 5 | 5316 | Shawarma Alagha | +971542068807 | https://web.whatsapp.com/send?phone=971542068807 | https://instagram.com/shawerma_alagha?igshid=OGQ5ZDc2ODk2ZA%3D%3D | 55 | Hi team at Shawarma Alagha, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, menu, location, directions, cancels in natural language, sends reminders, books the table on the spot. Want me to send a 45-second clip of the assistant booking a table? Maximo |
| 6 | 5326 | Abu Dhabi Cruise Terminal | +971502081700 | https://web.whatsapp.com/send?phone=971502081700 | http://csc2025.redfilo.com/ | 55 | Hi team at Abu Dhabi Cruise Terminal, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 7 | 5328 | AquaMania | +971562056566 | https://web.whatsapp.com/send?phone=971562056566 | https://www.instagram.com/aquamania_abudhabi/ | 55 | Hi team at AquaMania, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the session on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a session? Maximo |
| 8 | 5331 | Dream Dance Studio Abu | +971504343661 | https://web.whatsapp.com/send?phone=971504343661 | https://www.facebook.com/Dream-Dance-Studio-Abudhabi-103343431387286 | 55 | Hi team at Dream Dance Studio Abu, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the session on the spot. Want me to send a 45-second clip of the assistant booking a session? Maximo |
| 9 | 5333 | العيادة الإيرلندية البيطرية Irish | +971506431680 | https://web.whatsapp.com/send?phone=971506431680 | https://irishvetclinic.com/ | 55 | Hi team at العيادة الإيرلندية البيطرية Irish, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 10 | 5336 | Mankind Gentlemen Barbershop | +971561172621 | https://web.whatsapp.com/send?phone=971561172621 | https://www.mankindbarbershop.ae/ | 55 | Hi team at Mankind Gentlemen Barbershop, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 11 | 5343 | Retro Marina Gents Salon | +971565958678 | https://web.whatsapp.com/send?phone=971565958678 | http://www.retromarina.com/ | 55 | Hi team at Retro Marina Gents Salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 12 | 5349 | Vista gents saloon | +971582614456 | https://web.whatsapp.com/send?phone=971582614456 | https://66d03cf2bb7ca.site123.me/ | 55 | Hi team at Vista gents saloon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 13 | 5353 | White Angel Centre | +971552325467 | https://web.whatsapp.com/send?phone=971552325467 |  | 55 | Hi team at White Angel Centre, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 14 | 5365 | Top Touch Gents salon | +971568334333 | https://web.whatsapp.com/send?phone=971568334333 | https://toptouchspa.com/ | 55 | Hi team at Top Touch Gents salon, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 15 | 5369 | Mukbang Shows Restaurant Korean | +971501589433 | https://web.whatsapp.com/send?phone=971501589433 | https://mukbangshow.ae/korean-restaurant-abu-dhabi-mukbang-muroor/ | 50 | Hi team at Mukbang Shows Restaurant Korean, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, menu, location, directions, cancels in natural language, sends reminders, books the table on the spot. Want me to send a 45-second clip of the assistant booking a table? Maximo |

### Batch 6 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Draft (send exactly as written) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5376 | Abu Dhabi Pilates | +971504092971 | https://web.whatsapp.com/send?phone=971504092971 | http://www.abudhabipilates.com/ | 50 | Hi team at Abu Dhabi Pilates, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the session on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a session? Maximo |
| 2 | 5379 | Amal Sweets | +971568210006 | https://web.whatsapp.com/send?phone=971568210006 | http://www.amalsweets.com/ | 50 | Hi team at Amal Sweets, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, menu, location, directions, cancels in natural language, sends reminders, books the table on the spot. Want me to send a 45-second clip of the assistant booking a table? Maximo |
| 3 | 5431 | Exotic Car Care Abu | +971586095249 | https://web.whatsapp.com/send?phone=971586095249 | https://exoticcarcare.ae/ | 75 | Hi team at Exotic Car Care Abu, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 4 | 5451 | Tasleeh Tactical | +97125555303 | https://web.whatsapp.com/send?phone=97125555303 | http://www.tasleehonlinestore.com/ | 70 | Hi team at Tasleeh Tactical, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the session on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a session? Maximo |
| 5 | 5452 | Besbas Restaurant | +971502802020 | https://web.whatsapp.com/send?phone=971502802020 | http://www.besbasrestaurant.com/ | 65 | Hi team at Besbas Restaurant, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, menu, location, directions, cancels in natural language, sends reminders, books the table on the spot. Want me to send a 45-second clip of the assistant booking a table? Maximo |
| 6 | 5454 | Gulf Nursery | +971544424231 | https://web.whatsapp.com/send?phone=971544424231 | https://www.instagram.com/gulf_nursery/?hl=ar | 65 | Hi team at Gulf Nursery, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |
| 7 | 5460 | Smoke & Grill Nook | +971502202157 | https://web.whatsapp.com/send?phone=971502202157 | https://www.facebook.com/smokeandgrillnook | 65 | Hi team at Smoke & Grill Nook, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 8 | 5465 | Raxi henna and beauty | +971505312305 | https://web.whatsapp.com/send?phone=971505312305 | https://instagram.com/raxihennabeauty | 60 | Hi team at Raxi henna and beauty, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 9 | 5467 | Kids Dentist | +971545567296 | https://web.whatsapp.com/send?phone=971545567296 | http://www.kidsdentistuae.com/ | 60 | Hi team at Kids Dentist, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 10 | 5471 | Tajmeel Clinic | +971800825 | https://web.whatsapp.com/send?phone=971800825 | https://tajmeel.ae/shahama/ | 60 | Hi team at Tajmeel Clinic, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Reply YES and I'll send a 45-second clip of the assistant booking a visit? Maximo |
| 11 | 5474 | Car Wash Home Service | +971566976519 | https://web.whatsapp.com/send?phone=971566976519 | https://www.instagram.com/carwashhomeservice9/ | 60 | Hi team at Car Wash Home Service, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 12 | 5475 | Zahrat Al Batul Ladies | +971551259777 | https://web.whatsapp.com/send?phone=971551259777 | https://www.facebook.com/Zahrat-Al-Batul-Beauty-Center-107536681977145/ | 60 | Hi team at Zahrat Al Batul Ladies, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 13 | 5476 | Orient Magic Beauty Center | +971528677022 | https://web.whatsapp.com/send?phone=971528677022 | https://www.instagram.com/orientmagic_?igsh=MWN3eWI1cjd0Z21mMw%3D%3D | 60 | Hi team at Orient Magic Beauty Center, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |
| 14 | 5477 | Royal Nails Beauty Lounge | +971503570806 | https://web.whatsapp.com/send?phone=971503570806 | https://www.instagram.com/royalnailsbeautylounge.ae/ | 60 | Hi team at Royal Nails Beauty Lounge, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Want me to send a 45-second clip of the assistant booking an appointment? Maximo |
| 15 | 5478 | Sapna SR Ladies beauty | +971509458173 | https://web.whatsapp.com/send?phone=971509458173 | https://www.instagram.com/p/DMSU__chBbs/?igsh=MTViN2lpOHA2MzJqcw%3D%3D | 60 | Hi team at Sapna SR Ladies beauty, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the appointment on the spot. Reply YES and I'll send a 45-second clip of the assistant booking an appointment? Maximo |

### Batch 7 (1 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Draft (send exactly as written) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5490 | Softex IT Solutions | +971555435858 | https://web.whatsapp.com/send?phone=971555435858 | http://www.softexitsolutions.com/ | 60 | Hi team at Softex IT Solutions, you don't have an AI assistant on your WhatsApp. I am Maximo, an engineer in Mexicali. I build you an AI assistant that works 24/7, answers hours, location, services, prices, cancels in natural language, sends reminders, books the visit on the spot. Want me to send a 45-second clip of the assistant booking a visit? Maximo |


## Save results to disk as you go (do not skip)

A session can drop at any time: a tab closes, a connection is lost,
the agent restarts. Results that live only in the chat are lost with
it. So save each batch to disk the moment it finishes, before starting
the next batch.

- Results file: `~/workspace/ss-lead-search/ultra-marathon/tierb/verification-results/abu-dhabi-send-results-2026-12-04.md`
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

- A SENT row: T `Contacted`, AA `2026-12-04`. Z untouched (it already
  says how the number was verified). Every write is verified by
  read-back before the next batch.
- A DELETED AI AGENT row: Q cleared (empty), Z `2026-12-04: AI agent
  detected (website); draft deleted, not sent. Removed from send
  queue.` (or `(WhatsApp)` when the detection came from the chat).
  T stays `Not Contacted`, V stays `Verified`.
- A NOT ON WHATSAPP row: Z `2026-12-04: WhatsApp Web check: number no longer on WhatsApp. Stays Tier B.` T and V untouched.
- A FAILED row: no CRM change in this run. Note the reason in the
  report; it is retried only on Joe's say-so.

## Skipped (not in the send list)

| CRM row | Business | Reason |
| --- | --- | --- |
| 1103 | Thomas Dental Centre | phone not in international format (no + country code): 056 540 4950 |

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, every SENT message was confirmed visible in its
chat, and no message was sent to a lead with a detected AI agent or
to anyone not in this doc. If you stopped early, say exactly where,
and which batch and lead is next. The next run resumes from the
results file, not from scratch.

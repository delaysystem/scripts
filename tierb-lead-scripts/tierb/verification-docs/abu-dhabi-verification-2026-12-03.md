# WhatsApp verification — abu-dhabi (2026-12-03)

AI-ready verification doc. Generated automatically by
`compile_verification_doc.py` from the Tier B run for abu-dhabi on 2026-12-03.
Do not hand-edit this file: if a lead or a step is wrong, fix the
pipeline data and regenerate it.

## What this doc is

65 Low-confidence leads and 42 Medium-confidence leads from
the abu-dhabi Tier B run need a live WhatsApp check before any of them can
promote to Tier A. Your job is to check every number in the batches
below on WhatsApp Web, through the BrowserOS MCP, and report the result
for each one. Nothing in this doc sends a message. Verification only.

Counts: 107 leads to check, 8 batches of up to 15,
2 skipped (no usable number, listed at the end).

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
| 1 | 5059 | Impala Salon | +971554360146 | https://web.whatsapp.com/send?phone=971554360146 | http://twitter.com/Impala_Salon# | 30 | Low | candidate |  |
| 2 | 5100 | Ruqiya Mobile Phones Shop | +971545489199 | https://web.whatsapp.com/send?phone=971545489199 | https://www.facebook.com/Ruqiya.Mobile/ | 30 | Low | candidate |  |
| 3 | 5129 | Dr. Sahar Al Musleh | +971508180327 | https://web.whatsapp.com/send?phone=971508180327 | https://www.instagram.com/drsahar1/ | 25 | Low | candidate | Dr. Musleh |
| 4 | 5139 | Manama Opticals | +971562355227 | https://web.whatsapp.com/send?phone=971562355227 | https://www.instagram.com/manamaopticals?igsh=bTFwaWF2ZmFwMGl1&mibextid=LQQJ4d | 20 | Low | candidate |  |
| 5 | 5141 | Aetrex | +971558084464 | https://web.whatsapp.com/send?phone=971558084464 | https://www.aetrex.com/ | 20 | Low | candidate |  |
| 6 | 5154 | Mingyu Beauty Ladies Salon | +971564557563 | https://web.whatsapp.com/send?phone=971564557563 | https://www.facebook.com/ming.yu.98892 | 25 | Low | candidate |  |
| 7 | 5157 | Cool Time Salon | +971501387479 | https://web.whatsapp.com/send?phone=971501387479 | http://www.facebook.com/cootimesalon/ | 25 | Low | candidate |  |
| 8 | 5159 | Henna Artist in Abu | +971547687316 | https://web.whatsapp.com/send?phone=971547687316 | https://www.instagram.com/scribble_henna?igsh=eGMxYmltaHoxYXoy | 20 | Low | candidate |  |
| 9 | 5161 | Healthy Folks Medical Center | +971503842071 | https://web.whatsapp.com/send?phone=971503842071 | http://hfmc.ae/ | 20 | Low | candidate |  |
| 10 | 5162 | Al Dana Medical | +971585815600 | https://web.whatsapp.com/send?phone=971585815600 | http://www.indusdentalcenter.ae/ | 20 | Low | candidate |  |
| 11 | 5164 | ALEX VETERINARY Clinic | +971525230341 | https://web.whatsapp.com/send?phone=971525230341 | https://www.facebook.com/profile.php?id=61561326865111 | 20 | Low | confirmed |  |
| 12 | 5165 | BeauTyka Beauty Salon | +971561681261 | https://web.whatsapp.com/send?phone=971561681261 | https://www.instagram.com/beautyka.uae/ | 20 | Low | candidate |  |
| 13 | 5167 | Abu Dhabi Mussafah Auto | +971559237500 | https://web.whatsapp.com/send?phone=971559237500 | https://www.facebook.com/share/17rCDw6gEp/ | 20 | Low | candidate |  |
| 14 | 5169 | Estilo Beauty Center | +971568859266 | https://web.whatsapp.com/send?phone=971568859266 | https://www.facebook.com/profile.php?id=61585204860077 | 20 | Low | candidate |  |
| 15 | 5171 | Riders Hub bicycles | +971542551360 | https://web.whatsapp.com/send?phone=971542551360 | https://www.instagram.com/riders_hub_bicycles?igsh=MXhmaWlnNHJzcWJ0aA%3D%3D | 20 | Low | candidate |  |

### Batch 2 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5179 | Glamour's Touch Ladies Salon | +971501819004 | https://web.whatsapp.com/send?phone=971501819004 | https://www.instagram.com/glamourstouchs?igsh=MXAxdmFkZnMwcjRraQ%3D%3D | 20 | Low | candidate |  |
| 2 | 5180 | Icon Clinic | +971501204012 | https://web.whatsapp.com/send?phone=971501204012 | https://www.iconclinic.ae/ | 20 | Low | candidate |  |
| 3 | 5183 | Pet Paws | +971544445985 | https://web.whatsapp.com/send?phone=971544445985 | https://www.instagram.com/p/CAeORjrAjNE/?igshid=1qkutfym51pzm | 20 | Low | candidate |  |
| 4 | 5193 | Fakharah w Nar | +971521236006 | https://web.whatsapp.com/send?phone=971521236006 | https://instagram.com/fakharah_w_nar?igshid=YmMyMTA2M2Y%3D | 20 | Low | candidate |  |
| 5 | 5194 | Samaha Legal Consultants | +971544422260 | https://web.whatsapp.com/send?phone=971544422260 | https://samaha-group.com/ | 20 | Low | candidate |  |
| 6 | 5196 | Aliaa Saeed Alebri Lawyers | +971561665333 | https://web.whatsapp.com/send?phone=971561665333 | http://asalawfirm.co/ | 20 | Low | candidate |  |
| 7 | 5198 | Senora Ladies Gym | +971503141068 | https://web.whatsapp.com/send?phone=971503141068 | https://www.instagram.com/senora_fitness/ | 20 | Low | candidate |  |
| 8 | 5204 | Dr. Katarina Zivec | +971504571527 | https://web.whatsapp.com/send?phone=971504571527 | https://plasticsurgeryinabudhabi.com/ | 25 | Low | candidate | Dr. Zivec |
| 9 | 5207 | Luxury Henna Abu Dhabi | +971562774679 | https://web.whatsapp.com/send?phone=971562774679 | https://www.instagram.com/__luxury_henna__ | 20 | Low | candidate |  |
| 10 | 5208 | Natalia Beauty Center | +971529348622 | https://web.whatsapp.com/send?phone=971529348622 | https://www.facebook.com/profile.php?id=100095474620493 | 20 | Low | candidate |  |
| 11 | 5212 | Aqua Flora Animals Trading | +971501766759 | https://web.whatsapp.com/send?phone=971501766759 | https://www.facebook.com/share/1AyaoFgjLj/?mibextid=wwXIfr | 20 | Low | candidate |  |
| 12 | 5213 | M&J Designcrafts | +971544879846 | https://web.whatsapp.com/send?phone=971544879846 | https://www.instagram.com/jn.signatureprints?igsh=MXg5Y3drcGhta2I0MA%3D%3D&utm_source=qr | 20 | Low | candidate |  |
| 13 | 5214 | Biram | +971505050023 | https://web.whatsapp.com/send?phone=971505050023 | https://www.instagram.com/biram.ae?igsh=ZmdodG4zZHR2cTdy | 20 | Low | candidate |  |
| 14 | 5219 | Elegant Edge Ladies Salon | +971507889407 | https://web.whatsapp.com/send?phone=971507889407 | https://www.instagram.com/elegantedgeladiessalon/ | 20 | Low | candidate |  |
| 15 | 5226 | HealthHub | +971562011436 | https://web.whatsapp.com/send?phone=971562011436 | http://healthhub.ae/ | 20 | Low | candidate |  |

### Batch 3 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5228 | Beauty Clinic | +971568707862 | https://web.whatsapp.com/send?phone=971568707862 | https://www.instagram.com/beauty_clinic_ad | 20 | Low | candidate |  |
| 2 | 5232 | Nawal Al Zaabi | +971502277704 | https://web.whatsapp.com/send?phone=971502277704 | https://nawalalzaabi.ae/ | 20 | Low | candidate |  |
| 3 | 5233 | Fatema Hasan Alshehhi Advocates | +971522222824 | https://web.whatsapp.com/send?phone=971522222824 | https://fhsadvo.com/ | 20 | Low | candidate |  |
| 4 | 5234 | Laila AlJneibi Lawyers | +971506697033 | https://web.whatsapp.com/send?phone=971506697033 | http://www.ljlawyers.ae/ | 20 | Low | candidate |  |
| 5 | 5250 | Pro Handsome Mens Salon | +971567833966 | https://web.whatsapp.com/send?phone=971567833966 | https://www.facebook.com/profile.php?id=61559076329793&mibextid=ZbWKwL | 20 | Low | candidate |  |
| 6 | 5253 | Level Up Russian beauty | +971509398820 | https://web.whatsapp.com/send?phone=971509398820 | https://www.instagram.com/levelup__abudhabi/ | 20 | Low | candidate |  |
| 7 | 5255 | Saal Style Beauty Salon | +971503148000 | https://web.whatsapp.com/send?phone=971503148000 | https://www.instagram.com/saalstyle?igsh=MXVlaGhpMjUyemhuYg%3D%3D&igsi=MXVlaGhpMjUyemhuYg%3D%3D | 20 | Low | candidate |  |
| 8 | 5256 | Eyelash Extensions | +971545122559 | https://web.whatsapp.com/send?phone=971545122559 | https://instagram.com/lashesdonaa?r=nametag | 20 | Low | candidate |  |
| 9 | 5257 | Hair Space | +971565415541 | https://web.whatsapp.com/send?phone=971565415541 | https://www.instagram.com/hair_spacesalon?igsh=cTI3aWdyMmJvMGFp | 20 | Low | candidate |  |
| 10 | 5258 | Excellent Ladies Salon | +971548883008 | https://web.whatsapp.com/send?phone=971548883008 | https://www.instagram.com/excellent_ladies_salon_ad?igsh=M3Q0OWt6ZzlkY3px | 20 | Low | candidate |  |
| 11 | 5312 | Oh My Grill | +971502202304 | https://web.whatsapp.com/send?phone=971502202304 | https://www.google.com/maps/place/Oh+My+Grill/@24.4714928,54.3450443,17z/data=!3m1!4b1!4m6!3m5!1s0x3e5e67c460680179:0x79c3df6060fdbac4!8m2!3d24.4714928!4d54.3476192!16s%2Fg%2F11tjl93zfc?entry=ttu | 20 | Low | candidate |  |
| 12 | 5315 | Mammu Tea | +971559955734 | https://web.whatsapp.com/send?phone=971559955734 | https://www.facebook.com/profile.php?id=100057491288632&mibextid=LQQJ4d | 20 | Low | candidate |  |
| 13 | 5316 | Shawarma Alagha | +971542068807 | https://web.whatsapp.com/send?phone=971542068807 | https://instagram.com/shawerma_alagha?igshid=OGQ5ZDc2ODk2ZA%3D%3D | 20 | Low | candidate |  |
| 14 | 5320 | Ahmed Qasim | +971503742338 | https://web.whatsapp.com/send?phone=971503742338 | https://instagram.com/engr.ahmed.qasem?igshid=OGQ5ZDc2ODk2ZA%3D%3D | 20 | Low | candidate |  |
| 15 | 5328 | AquaMania | +971562056566 | https://web.whatsapp.com/send?phone=971562056566 | https://www.instagram.com/aquamania_abudhabi/ | 20 | Low | candidate |  |

### Batch 4 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5330 | Shokudo Express | +971522750913 | https://web.whatsapp.com/send?phone=971522750913 | https://www.facebook.com/ShokudoExpress/ | 20 | Low | candidate |  |
| 2 | 5331 | Dream Dance Studio Abu | +971504343661 | https://web.whatsapp.com/send?phone=971504343661 | https://www.facebook.com/Dream-Dance-Studio-Abudhabi-103343431387286 | 20 | Low | candidate |  |
| 3 | 5343 | Retro Marina Gents Salon | +971565958678 | https://web.whatsapp.com/send?phone=971565958678 | http://www.retromarina.com/ | 20 | Low | candidate |  |
| 4 | 5349 | Vista gents saloon | +971582614456 | https://web.whatsapp.com/send?phone=971582614456 | https://66d03cf2bb7ca.site123.me/ | 20 | Low | candidate |  |
| 5 | 5353 | White Angel Centre | +971552325467 | https://web.whatsapp.com/send?phone=971552325467 |  | 20 | Low | candidate |  |
| 6 | 5365 | Top Touch Gents salon | +971568334333 | https://web.whatsapp.com/send?phone=971568334333 | https://toptouchspa.com/ | 20 | Low | candidate |  |
| 7 | 5368 | Off the Hook Seafood | +971800684 | https://web.whatsapp.com/send?phone=971800684 | http://offthehookresto.com/ | 25 | Low | candidate |  |
| 8 | 5369 | Mukbang Shows Restaurant Korean | +971501589433 | https://web.whatsapp.com/send?phone=971501589433 | https://mukbangshow.ae/korean-restaurant-abu-dhabi-mukbang-muroor/ | 20 | Low | candidate |  |
| 9 | 5434 | Fit and Flex Studios | +971585006577 | https://web.whatsapp.com/send?phone=971585006577 | http://www.fitnflex.com/ | 30 | Low | candidate |  |
| 10 | 5454 | Gulf Nursery | +971544424231 | https://web.whatsapp.com/send?phone=971544424231 | https://www.instagram.com/gulf_nursery/?hl=ar | 20 | Low | candidate |  |
| 11 | 5455 | Dr. Muhammad Elbeesi د.محمد | +971509440680 | https://web.whatsapp.com/send?phone=971509440680 | https://www.instagram.com/dr.mhmd.raafat?igsh=ODViMWlrbG1wc2I5 | 25 | Low | candidate | Dr. Elbeesi |
| 12 | 5460 | Smoke & Grill Nook | +971502202157 | https://web.whatsapp.com/send?phone=971502202157 | https://www.facebook.com/smokeandgrillnook | 20 | Low | candidate |  |
| 13 | 5465 | Raxi henna and beauty | +971505312305 | https://web.whatsapp.com/send?phone=971505312305 | https://instagram.com/raxihennabeauty | 25 | Low | candidate |  |
| 14 | 5471 | Tajmeel Clinic | +971800825 | https://web.whatsapp.com/send?phone=971800825 | https://tajmeel.ae/shahama/ | 30 | Low | candidate |  |
| 15 | 5474 | Car Wash Home Service | +971566976519 | https://web.whatsapp.com/send?phone=971566976519 | https://www.instagram.com/carwashhomeservice9/ | 20 | Low | candidate |  |

### Batch 5 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5475 | Zahrat Al Batul Ladies | +971551259777 | https://web.whatsapp.com/send?phone=971551259777 | https://www.facebook.com/Zahrat-Al-Batul-Beauty-Center-107536681977145/ | 20 | Low | candidate |  |
| 2 | 5476 | Orient Magic Beauty Center | +971528677022 | https://web.whatsapp.com/send?phone=971528677022 | https://www.instagram.com/orientmagic_?igsh=MWN3eWI1cjd0Z21mMw%3D%3D | 20 | Low | candidate |  |
| 3 | 5477 | Royal Nails Beauty Lounge | +971503570806 | https://web.whatsapp.com/send?phone=971503570806 | https://www.instagram.com/royalnailsbeautylounge.ae/ | 20 | Low | candidate |  |
| 4 | 5478 | Sapna SR Ladies beauty | +971509458173 | https://web.whatsapp.com/send?phone=971509458173 | https://www.instagram.com/p/DMSU__chBbs/?igsh=MTViN2lpOHA2MzJqcw%3D%3D | 20 | Low | candidate |  |
| 5 | 5486 | Dr. Matta Naiem Naguib | +971526137450 | https://web.whatsapp.com/send?phone=971526137450 | https://saudigerman.com/doctors/dr-matta-naiem-naguib/ | 20 | Low | candidate |  |
| 6 | 4981 | Dr Abbas Hussain Mohammed | +97126448181 | https://web.whatsapp.com/send?phone=97126448181 | https://synergydental.ae/ | 90 | Medium | confirmed |  |
| 7 | 4985 | Chocolala Al Muroor Abu | +97126506696 | https://web.whatsapp.com/send?phone=97126506696 | http://www.chocolala.ae/ | 85 | Medium | confirmed |  |
| 8 | 5019 | Dr. Monica Chauhan | +971556363694 | https://web.whatsapp.com/send?phone=971556363694 | https://drmonicachauhan.com/ | 80 | Medium | confirmed | Dr. Chauhan |
| 9 | 5034 | Okapi Travel and Tourism | +971502340807 | https://web.whatsapp.com/send?phone=971502340807 | https://www.okapitravelandtourism.com/ | 80 | Medium | confirmed |  |
| 10 | 5035 | Emirates Advocates and Legal | +971567769861 | https://web.whatsapp.com/send?phone=971567769861 | http://www.emiratesadvocates.com/ | 80 | Medium | confirmed |  |
| 11 | 5053 | Bellebay Ladies Salon | +971544606675 | https://web.whatsapp.com/send?phone=971544606675 | https://bellebaysalon.my.canva.site/ | 80 | Medium | confirmed |  |
| 12 | 5073 | Nails Hair Master Ladies | +971561408662 | https://web.whatsapp.com/send?phone=971561408662 | https://www.nailshairmaster.com/ | 75 | Medium | candidate |  |
| 13 | 5081 | Appolonia Dentistry for Children | +9718007600 | https://web.whatsapp.com/send?phone=9718007600 | https://appolonia.ae/ | 75 | Medium | candidate |  |
| 14 | 5088 | Giving Movement | +97128779150 | https://web.whatsapp.com/send?phone=97128779150 | https://thegivingmovement.com/ | 75 | Medium | confirmed |  |
| 15 | 5095 | Hair By Marquee | +971600544002 | https://web.whatsapp.com/send?phone=971600544002 | https://marquee.ae/ | 75 | Medium | confirmed |  |

### Batch 6 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5104 | Cold Comfort Buildings Maintenance | +971562455620 | https://web.whatsapp.com/send?phone=971562455620 | https://coldcomfort61.carrd.co/ | 70 | Medium | confirmed |  |
| 2 | 5131 | Abu Dhabi Rent Car | +971506434207 | https://web.whatsapp.com/send?phone=971506434207 | https://adrentcar.com/ | 65 | Medium | candidate |  |
| 3 | 5132 | Hazem Auto Repair | +971506216295 | https://web.whatsapp.com/send?phone=971506216295 | https://hazemautorepair.ae/ | 65 | Medium | confirmed |  |
| 4 | 5137 | Handyman Abu Dhabi | +971555110636 | https://web.whatsapp.com/send?phone=971555110636 | https://handymanabudhabi.wixsite.com/handyman | 65 | Medium | candidate |  |
| 5 | 5147 | Waleed Alseiari For Legal | +971561660060 | https://web.whatsapp.com/send?phone=971561660060 | https://wks.ae/ | 65 | Medium | candidate |  |
| 6 | 5158 | Castle Pets' Center | +971556225515 | https://web.whatsapp.com/send?phone=971556225515 | http://castlepetscenter.com/ | 60 | Medium | candidate |  |
| 7 | 5195 | Istishara Legal Consultancy | +971505383823 | https://web.whatsapp.com/send?phone=971505383823 | https://istishara.ae/ | 60 | Medium | candidate |  |
| 8 | 5206 | Ann's Electrolysis Center | +971523439524 | https://web.whatsapp.com/send?phone=971523439524 | https://www.annselectrolysiscenter.com/ | 60 | Medium | candidate |  |
| 9 | 5209 | Dr. Ayesha Al Mheiri | +971501211621 | https://web.whatsapp.com/send?phone=971501211621 | https://www.drayeshaalmheiri.com/ | 60 | Medium | candidate | Dr. Mheiri |
| 10 | 5236 | Anisah Mohammed Nasser Law | +971507411717 | https://web.whatsapp.com/send?phone=971507411717 | http://www.amn-law.com/ | 60 | Medium | candidate |  |
| 11 | 5240 | Abdulhakim Al Khaleeji Advocates | +971559592233 | https://web.whatsapp.com/send?phone=971559592233 | https://khlaifilawyer.com/lawyer/authentication/login | 60 | Medium | candidate |  |
| 12 | 5243 | Alanoud Mohamed Saleh AlBriki | +971502368383 | https://web.whatsapp.com/send?phone=971502368383 | https://alanoud.ae/ar/ | 60 | Medium | candidate |  |
| 13 | 5251 | Verge Clinic Dental | +971558807788 | https://web.whatsapp.com/send?phone=971558807788 | https://www.thevergeclinic.com/ | 60 | Medium | candidate |  |
| 14 | 5252 | Different Aesthetic Clinic | +971585192533 | https://web.whatsapp.com/send?phone=971585192533 | https://n1313175.alteg.io/ | 60 | Medium | candidate |  |
| 15 | 5267 | Hairaholic salon | +971502492327 | https://web.whatsapp.com/send?phone=971502492327 | http://www.hairaholic.net/ | 55 | Medium | candidate |  |

### Batch 7 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5273 | Al khalidiya vet clinic | +971553897593 | https://web.whatsapp.com/send?phone=971553897593 | https://www.petfriendsgroups.com/index.html | 55 | Medium | candidate |  |
| 2 | 5277 | Road Prince Car Battery | +971503949390 | https://web.whatsapp.com/send?phone=971503949390 | https://www.roadprincecarbattery.com/ | 55 | Medium | candidate |  |
| 3 | 5288 | Arab Veavers Carpet | +971504409415 | https://web.whatsapp.com/send?phone=971504409415 | http://www.instgram.com/arabweaverscarpet | 55 | Medium | candidate |  |
| 4 | 5293 | Hulk Gym هولك جيم | +971501341924 | https://web.whatsapp.com/send?phone=971501341924 | http://hulk-gym.com/ | 55 | Medium | candidate |  |
| 5 | 5300 | Car Recovery Abu Dhabi | +971568654875 | https://web.whatsapp.com/send?phone=971568654875 | https://carrecoveryabudhabi.online/ | 55 | Medium | candidate |  |
| 6 | 5326 | Abu Dhabi Cruise Terminal | +971502081700 | https://web.whatsapp.com/send?phone=971502081700 | http://csc2025.redfilo.com/ | 55 | Medium | candidate |  |
| 7 | 5333 | العيادة الإيرلندية البيطرية Irish | +971506431680 | https://web.whatsapp.com/send?phone=971506431680 | https://irishvetclinic.com/ | 55 | Medium | candidate |  |
| 8 | 5336 | Mankind Gentlemen Barbershop | +971561172621 | https://web.whatsapp.com/send?phone=971561172621 | https://www.mankindbarbershop.ae/ | 55 | Medium | candidate |  |
| 9 | 5376 | Abu Dhabi Pilates | +971504092971 | https://web.whatsapp.com/send?phone=971504092971 | http://www.abudhabipilates.com/ | 50 | Medium | candidate |  |
| 10 | 5379 | Amal Sweets | +971568210006 | https://web.whatsapp.com/send?phone=971568210006 | http://www.amalsweets.com/ | 50 | Medium | candidate |  |
| 11 | 5408 | Mohamed Al Marzooqi Advocates | +97126584004 | https://web.whatsapp.com/send?phone=97126584004 | https://www.ml-advocates.com/ | 80 | Medium | confirmed |  |
| 12 | 5431 | Exotic Car Care Abu | +971586095249 | https://web.whatsapp.com/send?phone=971586095249 | https://exoticcarcare.ae/ | 75 | Medium | confirmed |  |
| 13 | 5451 | Tasleeh Tactical | +97125555303 | https://web.whatsapp.com/send?phone=97125555303 | http://www.tasleehonlinestore.com/ | 70 | Medium | confirmed |  |
| 14 | 5452 | Besbas Restaurant | +971502802020 | https://web.whatsapp.com/send?phone=971502802020 | http://www.besbasrestaurant.com/ | 65 | Medium | candidate |  |
| 15 | 5463 | TYREPLUS Round Track Tyres | +97126262950 | https://web.whatsapp.com/send?phone=97126262950 | https://www.tyreplus-me.com/ar/uae/dealers/abu-dhabi/tyreplus-round-track-tyres-llc | 65 | Medium | confirmed |  |

### Batch 8 (2 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5467 | Kids Dentist | +971545567296 | https://web.whatsapp.com/send?phone=971545567296 | http://www.kidsdentistuae.com/ | 60 | Medium | candidate |  |
| 2 | 5490 | Softex IT Solutions | +971555435858 | https://web.whatsapp.com/send?phone=971555435858 | http://www.softexitsolutions.com/ | 60 | Medium | candidate |  |


## Save results to disk as you go (do not skip)

A session can drop at any time: a tab closes, a connection is lost,
the agent restarts. Results that live only in the chat are lost with
it. So save each batch to disk the moment it finishes, before starting
the next batch.

- Results file: `~/workspace/ss-lead-search/ultra-marathon/tierb/verification-results/abu-dhabi-verification-results-2026-12-03.md`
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

| CRM row | Business | Reason |
| --- | --- | --- |
| 5126 | A2W Immigration Consultants | whatsapp_status=landline |
| 5457 | Martabaan by Hemant Oberoi | whatsapp_status=landline |

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, and no message was sent to anyone. If you stopped
early, say exactly where, and which batch and lead is next. The next
run resumes from the results file, not from scratch.

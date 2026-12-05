# WhatsApp verification — ALL PENDING (2026-12-05)

AI-ready verification doc. Consolidated by `consolidate_pending_verification.py`
from every verification doc with no results file yet. Do not hand-edit this
file: if a lead or a step is wrong, fix the source doc and regenerate it.

## What this doc is

91 Low-confidence leads and 47 Medium-confidence leads from the
Qatar and Bahrain ultra-marathon (Dec 4) and the Hermosillo Medium batch
(Dec 3) need a live WhatsApp check before any of them can promote to Tier A.
Your job is to check every number in the batches below on WhatsApp Web,
through the BrowserOS MCP, and report the result for each one. Nothing in
this doc sends a message. Verification only.

Counts: 138 leads to check, 10 batches of up to 15,
6 skipped (no usable number, listed at the end).

Per city: Doha 46, Al Rayyan 25, Al Wakrah 10, Manama 20,
Muharraq 16, Riffa 10, Hermosillo 11 (Medium only;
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


### Batch 1 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5848 | Aysel Beauty Lounge | +97433122200 | https://web.whatsapp.com/send?phone=97433122200 | http://www.instagram.com/ayselbeautylounge | 35 | Low | candidate |  |
| 2 | 5856 | Jasmine Thai Restaurant | +97455860011 | https://web.whatsapp.com/send?phone=97455860011 | https://www.facebook.com/pages/Jasmine-Thai-Restaurant/119898694698687 | 35 | Low | candidate |  |
| 3 | 5875 | Bodyzone Fitness Centre | +97431447475 | https://web.whatsapp.com/send?phone=97431447475 | https://www.facebook.com/1666673843641564 | 30 | Low | candidate |  |
| 4 | 5891 | Desert Rose | +97455259646 | https://web.whatsapp.com/send?phone=97455259646 | https://instagram.com/desertroseqr?igshid=YmMyMTA2M2Y%3D | 20 | Low | candidate |  |
| 5 | 5915 | Salsabeel Dental Center | +97466426449 | https://web.whatsapp.com/send?phone=97466426449 | https://www.sdcqa.com/ | 20 | Low | candidate |  |
| 6 | 5918 | Pink Beauty Lounge | +97470603865 | https://web.whatsapp.com/send?phone=97470603865 | https://www.facebook.com/share/HWkxfox8D3YmAXKy/ | 20 | Low | candidate |  |
| 7 | 5919 | mango beauty salon | +97433818128 | https://web.whatsapp.com/send?phone=97433818128 | https://instagram.com/mango_beautysalon?igshid=NmZiMzY2Mjc%3D | 20 | Low | candidate |  |
| 8 | 5920 | Angela Turkish barber shop | +97470034667 | https://web.whatsapp.com/send?phone=97470034667 | https://instagram.com/angelabarbershop?igshid=ZDdkNTZiNTM%3D | 20 | Low | candidate |  |
| 9 | 5921 | Alora Nails Ladies Salon | +97431197788 | https://web.whatsapp.com/send?phone=97431197788 | https://www.instagram.com/aloranails_qa | 20 | Low | candidate |  |
| 10 | 5922 | Arabali Beauty Salon | +97474770032 | https://web.whatsapp.com/send?phone=97474770032 | https://instagram.com/arabalibeautysalon.qa?igshid=OGQ5ZDc2ODk2ZA%3D%3D | 20 | Low | candidate |  |
| 11 | 5923 | Living room salon | +97455042351 | https://web.whatsapp.com/send?phone=97455042351 | https://www.instagram.com/living_room_salon?igsh=YzNuY3d2eXVxcGRw | 20 | Low | candidate |  |
| 12 | 5934 | Kcd Prestige Salon | +97455505428 | https://web.whatsapp.com/send?phone=97455505428 | https://www.facebook.com/share/1DsjaWNHxe/?mibextid=wwXIfr | 20 | Low | candidate |  |
| 13 | 5935 | Doha Maxx Auto Service | +97477730080 | https://web.whatsapp.com/send?phone=97477730080 | https://www.dohamaxx.com/ | 20 | Low | candidate |  |
| 14 | 5937 | Warisa Bin Mahmoud | +97439954646 | https://web.whatsapp.com/send?phone=97439954646 | https://www.instagram.com/warisarelaxingsalonqatar?igsh=MWtveHh6cWw5YWVmeQ%3D%3D | 20 | Low | candidate |  |
| 15 | 5949 | Shujaa Restaurant | +97455867895 | https://web.whatsapp.com/send?phone=97455867895 | http://www.facebook.com/pages/Shujaa-Restaurant-Souq-Waqif/466340410128767 | 25 | Low | candidate |  |

### Batch 2 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5975 | Santa Nata Doha | +97450475902 | https://web.whatsapp.com/send?phone=97450475902 | https://www.facebook.com/SantaNata.qa/ | 20 | Low | candidate |  |
| 2 | 5980 | CoolCare Qatar | +97477381180 | https://web.whatsapp.com/send?phone=97477381180 | https://coolcareqatar.com/ | 20 | Low | candidate |  |
| 3 | 5987 | Shaheen Restaurant Musherib | +97466299175 | https://web.whatsapp.com/send?phone=97466299175 | https://www.facebook.com/newshaheenrestaurant/ | 20 | Low | candidate |  |
| 4 | 5988 | Companion Mercy Veterinary Clinic | +97431552112 | https://web.whatsapp.com/send?phone=97431552112 | https://companionmercy.com/ | 20 | Low | candidate |  |
| 5 | 5993 | Le Boulevard | +97477771254 | https://web.whatsapp.com/send?phone=97477771254 | www.lauradoha.com | 20 | Low | candidate |  |
| 6 | 6006 | Rusk Artisanal Bakery | +97466677830 | https://web.whatsapp.com/send?phone=97466677830 | https://instagram.com/rusk.qa | 20 | Low | candidate |  |
| 7 | 6007 | Sobingsu | +97470359529 | https://web.whatsapp.com/send?phone=97470359529 | https://instagram.com/sobingsu_qa?igshid=YmMyMTA2M2Y%3D | 20 | Low | candidate |  |
| 8 | 6009 | Matka Junction | +97450100803 | https://web.whatsapp.com/send?phone=97450100803 | http://instagram.com/matka.junction | 20 | Low | candidate |  |
| 9 | 6011 | AC Repair Doha | +97430027203 | https://web.whatsapp.com/send?phone=97430027203 | https://acrepairdoha.com/ | 20 | Low | candidate |  |
| 10 | 6015 | Taste Of Mumbai | +97450241199 | https://web.whatsapp.com/send?phone=97450241199 | https://www.talabat.com/qatar/taste-of-mumbai | 25 | Low | candidate |  |
| 11 | 6025 | MA Pilates Qatar | +97477197718 | https://web.whatsapp.com/send?phone=97477197718 | https://mapilates.qa/ | 20 | Low | candidate |  |
| 12 | 6030 | Hoppers Doha | +97466067955 | https://web.whatsapp.com/send?phone=97466067955 | www.hoppersdoha.com | 20 | Low | candidate |  |
| 13 | 6047 | Nourlaya | +97470767780 | https://web.whatsapp.com/send?phone=97470767780 | https://instagram.com/nourlaya.qa?igshid=YmMyMTA2M2Y%3D | 20 | Low | candidate |  |
| 14 | 6052 | Marhaba beauty salon | +97470701538 | https://web.whatsapp.com/send?phone=97470701538 | http://marhababeautysaloon.com/ | 20 | Low | candidate |  |
| 15 | 6057 | Senorritas TexMex | +97466555261 | https://web.whatsapp.com/send?phone=97466555261 | https://www.senorritastexmex.com/al-sadd | 30 | Low | candidate |  |

### Batch 3 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5830 | Alfardan Commercial - Continental | +97444065557 | https://web.whatsapp.com/send?phone=97444065557 | http://www.alfardancommercial.com/ | 95 | Medium | confirmed |  |
| 2 | 5833 | Consultant Orthodontist Dr. Mohammed | +97444776444 | https://web.whatsapp.com/send?phone=97444776444 | https://alemadihospital.com.qa/ | 90 | Medium | confirmed | Dr. Mohammed |
| 3 | 5836 | MIS Consultants - Immigration | +97477868477 | https://web.whatsapp.com/send?phone=97477868477 | https://www.mis-consultants.com/ | 90 | Medium | confirmed |  |
| 4 | 5865 | Ella Healing | +97460007917 | https://web.whatsapp.com/send?phone=97460007917 | https://psychiatrist-in-qatar.com/ | 75 | Medium | confirmed | Dr. Abraham |
| 5 | 5869 | International Veterinary Pets Hospital | +97474433818 | https://web.whatsapp.com/send?phone=97474433818 | https://classy-fenglisu-36a485.netlify.app/ | 75 | Medium | confirmed |  |
| 6 | 5896 | MilkyWay Immigration Consultant- Qatar | +97452023892 | https://web.whatsapp.com/send?phone=97452023892 | https://milkywayimmigration.qa/ | 65 | Medium | candidate |  |
| 7 | 5902 | Grillzilla Restaurant | +97455336689 | https://web.whatsapp.com/send?phone=97455336689 | https://viwo.design/693da8a486bf083d05becadf | 65 | Medium | confirmed |  |
| 8 | 5914 | Kelma Dental Center | +97451218787 | https://web.whatsapp.com/send?phone=97451218787 | https://kelmadentalcenter.com/ | 60 | Medium | candidate |  |
| 9 | 5917 | Nu Yu Medi Spa | +97433149107 | https://web.whatsapp.com/send?phone=97433149107 | https://nuyumedispa.qa/ | 60 | Medium | candidate |  |
| 10 | 5928 | QPE Plumbing & Electrical | +97477188527 | https://web.whatsapp.com/send?phone=97477188527 | https://qpem.netlify.app/ | 60 | Medium | candidate |  |
| 11 | 5945 | MyFaida | +97433337525 | https://web.whatsapp.com/send?phone=97433337525 | https://myfaida.com/ | 60 | Medium | candidate |  |
| 12 | 5965 | SOB Beauty Salon | +97470544295 | https://web.whatsapp.com/send?phone=97470544295 | https://utak.io/store/exquisitesalon | 55 | Medium | candidate |  |
| 13 | 5972 | Nails Printemps | +97451004246 | https://web.whatsapp.com/send?phone=97451004246 | http://www.andtrading.net/ | 55 | Medium | candidate |  |
| 14 | 5977 | Oryx AC and Home | +97431156675 | https://web.whatsapp.com/send?phone=97431156675 | http://www.oryx-tec.com/ | 55 | Medium | candidate |  |
| 15 | 6012 | Doha Ac Repair Services | +97455020567 | https://web.whatsapp.com/send?phone=97455020567 | https://dohaacservice.com/ | 55 | Medium | candidate |  |

### Batch 4 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6017 | Nom Yum Pan Asian | +97466058888 | https://web.whatsapp.com/send?phone=97466058888 | http://nomyum.qa/ | 50 | Medium | candidate |  |
| 2 | 6069 | Violetta Beauty Lounge | +97433387687 | https://web.whatsapp.com/send?phone=97433387687 | https://www.instagram.com/viollettaqa?igsh=d3F1YThoYnF5d2Vv | 30 | Low | candidate |  |
| 3 | 6073 | Grill House Restaurant | +97433428731 | https://web.whatsapp.com/send?phone=97433428731 | https://www.facebook.com/karachigrillhouse/ | 30 | Low | candidate |  |
| 4 | 6074 | Hyderabad Palace Restaurant | +97431276789 | https://web.whatsapp.com/send?phone=97431276789 | http://hyderabad.qa/ | 30 | Low | candidate |  |
| 5 | 6085 | Al Farida Salon | +97477300677 | https://web.whatsapp.com/send?phone=97477300677 | https://instagram.com/alfaridasalon?igshid=NGExMmI2YTkyZg%3D%3D | 20 | Low | candidate |  |
| 6 | 6087 | AGADIR | +97450875222 | https://web.whatsapp.com/send?phone=97450875222 | https://www.instagram.com/agadirqa?igsh=MXU3MXk0OXZ6NmMzaQ%3D%3D | 20 | Low | candidate |  |
| 7 | 6088 | Edip Salon | +97477688892 | https://web.whatsapp.com/send?phone=97477688892 | https://www.instagram.com/edipsalon/ | 20 | Low | candidate |  |
| 8 | 6090 | SRP | +97471910007 | https://web.whatsapp.com/send?phone=97471910007 | https://srpmassage.com/ | 20 | Low | candidate |  |
| 9 | 6091 | Total body care salon | +97455150875 | https://web.whatsapp.com/send?phone=97455150875 | https://instagram.com/totalbodycarenailspa_qatar?igshid=NzZlODBkYWE4Ng%3D%3D | 20 | Low | candidate |  |
| 10 | 6098 | Oryx Veterinary Center | +97460005057 | https://web.whatsapp.com/send?phone=97460005057 | https://oryxvet.qa/ | 20 | Low | candidate |  |
| 11 | 6100 | Elite Pet Veterinary | +97430423623 | https://web.whatsapp.com/send?phone=97430423623 | https://elitepet.vet/ar | 20 | Low | candidate |  |
| 12 | 6108 | Bagerhat Car Accessories | +97433384757 | https://web.whatsapp.com/send?phone=97433384757 | https://www.bagerhatcar.com/ | 20 | Low | candidate |  |
| 13 | 6136 | Huda Bakery | +97450711687 | https://web.whatsapp.com/send?phone=97450711687 | https://huda.qa/salwa-road/ | 25 | Low | candidate |  |
| 14 | 6142 | Go Pilates | +97451777393 | https://web.whatsapp.com/send?phone=97451777393 | https://gopilatesqa.com/index.html | 20 | Low | candidate |  |
| 15 | 6144 | Pilates Ines | +97477663417 | https://web.whatsapp.com/send?phone=97477663417 | http://pilatesines.com/ | 20 | Low | candidate |  |

### Batch 5 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6145 | Curve Pilates Center | +97430055132 | https://web.whatsapp.com/send?phone=97430055132 | https://curve.tamarran.com/ | 20 | Low | candidate |  |
| 2 | 6161 | Cage Sport | +97455322798 | https://web.whatsapp.com/send?phone=97455322798 | https://www.instagram.com/the_cage_sport/?igshid=OGQ5ZDc2ODk2ZA%3D%3D | 25 | Low | candidate |  |
| 3 | 6162 | Dar Al Zawadah Restaurant | +97470024448 | https://web.whatsapp.com/send?phone=97470024448 | https://instagram.com/dar_alzawadah_resturant?igshid=YmMyMTA2M2Y%3D | 20 | Low | candidate |  |
| 4 | 6165 | Sallora Food | +97451787373 | https://web.whatsapp.com/send?phone=97451787373 | https://www.instagram.com/salloraqatar/ | 20 | Low | candidate |  |
| 5 | 6166 | Break Down Services | +97455447366 | https://web.whatsapp.com/send?phone=97455447366 | https://mzadqatar.page.link/cswpU;Check%20out%20this%20listing%20on%20dubizzle!%20https://www.dubizzle.qa/en/ad/break-down-services-ID120223113 | 20 | Low | candidate |  |
| 6 | 6064 | Her Avenue Salon | +97444645582 | https://web.whatsapp.com/send?phone=97444645582 | https://heravenuesalonandspa.com/ | 85 | Medium | confirmed |  |
| 7 | 6078 | J and A Car | +97450001879 | https://web.whatsapp.com/send?phone=97450001879 | https://jnadetailing.com/ | 65 | Medium | confirmed |  |
| 8 | 6101 | Al Galayel Equine Center | +97450299920 | https://web.whatsapp.com/send?phone=97450299920 | https://algalayelequinecenter.com/ | 55 | Medium | candidate |  |
| 9 | 6110 | Guard Car Tinting | +97433999593 | https://web.whatsapp.com/send?phone=97433999593 | http://www.theguard.qa/ | 55 | Medium | candidate |  |
| 10 | 6126 | Sadaf Electronics | +97455577278 | https://web.whatsapp.com/send?phone=97455577278 | http://www.sadafelectronics.com/ | 55 | Medium | candidate |  |
| 11 | 6171 | F&B Trade & Restaurant | +97430033690 | https://web.whatsapp.com/send?phone=97430033690 | https://fandb-qa.com/ | 50 | Medium | candidate |  |
| 12 | 6195 | Unique Lady Beauty Salon | +97470999476 | https://web.whatsapp.com/send?phone=97470999476 | https://www.instagram.com/uniqueladybeautysaloon?igsh=MXdvMW4yMGU3anRqZw%3D%3D | 20 | Low | candidate |  |
| 13 | 6217 | Royal Drive Qatar | +97430044642 | https://web.whatsapp.com/send?phone=97430044642 | http://www.royaldriveqatar.com/ | 20 | Low | candidate |  |
| 14 | 6250 | Pro Boxing Fitness Club | +97466762609 | https://web.whatsapp.com/send?phone=97466762609 | https://www.instagram.com/proboxing974?stkn=MTlyc2E3dXU0NGZ2Ng%3D%3D | 20 | Low | candidate |  |
| 15 | 6261 | Vulcan Coffee Roasters | +97466884472 | https://web.whatsapp.com/send?phone=97466884472 | https://vulcanroastery.com/ | 20 | Low | candidate |  |

### Batch 6 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6267 | Pasha Baklawa Kunafa Patisserie | +97433548812 | https://web.whatsapp.com/send?phone=97433548812 | http://www.thepashabaklawa.com/ | 20 | Low | candidate |  |
| 2 | 6276 | Hashem Central Kitchen | +97439912255 | https://web.whatsapp.com/send?phone=97439912255 | https://hashemrestaurants.com/Qatar/ | 20 | Low | candidate |  |
| 3 | 6193 | Bawarchi Restaurant | +97430305464 | https://web.whatsapp.com/send?phone=97430305464 | https://bawarchirestaurantbarwavillage.shop/ | 60 | Medium | candidate |  |
| 4 | 6252 | Euvo Grooming Salon | +97470120303 | https://web.whatsapp.com/send?phone=97470120303 | https://euvogroomingstudio.com/ | 55 | Medium | candidate |  |
| 5 | 6259 | Willkommen HVAC Services | +97433667970 | https://web.whatsapp.com/send?phone=97433667970 | http://willkoservices.com/ | 55 | Medium | candidate |  |
| 6 | 6273 | مقهى اوت قيم | +97431116011 | https://web.whatsapp.com/send?phone=97431116011 | https://www.outgamestore.com/ | 50 | Medium | candidate |  |
| 7 | 6297 | Tails Veterinary Centre | +97377113334 | https://web.whatsapp.com/send?phone=97377113334 | http://tailsvet.com/ | 35 | Low | candidate |  |
| 8 | 6302 | Sawa Salon | +97332326493 | https://web.whatsapp.com/send?phone=97332326493 | https://www.facebook.com/sawasalon.bh/ | 30 | Low | candidate |  |
| 9 | 6314 | Terrace Garden | +97333070750 | https://web.whatsapp.com/send?phone=97333070750 | https://www.facebook.com/call13308080/ | 30 | Low | candidate |  |
| 10 | 6317 | Barberia Bahrain® | +97332002210 | https://web.whatsapp.com/send?phone=97332002210 | https://barberiabahrain.com/ | 20 | Low | confirmed |  |
| 11 | 6324 | Pet Paradise | +97335142434 | https://web.whatsapp.com/send?phone=97335142434 | http://petparadisebah.com/ | 20 | Low | candidate |  |
| 12 | 6335 | VSOB Veterinary Clinic | +97339990575 | https://web.whatsapp.com/send?phone=97339990575 | http://www.vsobvetclinic.com/ | 20 | Low | candidate |  |
| 13 | 6337 | OneTouch Therapy Centre | +97333007289 | https://web.whatsapp.com/send?phone=97333007289 |  | 20 | Low | candidate |  |
| 14 | 6342 | Makeup Manual | +97338338513 | https://web.whatsapp.com/send?phone=97338338513 | http://themakeupmanual.com/ | 25 | Low | candidate |  |
| 15 | 6355 | Pine Tree Car Wash | +97333050591 | https://web.whatsapp.com/send?phone=97333050591 | https://www.instagram.com/pinetree.carwash | 20 | Low | candidate |  |

### Batch 7 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6358 | Layali Fairouz | +97366635355 | https://web.whatsapp.com/send?phone=97366635355 | https://www.facebook.com/layalifairouzbh/ | 20 | Low | candidate |  |
| 2 | 6359 | FNSS | +97333600021 | https://web.whatsapp.com/send?phone=97333600021 |  | 20 | Low | candidate |  |
| 3 | 6373 | Mrshine | +97336331314 | https://web.whatsapp.com/send?phone=97336331314 |  | 20 | Low | candidate |  |
| 4 | 6398 | Ciao Cafe | +97333535531 | https://web.whatsapp.com/send?phone=97333535531 | https://www.instagram.com/ciaocafe_bh?... | 20 | Low | candidate |  |
| 5 | 6304 | Snuggles Pet Care Shop | +97332207799 | https://web.whatsapp.com/send?phone=97332207799 | https://flow.page/snugglespetcareshop | 70 | Medium | confirmed |  |
| 6 | 6311 | Cedar Medical Center | +97337774779 | https://web.whatsapp.com/send?phone=97337774779 | https://cedarmedicalbh.com/ | 70 | Medium | candidate |  |
| 7 | 6312 | Karisma Medical Center | +97332004343 | https://web.whatsapp.com/send?phone=97332004343 | https://www.karismamedical.com/ | 70 | Medium | candidate |  |
| 8 | 6315 | Urban Dhaba | +97336744748 | https://web.whatsapp.com/send?phone=97336744748 | https://urbandhaba.org/ | 65 | Medium | candidate |  |
| 9 | 6343 | Falafel Gaza | +97338212628 | https://web.whatsapp.com/send?phone=97338212628 | http://www.instagram.com/falafel.gaza | 60 | Medium | candidate |  |
| 10 | 6364 | lady of today | +97333280229 | https://web.whatsapp.com/send?phone=97333280229 | https://www.facebook.com/189299764539092 | 55 | Medium | candidate |  |
| 11 | 6393 | Bahrain Auto Workshop | +97338852029 | https://web.whatsapp.com/send?phone=97338852029 | http://www.bahrainautoworkshop.com/ | 55 | Medium | candidate |  |
| 12 | 6413 | Al Taawen Documents Clearing | +97337798177 | https://web.whatsapp.com/send?phone=97337798177 | https://www.facebook.com/Al-Taawen-Documents-clearing-and-services-405866529807784/ | 25 | Low | candidate |  |
| 13 | 6421 | Dame Salon and Spa | +97366939069 | https://web.whatsapp.com/send?phone=97366939069 | https://www.instagram.com/p/COVInPfApQO/?igshid=y2dtvfj9uvd | 20 | Low | candidate |  |
| 14 | 6424 | Muharraq Garage | +97333664705 | https://web.whatsapp.com/send?phone=97333664705 | https://www.instagram.com/muharraq_garage.bh?igsh=MWx5d240YWhjaHl3eg%3D%3D | 20 | Low | candidate |  |
| 15 | 6433 | Nawar Al Sham Car | +97333669511 | https://web.whatsapp.com/send?phone=97333669511 | https://instagram.com/noralsham_carwash_polishing?igshid=YzAwZjE1ZTI0Zg%3D%3D | 20 | Low | candidate |  |

### Batch 8 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6435 | Beauteco Beauty Salon | +97333666343 | https://web.whatsapp.com/send?phone=97333666343 | https://www.instagram.com/p/Cuu0TMDLuT1/?igshid=MzRlODBiNWFlZA%3D%3D | 20 | Low | candidate |  |
| 2 | 6457 | Yabalash Muharraq-يابلاش المحرق | +97336777125 | https://web.whatsapp.com/send?phone=97336777125 | https://www.instagram.com/yabalash_muharraq?igsh=cWdnaGFzNGRmYjdm | 20 | Low | candidate |  |
| 3 | 6458 | Hikaya Cafe حكاية كافيه | +97332210075 | https://web.whatsapp.com/send?phone=97332210075 | https://www.instagram.com/hikayacafe.bh?igsh=N2ZvMG55YjV0dnZz | 20 | Low | candidate |  |
| 4 | 6461 | Alnakheel Premium Fitness | +97338800113 | https://web.whatsapp.com/send?phone=97338800113 | https://www.instagram.com/alnakheelladies_muharraq/?hl=en | 20 | Low | candidate |  |
| 5 | 6462 | Solo Fitness Gym | +97333794455 | https://web.whatsapp.com/send?phone=97333794455 | https://www.instagram.com/sologymbh?igsh=ZGxyNzBpcjE1dDc0 | 20 | Low | candidate |  |
| 6 | 6463 | B Fit Gym | +97334327467 | https://web.whatsapp.com/send?phone=97334327467 | https://www.instagram.com/b_fit_gym_bh/ | 20 | Low | candidate |  |
| 7 | 6465 | Glamour and Glow Beauty | +97333805721 | https://web.whatsapp.com/send?phone=97333805721 | https://glamourandglow.online/ | 25 | Low | candidate | Pushpa |
| 8 | 6472 | Lifeline Fitness Hall Muharraq | +97334579008 | https://web.whatsapp.com/send?phone=97334579008 | https://www.instagram.com/reel/Cp9dgDDDjgr/?igshid=NTc4MTIwNjQ2YQ%3D%3D | 20 | Low | candidate |  |
| 9 | 6481 | Reform | +97334374531 | https://web.whatsapp.com/send?phone=97334374531 | http://reformbh.tamarran.com/ | 20 | Low | candidate |  |
| 10 | 6426 | Volta | +97333007089 | https://web.whatsapp.com/send?phone=97333007089 | https://volta-ips.com/ | 60 | Medium | candidate |  |
| 11 | 6443 | Miraaya Beauty Salon | +97333032467 | https://web.whatsapp.com/send?phone=97333032467 | https://www.miraayabeautysalon.com/ | 55 | Medium | candidate |  |
| 12 | 6473 | Ruchi Restaurant Muharraq | +97377097199 | https://web.whatsapp.com/send?phone=97377097199 | http://www.ruchirestaurants.com/ | 50 | Medium | candidate |  |
| 13 | 6493 | Eman Veterinary Clinic | +97339442216 | https://web.whatsapp.com/send?phone=97339442216 | http://facebook.com/emanvetclinic | 30 | Low | candidate |  |
| 14 | 6498 | Dr. Ghassana Sadik Medical | +97334040590 | https://web.whatsapp.com/send?phone=97334040590 | https://www.instagram.com/drghassanasadikclinic/ | 25 | Low | candidate | Dr. Sadik |
| 15 | 6499 | Asnani Dental Center | +97333700336 | https://web.whatsapp.com/send?phone=97333700336 | https://instagram.com/asnani.center | 20 | Low | candidate |  |

### Batch 9 (15 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6501 | Brown Beard Barber Shop | +97337778052 | https://web.whatsapp.com/send?phone=97337778052 | https://www.instagram.com/brownbeard.bahrain?igsh=MWJrcG5lcHpwZnl4eg%3D%3D | 20 | Low | candidate |  |
| 2 | 6508 | Miss Reem Beauty Salon | +97335339611 | https://web.whatsapp.com/send?phone=97335339611 | https://www.instagram.com/p/Cf_z0AssmZf/?igshid=YmMyMTA2M2Y%3D | 20 | Low | candidate |  |
| 3 | 6509 | Mimi Beauty Salon | +97332323366 | https://web.whatsapp.com/send?phone=97332323366 | https://www.instagram.com/mimi_beautysalon19/ | 20 | Low | candidate |  |
| 4 | 6510 | Smart Look Salon | +97333240727 | https://web.whatsapp.com/send?phone=97333240727 | https://instagram.com/smartlooksalon.bh?r=nametag | 20 | Low | candidate |  |
| 5 | 6513 | Catering Boutique | +97339399090 | https://web.whatsapp.com/send?phone=97339399090 | https://www.instagram.com/rue.catering?igsh=a3NiNXJiYnU2bDlz | 20 | Low | candidate |  |
| 6 | 6526 | Golden Shrimp | +97334354506 | https://web.whatsapp.com/send?phone=97334354506 | https://www.instagram.com/golden_shrimps | 20 | Low | candidate |  |
| 7 | 6529 | Iron Man Gym | +97333152531 | https://web.whatsapp.com/send?phone=97333152531 | https://www.instagram.com/iron_man_gym/ | 20 | Low | candidate |  |
| 8 | 4689 | Dentista en Hermosillo | +526623800291 (mobile form +5216623800291) | https://web.whatsapp.com/send?phone=526623800291 | https://dreluani.com/ | 80 | Medium | confirmed | Dr. Ir |
| 9 | 4721 | Boulder Grid | +526623698663 (mobile form +5216623698663) | https://web.whatsapp.com/send?phone=526623698663 | https://bouldergrid.com/ | 65 | Medium | candidate |  |
| 10 | 4725 | Dr. Jaime Garcia Moreno | +526623014753 (mobile form +5216623014753) | https://web.whatsapp.com/send?phone=526623014753 | http://drjaimegarcia.com/ | 65 | Medium | candidate | Dr. Moreno |
| 11 | 4741 | Apaleados de Manina | +526621519589 (mobile form +5216621519589) | https://web.whatsapp.com/send?phone=526621519589 | https://www.instagram.com/losapaleadosdemanina | 60 | Medium | candidate |  |
| 12 | 4744 | Dental clinic Dentallis | +526621942338 (mobile form +5216621942338) | https://web.whatsapp.com/send?phone=526621942338 | https://www.instagram.com/clinicadentallis/ | 60 | Medium | candidate |  |
| 13 | 4755 | Dental Artistics | +526622170207 (mobile form +5216622170207) | https://web.whatsapp.com/send?phone=526622170207 | https://instagram.com/dental.artistics?igshid=MzRlODBiNWFlZA%3D%3D | 60 | Medium | candidate |  |
| 14 | 4772 | Notaria 4 Hermosillo | +526622620471 (mobile form +5216622620471) | https://web.whatsapp.com/send?phone=526622620471 | http://www.notariapublica4.mx/ | 60 | Medium | candidate |  |
| 15 | 4802 | Car Care Hermosillo | +526621372905 (mobile form +5216621372905) | https://web.whatsapp.com/send?phone=526621372905 | http://www.carcare.mx/ | 55 | Medium | candidate |  |

### Batch 10 (3 leads)

| # | CRM row | Business | Phone | Click-to-chat | Website | Score | Confidence | WhatsApp status | DM name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 4821 | French Nails Bar | +526621406006 (mobile form +5216621406006) | https://web.whatsapp.com/send?phone=526621406006 | https://www.instagram.com/frenchnailsbar/ | 55 | Medium | candidate |  |
| 2 | 4828 | Corral Confort en Clima | +526622135999 (mobile form +5216622135999) | https://web.whatsapp.com/send?phone=526622135999 | http://www.york.com/ | 55 | Medium | candidate |  |
| 3 | 4841 | Duppe Café | +526623511545 (mobile form +5216623511545) | https://web.whatsapp.com/send?phone=526623511545 | http://instagram.com/duppecafe | 50 | Medium | candidate |  |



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
A NOT ON WHATSAPP row stays Tier B: Z only, `{Low|Medium} {score}. WhatsApp
Web check 2026-12-05: number NOT on WhatsApp. Stays Tier B.` (V/W/X/Y/AA/AB
untouched). Every write is verified by read-back before the next batch.

## Skipped (no usable number, not checked)

| CRM row | Business | Reason | City |
| --- | --- | --- | --- |
| 5877 | Tadmur Trading | whatsapp_status=landline | Doha |
| 5907 | MRA Bakery & Restaurant | whatsapp_status=landline | Doha |
| 6032 | Naija Restaurant Doha | whatsapp_status=landline | Doha |
| 6191 | al Harfey public kitchen | AB is a landline number | Al Wakrah |
| 6318 | Astéria Bahrain | AB is a landline number | Manama |
| 6322 | Manaeesh Jubran | AB is a landline number | Manama |

## Done when

Every batch in this doc has a result row in the results file AND in
the returned report, and no message was sent to anyone. If you stopped
early, say exactly where, and which batch and lead is next. The next
run resumes from the results file, not from scratch.

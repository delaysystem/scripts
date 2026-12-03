# Tier B lead scripts

Reusable scripts for the Stainless Studio ultra-marathon lead search. They find
local businesses, check the website gap by script, find WhatsApp numbers, score
confidence, draft outreach, and append leads to the CRM. All Tier B: a scripted
check only, never presented as verified, never sent without a live browser check
first. Tier A is the live-browser verification that promotes a Tier B lead.

## Pipeline order

1. Harvest, several channels at once (Joe, Dec 2, 2026). Channel A `harvest.py`
   (local-search, 10 verticals: dental, medspa, veterinary, auto, salon,
   restaurant, clinic, home services, legal, fitness; up to 6 query variants
   each; dedupe by place_id, filter to the city and country). Channel B
   `maps_browser_brief.md` (a browser task that opens Google Maps, searches a
   vertical + area, scrolls the results list, and captures each card, then
   clicks in for phone and website; about 20 leads per query in about 15
   minutes; faster than Tier A because it reads the Maps list, it does not
   visit each business's own site). Channels C (Places connector) and D (Google
   web search) where the first two are thin. `merge_harvest.py` combines all
   channels into one list, dedupes by place id, then name + phone, then name +
   website host, and applies the blocklist.
2. `gapcheck.py` — fetches each site: strong/weak booking signals (context
   only, never a gap), AI chat widgets, WhatsApp links, public emails, social
   links, English ratio, US-facing signals, broken/thin/stale. Enriches rating
   and review count. Scoring is 100% AI agent (Joe, Dec 2, 2026): the only gap
   is "no AI agent". The AI-agent gap is the baseline for every lead (+40);
   no_website +15, broken_or_thin +10, no_english_us +10, WhatsApp confirmed
   +15, phone +5, has email +5, rating 4.5+ with 20+ reviews +15, rating 4.0+
   with 10+ reviews +10. "No booking" is not a gap and scores nothing. A booking
   form or a live-chat widget does not remove the AI-agent gap.
3. `whatsapp_finder.py` — finds WhatsApp numbers. CONFIRMED: a wa.me link on
   the business's own website. CANDIDATE: the Maps/CRM phone normalised to
   WhatsApp E.164 (Mexico mobiles +52 1 + 10 digits). A scripted wa.me fetch
   does NOT validate a number (the wa.me page is an identical JS shell for
   valid and invalid numbers), so validity needs a real browser or a per-number
   API check right before sending.
4. `confidence.py` — Tier B confidence 0-100 and level (High 80+, Medium 50-79,
   Low below 50) from the scripted evidence only. Site observation 0-40
   (fetched substantial 40, fetched thin 25, no website 40, fetch failed 5).
   Gap evidence 0-25 (no AI chat widget seen 25, chat widget present 10, no
   website 25, fetch failed 0). Contact reachability 0-25 (WhatsApp confirmed
   25, phone 15, email 10). Business substance 0-10 (rated 4.0+ with 10+ reviews 10).
   No website is not a penalty: a Maps+WhatsApp-only business is a normal
   pattern, and for the AI-agent pitch the website is irrelevant.
5. `draft.py` — AI-agent outreach templates, vertical-aware (cita/mesa/visita),
   polite usted in Spanish, clear CTA naming what the clip shows, under
   65 words. Two openings: has-booking (names the booking they have, pitches
   the AI layer on top) and needs-agent (clients write in, nobody answers).
   Never mentions "no booking".
6. `append.py` — dedupe vs the CRM by normalised name, website host, and phone
   digits, dynamic first-free-row lookup, chunked appends of 25 rows, read-back
   verify. Writes the confidence into column Z.
7. `topup.py` — extra harvest by neighbourhood when a city needs more leads.

## Promotion rule (Tier B to Tier A)

Low first, then Medium, then High. Tier A exists to get real data, so it goes
where the data is thinnest: the fetch-failed leads are the only ones the script
could not see at all, and the live check is the only source of truth for them.
A promotion is a live browser check that confirms the gap and the WhatsApp
number; if confirmed, the row becomes Tier A (V becomes Verified).

## Lessons baked in

- A bare "404" substring causes false broken-site flags; match "404 not found"
  or "error 404" only.
- One CLI append of 162 rows hits the OS argument limit; chunk appends at 25.
- Maps business names are keyword-stuffed; clean them (split on colon/pipe/URL,
  max 4 words, no dangling preposition) for the draft and column B.
- Before promoting, filter out harvest noise: chains, landmarks, government
  offices (a Holiday Inn, a Cinepolis, a monument, a customs office all slipped
  into the Tijuana run from broad place queries).

## Environment

These scripts call the local `local-search` and `places` CLIs and the Google
Sheets CLI for CRM reads and appends. They are written for the environment they
were built in; the CLIs and the CRM sheet ID in `append.py` need to match
wherever they run.

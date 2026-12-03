# Tier B Lead Scripts — Ultra-Marathon Mode

Bulk SMB lead search for Stainless Studio. Finds small and medium businesses with
no AI agent and pitches them a 24/7 AI agent (answers questions, cancels in
natural language, sends reminders, books). 200 leads per city, 100 cities,
20,000 leads total.

## What lives here, and what does not

- **Here (this repo):** the mode instructions (`ultra-marathon-mode.md`) and all
  the scripts that run Tier B (`tierb/`). This repo is the source of truth for
  how Tier B works.
- **NOT here:** the lead data. The CRM lives in Google Sheets ("Stainless Studio
  - Freelance Client Acquisition CRM (Nov 2026)", Leads CRM tab). Sheets stay in
  Google Sheets. No lead data, no credentials, and no API keys are committed to
  this repo.

## Layout

- `ultra-marathon-mode.md` — the mode: purpose, city list, verticals, the
  several harvest channels, the pipeline, the two-tier verification, the
  promotion rule, autonomous operation, and the AI-agent priority rules.
- `tierb/harvest.py` — channel A: bulk place discovery via `local-search`.
- `tierb/maps_browser_brief.md` — channel B: the brief for a browser task that
  harvests Google Maps by scrolling (search a vertical + area, scroll the
  results list, capture each card, click in for phone and website).
- `tierb/merge_harvest.py` — combines all harvest channels into one list,
  dedupes across channels, applies the blocklist.
- `tierb/gapcheck.py` — fetches each website, extracts the AI-agent gap and the
  other signals, scores 100% AI agent.
- `tierb/draft.py` — AI-agent outreach templates (five-part structure, see the
  mode file), vertical-aware, usted form, under 65 words.
- `tierb/whatsapp_finder.py` — finds WhatsApp numbers (CONFIRMED from a wa.me
  link on the business's own site, else CANDIDATE from the Maps phone).
- `tierb/confidence.py` — Tier B confidence 0-100 and level (High 80+, Medium
  50-79, Low below 50).
- `tierb/append.py` — dedupes vs the CRM, appends in chunks of 25, read-back
  verifies.
- `tierb/topup.py` — extra harvest by neighbourhood when a city needs more leads.
- `tierb/README.md` — pipeline order, scoring, promotion rule, lessons baked in.

## Pipeline order

1. Harvest on several channels at once (`harvest.py`, browser Maps via
   `maps_browser_brief.md`, Places, web search), then `merge_harvest.py`.
2. `gapcheck.py` — the only gap is "no AI agent". Booking is context only.
3. `whatsapp_finder.py`, then `confidence.py`.
4. `draft.py` — five-part template: greeting, problem (no AI agent), identity +
   offer ("I build you"), CTA naming what the clip shows, sign-off Maximo.
5. `append.py` — to the Google Sheet. Nothing sends.

## Rules that matter

- The only gap is "no AI agent". "No booking" is not a gap and never appears in
  a draft, a gap description, or a score. A booking form books; it does not
  answer questions, send reminders, or cancel in natural language, and a
  live-chat widget is not an AI agent.
- The draft problem is always "no AI agent", never "nobody answers" (that mixes
  the human staff with the AI agent). The offer always connects Maximo to the
  agent with "I build you" (Le construyo), never a bare "an agent exists".
  The offer names the general questions the agent answers, so the reader does
  not think the agent is only for reservations or bookings: it is general.
  Restaurants get hours, menu, location, directions; every other vertical gets
  hours, location, services, prices.
- Draft language: the site's English ratio decides when the site was read.
  When it could not be read, the lead's country decides (US/CA/GB/AU/IE/NZ get
  English, MX gets Spanish). Never default a US lead to Spanish because its
  site was unreadable.
- Tier B is a scripted check only, never presented as verified, never sent
  without a live browser check first. Tier A is the live-browser verification.
- Promotion order is Low first, then Medium, then High. Only the Tier A live
  check can disprove the AI-agent gap (the business already runs an AI agent).

## Environment

These scripts call the local `local-search` and `places` CLIs and the Google
Sheets CLI for CRM reads and appends. They are written for the environment they
were built in; the CLIs and the CRM sheet ID in `append.py` need to match
wherever they run.

# Browser Maps harvest — Tier B channel B

A browser task that harvests Google Maps by scrolling, for one vertical in one
area. This is a Tier B harvest channel, NOT a Tier A verification: it is a quick
scroll-and-capture, not a per-lead deep visit. That is why it is faster than Tier A.

## What the browser does

1. Open https://www.google.com/maps (signed out is fine).
2. Search for the query, e.g. `dentists in Tijuana, Zona Rio` or
   `dentistas en Tijuana, Zona Rio`. Use the query given in the task.
3. Wait for the results list on the left to load. Scroll the results pane to the
   bottom, slowly, until no new results appear (the list loads about 20 at a time).
   Do NOT click anything while scrolling; just capture the list.
4. For every result card in the list, capture: name, star rating, review count,
   category (e.g. Dentist, Barber shop), and the short address line. Skip obvious
   chains, landmarks, and government offices by name (Holiday Inn, Ibis, Cinepolis,
   monuments, customs) — do not capture them.
5. Then click into each captured card, one at a time, and from the details pane
   capture: phone number, website URL, full address, and hours if shown. Then go
   back to the list and continue with the next card. If a card has no phone and no
   website, keep it anyway (name + Maps listing is enough for Tier B).
6. Stop after the target count for this query (given in the task, usually 20), or
   when the list is exhausted, whichever comes first. Do not spend more than
   about 15 minutes on one query.

## Output

Write one JSON file to the path given in the task (e.g.
`~/workspace/ss-lead-search/ultra-marathon/tierb/browser-maps-tijuana-dental.json`).
Format (the shared candidate format, same as harvest.py output):

```json
{
  "city": "Tijuana",
  "area": "Zona Rio",
  "vertical": "dental",
  "source_channel": "browser_maps",
  "candidates": [
    {
      "place_id": "",
      "vertical": "dental",
      "name": "Dental Royal",
      "address": {"locality": "Tijuana", "country": "MX", "formatted": "Av ..."},
      "phone": "+52 664 123 4567",
      "website": "https://dentalroyal.mx",
      "description": "Dentist",
      "latitude": null,
      "longitude": null,
      "maps_url": "https://www.google.com/maps/place/...",
      "rating": 4.8,
      "reviews": 120,
      "source_channel": "browser_maps"
    }
  ]
}
```

- `place_id` is empty for this channel: Google Maps in the browser does not expose
  a stable place id in the list. The merge step dedupes by name + phone and by
  name + website host instead. Always include `maps_url` (the URL of the details
  pane for that business); it is the only stable identifier this channel has.
- `rating` and `reviews` come from the list card (the stars and the count in
  parentheses). If a card shows no rating, leave them null.
- `address.formatted` is the short address line from the card or the details pane.
- Do NOT message, call, or contact any business. Do NOT fill any form. Only read
  pages and capture what Maps shows.

## After the run

The runner merges this file with the other channels using
`merge_harvest.py --in <files...> --city <city> --out candidates.json`, then runs
`gapcheck.py` on the merged file. The browser file is kept as the channel's raw
record; the merged file is what gapcheck reads.

#!/usr/bin/env python3
"""Unit tests for the Dec 5, 2026 channel expansion (Joe: "do 4 and 5").

  (1) harvest.assemble_queries: --max-specific 0 queries ALL specific types
      per vertical (the new default); a positive number caps the slice and
      --type-offset rotates it.
  (2) websearch_harvest: browser.search results convert to the shared
      candidate format with source_channel "web_search"; aggregator URLs are
      skipped, phones are pulled from snippets, Facebook URLs are kept.
  (3) places_enrich: candidates missing a phone get it from
      details.phone_numbers.e164_number, ratings fill in, and closed
      businesses are flagged.

Run: python3 test_channels_450.py
"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harvest import assemble_queries, VERTICALS  # noqa: E402
from smb_types import VERTICAL_QUERIES  # noqa: E402
import websearch_harvest  # noqa: E402
import places_enrich  # noqa: E402


def test_max_specific_zero_queries_all():
    # home: 5 broad + 77 specific = 82 queries with the new default (0 = all).
    q = assemble_queries("home", "Tijuana", 0)
    assert len(q) == len(VERTICALS["home"]) + len(VERTICAL_QUERIES["home"]), len(q)
    assert len(q) == 82, len(q)
    # dental: 4 broad + 2 specific = 6.
    assert len(assemble_queries("dental", "Tijuana", 0)) == 6
    # total across all 16 verticals: 70 broad + 450 specific = 520.
    total = sum(len(assemble_queries(v, "Tijuana", 0)) for v in VERTICALS)
    assert total == 520, total


def test_max_specific_positive_caps_and_rotates():
    q12 = assemble_queries("home", "Tijuana", 12)
    assert len(q12) == 5 + 12, len(q12)
    q_off = assemble_queries("home", "Tijuana", 12, type_offset=12)
    assert len(q_off) == 17
    assert q_off[5:] != q12[5:], "offset must rotate the slice"


def test_websearch_converts_and_skips_aggregators():
    results = [
        {"title": "Bright Smile Dental - Doha", "url": "https://brightsmile.qa",
         "snippet": "Family dental clinic. Call +974 4412 3456 for appointments."},
        {"title": "Best Dentists in Doha", "url": "https://www.yelp.com/search?find_desc=Dentists&find_loc=Doha",
         "snippet": "Top 10 dentists."},
        {"title": "Luna Nails Doha", "url": "https://www.facebook.com/lunanailsdoha",
         "snippet": "Nail salon open daily."},
        {"title": "No Contact Business", "url": "",
         "snippet": "A business with no phone and no website."},
    ]
    with tempfile.TemporaryDirectory() as d:
        inp = os.path.join(d, "in.json")
        out = os.path.join(d, "out.json")
        json.dump(results, open(inp, "w"))
        sys.argv = ["websearch_harvest.py", "--in", inp, "--city", "Doha",
                    "--location", "Doha, Qatar", "--country", "QA",
                    "--country-code", "+974", "--vertical", "dental", "--out", out]
        websearch_harvest.main()
        data = json.load(open(out))
    cands = data["candidates"]
    assert len(cands) == 2, [c["name"] for c in cands]
    by_name = {c["name"]: c for c in cands}
    assert by_name["Bright Smile Dental"]["phone"] == "+97444123456", by_name["Bright Smile Dental"]
    assert by_name["Bright Smile Dental"]["website"] == "https://brightsmile.qa"
    assert by_name["Bright Smile Dental"]["source_channel"] == "web_search"
    # Facebook URL is kept as the website (only web presence for many SMBs).
    assert by_name["Luna Nails Doha"]["website"] == "https://www.facebook.com/lunanailsdoha"
    # The Yelp aggregator and the no-contact result are skipped.


def test_places_enrich_fills_phone_rating_and_flags_closed():
    cands = {"city": "Tijuana", "location": "Tijuana, Mexico", "candidates": [
        {"place_id": "111", "vertical": "dental", "name": "No Phone Dental",
         "phone": "", "website": "https://nophone.example"},
        {"place_id": "222", "vertical": "salon", "name": "Has Phone Salon",
         "phone": "+526641112233", "website": "", "rating_count": None},
        {"place_id": "", "vertical": "clinic", "name": "No Place Id",
         "phone": "", "website": ""},
    ]}
    fake = {
        "111": {"details": {"phone_numbers": {"e164_number": "+526649998877"},
                            "rating": {"avg_rating": 4.8, "num_rating": 120},
                            "is_permanently_closed": False,
                            "is_temporarily_closed": False}},
        "222": {"details": {"phone_numbers": {"e164_number": "+526641112233"},
                            "rating": {"avg_rating": 4.2, "num_rating": 30},
                            "is_permanently_closed": True,
                            "is_temporarily_closed": False}},
    }
    orig = places_enrich.run_details
    places_enrich.run_details = lambda ids: {i: fake[i] for i in ids if i in fake}
    try:
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "in.json")
            out = os.path.join(d, "out.json")
            json.dump(cands, open(inp, "w"))
            sys.argv = ["places_enrich.py", "--in", inp, "--out", out]
            places_enrich.main()
            data = json.load(open(out))
    finally:
        places_enrich.run_details = orig
    by_name = {c["name"]: c for c in data["candidates"]}
    assert by_name["No Phone Dental"]["phone"] == "+526649998877"
    assert by_name["No Phone Dental"]["rating_count"] == 120
    assert by_name["No Phone Dental"]["rating_avg"] == 4.8
    assert by_name["Has Phone Salon"]["phone"] == "+526641112233", "existing phone is never overwritten"
    assert by_name["Has Phone Salon"]["rating_count"] == 30
    assert by_name["Has Phone Salon"].get("closed") is True
    assert by_name["No Place Id"]["phone"] == "", "no place_id means no enrichment"
    assert "places" in by_name["No Phone Dental"]["source_channel"]


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
    print(f"{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

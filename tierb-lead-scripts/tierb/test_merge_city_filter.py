#!/usr/bin/env python3
"""Unit tests for merge_harvest.py city filtering (fixed Dec 3, 2026).

The old filter required the Latin city name inside the locality string, so
it rejected every Abu Dhabi result whose locality came back in Arabic
("أبوظبي") or as a neighborhood ("Al Reem Island"): a 773-candidate merge
collapsed to 1 row. The filter now uses harvest.city_matches, which accepts
the Latin name, the Arabic alias, and an empty locality, and rejects a
different city in any script.

Run: python3 test_merge_city_filter.py
"""

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _cand(pid, name, locality, region, country="AE"):
    return {"place_id": pid, "vertical": "dental", "name": name,
            "address": {"country": country, "locality": locality,
                        "region": region},
            "phone": "+9712000000" + pid[-1], "website": "",
            "description": "", "latitude": None, "longitude": None,
            "maps_url": ""}


def test_arabic_and_neighborhood_localities_kept():
    import merge_harvest
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, "in.json")
        out = os.path.join(tmp, "out.json")
        json.dump({"candidates": [
            _cand("1", "Arabic Locality Clinic", "أبوظبي", "أبوظبي"),
            _cand("2", "Neighborhood Salon", "Al Reem Island", "Abu Dhabi"),
            _cand("3", "Latin City Gym", "Abu Dhabi", "Abu Dhabi"),
            _cand("4", "Empty Locality Vet", "", ""),
            _cand("5", "Dubai Clinic", "Dubai", "Dubai"),
            _cand("6", "Ajman Arabic Clinic", "عجمان", "عجمان"),
        ]}, open(inp, "w"))
        sys.argv = ["merge_harvest.py", "--in", inp, "--city", "Abu Dhabi",
                    "--country", "AE", "--out", out]
        merge_harvest.main()
        merged = json.load(open(out))["candidates"]
        kept = {c["place_id"] for c in merged}
        assert kept == {"1", "2", "3", "4"}, kept


def test_blocklist_still_applied():
    import merge_harvest
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, "in.json")
        out = os.path.join(tmp, "out.json")
        json.dump({"candidates": [
            _cand("1", "Good Dental", "Abu Dhabi", "Abu Dhabi"),
            _cand("2", "Holiday Inn Dental", "Abu Dhabi", "Abu Dhabi"),
        ]}, open(inp, "w"))
        sys.argv = ["merge_harvest.py", "--in", inp, "--city", "Abu Dhabi",
                    "--country", "AE", "--out", out]
        merge_harvest.main()
        merged = json.load(open(out))["candidates"]
        assert [c["place_id"] for c in merged] == ["1"], merged


def test_rerun_merge_accepts_list_channel():
    # Re-merging an already-merged file must not crash: the merge itself
    # stores source_channel as a list, and the per-channel count used the
    # raw value as a dict key (unhashable list -> TypeError, Dec 4, 2026).
    import merge_harvest
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, "in.json")
        out = os.path.join(tmp, "out.json")
        a = _cand("1", "Merged Once Dental", "Abu Dhabi", "Abu Dhabi")
        a["source_channel"] = ["local_search", "web_search"]
        b = _cand("2", "Fresh Salon", "Abu Dhabi", "Abu Dhabi")
        json.dump({"candidates": [a, b]}, open(inp, "w"))
        sys.argv = ["merge_harvest.py", "--in", inp, "--city", "Abu Dhabi",
                    "--country", "AE", "--out", out]
        merge_harvest.main()
        merged = json.load(open(out))["candidates"]
        assert {c["place_id"] for c in merged} == {"1", "2"}, merged
        once = next(c for c in merged if c["place_id"] == "1")
        assert once["source_channel"] == ["local_search", "web_search"], once


def test_muharraq_arabic_alias():
    # Muharraq alias added Dec 4, 2026: locality المحرق is kept for
    # Muharraq, and Manama's المنامة is rejected (different city).
    import harvest
    assert harvest.city_matches("Muharraq", "المحرق", "")
    assert harvest.city_matches("Muharraq", "Muharraq", "")
    assert not harvest.city_matches("Muharraq", "المنامة", "")
    assert not harvest.city_matches("Muharraq", "Manama", "")


def test_riffa_arabic_alias():
    # Riffa alias added Dec 4, 2026: locality الرفاع is kept for Riffa,
    # and Manama's المنامة / Muharraq's المحرق are rejected.
    import harvest
    assert harvest.city_matches("Riffa", "الرفاع", "")
    assert harvest.city_matches("Riffa", "Riffa", "")
    assert not harvest.city_matches("Riffa", "المنامة", "")
    assert not harvest.city_matches("Riffa", "المحرق", "")
    assert not harvest.city_matches("Riffa", "Manama", "")


def test_penang_region_code_alias():
    # Penang, Dec 5, 2026: local-search returns town localities
    # (George Town, Jelutong) with region code "PNG" (Pulau Pinang), never
    # the string "Penang"; city_matches rejected 2,832 of 2,833 places.
    import harvest
    assert harvest.city_matches("Penang", "George Town", "PNG")
    assert harvest.city_matches("Penang", "Jelutong", "PNG")
    assert harvest.city_matches("Penang", "Gelugor", "Penang")
    assert harvest.city_matches("Penang", "Bayan Lepas", "Pulau Pinang")
    assert harvest.city_matches("Penang", "Penang", "")
    assert not harvest.city_matches("Penang", "Kuala Lumpur", "WLY")
    assert not harvest.city_matches("Penang", "Johor Bahru", "JHR")


def test_merge_country_full_name_keeps_iso_code_rows():
    # Malaysia run, Dec 5, 2026: merge_harvest.py --country Malaysia
    # collapsed the merge to 0 rows because it compared the flag
    # ("MALAYSIA") directly against the ISO code in the data ("MY").
    # The flag is now normalized the same way harvest.py normalizes it.
    import merge_harvest
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, "in.json")
        out = os.path.join(tmp, "out.json")
        json.dump({"candidates": [
            _cand("1", "KL Dental", "Kuala Lumpur", "Kuala Lumpur",
                  country="MY"),
            _cand("2", "Singapore Dental", "Singapore", "Singapore",
                  country="SG"),
        ]}, open(inp, "w"))
        sys.argv = ["merge_harvest.py", "--in", inp, "--city",
                    "Kuala Lumpur", "--country", "Malaysia", "--out", out]
        merge_harvest.main()
        merged = json.load(open(out))["candidates"]
        kept = {c["place_id"] for c in merged}
        assert kept == {"1"}, kept


def test_country_name_normalizes_to_iso_code():
    # Toronto, Dec 5, 2026: --country Canada kept 0 of 2,832 places
    # because local-search returns address.country as "CA". A full name
    # now maps to its ISO code; a 2-letter code passes through unchanged.
    import harvest
    assert harvest.normalize_country("Canada") == "CA"
    assert harvest.normalize_country("CA") == "CA"
    assert harvest.normalize_country("ca") == "CA"
    assert harvest.normalize_country("Australia") == "AU"
    assert harvest.normalize_country("United Kingdom") == "GB"
    assert harvest.normalize_country("UK") == "GB"
    assert harvest.normalize_country("Bahrain") == "BH"
    assert harvest.normalize_country("New Zealand") == "NZ"
    assert harvest.normalize_country("Malaysia") == "MY"
    assert harvest.normalize_country("South Africa") == "ZA"
    assert harvest.normalize_country("Mexico") == "MX"
    assert harvest.normalize_country("MX") == "MX"


TESTS = [test_arabic_and_neighborhood_localities_kept,
         test_blocklist_still_applied,
         test_rerun_merge_accepts_list_channel,
         test_muharraq_arabic_alias,
         test_riffa_arabic_alias,
         test_penang_region_code_alias,
         test_merge_country_full_name_keeps_iso_code_rows,
         test_country_name_normalizes_to_iso_code]

if __name__ == "__main__":
    for t in TESTS:
        t()
        print("PASS %s" % t.__name__)
    print("%d/%d tests passed" % (len(TESTS), len(TESTS)))

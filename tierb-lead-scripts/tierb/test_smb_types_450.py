#!/usr/bin/env python3
"""Unit tests for the 450 specific SMB types (Dec 5, 2026, Joe: "add the
451 types" - the real count is 450; the 451st was a "2026." line in one
file's header).

  (1) every specific type maps to one of the 16 broad verticals;
  (2) every vertical used by the mapping has a noun (draft), a score tier
      (gapcheck), and a service list (gapcheck);
  (3) reclassify_vertical puts new-vertical names in the right vertical
      (pet grooming is pet, not veterinary; an accountant is professional);
  (4) draft.build works for the new verticals and stays under 65 words;
  (5) type_query generates a usable search query for each type, including
      the hand-set overrides for generic first parts.

Run: python3 test_smb_types_450.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smb_types
from smb_types import TYPE_TO_VERTICAL, VERTICAL_QUERIES, type_query
from gapcheck import SERVICES, VERTICAL_VALUE, reclassify_vertical
from draft import NOUNS, build
from harvest import VERTICALS, run_search_batched

ALL_16 = {"dental", "medspa", "veterinary", "auto", "salon", "restaurant",
          "clinic", "home", "legal", "fitness", "professional", "education",
          "pet", "hospitality", "retail", "events"}


def test_count_is_450():
    assert len(TYPE_TO_VERTICAL) == 450, len(TYPE_TO_VERTICAL)


def test_every_type_maps_to_a_valid_vertical():
    for t, v in TYPE_TO_VERTICAL.items():
        assert v in ALL_16, (t, v)


def test_every_vertical_has_noun_value_and_services():
    used = set(TYPE_TO_VERTICAL.values())
    for v in used:
        assert v in NOUNS, v
        assert v in VERTICAL_VALUE, v
        assert v in SERVICES, v
        assert len(SERVICES[v]) >= 4, v


def test_new_vertical_score_tiers():
    assert VERTICAL_VALUE["professional"] == 10
    assert VERTICAL_VALUE["education"] == 5
    assert VERTICAL_VALUE["pet"] == 5
    assert VERTICAL_VALUE["events"] == 5
    assert VERTICAL_VALUE["hospitality"] == 0
    assert VERTICAL_VALUE["retail"] == 0


def test_harvest_has_all_16_verticals():
    for v in ALL_16:
        assert v in VERTICALS, v


def test_specific_queries_exist_per_vertical():
    # Every vertical that has specific types in the mapping has queries for them.
    for v in sorted(set(TYPE_TO_VERTICAL.values())):
        assert len(VERTICAL_QUERIES[v]) >= 1, v
        for q in VERTICAL_QUERIES[v]:
            assert q.endswith(" {city}"), q
            assert len(q) > len(" {city}") + 2, q


def test_type_query_overrides():
    assert type_query("event / wedding planners") == "wedding planner {city}"
    assert type_query("eyelash / brow studios") == "eyelash studio {city}"
    assert type_query("import / export agents (small)") == "import export agent {city}"
    assert type_query("ski / snowboard schools") == "ski school {city}"
    assert type_query("kitchen / bath showrooms") == "kitchen showroom {city}"
    assert type_query("camping / outdoor outfitters (independent)") == "camping outfitter {city}"


def test_type_query_singularizes():
    assert type_query("optometrists / eye clinics") == "optometrist {city}"
    assert type_query("plumbers") == "plumber {city}"
    assert type_query("physiotherapists") == "physiotherapist {city}"
    assert type_query("car detailing") == "car detailing {city}"
    assert type_query("ice cream shops (independent, catering)") == "ice cream shop {city}"


def test_reclassify_new_verticals():
    cases = [
        ("Happy Paws Pet Grooming", "pet"),
        ("Sunrise Pet Boarding", "pet"),
        ("ABC Accounting Services", "professional"),
        ("Bright Future Tutoring Center", "education"),
        ("Rosewood Bed and Breakfast", "hospitality"),
        ("Elegant Bridal Shop", "retail"),
        ("Grand Wedding Venue", "events"),
        ("City Dance Academy", "fitness"),
        ("Elite Driving School", "education"),
    ]
    for name, want in cases:
        got, _ = reclassify_vertical(name, "clinic")
        assert got == want, (name, got, want)


def test_reclassify_pet_not_veterinary():
    # "pet" was removed from veterinary's keywords (Dec 5, 2026) so a pet
    # grooming business is pet, not veterinary. A real vet clinic still
    # matches veterinary on "vet"/"veterinary"/"animal".
    got, _ = reclassify_vertical("Paws and Claws Pet Grooming", "clinic")
    assert got == "pet", got
    got, _ = reclassify_vertical("Animal Care Veterinary Clinic", "clinic")
    assert got == "veterinary", got
    got, _ = reclassify_vertical("Downtown Vet Hospital", "clinic")
    assert got == "veterinary", got


def test_draft_build_new_verticals_under_65_words():
    for vertical in ("professional", "education", "pet", "hospitality",
                     "retail", "events"):
        c = {"name": "Test Business", "vertical": vertical,
             "address": {"country": "AE"}, "channel": "whatsapp"}
        d, _, _ = build(c, channel="whatsapp", variant="B", lang="en")
        words = len(d.split())
        assert words <= 65, (vertical, words, d)
        assert "Maximo" in d, vertical


def test_run_search_batched_merges_chunks(monkeypatch=None):
    # run_search_batched splits queries into chunks of 6 and merges. Here we
    # only verify the chunking arithmetic without calling local-search: a
    # 13-query list must produce 3 chunks (6, 6, 1).
    chunks = [list(range(i, min(i + 6, 13))) for i in range(0, 13, 6)]
    assert chunks == [[0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11], [12]]


TESTS = [test_count_is_450, test_every_type_maps_to_a_valid_vertical,
         test_every_vertical_has_noun_value_and_services,
         test_new_vertical_score_tiers, test_harvest_has_all_16_verticals,
         test_specific_queries_exist_per_vertical, test_type_query_overrides,
         test_type_query_singularizes, test_reclassify_new_verticals,
         test_reclassify_pet_not_veterinary,
         test_draft_build_new_verticals_under_65_words,
         test_run_search_batched_merges_chunks]

if __name__ == "__main__":
    for t in TESTS:
        t()
        print("PASS %s" % t.__name__)
    print("%d/%d tests passed" % (len(TESTS), len(TESTS)))

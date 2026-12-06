#!/usr/bin/env python3
"""Unit tests for harvest.py 429 backoff + pacing (fixed Dec 5, 2026).

The Sydney run fired ~87 local-search calls in ~35s with no pacing and
hit HTTP 429; run_search treated any non-zero exit as a dead chunk, so
11 of 16 verticals came back empty (329 candidates instead of ~1000+).
run_search now backs off 60s and retries once on a 429, and
run_search_batched paces 2s between chunks (mode doc failure handling:
back off, slow to 1 request per 2 seconds, resume).

Run: python3 test_harvest_rate_limit.py
"""

import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import harvest


class _FakeResult:
    def __init__(self, returncode, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def test_run_search_retries_once_on_429():
    calls = []
    sleeps = []
    orig_run = harvest.subprocess.run
    orig_sleep = harvest.time.sleep
    try:
        def fake_run(cmd, capture_output, text, timeout):
            calls.append(list(cmd))
            if len(calls) == 1:
                return _FakeResult(1, "", "local_search HTTP 429 Too Many Requests")
            return _FakeResult(0, '{"results": [{"place_id": "1"}]}', "")
        harvest.subprocess.run = fake_run
        harvest.time.sleep = lambda s: sleeps.append(s)
        results = harvest.run_search(["dentists in Sydney"], "Sydney")
        assert results == [{"place_id": "1"}], results
        assert len(calls) == 2, calls
        assert sleeps == [60], sleeps
    finally:
        harvest.subprocess.run = orig_run
        harvest.time.sleep = orig_sleep


def test_run_search_gives_up_after_one_retry():
    calls = []
    sleeps = []
    orig_run = harvest.subprocess.run
    orig_sleep = harvest.time.sleep
    try:
        def fake_run(cmd, capture_output, text, timeout):
            calls.append(1)
            return _FakeResult(1, "", "local_search HTTP 429 Too Many Requests")
        harvest.subprocess.run = fake_run
        harvest.time.sleep = lambda s: sleeps.append(s)
        results = harvest.run_search(["dentists in Sydney"], "Sydney")
        assert results == [], results
        assert len(calls) == 2, calls
        assert sleeps == [60], sleeps
    finally:
        harvest.subprocess.run = orig_run
        harvest.time.sleep = orig_sleep


def test_run_search_non429_failure_returns_empty_without_retry():
    calls = []
    orig_run = harvest.subprocess.run
    try:
        def fake_run(cmd, capture_output, text, timeout):
            calls.append(1)
            return _FakeResult(1, "", "some other error")
        harvest.subprocess.run = fake_run
        results = harvest.run_search(["dentists in Sydney"], "Sydney")
        assert results == [], results
        assert len(calls) == 1, calls
    finally:
        harvest.subprocess.run = orig_run


def test_run_search_batched_paces_between_chunks():
    sleeps = []
    orig_run_search = harvest.run_search
    orig_sleep = harvest.time.sleep
    try:
        harvest.run_search = lambda chunk, location: [{"place_id": "x"}]
        harvest.time.sleep = lambda s: sleeps.append(s)
        out = harvest.run_search_batched(["q%d" % i for i in range(13)], "Sydney")
        assert len(out) == 3, out
        assert sleeps == [2, 2], sleeps  # 3 chunks -> 2 gaps
    finally:
        harvest.run_search = orig_run_search
        harvest.time.sleep = orig_sleep


TESTS = [test_run_search_retries_once_on_429,
         test_run_search_gives_up_after_one_retry,
         test_run_search_non429_failure_returns_empty_without_retry,
         test_run_search_batched_paces_between_chunks]

if __name__ == "__main__":
    for t in TESTS:
        t()
        print("PASS %s" % t.__name__)
    print("%d/%d tests passed" % (len(TESTS), len(TESTS)))

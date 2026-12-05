#!/usr/bin/env python3
"""Unit tests for the Doha run fixes (Dec 4, 2026):
- harvest.city_matches accepts Doha's Arabic locality (الدوحة) and rejects
  other cities' Arabic localities (e.g. Al Rayyan الريان).
- whatsapp_finder / gapcheck Qatar landline filter: +974 numbers starting
  with 4 are landlines; 5/6/7 are mobiles.
Run: python3 test_doha_landline.py
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from harvest import city_matches
from whatsapp_finder import is_qatar_landline
from gapcheck import is_qatar_landline as gc_is_qatar_landline

fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


# Doha Arabic locality accepted; other Arabic cities rejected.
check("doha arabic locality", city_matches("Doha", "الدوحة", "الدوحة"), True)
check("doha latin locality", city_matches("Doha", "Doha", "Doha"), True)
check("rayyan arabic rejected", city_matches("Doha", "الريان", "الريان"), False)
check("wakrah arabic rejected", city_matches("Doha", "الوكرة", "الوكرة"), False)
check("empty locality accepted", city_matches("Doha", "", ""), True)
# Al Rayyan run, Dec 4, 2026: its own Arabic alias is accepted; Doha's is
# rejected for Al Rayyan, so Doha rows cannot leak into the Al Rayyan run.
check("rayyan arabic locality", city_matches("Al Rayyan", "الريان", "الريان"), True)
check("rayyan latin locality", city_matches("Al Rayyan", "Al Rayyan", "Al Rayyan"), True)
check("doha arabic rejected for rayyan", city_matches("Al Rayyan", "الدوحة", "الدوحة"), False)
check("wakrah arabic rejected for rayyan", city_matches("Al Rayyan", "الوكرة", "الوكرة"), False)
# Al Wakrah run, Dec 4, 2026: its own Arabic alias is accepted; Doha's and
# Al Rayyan's are rejected for Al Wakrah, so no other city's rows leak in.
check("wakrah arabic locality", city_matches("Al Wakrah", "الوكرة", "الوكرة"), True)
check("wakrah latin locality", city_matches("Al Wakrah", "Al Wakrah", "Al Wakrah"), True)
check("doha arabic rejected for wakrah", city_matches("Al Wakrah", "الدوحة", "الدوحة"), False)
check("rayyan arabic rejected for wakrah", city_matches("Al Wakrah", "الريان", "الريان"), False)

# Qatar landline: +974 4xxx xxxx (8 digits after code) and local 4xxxxxxx.
for fn in (is_qatar_landline, gc_is_qatar_landline):
    check(f"{fn.__module__} +9744 landline", fn("+974 4412 3456"), True)
    check(f"{fn.__module__} local 4 landline", fn("44123456"), True)
    check(f"{fn.__module__} +9745 mobile", fn("+974 5512 3456"), False)
    check(f"{fn.__module__} +9746 mobile", fn("+974 6612 3456"), False)
    check(f"{fn.__module__} +9747 mobile", fn("+974 7712 3456"), False)
    check(f"{fn.__module__} local 5 mobile", fn("55123456"), False)
    check(f"{fn.__module__} empty", fn(""), False)
    check(f"{fn.__module__} UAE mobile not qatar landline", fn("+971 551234567"), False)

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("\nALL PASS")

#!/usr/bin/env python3
"""Unit tests for the write-confidence.py replay fix (Dec 5, 2026,
Singapore run): the replay must apply append.py's finder
effective-status upgrade before deduping. Without it, a row gapcheck
called "confirmed" whose finder result is "landline" is kept by the
replay but skipped by append.py, so the counts diverge (Singapore:
352 vs 349) and the downstream batch dedupe shifts too.
Run: python3 test_write_confidence.py
"""
import importlib.util
import sys

_spec = importlib.util.spec_from_file_location(
    "write_confidence", __file__.rsplit("/", 1)[0] + "/write-confidence.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
replay_kept = _mod.replay_kept

fails = []


def check(label, got, want):
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")
    else:
        print(f"ok: {label}")


def row(name, pid, phone, status, emails=None, website=""):
    return {"name": name, "place_id": pid, "phone": phone,
            "whatsapp_status": status, "draft": "Hi team, draft. Maximo",
            "draft_gap": "", "website": website,
            "site": {"emails": emails or []}}


CRM = {"names": [], "websites": [], "phones": []}

# A row gapcheck called "confirmed" (wa.me link on the site) whose finder
# result is "landline" (the site links its +65 6... landline on wa.me):
# append.py upgrades it to landline and skips it (no email). The replay
# must skip it too when given the finder map. The Maps phone is a mobile
# (+65 8...): the row is skipped only because of the finder result, so a
# later row sharing that phone tests the batch dedupe, not the landline
# filter (a landline Maps phone is skipped by append.py on its own).
divergent = row("Little Island Brewing", "p1", "+6581234567", "confirmed")
finder = {"p1": {"place_id": "p1", "confidence": "landline",
                 "source": "landline number, not on WhatsApp"}}
check("finder-landline row skipped by replay (with finder map)",
      [r["name"] for r in replay_kept([dict(divergent)], CRM, finder)], [])
check("same row kept without a finder map (old behaviour)",
      [r["name"] for r in replay_kept([dict(divergent)], CRM, None)],
      ["Little Island Brewing"])

# A finder-landline row WITH an email is kept: the email is the contact path.
with_email = row("Alcove House", "p2", "+6563365320", "confirmed",
                 emails=["hello@alcove.example"])
check("finder-landline row with email is kept",
      [r["name"] for r in replay_kept([dict(with_email)], CRM, finder)],
      ["Alcove House"])

# Batch dedupe follows the upgrade: when the divergent row is skipped,
# its phone is not in the batch set, so a later row sharing that phone
# is kept (append.py's behaviour). Without the upgrade the later row
# would be dropped as a batch duplicate.
later = row("Jeansfix", "p3", "+6581234567", "candidate")
kept = replay_kept([dict(divergent), dict(later)], CRM, finder)
check("later row sharing the skipped row's phone is kept",
      [r["name"] for r in kept], ["Jeansfix"])

# A normal confirmed row is kept, and a gapcheck-landline row is skipped.
normal = row("Normal Salon", "p4", "+6581234567", "confirmed")
gap_landline = row("Landline Shop", "p5", "+6561234567", "landline")
kept = replay_kept([dict(normal), dict(gap_landline)], CRM, {})
check("normal confirmed kept, gapcheck landline skipped",
      [r["name"] for r in kept], ["Normal Salon"])

if fails:
    print(f"\n{len(fails)} FAILURES:")
    for f in fails:
        print("FAIL", f)
    sys.exit(1)
print(f"\nALL PASS ({len(fails)} failures)")

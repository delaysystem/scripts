#!/usr/bin/env python3
"""
==============================================================================
TuBot Salesforce Channel Setup Wizard (Zero-Mock Interactive CLI)
==============================================================================
Thin wrapper around the canonical post-install module
(tubot-sf-app/scripts/tubot_postinstall.py).

Flow:
  0. Optionally creates a new scratch org (-s/--create-scratch-org).
  1-6. Delegates the full interactive post-install to
     tubot_postinstall.run_postinstall() against the resolved org.

For post-install on ONE specific org without scratch creation, run the module
directly (or via the curl one-liner shown in tubot__Panel_Settings) and pick
the org in the wizard:

  python3 tubot-sf-app/scripts/tubot_postinstall.py
==============================================================================
"""

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import List, Optional

# Resolve the canonical post-install module shipped with the package.
_POSTINSTALL_CANDIDATES = [
    Path(__file__).resolve().parent.parent / "tubot-sf-app" / "scripts",
    Path(__file__).resolve().parent / "tubot_postinstall.py",
    Path.cwd() / "tubot-sf-app" / "scripts",
]
for _candidate in _POSTINSTALL_CANDIDATES:
    _dir = _candidate if _candidate.is_dir() else _candidate.parent
    if (_dir / "tubot_postinstall.py").exists():
        sys.path.insert(0, str(_dir))
        break

try:
    from tubot_postinstall import (  # noqa: E402
        TUBOT_POSTINSTALL_VERSION,
        build_parser,
        ensure_tubot_package_installed,
        package_version_aliases,
        log_error,
        log_info,
        log_phase,
        log_success,
        log_warn,
        run_postinstall,
        run_sf,
    )
except ImportError as exc:
    print(f"[ERROR] Could not import tubot_postinstall module: {exc}", file=sys.stderr)
    print("[ERROR] Expected at tubot-sf-app/scripts/tubot_postinstall.py", file=sys.stderr)
    sys.exit(1)


def free_oldest_scratch_org(dev_hub: str) -> bool:
    """Find and delete the oldest active scratch org in the Dev Hub to free capacity."""
    log_info(f"Querying oldest ActiveScratchOrg in Dev Hub '{dev_hub}'...")
    soql = "SELECT Id, ScratchOrg, SignupUsername, CreatedDate, OrgName FROM ActiveScratchOrg ORDER BY CreatedDate ASC LIMIT 1"
    res = run_sf(["data", "query", "--query", soql, "--target-org", dev_hub])
    records = res.get("data", {}).get("result", {}).get("records", [])
    if not records:
        log_warn("No ActiveScratchOrg records found in Dev Hub.")
        return False

    oldest = records[0]
    rec_id = oldest["Id"]
    username = oldest.get("SignupUsername", "N/A")
    created = oldest.get("CreatedDate", "N/A")
    log_warn(f"Deleting oldest scratch org '{username}' (Created: {created}, Id: {rec_id}) to free capacity...")

    del_res = run_sf([
        "data", "delete", "record",
        "--sobject", "ActiveScratchOrg",
        "--record-id", rec_id,
        "--target-org", dev_hub,
    ])
    # Also clean up local CLI scratch cache if present
    if username and username != "N/A":
        run_sf(["org", "delete", "scratch", "--target-org", username, "--no-prompt"], timeout=30)

    if del_res["returncode"] == 0:
        log_success(f"Oldest scratch org '{username}' deleted from Dev Hub.")
        time.sleep(3)
        return True
    else:
        log_warn(f"Failed to delete ActiveScratchOrg: {del_res.get('error_msg') or del_res['stderr']}")
        return False

def get_daily_scratch_org_remaining(dev_hub: str) -> Optional[int]:
    """Check remaining daily scratch org signups for the Dev Hub."""
    res = run_sf(["org", "list", "limits", "--target-org", dev_hub])
    if res["returncode"] == 0:
        for limit in res.get("data", {}).get("result", []):
            if limit.get("name") == "DailyScratchOrgs":
                return limit.get("remaining")
    return None

def find_existing_active_scratch_org(dev_hub: Optional[str] = None) -> Optional[str]:
    """Find the most recently active scratch org registered in sf CLI."""
    orgs_res = run_sf(["org", "list"])
    scratch_orgs = orgs_res.get("data", {}).get("result", {}).get("scratchOrgs", [])
    if dev_hub:
        hub_res = run_sf(["org", "display", "--target-org", dev_hub])
        hub_org_id = hub_res.get("data", {}).get("result", {}).get("id")
        if hub_res.get("returncode") != 0 or not hub_org_id:
            log_warn(f"Cannot verify the Dev Hub identity for '{dev_hub}'; refusing to reuse another scratch org.")
            return None
        scratch_orgs = [org for org in scratch_orgs if org.get("devHubId") == hub_org_id]
    active = [
        o for o in scratch_orgs
        if o.get("status") == "Active" and not o.get("isExpired")
    ]
    if not active:
        return None
    active.sort(key=lambda x: str(x.get("createdDate") or x.get("created") or ""), reverse=True)
    best = active[0]
    return best.get("alias") or best.get("username")

def create_scratch_org(
    alias: Optional[str],
    dev_hub: Optional[str],
    duration_days: int,
    scratch_def: Optional[str],
    package_id: Optional[str] = None,
    skip_package_install: bool = False,
) -> str:
    """Create a new scratch org with Omni-Channel, Service Cloud, and TuBot package installed."""
    log_phase("Step 0: Creating Scratch Org")
    resolved_alias = alias if alias and alias != "DEFAULT_SCRATCH_ALIAS" else f"tubot-scratch-{int(time.time()) % 10000}"

    # This package is owned by the partner Dev Hub; never infer another hub.
    dev_hub = dev_hub or "partner"
    if dev_hub != "partner":
        log_error("tubot-sf-app scratch orgs must use the partner Dev Hub.")
        sys.exit(1)

    if not skip_package_install:
        try:
            version_aliases = package_version_aliases()
            configured_ids = {version_id for _, version_id in version_aliases}
            if package_id and package_id not in configured_ids:
                raise RuntimeError("The requested package version is not aliased to tubot-sf-app.")
            if not package_id and not version_aliases:
                raise RuntimeError("No tubot-sf-app version is configured in sfdx-project.json.")
            if not package_id:
                package_id = max(version_aliases, key=lambda item: item[0])[1]
        except RuntimeError as exc:
            log_error(f"{exc} No scratch org was created. Use --skip-package-install for a source-deploy scratch org.")
            sys.exit(1)

    log_info(f"Dev Hub       : {dev_hub}")
    log_info(f"Scratch Alias : {resolved_alias}")
    log_info(f"Duration      : {duration_days} days")

    # Pre-flight check for Dev Hub daily scratch org signups
    daily_remaining = get_daily_scratch_org_remaining(dev_hub)
    if daily_remaining is not None and daily_remaining <= 0:
        log_warn(f"Dev Hub '{dev_hub}' has reached its daily scratch org signup limit (6/6 used in last 24h).")
        log_info("Daily signup limits cannot be freed by deleting orgs (they reset 24 hours after creation).")
        existing_alias = find_existing_active_scratch_org(dev_hub)
        if existing_alias:
            log_success(f"Reusing active scratch org: {BOLD}{existing_alias}{RESET} to continue setup...")
            if not skip_package_install:
                ensure_tubot_package_installed(existing_alias, package_id=package_id)
            return existing_alias
        else:
            log_error(f"Dev Hub '{dev_hub}' has 0 daily scratch org signups remaining and no active scratch orgs are available. Target an existing org with -o/--target-org or wait for the daily limit to reset.")
            sys.exit(1)

    # Resolve scratch def
    if not scratch_def:
        script_dir = Path(__file__).resolve().parent
        candidates = [
            script_dir.parent / "config" / "project-scratch-def.json",
            script_dir / "project-scratch-def.json",
            Path("config/project-scratch-def.json"),
        ]
        for c in candidates:
            if c.exists():
                scratch_def = str(c)
                break

    temp_def_path = None
    if not scratch_def or not os.path.exists(scratch_def):
        temp_fd, temp_def_path = tempfile.mkstemp(prefix="scratch-def-", suffix=".json")
        with os.fdopen(temp_fd, "w") as f:
            json.dump({
                "orgName": "TuBot Test Scratch Org",
                "edition": "Developer",
                "features": ["Communities", "ServiceCloud", "LightningSalesConsole", "LightningServiceConsole"],
                "settings": {
                    "communitiesSettings": {"enableNetworksEnabled": True},
                    "omniChannelSettings": {"enableOmniChannel": True},
                    "lightningExperienceSettings": {"enableS1DesktopEnabled": True},
                },
            }, f, indent=2)
        scratch_def = temp_def_path

    create_args = [
        "org", "create", "scratch",
        "--target-dev-hub", dev_hub,
        "--definition-file", scratch_def,
        "--alias", resolved_alias,
        "--duration-days", str(duration_days),
        "--wait", "15",
        "--set-default",
    ]

    res = None
    for attempt in range(2):
        log_info(f"Creating scratch org '{resolved_alias}' from Dev Hub '{dev_hub}'...")
        res = run_sf(create_args, timeout=900)
        if res["returncode"] == 0:
            break

        err = res.get("error_msg") or res["stderr"] or res["stdout"]
        if "daily scratch org signup limit" in err.lower() or "daily" in err.lower():
            log_warn(f"Dev Hub '{dev_hub}' has reached its daily scratch org signup limit (6/6 used in last 24h).")
            existing_alias = find_existing_active_scratch_org(dev_hub)
            if existing_alias:
                log_success(f"Reusing active scratch org: {BOLD}{existing_alias}{RESET} to continue setup...")
                if temp_def_path and os.path.exists(temp_def_path):
                    os.remove(temp_def_path)
                if not skip_package_install:
                    ensure_tubot_package_installed(existing_alias, package_id=package_id)
                return existing_alias
            else:
                log_error(f"Dev Hub '{dev_hub}' has reached its daily scratch org signup limit and no active scratch orgs were found. Target an existing org or wait for the limit to reset.")
                sys.exit(1)

        if "active scratch org limit" in err.lower() and attempt == 0:
            log_warn(f"Active scratch org limit reached on Dev Hub '{dev_hub}'.")
            if free_oldest_scratch_org(dev_hub):
                log_info("Retrying scratch org creation after freeing oldest scratch org...")
                continue

        if temp_def_path and os.path.exists(temp_def_path):
            os.remove(temp_def_path)
        log_error(f"Failed to create scratch org '{resolved_alias}': {err}")
        sys.exit(1)

    if temp_def_path and os.path.exists(temp_def_path):
        os.remove(temp_def_path)

    scratch_user = res.get("data", {}).get("result", {}).get("username")
    scratch_id = res.get("data", {}).get("result", {}).get("orgId")
    log_success(f"Scratch org created: {BOLD}{resolved_alias}{RESET} ({scratch_id}, User: {scratch_user})")

    # Install TuBot Managed Package into scratch org
    if not skip_package_install:
        ensure_tubot_package_installed(resolved_alias, package_id=package_id)

    return resolved_alias


# ==============================================================================
# Main Orchestrator (scratch creation + delegated post-install)
# ==============================================================================
def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()
    parser.description = (
        "TuBot Salesforce Channel Setup Wizard (Zero-Mock Interactive CLI). "
        "Optionally creates a scratch org, then runs the interactive post-install."
    )
    parser.add_argument("-s", "--create-scratch-org", nargs="?", const="DEFAULT_SCRATCH_ALIAS", default=None, help="Create a new scratch org first and run setup in it (optional alias)")
    parser.add_argument("-d", "--dev-hub", default="partner", help="Partner Dev Hub alias for scratch org creation (must be partner)")
    parser.add_argument("-e", "--duration", "--duration-days", dest="duration_days", type=int, default=7, help="Scratch org duration in days (default: 7)")
    parser.add_argument("--scratch-def", help="Path to project-scratch-def.json")
    args = parser.parse_args(argv)

    if args.version:
        print(TUBOT_POSTINSTALL_VERSION)
        return

    # 0. Create Scratch Org if requested
    if args.create_scratch_org:
        scratch_alias = create_scratch_org(
            alias=args.create_scratch_org if args.create_scratch_org != "DEFAULT_SCRATCH_ALIAS" else getattr(args, "target_org", None),
            dev_hub=args.dev_hub,
            duration_days=args.duration_days,
            scratch_def=args.scratch_def,
            package_id=args.package_id,
            skip_package_install=args.skip_package_install,
        )
        args.target_org = scratch_alias

    run_postinstall(args)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Temporal TuBot ecosystem deploys for branch-scoped e2e testing.

Deploys the worker set as branch-suffixed Cloudflare Workers
(`<base>-t-<slug>`), rewires service bindings to the temporal peers,
probes every generated URL, and tracks state in a local ledger so stale
branch deployments can be recycled without touching staging or prod.

Reuse notes (verified in-tree, not invented):
- Generated-config technique mirrors agentcode/test/live-real-dispatch.ts
  `genConfig` (strip jsonc, patch name/services, write sibling config).
  Configs are written INSIDE each repo dir because wrangler resolves
  relative `tsconfig`/`main` paths against its own cwd (same file).
- RPC caller-key pairs come from docs/secret-inventory.md.
- `wrangler deployments list --name <w> --json` and
  `wrangler delete [name]` flag shapes were taken from the installed
  wrangler 4.105.0 `--help` output.

Secrets: generated mesh keys are uploaded via a 0600 temp `--secrets-file`
(never on the command line). Operator keys (staging encryption/provider
values, which are write-only in Cloudflare and cannot be derived) may be
merged in via `--secrets-file`. Only the web unlock key and the seeder key
are retained, in the 0600 ledger, for `e2e-env`.
"""

import argparse
import base64
import copy
import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# Own convention; must match isTemporalUrl() in
# tubot-sf-app/e2e/harness/login.ts. No production or staging worker name
# contains "-t-" (verified against the six configs below).
TEMPORAL_INFIX = "-t-"
# Own readability choice: keep this many chars of the sanitized branch.
SLUG_KEEP = 12
# Own choices: probe budget per URL; deploy budget covers vite build +
# upload of the largest worker (agentcode web).
PROBE_TIMEOUT_S = 15
DEPLOY_TIMEOUT_S = 600
DELETE_TIMEOUT_S = 120
LIST_TIMEOUT_S = 60
GIT_TIMEOUT_S = 30
PROBE_BODY_CAP = 4096
# Generated sibling configs (removed after deploy; gc sweeps crash leftovers).
TEMPORAL_CONFIG_TEMPLATE = "wrangler.temporal-{slug}.jsonc"
STATE_FILENAME = ".temporal-state.json"
LEDGER_VERSION = 1

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# id -> repo dir, source config, optional build step, probe path, wanted code
# (display only; `up` fails only when the worker does not answer at all).
# Health-path evidence: gateway agentcode/src/index.ts (/health),
# data360 tubot-sf-data360/src/index.ts:1226 (/health), web serves
# agentcode/web/dist assets at /. Proxy/auth/searcher expose no cheap
# unauthenticated route, so / is probed and any HTTP answer counts.
ECOSYSTEM = {
    # data360 first: auth binds DATA360 and data360 binds auth (circular),
    # so ordering only minimizes retries; failures are retried in pass 2.
    "data360": {
        "dir": "tubot-sf-data360",
        "config": "wrangler.jsonc",
        "build": [],
        "health": "/health",
        "want": 200,
    },
    "auth": {
        "dir": "tubot-sf-auth",
        "config": "wrangler.jsonc",
        "build": [],
        "health": "/",
        "want": None,
    },
    "searcher": {
        "dir": "1action-searcher",
        "config": "wrangler.jsonc",
        "build": [],
        "health": "/",
        "want": None,
    },
    "gateway": {
        "dir": "agentcode",
        "config": "wrangler.jsonc",
        "build": [],
        "health": "/health",
        "want": 200,
    },
    "web": {
        "dir": "agentcode",
        "config": "wrangler.web.jsonc",
        "build": ["bun", "run", "web:build"],
        "health": "/",
        "want": 200,
    },
    "proxy": {
        "dir": "tubot-sf-proxy",
        "config": "wrangler.jsonc",
        "build": [],
        "health": "/",
        "want": None,
    },
    # Twin-less temporal-only member (no staging counterpart): bridges the
    # e2e harness to the temporal proxy's ProxyAdmin.register RPC, which is
    # reachable only via service binding. Proxy registrations live in the
    # REGISTRATIONS DO namespace (per-worker-script), so staging-panel
    # registrations are invisible to the temporal proxy; the seeder creates
    # mesh-local ones. Never deployed outside `up`.
    "seeder": {
        "dir": "scripts/temporal-seeder",
        "config": "wrangler.jsonc",
        "build": [],
        "health": "/",
        "want": 200,
    },
}
DEPLOY_ORDER = ["data360", "auth", "searcher", "gateway", "web", "proxy", "seeder"]

# (worker id, var name) groups sharing one generated value. Pairings from
# docs/secret-inventory.md; DATA360_INTERNAL_KEY is held by both ends
# (auth sends at src/index.ts:2738, data360 verifies at src/index.ts:251).
SECRET_PAIRS = [
    [("proxy", "SF_AUTH_CALLER_KEY"), ("auth", "AUTH_CALLER_KEY_PROXY")],
    [("searcher", "SF_AUTH_CALLER_KEY"), ("auth", "AUTH_CALLER_KEY_SEARCHER")],
    [("gateway", "SF_AUTH_CALLER_KEY"), ("web", "SF_AUTH_CALLER_KEY"),
     ("auth", "AUTH_CALLER_KEY_AGENTCODE")],
    [("gateway", "SEARCHER_CALLER_KEY"), ("web", "SEARCHER_CALLER_KEY"),
     ("searcher", "SEARCHER_CALLER_KEY_AGENTCODE")],
    [("proxy", "AGENT_RPC_KEY"), ("gateway", "PROXY_AGENT_CALLER_KEY")],
    [("data360", "SF_AUTH_CALLER_KEY"), ("auth", "AUTH_CALLER_KEY_DATA360")],
    [("auth", "DATA360_INTERNAL_KEY"), ("data360", "DATA360_INTERNAL_KEY")],
]
# Singletons (no peer): web tester unlock (sent as x-web-staging-key,
# agentcode/web/worker.ts:277), the searcher sweep secret, the proxy's
# session-sealing key (tubot-sf-proxy/src/index.ts seals visitor refs with
# it; fresh per up is safe — temporal sessions are ephemeral), and the
# temporal seeder's caller key (scripts/temporal-seeder/worker.ts).
SECRET_SINGLETONS = [
    ("web", "WEB_STAGING_UNLOCK_KEY"),
    ("searcher", "SWEEP_SHARED_SECRET"),
    ("proxy", "PROXY_ENCRYPTION_KEY"),
    ("seeder", "SEEDER_KEY"),
]
# Singleton value formats. Default is 64-char hex (fine for HMAC/compare
# keys); PROXY_ENCRYPTION_KEY must be standard-base64 of exactly 32 bytes
# (tubot-sf-proxy/src/crypto.ts key(): atob() then AES-GCM import — hex
# decodes to 48 bytes and throws proxy_encryption_key_invalid).
SECRET_SINGLETON_FORMATS = {
    "PROXY_ENCRYPTION_KEY": "b64-32",
}
WEB_UNLOCK_VAR = "WEB_STAGING_UNLOCK_KEY"

DEPLOY_URL_RE = re.compile(r"https://([A-Za-z0-9.-]+\.workers\.dev)")
SUBDOMAIN_SCAN_RE = re.compile(r"https://[A-Za-z0-9-]+\.([A-Za-z0-9-]+\.workers\.dev)")

# Calibrated live 2026-11-02: unknown <name>.workers.dev answers HTTP 404
# with body "error code: 1042" (same edge 1042 cited in
# agentcode/wrangler.jsonc). Our workers answer 404 with JSON bodies, which
# never match this. Note: urllib's DEFAULT UA is edge-blocked (1010); the
# probe below sends an explicit UA instead.
_MISSING_PAGE_RE = re.compile(r"error\s+code:\s*1042", re.I)


def looks_like_missing_worker(code, body):
    """True when the response is Cloudflare's unknown-worker page rather
    than an answer from our code. Signature is calibrated live (see
    TEMPORAL.md); our own 404 JSON bodies must never match."""
    if code != 404:
        return False
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    return bool(_MISSING_PAGE_RE.search(text))


def err(msg):
    print(f"tubot-temporal: {msg}", file=sys.stderr)


def sh(argv, cwd, timeout, inp=None):
    """Run argv in cwd, capture combined output. Returns (rc, output)."""
    try:
        proc = subprocess.run(
            argv, cwd=cwd, timeout=timeout,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            input=inp.encode() if inp else None,
        )
        return proc.returncode, proc.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b"").decode("utf-8", "replace")
        return 124, out + f"\n[TIMEOUT after {timeout}s: {' '.join(argv)}]"


def load_jsonc(path):
    """Parse a wrangler.jsonc file (block + full-line // comments)."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    text = re.sub(r"/\*[\s\S]*?\*/", "", text)
    text = "\n".join(
        line for line in text.split("\n") if not re.match(r"^\s*//", line)
    )
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"cannot parse {path}: {exc}")


def slugify(branch):
    base = re.sub(r"[^a-z0-9]+", "-", branch.lower()).strip("-") or "branch"
    digest = hashlib.sha1(branch.encode("utf-8")).hexdigest()[:4]
    return f"{base[:SLUG_KEEP].rstrip('-') or 'branch'}-{digest}"


def temporal_name(src_cfg, slug):
    """Staging-derived name when a staging env exists, else top-level name,
    suffixed with the temporal infix (e.g. agentcode-web-t-featx-a1b2)."""
    staging = (src_cfg.get("env") or {}).get("staging") or {}
    suffix = f"{TEMPORAL_INFIX}{slug}"
    sname = staging.get("name")
    if isinstance(sname, str) and sname.endswith("-staging"):
        return sname[: -len("-staging")] + suffix
    return src_cfg["name"] + suffix


def discover_subdomain():
    """Derive the account workers.dev suffix from committed configs
    (proxy carries it in PROXY_PUBLIC_ORIGIN). Never hardcoded."""
    found = set()
    for worker in ECOSYSTEM.values():
        path = os.path.join(ROOT, worker["dir"], worker["config"])
        with open(path, encoding="utf-8") as handle:
            found.update(SUBDOMAIN_SCAN_RE.findall(handle.read()))
    if len(found) != 1:
        raise SystemExit(
            f"expected exactly one workers.dev suffix in ecosystem configs, found: {sorted(found)}"
        )
    return found.pop()


def gen_config(src_cfg, tname, service_map, subdomain, defer=frozenset()):
    """Flatten top-level + staging overlay into a temporal config.

    Staging overlay uses wrangler env semantics: whole-key replace, except
    `vars` which merge per key. Temporal transforms: fresh name, forced
    workers_dev (URL verification needs a public URL), no routes (a
    temporal gateway must never steal ai.tubot.lat), no triggers/queue
    consumers (must not steal staging queue messages or duplicate crons),
    peer services rewired to temporal names, peer hosts in vars rewired.
    Shared staging D1/KV/producers/AI/DO classes are kept (v1 scope).

    `defer` holds temporal peer names left at their ORIGINAL target because
    the peer does not exist yet (wrangler rejects missing services, and
    auth<->data360 is circular). Returns (config, deferred_temporal_names);
    the caller redeploys with empty defer once every peer exists."""
    cfg = copy.deepcopy(src_cfg)
    staging = (cfg.get("env") or {}).get("staging") or {}
    merged_vars = dict(cfg.get("vars") or {})
    merged_vars.update(staging.get("vars") or {})
    for key, value in staging.items():
        if key == "vars":
            continue
        cfg[key] = copy.deepcopy(value)
    if merged_vars:
        cfg["vars"] = merged_vars
    else:
        cfg.pop("vars", None)
    cfg.pop("env", None)
    cfg["name"] = tname
    cfg["workers_dev"] = True
    cfg["routes"] = []
    cfg.pop("triggers", None)
    cfg.pop("dev", None)
    if isinstance(cfg.get("queues"), dict):
        cfg["queues"].pop("consumers", None)
    deferred = set()
    for svc in cfg.get("services") or []:
        tpeer = service_map.get(svc.get("service"))
        if not tpeer:
            continue
        if tpeer in defer:
            deferred.add(tpeer)
            continue
        svc["service"] = tpeer
    for alias, tpeer in service_map.items():
        if tpeer in defer:
            continue
        old_host = f"{alias}.{subdomain}"
        new_host = f"{tpeer}.{subdomain}"
        for key, value in (cfg.get("vars") or {}).items():
            if isinstance(value, str) and old_host in value:
                cfg["vars"][key] = value.replace(old_host, new_host)
    assert cfg["routes"] == [] and "env" not in cfg
    assert "triggers" not in cfg
    assert "consumers" not in (cfg.get("queues") or {})
    return cfg, deferred

def plan_names(slug):
    """Temporal worker name + config aliases per ecosystem id."""
    names, aliases = {}, {}
    for wid, worker in ECOSYSTEM.items():
        src = load_jsonc(os.path.join(ROOT, worker["dir"], worker["config"]))
        names[wid] = temporal_name(src, slug)
        staging = (src.get("env") or {}).get("staging") or {}
        for candidate in (src.get("name"), staging.get("name")):
            if isinstance(candidate, str):
                aliases[candidate] = names[wid]
    return names, aliases


SEEDER_KEY_VAR = "SEEDER_KEY"


def gen_mesh_secrets():
    """Random per-up mesh keys. Returns (per_worker dict, web_unlock_key,
    seeder_key)."""
    per_worker = {wid: {} for wid in ECOSYSTEM}
    for group in SECRET_PAIRS:
        value = secrets.token_hex(32)
        for wid, var in group:
            per_worker[wid][var] = value
    for wid, var in SECRET_SINGLETONS:
        if SECRET_SINGLETON_FORMATS.get(var) == "b64-32":
            per_worker[wid][var] = base64.b64encode(
                secrets.token_bytes(32)).decode("ascii")
        else:
            per_worker[wid][var] = secrets.token_hex(32)
    return (per_worker, per_worker["web"][WEB_UNLOCK_VAR],
            per_worker["seeder"][SEEDER_KEY_VAR])


def parse_operator_secrets(path):
    """Parse a JSON or .env operator secrets file into a dict."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    stripped = text.strip()
    if path.endswith(".json") or stripped.startswith("{"):
        data = json.loads(text)
        if not isinstance(data, dict):
            raise SystemExit(f"operator secrets {path} must be a JSON object")
        return {str(k): str(v) for k, v in data.items()}
    data = {}
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key.strip()] = value.strip().strip("'").strip('"')
    return data


def write_secrets_file(values):
    """Write a 0600 temp JSON secrets file for `wrangler deploy
    --secrets-file`. Caller must delete it."""
    fd, path = tempfile.mkstemp(prefix="tubot-temporal-secrets-", suffix=".json")
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(values, handle)
    return path


def parse_deploy_url(output, tname=None):
    hosts = DEPLOY_URL_RE.findall(output or "")
    if not hosts:
        return None
    if tname:
        for host in hosts:
            if host.startswith(tname + "."):
                return f"https://{host}"
    return f"https://{hosts[0]}"


def probe(url, timeout=PROBE_TIMEOUT_S):
    """GET url. Returns dict(alive, code, ms, note, body). Any HTTP answer
    from our code counts as alive, including 4xx/5xx; only transport
    failure or Cloudflare's unknown-worker page counts as down."""
    start = time.monotonic()
    req = urllib.request.Request(
        url, headers={"User-Agent": "tubot-temporal/1"}, method="GET"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(PROBE_BODY_CAP)
            ms = int((time.monotonic() - start) * 1000)
            code = resp.status
    except urllib.error.HTTPError as exc:
        ms = int((time.monotonic() - start) * 1000)
        try:
            body = exc.read(PROBE_BODY_CAP)
        except Exception:  # noqa: BLE001 - best-effort body read
            body = b""
        code = exc.code
    except Exception as exc:  # noqa: BLE001 - transport failure is data
        ms = int((time.monotonic() - start) * 1000)
        return {"alive": False, "code": None, "ms": ms,
                "note": f"{type(exc).__name__}: {exc}"[:160], "body": ""}
    text = body.decode("utf-8", "replace")
    if looks_like_missing_worker(code, body):
        return {"alive": False, "code": code, "ms": ms,
                "note": "unknown-worker page", "body": text[:200]}
    return {"alive": True, "code": code, "ms": ms, "note": "",
            "body": text[:200]}


def state_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), STATE_FILENAME)


def load_state():
    path = state_path()
    if not os.path.exists(path):
        return {"version": LEDGER_VERSION, "branches": {}}
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if data.get("version") != LEDGER_VERSION or "branches" not in data:
        raise SystemExit(f"{path}: unsupported ledger version")
    return data


class locked_state:
    """Exclusive ledger lock; fails fast when another run holds it."""

    def __enter__(self):
        self.path = state_path()
        self.handle = open(self.path, "a+", encoding="utf-8")
        try:
            fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("another tubot-temporal run holds the ledger lock")
        self.handle.seek(0)
        text = self.handle.read()
        self.data = json.loads(text) if text.strip() else {
            "version": LEDGER_VERSION, "branches": {}}
        if self.data.get("version") != LEDGER_VERSION:
            raise SystemExit(f"{self.path}: unsupported ledger version")
        return self.data

    def __exit__(self, *exc):
        if exc[0] is None:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, indent=2, sort_keys=True)
                handle.write("\n")
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
        self.handle.close()
        return False


def key_file_path(slug):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        f".temporal-web-key-{slug}.txt")


def write_key_file(slug, key):
    path = key_file_path(slug)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(key + "\n")
    return path


def seeder_key_file_path(slug):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        f".temporal-seeder-key-{slug}.txt")


def write_seeder_key_file(slug, key):
    path = seeder_key_file_path(slug)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(key + "\n")
    return path


def repo_dirs():
    return sorted({w["dir"] for w in ECOSYSTEM.values()})


def branch_exists(branch):
    """True when the branch exists (local or origin) in ANY ecosystem repo."""
    for repo in repo_dirs():
        for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"):
            rc, _ = sh(["git", "rev-parse", "--verify", "--quiet", ref],
                       os.path.join(ROOT, repo), GIT_TIMEOUT_S)
            if rc == 0:
                return True
    return False


def repo_rev(repo):
    rc, out = sh(["git", "rev-parse", "--short", "HEAD"],
                 os.path.join(ROOT, repo), GIT_TIMEOUT_S)
    return out.strip() if rc == 0 else None


def delete_worker(name, cwd, dry_run=False):
    """Delete one temporal worker. Refuses names without the infix."""
    if TEMPORAL_INFIX not in name:
        return False, f"refused: {name} lacks temporal infix {TEMPORAL_INFIX}"
    argv = ["bunx", "wrangler", "delete", name]
    if dry_run:
        argv.append("--dry-run")
    # stdin "y" answers the confirmation prompt when present; harmless
    # when wrangler does not prompt.
    rc, out = sh(argv, cwd, DELETE_TIMEOUT_S, inp="y\n")
    if rc == 0:
        return True, out.strip().split("\n")[-1][:160] if out.strip() else "deleted"
    if re.search(r"not found|does not exist|no .* found|error 10090|"
                 r"couldn.t find|failed to find", out, re.I):
        return True, "already gone"
    return False, (out.strip().split("\n")[-1][:200] if out.strip()
                   else f"exit {rc}")


def deployment_evidence(name, cwd):
    """Independent existence check: latest deployment via wrangler JSON."""
    rc, out = sh(["bunx", "wrangler", "deployments", "list",
                  "--name", name, "--json"], cwd, LIST_TIMEOUT_S)
    if rc != 0:
        return None, (out.strip().split("\n")[-1][:160] if out.strip()
                      else f"exit {rc}")
    try:
        items = json.loads(out[out.index("["):])
    except (ValueError, json.JSONDecodeError):
        return None, "unparseable deployments JSON"
    if not items:
        return None, "no deployments listed"
    latest = items[0]
    return {"id": str(latest.get("id", ""))[:12],
            "created_on": latest.get("created_on", "")}, ""

def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def select_workers(only):
    if not only:
        return [wid for wid in DEPLOY_ORDER if wid in ECOSYSTEM]
    wanted = [w.strip() for w in only.split(",") if w.strip()]
    unknown = [w for w in wanted if w not in ECOSYSTEM]
    if unknown:
        raise SystemExit(f"unknown workers: {','.join(unknown)} "
                         f"(choices: {','.join(DEPLOY_ORDER)})")
    return [wid for wid in DEPLOY_ORDER if wid in wanted]


def deploy_one(wid, tname, cfg, secrets_file, cwd, skip_install, skip_build,
               dry_run):
    """Install, build, deploy one worker with its temporal config. Returns
    (ok, url_or_None, detail). The temporal config file is always removed."""
    worker = ECOSYSTEM[wid]
    cfg_name = TEMPORAL_CONFIG_TEMPLATE.format(slug=cfg["_slug"])
    cfg_path = os.path.join(cwd, cfg_name)
    if dry_run:
        services = [(s.get("binding"), s.get("service"))
                    for s in cfg.get("services") or []]
        print(f"[dry-run] {wid}: name={tname} workers_dev={cfg.get('workers_dev')} "
              f"routes={cfg.get('routes')} vars={sorted((cfg.get('vars') or {}))}")
        for binding, service in services:
            print(f"[dry-run]   service {binding} -> {service}")
        return True, None, "dry-run"
    with open(cfg_path, "w", encoding="utf-8") as handle:
        slim = {k: v for k, v in cfg.items() if k != "_slug"}
        json.dump(slim, handle, indent=2)
        handle.write("\n")
    try:
        if not skip_install:
            rc, out = sh(["bun", "install"], cwd, DEPLOY_TIMEOUT_S)
            if rc != 0:
                return False, None, "bun install failed: " + out[-400:]
        if worker["build"] and not skip_build:
            rc, out = sh(worker["build"], cwd, DEPLOY_TIMEOUT_S)
            if rc != 0:
                return False, None, f"{' '.join(worker['build'])} failed: " + out[-400:]
        rc, out = sh(["bunx", "wrangler", "deploy", "-c", cfg_name,
                      "--secrets-file", secrets_file], cwd, DEPLOY_TIMEOUT_S)
        url = parse_deploy_url(out, tname)
        if rc != 0:
            return False, url, "wrangler deploy failed: " + out[-600:]
        if not url:
            return False, None, "deploy exited 0 but no workers.dev URL parsed: " + out[-400:]
        return True, url, out.strip().split("\n")[-1][:160]
    finally:
        try:
            os.remove(cfg_path)
        except OSError:
            pass


def required_peers(wanted, names, aliases, subdomain):
    """Worker ids the wanted set's temporal bindings point at. Wrangler
    rejects deploys whose bound services do not exist yet, so peers must
    deploy in the same run or already exist under this slug."""
    by_temporal = {tname: wid for wid, tname in names.items()}
    required = set()
    for wid in wanted:
        src = load_jsonc(os.path.join(ROOT, ECOSYSTEM[wid]["dir"],
                                      ECOSYSTEM[wid]["config"]))
        cfg, _ = gen_config(src, names[wid], aliases, subdomain)
        for svc in cfg.get("services") or []:
            peer = by_temporal.get(svc.get("service"))
            if peer and peer != wid:
                required.add(peer)
    return required


def cmd_up(args):
    slug = slugify(args.branch)
    wanted = select_workers(args.workers)
    subdomain = discover_subdomain()
    names, aliases = plan_names(slug)
    for wid in wanted:
        if TEMPORAL_INFIX not in names[wid]:
            raise SystemExit(f"internal: {names[wid]} lacks temporal infix")
    ledger = load_state().get("branches", {}).get(args.branch, {})
    present = {wid for wid, rec in (ledger.get("workers") or {}).items()
               if rec.get("url")}
    missing = required_peers(wanted, names, aliases, subdomain) - set(wanted) - present
    if missing:
        raise SystemExit(
            f"workers {','.join(sorted(missing))} must deploy too: "
            f"{','.join(wanted)} binds to them and wrangler rejects "
            f"missing services (add --workers {','.join(sorted(set(wanted) | missing))} "
            f"or deploy the full set)")
    if ledger.get("slug") and ledger["slug"] != slug:
        raise SystemExit(f"branch {args.branch} was tracked with slug "
                         f"{ledger['slug']}, now {slug}; run down first")
    operator = parse_operator_secrets(args.secrets_file) if args.secrets_file else {}
    mesh, web_key, seeder_key = gen_mesh_secrets()
    # Mesh owns its var names on EVERY worker: an operator value for a
    # mesh-managed name must never be uploaded anywhere, or workers where
    # mesh lacks that var get poisoned with a foreign (staging) value while
    # their peers verify with mesh values (live 401s, 2026-11-03).
    mesh_names = {var for wid in mesh for var in mesh[wid]}
    for key in list(operator):
        if key in mesh_names:
            err(f"warning: operator secrets-file {key} dropped "
                "(mesh-managed: operator values would poison peer workers)")
            del operator[key]
    if args.dry_run:
        print(f"branch={args.branch} slug={slug} subdomain={subdomain}")
        for wid in wanted:
            src = load_jsonc(os.path.join(ROOT, ECOSYSTEM[wid]["dir"],
                                          ECOSYSTEM[wid]["config"]))
            cfg, _ = gen_config(src, names[wid], aliases, subdomain)
            cfg["_slug"] = slug
            deploy_one(wid, names[wid], cfg, "<secrets>",
                       os.path.join(ROOT, ECOSYSTEM[wid]["dir"]),
                       args.skip_install, args.skip_build, True)
        print("e2e-env would export E2E_GATEWAY=<gateway url> "
              "E2E_WEB_BASE=<web url> E2E_ALLOW_TEMPORAL=1 "
              "WEB_STAGING_KEY_FILE=<key file> E2E_SEEDER=<seeder url> "
              "E2E_SEEDER_KEY_FILE=<seeder key file>")
        return 0
    with locked_state() as state:
        entry = {"slug": slug, "created_at": now_iso(), "updated_at": now_iso(),
                 "rev": {}, "web_unlock_key": web_key,
                 "seeder_key": seeder_key, "workers": {}}
        by_temporal = {tname: wid for wid, tname in names.items()}
        live = set(present)

        def deploy_wid(wid):
            worker = ECOSYSTEM[wid]
            cwd = os.path.join(ROOT, worker["dir"])
            src = load_jsonc(os.path.join(cwd, worker["config"]))
            defer = {names[p] for p in
                     required_peers([wid], names, aliases, subdomain)
                     if p not in live}
            cfg, deferred = gen_config(src, names[wid], aliases, subdomain, defer)
            cfg["_slug"] = slug
            values = dict(operator)
            values.update(mesh[wid])
            secrets_file = write_secrets_file(values)
            try:
                ok, url, detail = deploy_one(
                    wid, names[wid], cfg, secrets_file, cwd,
                    args.skip_install, args.skip_build, False)
            finally:
                try:
                    os.remove(secrets_file)
                except OSError:
                    pass
            record = {"name": names[wid], "url": url, "deploy_ok": ok,
                      "alive": False, "code": None, "ms": None,
                      "note": detail[:200], "body": "",
                      "deferred": sorted(deferred),
                      "deployed_at": now_iso()}
            if ok and url:
                res = probe(url + worker["health"])
                record.update({k: res[k] for k in
                               ("alive", "code", "ms", "note", "body")})
                if not res["alive"]:
                    record["note"] = f"deployed but probe failed: {res['note']}"
            return record

        def report(wid, record, extra=""):
            entry["workers"][wid] = record
            entry["rev"][wid] = repo_rev(ECOSYSTEM[wid]["dir"])
            status = "OK" if record["alive"] else "FAIL"
            print(f"[{status}] {wid} {names[wid]} {record['url'] or '-'} "
                  f"code={record['code']} ms={record['ms']} "
                  f"{record['note'][:120]} {extra}".rstrip(), flush=True)

        # Pass 1 in dependency order; bindings to not-yet-live peers stay
        # on their original target (wrangler rejects missing services).
        for wid in wanted:
            record = deploy_wid(wid)
            if record["deploy_ok"] and record["alive"]:
                live.add(wid)
            extra = ("(bindings deferred, fixup next)" if record["deferred"] else "")
            report(wid, record, extra)
        # Pass 2: redeploy deferred/failed workers now that peers exist.
        pending = [wid for wid in wanted
                   if entry["workers"][wid]["deferred"]
                   or not entry["workers"][wid]["alive"]]
        if pending:
            print(f"pass 2: fixup {','.join(pending)}")
        for wid in pending:
            record = deploy_wid(wid)
            if record["deploy_ok"] and record["alive"]:
                live.add(wid)
            if record["deferred"]:
                blocked = sorted(by_temporal.get(t, t) for t in record["deferred"])
                record["alive"] = False
                record["note"] = f"blocked: peers never deployed: {','.join(blocked)}"
            report(wid, record)
        failures = [wid for wid in wanted if not entry["workers"][wid]["alive"]]
        entry["updated_at"] = now_iso()
        state["branches"][args.branch] = entry
    key_path = write_key_file(slug, web_key)
    seeder_key_path = write_seeder_key_file(slug, seeder_key)
    print(f"slug={slug} key_file={key_path} seeder_key_file={seeder_key_path}")
    print(f"E2E_GATEWAY={entry['workers'].get('gateway', {}).get('url') or '-'}")
    print(f"E2E_WEB_BASE={entry['workers'].get('web', {}).get('url') or '-'}")
    if failures:
        err(f"FAILED workers: {','.join(failures)} (see ledger for detail)")
        return 1
    return 0


def cmd_status(args):
    slug = slugify(args.branch)
    with locked_state() as state:
        entry = state["branches"].get(args.branch)
        if not entry:
            raise SystemExit(f"no ledger entry for branch {args.branch}")
        wanted = [w for w in select_workers(args.workers) if w in entry["workers"]]
        rows = []
        for wid in wanted:
            record = entry["workers"][wid]
            worker = ECOSYSTEM[wid]
            if record.get("url"):
                res = probe(record["url"] + worker["health"])
                record.update({k: res[k] for k in
                               ("alive", "code", "ms", "note", "body")})
            ev, ev_note = deployment_evidence(
                record["name"], os.path.join(ROOT, worker["dir"]))
            record["deployment"] = ev or {"error": ev_note}
            rows.append((wid, record))
        entry["updated_at"] = now_iso()
    if args.json:
        print(json.dumps({wid: rec for wid, rec in rows}, indent=2))
        return 0
    print(f"branch={args.branch} slug={slug}")
    failed = 0
    for wid, record in rows:
        mark = "OK" if record.get("alive") else "FAIL"
        if not record.get("alive"):
            failed += 1
        dep = record.get("deployment") or {}
        print(f"[{mark}] {wid} {record.get('name')} {record.get('url')} "
              f"code={record.get('code')} ms={record.get('ms')} "
              f"deploy={dep.get('id', dep.get('error', '?'))} "
              f"{(record.get('note') or '')[:100]}")
    return 1 if failed else 0


def cmd_list(args):
    state = load_state()
    if args.json:
        redacted = copy.deepcopy(state["branches"])
        for entry in redacted.values():
            entry.pop("web_unlock_key", None)
            entry.pop("seeder_key", None)
        print(json.dumps(redacted, indent=2))
        return 0
    if not state["branches"]:
        print("no temporal branches tracked")
        return 0
    for branch, entry in sorted(state["branches"].items()):
        workers = entry.get("workers", {})
        alive = sum(1 for r in workers.values() if r.get("alive"))
        print(f"{branch} slug={entry.get('slug')} workers={alive}/{len(workers)} "
              f"updated={entry.get('updated_at')}")
        for wid in DEPLOY_ORDER:
            if wid in workers:
                rec = workers[wid]
                mark = "OK" if rec.get("alive") else "FAIL"
                print(f"  [{mark}] {wid} {rec.get('name')} {rec.get('url')} "
                      f"code={rec.get('code')}")
    return 0


def cmd_e2e_env(args):
    state = load_state()
    entry = state["branches"].get(args.branch)
    if not entry:
        raise SystemExit(f"no ledger entry for branch {args.branch}")
    workers = entry.get("workers", {})
    gateway = (workers.get("gateway") or {}).get("url") or ""
    web = (workers.get("web") or {}).get("url") or ""
    seeder = (workers.get("seeder") or {}).get("url") or ""
    if not gateway or not web or not seeder:
        raise SystemExit(f"branch {args.branch} lacks gateway/web/seeder URLs "
                         "(re-run up to provision the seeder)")
    key_path = key_file_path(entry["slug"])
    if not os.path.exists(key_path):
        write_key_file(entry["slug"], entry["web_unlock_key"])
    seeder_key_path = seeder_key_file_path(entry["slug"])
    if not os.path.exists(seeder_key_path):
        if not entry.get("seeder_key"):
            raise SystemExit(f"branch {args.branch} ledger lacks seeder_key "
                             "(re-run up to provision the seeder)")
        write_seeder_key_file(entry["slug"], entry["seeder_key"])
    lines = [f"export E2E_GATEWAY={gateway}",
             f"export E2E_WEB_BASE={web}",
             "export E2E_ALLOW_TEMPORAL=1",
             f"export WEB_STAGING_KEY_FILE={key_path}",
             f"export E2E_SEEDER={seeder}",
             f"export E2E_SEEDER_KEY_FILE={seeder_key_path}"]
    if args.export:
        print("\n".join(lines))
    else:
        print(f"branch={args.branch} (eval \"$(... e2e-env --branch "
              f"{args.branch} --export)\" to apply)")
        print("\n".join(lines))
    dead = [wid for wid, rec in workers.items() if not rec.get("alive")]
    if dead:
        err(f"warning: recorded down: {','.join(dead)} (run status to re-probe)")
    return 0


def remove_branch(state, branch, dry_run):
    entry = state["branches"][branch]
    ok_all = True
    for wid in DEPLOY_ORDER:
        record = entry.get("workers", {}).get(wid)
        if not record:
            continue
        ok, detail = delete_worker(
            record["name"], os.path.join(ROOT, ECOSYSTEM[wid]["dir"]), dry_run)
        print(f"[{'OK' if ok else 'FAIL'}] delete {wid} {record['name']}: {detail}")
        ok_all = ok_all and ok
    if ok_all and not dry_run:
        del state["branches"][branch]
        try:
            os.remove(key_file_path(entry["slug"]))
        except OSError:
            pass
    return ok_all


def cmd_down(args):
    with locked_state() as state:
        if args.branch not in state["branches"]:
            raise SystemExit(f"no ledger entry for branch {args.branch}")
        ok = remove_branch(state, args.branch, args.dry_run)
    return 0 if ok else 1


def cmd_gc(args):
    now = time.time()
    ttl_s = args.ttl_hours * 3600
    removed, kept, failed = [], [], []
    with locked_state() as state:
        for branch in sorted(state["branches"]):
            entry = state["branches"][branch]
            try:
                updated = datetime.fromisoformat(entry["updated_at"]).timestamp()
            except (KeyError, ValueError):
                updated = 0
            age_h = (now - updated) / 3600
            missing = args.prune_missing_branch and not branch_exists(branch)
            stale = (now - updated) > ttl_s
            if not (stale or missing):
                kept.append(f"{branch} (age {age_h:.1f}h)")
                continue
            reason = ("missing branch" if missing
                      else f"age {age_h:.1f}h > {args.ttl_hours}h")
            print(f"gc {branch}: {reason}")
            ok = remove_branch(state, branch, args.dry_run)
            (removed if ok else failed).append(branch)
        if not args.dry_run:
            for repo in repo_dirs():
                repo_path = os.path.join(ROOT, repo)
                try:
                    names = os.listdir(repo_path)
                except OSError:
                    continue
                for name in names:
                    if name.startswith("wrangler.temporal-") and name.endswith(".jsonc"):
                        print(f"gc leftover config: {repo}/{name}")
                        try:
                            os.remove(os.path.join(repo_path, name))
                        except OSError as exc:
                            err(f"cannot remove {repo}/{name}: {exc}")
                            failed.append(f"{repo}/{name}")
    print(f"gc done: removed={removed} kept={kept} failed={failed}")
    return 1 if failed else 0


def build_parser():
    parser = argparse.ArgumentParser(
        description="Temporal TuBot ecosystem deploys for branch e2e testing.")
    sub = parser.add_subparsers(dest="command", required=True)
    common_workers = argparse.ArgumentParser(add_help=False)
    common_workers.add_argument("--workers", default="",
                                help="comma subset of: " + ",".join(DEPLOY_ORDER))
    up = sub.add_parser("up", parents=[common_workers],
                        help="deploy temporal workers and verify their URLs")
    up.add_argument("--branch", required=True)
    up.add_argument("--dry-run", action="store_true")
    up.add_argument("--skip-install", action="store_true")
    up.add_argument("--skip-build", action="store_true")
    up.add_argument("--secrets-file", default="",
                    help="operator JSON/.env secrets merged under mesh keys")
    status = sub.add_parser("status", parents=[common_workers],
                            help="re-probe temporal URLs + deployment evidence")
    status.add_argument("--branch", required=True)
    status.add_argument("--json", action="store_true")
    lst = sub.add_parser("list", help="show tracked branches (secrets redacted)")
    lst.add_argument("--json", action="store_true")
    env = sub.add_parser("e2e-env", help="print e2e env exports for a branch")
    env.add_argument("--branch", required=True)
    env.add_argument("--export", action="store_true",
                     help="print pure export lines for eval")
    down = sub.add_parser("down", help="delete a branch's temporal workers")
    down.add_argument("--branch", required=True)
    down.add_argument("--dry-run", action="store_true")
    gc = sub.add_parser("gc", help="recycle stale/missing-branch deployments")
    gc.add_argument("--ttl-hours", type=float, default=72)
    gc.add_argument("--prune-missing-branch", action="store_true")
    gc.add_argument("--dry-run", action="store_true")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "up":
        return cmd_up(args)
    if args.command == "status":
        return cmd_status(args)
    if args.command == "list":
        return cmd_list(args)
    if args.command == "e2e-env":
        return cmd_e2e_env(args)
    if args.command == "down":
        return cmd_down(args)
    if args.command == "gc":
        return cmd_gc(args)
    raise SystemExit("unknown command")


if __name__ == "__main__":
    sys.exit(main())



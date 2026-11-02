# Temporal TuBot ecosystem (`scripts/tubot_temporal.py`)

Branch-scoped Cloudflare Workers for running the full e2e suite without
deploying to staging and without `wrangler dev` tunnels.

## Commands

```bash
python3 scripts/tubot_temporal.py up --branch feat/my-thing
python3 scripts/tubot_temporal.py up --branch feat/my-thing --workers gateway,web
python3 scripts/tubot_temporal.py status --branch feat/my-thing
python3 scripts/tubot_temporal.py list
eval "$(python3 scripts/tubot_temporal.py e2e-env --branch feat/my-thing --export)"
python3 scripts/tubot_temporal.py down --branch feat/my-thing
python3 scripts/tubot_temporal.py gc --ttl-hours 72 --prune-missing-branch
```

`up --dry-run` prints every worker name, service rewire, and var set
without executing anything. `--workers` accepts any comma subset of
`data360,auth,searcher,gateway,web,proxy`.

## How it works

- Each worker deploys as `<staging-or-top-name>-t-<slug>`, e.g.
  `agentcode-gateway-t-feat-my-thi-9dac`. The slug is deterministic per
  branch, so re-running `up` redeploys the same names (idempotent).
- The script flattens each `wrangler.jsonc` top-level + `staging` overlay
  into a sibling `wrangler.temporal-<slug>.jsonc` inside the repo dir
  (relative paths keep resolving; removed after deploy), rewires
  peer `services[]` to the temporal names, forces `workers_dev: true`,
  strips `routes` (a temporal gateway must never steal `ai.tubot.lat`),
  `triggers`, and queue consumers (must not steal staging messages).
- RPC caller-key pairs (see `docs/secret-inventory.md`) are generated fresh
  per `up` and uploaded via a 0600 temp `--secrets-file`, so the temporal
  mesh is self-consistent. Only the web unlock key is retained (0600
  ledger) for `e2e-env`.
- Every deployed URL is parsed from real `wrangler deploy` output and
  probed live. `up` fails loudly when a worker does not answer. Unknown
  workers answer HTTP 404 `error code: 1042`, which never counts as alive.
- State lives in `scripts/.temporal-state.json` (0600, gitignored):
  branch -> slug, revs, per-worker url/health/deployment evidence.
  `status` re-probes and refreshes it; `list --json` dumps it redacted.

## Safety rules

- `down`/`gc` refuse any worker name without the `-t-` infix and only
  delete names recorded in the ledger.
- `gc` deletes branches older than `--ttl-hours` (default 72) and, with
  `--prune-missing-branch`, branches gone from every ecosystem repo.
- Temporal workers share staging D1/KV/queues/AI and staging-only
  singletons (panel signer, retrieve64, laya, trust-layer, parser).
  Queue consumers and crons are stripped so temporal workers cannot
  steal or duplicate staging background work.

## v1 limits (honest)

- Staging secret VALUES (encryption keys, provider tokens) are write-only
  in Cloudflare and cannot be derived. URL verification passes without
  them, but SF-decrypting e2e stages need an operator `--secrets-file`
  (JSON or .env) with the staging values re-provisioned.
- The e2e suite runs against temporal gateway/web via
  `E2E_GATEWAY`/`E2E_WEB_BASE` + `E2E_ALLOW_TEMPORAL=1` (see
  `tubot-sf-app/e2e/harness/login.ts`). Repointing the Salesforce-side
  deployment records at temporal proxy/auth URLs needs setup-flow
  support and is a follow-up.
- Panel apps stay on staging in v1 (different deploy mechanism).
- `scripts/` lives in the private `mountaintops/scripts` repo; the
  ledger and key files are local-only (gitignored) and must never be
  committed.

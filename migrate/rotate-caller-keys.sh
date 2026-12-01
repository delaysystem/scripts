#!/usr/bin/env bash
# Rotate ALL cross-worker caller secrets to fresh MATCHED values.
# Caller pairs must hold identical values on caller + verifier; the initial
# provision diverged some pairs (killed run), causing 401s (auth RPC) and
# hung widget turns. Each put must print Success or the script aborts
# (set -e + grep -q) — never leave half-rotated pairs.
# Structure mirrors provision-3b27-secrets.sh EXACTLY (shared-once vs
# per-env vars, cross-env NEXT design, data360's inverted env naming,
# single-env workers). Deliberately EXCLUDED (self-contained or sealed):
# STATE_ENCRYPTION_KEY/AGENTCODE_STATE_KEY, SF_CREDENTIAL_ENCRYPTION_KEY,
# LIVE_CONNECTION_SECRET, HARNESS_SECRET, TRUST API_TOKEN, LAYA token,
# TEST_AUTH_SECRET, WEB_STAGING_UNLOCK_KEY (see rotate-e2e-secrets.sh),
# TUBOT_JWT_PRIVATE_KEY (see provision; ECA cert must match).
# Usage: ./rotate-caller-keys.sh (idempotent; safe to re-run)
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
export CLOUDFLARE_ACCOUNT_ID=3b27bbae23636a0e40eff144e12d7317
gen() { openssl rand -hex 32 | tr -d '\n'; }
put() { # dir, cfg, name, value
  printf '%s' "$4" | (cd "$ROOT/$1" && wrangler secret put "$3" $2 2>&1 | grep -q 'Success! Uploaded secret') \
    && echo "OK $1[$2] $3" || { echo "FAIL $1[$2] $3"; return 1; };
}
# ---- shared-once (same value across envs/workers) ----
S1=$(gen); S2=$(gen); SS=$(gen); C1=$(gen); SWs=$(gen); SWp=$(gen); SW_SH=$(gen)
# ---- per env ----
A1p=$(gen); A2p=$(gen); P1p=$(gen); X1p=$(gen); D1p=$(gen); H1p=$(gen); BLp=$(gen); SPp=$(gen)
A1s=$(gen); A2s=$(gen); P1s=$(gen); X1s=$(gen); D1s=$(gen); H1s=$(gen); BLs=$(gen); SPs=$(gen)
# agentcode gateway prod + staging
for kv in "SF_AUTH_CALLER_KEY:$A1p" "SF_AUTH_SNAPSHOT_CALLER_KEY:$A2p" "SEARCHER_CALLER_KEY:$S2" "PROXY_AGENT_CALLER_KEY:$P1p" "BILLING_INTERNAL_KEY:$BLp" "SPOOF_MISMATCH_INTERNAL_KEY:$SPp"; do put agentcode "--config wrangler.jsonc" "${kv%%:*}" "${kv#*:}"; done
for kv in "SF_AUTH_CALLER_KEY:$A1s" "SF_AUTH_SNAPSHOT_CALLER_KEY:$A2s" "SEARCHER_CALLER_KEY:$S1" "PROXY_AGENT_CALLER_KEY:$P1s" "BILLING_INTERNAL_KEY:$BLs" "SPOOF_MISMATCH_INTERNAL_KEY:$SPs"; do put agentcode "--config wrangler.jsonc --env staging" "${kv%%:*}" "${kv#*:}"; done
# agentcode web staging (staging values only)
for kv in "SF_AUTH_CALLER_KEY:$A1s" "SF_AUTH_SNAPSHOT_CALLER_KEY:$A2s" "SEARCHER_CALLER_KEY:$S1"; do put agentcode "--config wrangler.web.jsonc --env staging" "${kv%%:*}" "${kv#*:}"; done
# auth prod + staging (CONVERSATION staging-only, SEARCHER shared)
for kv in "AUTH_CALLER_KEY_AGENTCODE:$A1p" "AUTH_CALLER_KEY_AGENTCODE_SNAPSHOTS:$A2p" "AUTH_CALLER_KEY_SEARCHER:$SS" "AUTH_CALLER_KEY_PROXY:$X1p" "AUTH_CALLER_KEY_DATA360:$D1p" "DATA360_INTERNAL_KEY:$D1p" "SELF_OAUTH_NEW_PANEL_HMAC_KEY:$H1p"; do put tubot-sf-auth "" "${kv%%:*}" "${kv#*:}"; done
for kv in "AUTH_CALLER_KEY_AGENTCODE:$A1s" "AUTH_CALLER_KEY_AGENTCODE_SNAPSHOTS:$A2s" "AUTH_CALLER_KEY_SEARCHER:$SS" "AUTH_CALLER_KEY_PROXY:$X1s" "AUTH_CALLER_KEY_CONVERSATION:$C1" "AUTH_CALLER_KEY_DATA360:$D1s" "DATA360_INTERNAL_KEY:$D1s" "SELF_OAUTH_NEW_PANEL_HMAC_KEY:$H1s"; do put tubot-sf-auth "--env staging" "${kv%%:*}" "${kv#*:}"; done
# proxy prod + staging
put tubot-sf-proxy "" "SF_AUTH_CALLER_KEY" "$X1p"
put tubot-sf-proxy "" "AGENT_RPC_KEY" "$P1p"
put tubot-sf-proxy "--env staging" "SF_AUTH_CALLER_KEY" "$X1s"
put tubot-sf-proxy "--env staging" "AGENT_RPC_KEY" "$P1s"
# panel prod + staging
for kv in "BILLING_INTERNAL_KEY:$BLp" "SPOOF_MISMATCH_INTERNAL_KEY:$SPp" "SELF_OAUTH_NEW_PANEL_HMAC_KEY:$H1p" "DATA360_INTERNAL_KEY:$D1p" "SWEEP_INTERNAL_KEY:$SWp"; do put tubot-new-panel "" "${kv%%:*}" "${kv#*:}"; done
for kv in "BILLING_INTERNAL_KEY:$BLs" "SPOOF_MISMATCH_INTERNAL_KEY:$SPs" "SELF_OAUTH_NEW_PANEL_HMAC_KEY:$H1s" "DATA360_INTERNAL_KEY:$D1s" "SWEEP_INTERNAL_KEY:$SWs"; do put tubot-new-panel "--env staging" "${kv%%:*}" "${kv#*:}"; done
# data360 (INVERTED: top="" is staging, production is prod)
put tubot-sf-data360 "" "DATA360_INTERNAL_KEY" "$D1s"
put tubot-sf-data360 "--env production" "DATA360_INTERNAL_KEY" "$D1p"
# searcher + conversation (single-env, top only)
for kv in "SEARCHER_CALLER_KEY_AGENTCODE:$S1" "SEARCHER_CALLER_KEY_AGENTCODE_NEXT:$S2" "SF_AUTH_CALLER_KEY:$SS" "SWEEP_SHARED_SECRET:$SW_SH" "SWEEP_INTERNAL_KEY:$SWs" "SWEEP_INTERNAL_KEY_NEXT:$SWp"; do put 1action-searcher "" "${kv%%:*}" "${kv#*:}"; done
put 1conversation-api "" "SF_AUTH_CALLER_KEY" "$C1"
echo "OK: all caller pairs rotated coherently"

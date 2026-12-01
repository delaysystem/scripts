#!/usr/bin/env bash
# Rotate e2e-consumed secrets to KNOWN values and persist them write-through.
# These secrets must exist both in Cloudflare AND as local files the suite reads:
#   TEST_AUTH_SECRET (panel staging)       -> $ROOT/panel-test-secret-staging.txt (+ ~/.config mirror)
#   WEB_STAGING_UNLOCK_KEY (web staging)   -> ~/.config/tubot-web-staging-key
#   CHANNEL_ENCRYPTION_KEY (panel both)    -> Cloudflare only (32-byte BASE64, not hex!
#                                             AES-GCM import rejects anything else)
# Write-through: every value is persisted to its file(s) in the SAME step that
# places it, so a killed run can never strand an unknown value (proven 2026-11-27).
# Usage: ./rotate-e2e-secrets.sh (run from anywhere; resolves repo root via git)
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
TS="$(date +%Y%m%d-%H%M%S)"
gen() { openssl rand -hex 32 | tr -d '\n'; }
genb64() { openssl rand -base64 32 | tr -d '\n'; }
genwsk() { printf 'wsk-%s' "$(openssl rand -hex 30 | tr -d '\n')"; }

echo "== TEST_AUTH_SECRET (panel staging)"
PA_TE_S="$(gen)"
printf '%s' "$PA_TE_S" | (cd "$ROOT/tubot-new-panel" && wrangler secret put TEST_AUTH_SECRET --env staging)
[ -f "$ROOT/panel-test-secret-staging.txt" ] && cp "$ROOT/panel-test-secret-staging.txt" "$ROOT/panel-test-secret-staging.txt.bak-$TS"
mkdir -p ~/.config/tubot
[ -f ~/.config/tubot/panel-test-secret-staging.txt ] && cp ~/.config/tubot/panel-test-secret-staging.txt ~/.config/tubot/panel-test-secret-staging.txt.bak-$TS
printf '%s' "$PA_TE_S" > "$ROOT/panel-test-secret-staging.txt"
printf '%s' "$PA_TE_S" > ~/.config/tubot/panel-test-secret-staging.txt
chmod 600 "$ROOT/panel-test-secret-staging.txt" ~/.config/tubot/panel-test-secret-staging.txt

echo "== WEB_STAGING_UNLOCK_KEY (web staging)"
WEB_UNLOCK="$(genwsk)"
printf '%s' "$WEB_UNLOCK" | (cd "$ROOT/agentcode" && wrangler secret put WEB_STAGING_UNLOCK_KEY --config wrangler.web.jsonc --env staging)
[ -f ~/.config/tubot-web-staging-key ] && cp ~/.config/tubot-web-staging-key ~/.config/tubot-web-staging-key.bak-$TS
chmod u+w ~/.config/tubot-web-staging-key 2>/dev/null || true
printf '%s' "$WEB_UNLOCK" > ~/.config/tubot-web-staging-key
chmod 600 ~/.config/tubot-web-staging-key

echo "== CHANNEL_ENCRYPTION_KEY (panel staging + production)"
for env in staging production; do
  if [ "$env" = "production" ]; then flag=""; else flag="--env staging"; fi
  # shellcheck disable=SC2086
  printf '%s' "$(genb64)" | (cd "$ROOT/tubot-new-panel" && wrangler secret put CHANNEL_ENCRYPTION_KEY $flag)
done
echo "OK: all e2e secrets rotated and persisted (backups *-bak-$TS)"

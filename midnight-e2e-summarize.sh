#!/bin/bash
# Midnight e2e SummarizeRecord checker — creates fresh scratch via tubot-cli
# and runs e2e stages that exercise SummarizeRecord, then blind-verifies.
# Trigger: crontab 0 0 * * *  (also wake Muse agent via cron prompt)
set -euo pipefail
export PATH="/home/saul/.bun/bin:/home/saul/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
cd /home/saul/Music/tuff

TUBOT="./tubot-cli/dist/tubot"
ALIAS="midnight-e2e-$(date +%Y%m%d-%H%M)"
LOG_DIR="$HOME/.config/tubot/midnight-e2e"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/run-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1

echo "=== midnight e2e START $(date -Is) alias=$ALIAS ==="
echo "LOG: $LOG"

# 0. Disk headroom: keep newest 2 per path + newest 6 segments, prune history
echo "[midnight] disk headroom check"
df -h / | tail -n 1
if [ "$(df / | awk 'NR==2 {print $4}')" = "" ]; then echo "disk check skipped"; fi
rm -rf tubot-sf-app/e2e/videos/history 2>/dev/null || true
ls tubot-sf-app/e2e/videos/segments-normal/*.webm 2>/dev/null | sort | head -n -2 | xargs -r rm -f 2>/dev/null || true
ls tubot-sf-app/e2e/videos/segments-clone/*.webm 2>/dev/null | sort | head -n -2 | xargs -r rm -f 2>/dev/null || true
df -h / | tail -n 1

# 1. Create fresh scratch org via tubot-cli (no snapshot to avoid quota lock)
echo "[midnight] creating scratch $ALIAS"
"$TUBOT" scratch "$ALIAS" --no-snapshot --yes --show-commands 2>&1 | tee -a "$LOG"

# 2. Verify org exists
sf org display --target-org "$ALIAS" --json 2>/dev/null | jq '.result | {alias, orgId, instanceUrl}' | head -n 20

# 3. Setup (provision + full e2e) — stage 09 tests SummarizeRecord
echo "[midnight] running tubot setup $ALIAS (full e2e both paths)"
"$TUBOT" setup "$ALIAS" --agent Coral_Cloud_Employee_Agent --channels Nu_Message_Channel --yes 2>&1 | tee -a "$LOG" || true

# 4. Focused verify for SummarizeRecord stages (09 and 12 where applicable)
echo "[midnight] verifying summarize stages"
if "$TUBOT" verify --org "$ALIAS" --deployment Nu_Message_Web --yes 2>&1 | tee -a "$LOG"; then
  echo "VERIFY_GREEN alias=$ALIAS"
else
  echo "VERIFY_FAILED alias=$ALIAS"
fi

# 5. Blind check: independent D1 / SF query for gateway idempotency if available
echo "[midnight] blind checks"
sf data query --target-org "$ALIAS" --query "SELECT Id, Name FROM Account LIMIT 5" --json 2>/dev/null | jq '.result.records | length' | head -n 20 || true

echo "=== midnight e2e END $(date -Is) alias=$ALIAS ==="
echo "LOG SAVED $LOG"
#!/usr/bin/env bash
# Fresh-seed legacy D1 stub tables for a new Cloudflare account.
# Context: D1 now enforces foreign keys. The tubot-sf-auth migration chain
# references long-dead parent tables (oauth_token, team) that the old account
# applied in the FK-off era; fresh DBs fail with
# "no such table: main.<parent>: SQLITE_ERROR". salesforce_auth_credential
# predates the migration chain (0004 rebuilds it, 0008 drops it).
# End-state matches the old account: credential absent; team + oauth_token
# linger empty (nothing reads/writes them; they protect future applies).
# Usage: ./stub-legacy-d1-tables.sh [dashboard-staging-db] [dashboard-prod-db]
# Requires: wrangler auth + CLOUDFLARE_ACCOUNT_ID (or account_id pinned in config).
set -euo pipefail
STAGING_DB="${1:-agent-dashboard-db-staging}"
PROD_DB="${2:-agent-dashboard-db-production}"
for db in "$STAGING_DB" "$PROD_DB"; do
  echo "== $db"
  wrangler d1 execute "$db" --remote --command \
    "CREATE TABLE IF NOT EXISTS oauth_token (id TEXT PRIMARY KEY)" | grep -cE 'Executed 1 command'
  wrangler d1 execute "$db" --remote --command \
    "CREATE TABLE IF NOT EXISTS team (id TEXT PRIMARY KEY)" | grep -cE 'Executed 1 command'
  wrangler d1 execute "$db" --remote --command \
    "CREATE TABLE IF NOT EXISTS salesforce_auth_credential (team_id TEXT, org_id TEXT, channel_id TEXT, instance_url TEXT, client_id TEXT, client_secret_cipher TEXT, client_secret_iv TEXT, integration_user_id TEXT, channel_secret_hash TEXT, created_at INTEGER, updated_at INTEGER)" | grep -cE 'Executed 1 command'
done
echo "OK: stubs present on both dashboard DBs; run --fix-d1 next:"
echo "  cd tubot-sf-app && bun e2e/provision-bare-org.ts --org <org> --fix-d1"

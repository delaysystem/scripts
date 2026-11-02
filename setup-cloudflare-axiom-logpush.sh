#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Cloudflare Workers Logpush to Axiom Setup Script
#
# Configures Cloudflare Logpush for the `workers_trace_events` dataset
# streaming all worker execution traces and console JSON logs directly to Axiom.
# ==============================================================================

CLOUDFLARE_ACCOUNT_ID="${CLOUDFLARE_ACCOUNT_ID:-fb7022521c7b72afc43985ce70e76d7d}"
CLOUDFLARE_API_TOKEN="${CLOUDFLARE_API_TOKEN:-}"
AXIOM_API_TOKEN="${AXIOM_API_TOKEN:-}"
AXIOM_DATASET="${AXIOM_DATASET:-tubot-telemetry}"
JOB_NAME="${JOB_NAME:-tubot-workers-axiom-logpush}"

echo "======================================================================"
echo " Cloudflare Workers Logpush -> Axiom Configuration"
echo "======================================================================"
echo "Account ID:     ${CLOUDFLARE_ACCOUNT_ID}"
echo "Axiom Dataset:  ${AXIOM_DATASET}"
echo "Job Name:       ${JOB_NAME}"
echo "======================================================================"

if [[ -z "${CLOUDFLARE_API_TOKEN}" ]]; then
  echo "Error: CLOUDFLARE_API_TOKEN environment variable is required."
  echo "Usage: CLOUDFLARE_API_TOKEN=... AXIOM_API_TOKEN=... ./scripts/setup-cloudflare-axiom-logpush.sh"
  exit 1
fi

if [[ -z "${AXIOM_API_TOKEN}" ]]; then
  echo "Error: AXIOM_API_TOKEN environment variable is required."
  echo "Usage: CLOUDFLARE_API_TOKEN=... AXIOM_API_TOKEN=... ./scripts/setup-cloudflare-axiom-logpush.sh"
  exit 1
fi

# Destination URI formatted for Axiom Cloudflare Ingestion API
DESTINATION_CONF="https://api.axiom.co/v1/datasets/${AXIOM_DATASET}/ingest/raw?format=cloudflare&header_Authorization=Bearer%20${AXIOM_API_TOKEN}"

echo "Step 1: Checking existing Logpush jobs..."
EXISTING_JOBS=$(curl -s -X GET \
  "https://api.cloudflare.com/client/v4/accounts/${CLOUDFLARE_ACCOUNT_ID}/logpush/jobs" \
  -H "Authorization: Bearer ${CLOUDFLARE_API_TOKEN}" \
  -H "Content-Type: application/json")

echo "Existing Logpush response summary: $(echo "${EXISTING_JOBS}" | grep -o '"success":[^,]*' || echo 'none')"

echo "Step 2: Creating or updating Logpush job for workers_trace_events..."

PAYLOAD=$(cat <<EOF
{
  "name": "${JOB_NAME}",
  "dataset": "workers_trace_events",
  "destination_conf": "${DESTINATION_CONF}",
  "enabled": true,
  "output_options": {
    "field_names": [
      "Event",
      "EventTimestamp",
      "Outcome",
      "ScriptName",
      "ScriptVersion",
      "ScriptTags",
      "CPUTime",
      "Duration",
      "Exceptions",
      "Logs"
    ],
    "output_type": "ndjson",
    "record_delimiter": "\n"
  }
}
EOF
)

RESPONSE=$(curl -s -X POST \
  "https://api.cloudflare.com/client/v4/accounts/${CLOUDFLARE_ACCOUNT_ID}/logpush/jobs" \
  -H "Authorization: Bearer ${CLOUDFLARE_API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d "${PAYLOAD}")

echo "Response from Cloudflare API:"
echo "${RESPONSE}"

if echo "${RESPONSE}" | grep -q '"success":true'; then
  echo ">>> SUCCESS: Cloudflare Workers Logpush job active and streaming to Axiom dataset: ${AXIOM_DATASET}"
else
  echo ">>> NOTE: If job already exists, update via PUT /accounts/${CLOUDFLARE_ACCOUNT_ID}/logpush/jobs/{job_id}"
fi

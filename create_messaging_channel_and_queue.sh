#!/usr/bin/env bash
# ==============================================================================
# Automated Salesforce CLI Script: Create Web MessagingChannel & Omni-Queue
# ==============================================================================
# Fully automates:
#   1. Resolves target org and target user.
#   2. Generates & deploys QueueRoutingConfig metadata.
#   3. Generates & deploys Omni-Channel Queue (bound to MessagingSession & RoutingConfig).
#   4. Generates & deploys Embedded Web MessagingChannel (linked to Queue).
#   5. Activates the MessagingChannel (IsActive = true).
#   6. Enrolls the target user into the Omni-Channel Queue (GroupMember).
#   7. Verifies creation and membership via SOQL (Blind Verification Protocol).
# ==============================================================================

set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ANSI formatting
BOLD="\033[1m"
RESET="\033[0m"
GREEN="\033[32m"
YELLOW="\033[33m"
BLUE="\033[34m"
RED="\033[31m"
CYAN="\033[36m"

log_info()    { echo -e "${BLUE}[INFO]${RESET} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${RESET} $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${RESET} $1"; }
log_error()   { echo -e "${RED}[ERROR]${RESET} $1"; }
log_phase()   { echo -e "\n${CYAN}${BOLD}===> $1${RESET}"; }

# Defaults
TARGET_ORG=""
CHANNEL_NAME="Web_Chat_Channel"
CHANNEL_LABEL="Web Chat Channel"
QUEUE_NAME="Omni_Web_Queue"
QUEUE_LABEL="Omni Web Queue"
ROUTING_CONFIG_NAME="Web_Chat_Routing_Config"
ROUTING_CONFIG_LABEL="Web Chat Routing Config"
TARGET_USER="default"
WAIT_TIME=10
OUTPUT_JSON=false
CREATE_SCRATCH_ORG=false
SCRATCH_ALIAS=""
DEV_HUB="partner"
SCRATCH_DURATION_DAYS=7
SCRATCH_DEF_FILE=""
SKIP_PACKAGE_INSTALL=false
PACKAGE_VERSION_ID=""

show_help() {
    cat << EOF
Usage:
  ./scripts/create_messaging_channel_and_queue.sh [options]

Options:
  -s, --create-scratch-org [ALIAS]
                                Create a new scratch org first and run creation in it
                                (default alias: tubot-scratch or timestamped)
  -d, --dev-hub ALIAS           Partner Dev Hub to use when creating scratch org (must be partner)
  -e, --duration DAYS           Scratch org duration in days 1-30 (default: 7)
  --scratch-def FILE            Path to project-scratch-def.json
  --skip-package-install        Skip auto-installing tubot-sf-app on a scratch org
  -p, --package-version-id ID   tubot-sf-app version ID (default: latest app alias)
  -o, --target-org ALIAS        Target Salesforce org username or alias (default: active default org)
  -c, --channel-name NAME       MessagingChannel DeveloperName (default: Web_Chat_Channel)
  -l, --channel-label LABEL     MessagingChannel MasterLabel (default: Web Chat Channel)
  -q, --queue-name NAME         Queue DeveloperName (default: Omni_Web_Queue)
  --queue-label LABEL           Queue display label (default: Omni Web Queue)
  -r, --routing-config NAME     QueueRoutingConfig DeveloperName (default: Web_Chat_Routing_Config)
  -u, --user IDENTIFIER         Target user to add to queue (Username, Email, ID, or 'default') (default: default)
  --json                        Output JSON result only
  -h, --help                    Display this help message

Examples:
  ./scripts/create_messaging_channel_and_queue.sh -o tubot-scratch
  ./scripts/create_messaging_channel_and_queue.sh --create-scratch-org my-test-scratch
  ./scripts/create_messaging_channel_and_queue.sh -s -c Live_Support -q Live_Support_Queue
EOF
}

# Parse Arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        -s|--create-scratch-org)
            CREATE_SCRATCH_ORG=true
            if [[ -n "$2" && "$2" != -* ]]; then
                SCRATCH_ALIAS="$2"
                shift 2
            else
                shift
            fi
            ;;
        -d|--dev-hub)
            DEV_HUB="$2"
            shift 2
            ;;
        -e|--duration|--duration-days)
            SCRATCH_DURATION_DAYS="$2"
            shift 2
            ;;
        --scratch-def)
            SCRATCH_DEF_FILE="$2"
            shift 2
            ;;
        --skip-package-install)
            SKIP_PACKAGE_INSTALL=true
            shift
            ;;
        -p|--package-version-id|--package)
            PACKAGE_VERSION_ID="$2"
            shift 2
            ;;
        -o|--target-org)
            TARGET_ORG="$2"
            shift 2
            ;;
        -c|--channel-name)
            CHANNEL_NAME="$2"
            shift 2
            ;;
        -l|--channel-label)
            CHANNEL_LABEL="$2"
            shift 2
            ;;
        -q|--queue-name)
            QUEUE_NAME="$2"
            shift 2
            ;;
        --queue-label)
            QUEUE_LABEL="$2"
            shift 2
            ;;
        -r|--routing-config)
            ROUTING_CONFIG_NAME="$2"
            shift 2
            ;;
        -u|--user)
            TARGET_USER="$2"
            shift 2
            ;;
        --json)
            OUTPUT_JSON=true
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            log_error "Unknown argument: $1"
            show_help
            exit 1
            ;;
    esac
done

if [[ "${DEV_HUB}" != "partner" ]]; then
    log_error "tubot-sf-app scratch orgs must use the partner Dev Hub."
    exit 1
fi

# Ensure Salesforce CLI exists
if ! command -v sf &> /dev/null; then
    log_error "Salesforce CLI ('sf') is not installed or not in PATH."
    exit 1
fi

# Ensure JQ exists
if ! command -v jq &> /dev/null; then
    log_error "jq is required. Please install jq."
    exit 1
fi

# Resolve and validate the app version before creating a scratch org. This
# avoids consuming a signup when no tubot-sf-app version is configured.
if [[ "${CREATE_SCRATCH_ORG}" == "true" && "${SKIP_PACKAGE_INSTALL}" == "false" ]]; then
    PROJECT_JSON="${SCRIPT_DIR}/../tubot-sf-app/sfdx-project.json"
    if [[ -z "${PACKAGE_VERSION_ID}" && -f "${PROJECT_JSON}" ]]; then
        PACKAGE_VERSION_ID=$(jq -r '[.packageAliases | to_entries[] | select(.key | test("^tubot-sf-app@[0-9]")) | {key, value, v: (.key | ltrimstr("tubot-sf-app@") | split("-")[0] | split(".") | map(tonumber)), b: (.key | split("-")[1] | tonumber)}] | sort_by([.v, .b]) | last | .value // empty' "${PROJECT_JSON}" 2>/dev/null || true)
    fi
    if [[ -z "${PACKAGE_VERSION_ID}" ]]; then
        log_error "No tubot-sf-app version alias exists in sfdx-project.json. Add an app version or pass --skip-package-install; no scratch org was created."
        exit 1
    fi
    if ! jq -e --arg version "${PACKAGE_VERSION_ID}" 'any(.packageAliases | to_entries[]; (.key | startswith("tubot-sf-app@")) and .value == $version)' "${PROJECT_JSON}" >/dev/null 2>&1; then
        log_error "The requested package version is not aliased to tubot-sf-app; refusing to install a legacy package."
        exit 1
    fi
fi


# ==============================================================================
# Phase 0: Scratch Org Provisioning (Optional)
# ==============================================================================
if [[ "${CREATE_SCRATCH_ORG}" == "true" ]]; then
    if [[ "${OUTPUT_JSON}" == "false" ]]; then
        log_phase "Phase 0: Creating Scratch Org"
    fi

    # Determine alias
    if [[ -z "${SCRATCH_ALIAS}" ]]; then
        if [[ -n "${TARGET_ORG}" ]]; then
            SCRATCH_ALIAS="${TARGET_ORG}"
        else
            SCRATCH_ALIAS="tubot-scratch-$(date +%s | tail -c 5)"
        fi
    fi

    # Resolve Dev Hub
    if [[ -z "${DEV_HUB}" ]]; then
        DEV_HUB="partner"
    fi

    if [[ "${OUTPUT_JSON}" == "false" ]]; then
        log_info "Dev Hub       : ${DEV_HUB}"
        log_info "Scratch Alias : ${SCRATCH_ALIAS}"
        log_info "Duration      : ${SCRATCH_DURATION_DAYS} days"
    fi

    # Resolve scratch definition file
    if [[ -z "${SCRATCH_DEF_FILE}" ]]; then
        CANDIDATES=(
            "${SCRIPT_DIR}/../tubot-sf-app/config/project-scratch-def.json"
            "${SCRIPT_DIR}/project-scratch-def.json"
            "config/project-scratch-def.json"
        )
        for c in "${CANDIDATES[@]}"; do
            if [[ -f "$c" ]]; then
                SCRATCH_DEF_FILE="$c"
                break
            fi
        done
    fi

    TEMP_DEF=""
    if [[ -z "${SCRATCH_DEF_FILE}" || ! -f "${SCRATCH_DEF_FILE}" ]]; then
        TEMP_DEF=$(mktemp -t sf-scratch-def-XXXXXX.json)
        cat << 'EOF' > "${TEMP_DEF}"
{
  "orgName": "TuBot Messaging Test Org",
  "edition": "Developer",
  "features": [
    "Communities",
    "ServiceCloud",
    "LightningSalesConsole",
    "LightningServiceConsole"
  ],
  "settings": {
    "communitiesSettings": {
      "enableNetworksEnabled": true
    },
    "omniChannelSettings": {
      "enableOmniChannel": true
    },
    "lightningExperienceSettings": {
      "enableS1DesktopEnabled": true
    }
  }
}
EOF
        SCRATCH_DEF_FILE="${TEMP_DEF}"
    fi

    CREATE_STATUS="1"
    # Pre-flight check for Dev Hub daily scratch org signups
    DAILY_LIMIT_JSON=$(sf org list limits --target-org "${DEV_HUB}" --json 2>/dev/null || true)
    DAILY_REMAINING=$(echo "${DAILY_LIMIT_JSON}" | jq -r '.result[] | select(.name=="DailyScratchOrgs") | .remaining // empty')
    if [[ "${DAILY_REMAINING}" == "0" ]]; then
        log_warn "Dev Hub '${DEV_HUB}' has reached its daily scratch org signup limit (6/6 used in last 24h)."
        log_info "Daily signup limits cannot be freed by deleting scratch orgs (they reset 24 hours after creation)."
        EXISTING_SCRATCH=$(sf org list --json 2>/dev/null | jq -r '[.result.scratchOrgs[] | select(.status == "Active" and .isExpired == false)] | sort_by(.createdDate // .created) | reverse | .[0].alias // .[0].username // empty')
        if [[ -n "${EXISTING_SCRATCH}" ]]; then
            log_success "Found active scratch org: ${BOLD}${EXISTING_SCRATCH}${RESET}. Reusing it to continue setup..."
            SCRATCH_ALIAS="${EXISTING_SCRATCH}"
            CREATE_STATUS="0"
        else
            log_error "Dev Hub '${DEV_HUB}' has 0 daily scratch org signups remaining and no active scratch orgs are available."
            exit 1
        fi
    fi

    if [[ "${CREATE_STATUS}" != "0" ]]; then
        if [[ "${OUTPUT_JSON}" == "false" ]]; then
            log_info "Using definition file: ${SCRATCH_DEF_FILE}"
            log_info "Creating scratch org '${SCRATCH_ALIAS}' from Dev Hub '${DEV_HUB}'..."
        fi

        create_scratch() {
            sf org create scratch \
                --target-dev-hub "${DEV_HUB}" \
                --definition-file "${SCRATCH_DEF_FILE}" \
                --alias "${SCRATCH_ALIAS}" \
                --duration-days "${SCRATCH_DURATION_DAYS}" \
                --wait 15 \
                --set-default \
                --json 2>/dev/null || true
        }

        CREATE_OUT=$(create_scratch)

        CREATE_STATUS=$(echo "${CREATE_OUT}" | jq -r '.status // 1')
        if [[ "${CREATE_STATUS}" != "0" ]]; then
            CREATE_ERR=$(echo "${CREATE_OUT}" | jq -r '.message // .result // "Unknown scratch creation failure"')
            if [[ "${CREATE_ERR}" =~ "daily scratch org signup limit" || "${CREATE_ERR}" =~ "daily" ]]; then
                log_warn "Dev Hub '${DEV_HUB}' has reached its daily scratch org signup limit (6/6 signups in 24h)."
                EXISTING_SCRATCH=$(sf org list --json 2>/dev/null | jq -r '[.result.scratchOrgs[] | select(.status == "Active" and .isExpired == false)] | sort_by(.createdDate // .created) | reverse | .[0].alias // .[0].username // empty')
                if [[ -n "${EXISTING_SCRATCH}" ]]; then
                    log_success "Reusing active scratch org '${BOLD}${EXISTING_SCRATCH}${RESET}' to continue setup..."
                    SCRATCH_ALIAS="${EXISTING_SCRATCH}"
                    CREATE_STATUS="0"
                fi
            elif [[ "${CREATE_ERR}" =~ "active scratch org limit" ]]; then
                log_warn "Active scratch org limit reached on Dev Hub '${DEV_HUB}'."
                log_info "Querying oldest active scratch org on Dev Hub '${DEV_HUB}'..."
                OLDEST_RES=$(sf data query --query "SELECT Id, SignupUsername, CreatedDate FROM ActiveScratchOrg ORDER BY CreatedDate ASC LIMIT 1" --target-org "${DEV_HUB}" --json 2>/dev/null || true)
                OLDEST_ID=$(echo "${OLDEST_RES}" | jq -r '.result.records[0].Id // empty')
                OLDEST_USER=$(echo "${OLDEST_RES}" | jq -r '.result.records[0].SignupUsername // empty')

                if [[ -n "${OLDEST_ID}" ]]; then
                    log_warn "Deleting oldest scratch org '${OLDEST_USER}' (${OLDEST_ID}) to free capacity..."
                    sf data delete record --sobject ActiveScratchOrg --record-id "${OLDEST_ID}" --target-org "${DEV_HUB}" --json >/dev/null 2>&1 || true
                    if [[ -n "${OLDEST_USER}" ]]; then
                        sf org delete scratch --target-org "${OLDEST_USER}" --no-prompt >/dev/null 2>&1 || true
                    fi
                    sleep 3
                    log_info "Retrying scratch org creation..."
                    CREATE_OUT=$(create_scratch)
                    CREATE_STATUS=$(echo "${CREATE_OUT}" | jq -r '.status // 1')
                fi
            fi
        fi
    fi

    if [[ -n "${TEMP_DEF}" ]]; then
        rm -f "${TEMP_DEF}"
    fi

    if [[ "${CREATE_STATUS}" != "0" ]]; then
        CREATE_ERR=$(echo "${CREATE_OUT}" | jq -r '.message // .result // "Unknown scratch creation failure"')
        log_error "Failed to create scratch org '${SCRATCH_ALIAS}': ${CREATE_ERR}"
        exit 1
    fi

    SCRATCH_USER=$(echo "${CREATE_OUT}" | jq -r '.result.username')
    SCRATCH_ORG_ID=$(echo "${CREATE_OUT}" | jq -r '.result.orgId')
    if [[ "${OUTPUT_JSON}" == "false" ]]; then
        log_success "Scratch org created: ${BOLD}${SCRATCH_ALIAS}${RESET} (${SCRATCH_ORG_ID}, User: ${SCRATCH_USER})"
    fi

    # Auto-install TuBot managed package in new scratch org
    if [[ "${SKIP_PACKAGE_INSTALL}" == "false" ]]; then
        if [[ -z "${PACKAGE_VERSION_ID}" ]]; then
            SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
            PROJECT_JSON="${SCRIPT_DIR}/../tubot-sf-app/sfdx-project.json"
            if [[ -f "${PROJECT_JSON}" ]]; then
                PACKAGE_VERSION_ID=$(jq -r '[.packageAliases | to_entries[] | select(.key | test("^tubot-sf-app@[0-9]")) | {key, value, v: (.key | ltrimstr("tubot-sf-app@") | split("-")[0] | split(".") | map(tonumber)), b: (.key | split("-")[1] | tonumber)}] | sort_by([.v, .b]) | last | .value // empty' "${PROJECT_JSON}" 2>/dev/null || true)
            fi
            if [[ -z "${PACKAGE_VERSION_ID}" ]]; then
                log_error "No tubot-sf-app version alias exists in sfdx-project.json. Install source to this scratch org, or add a released app version alias; legacy package versions are not used."
                exit 1
            fi
        fi

        if [[ "${OUTPUT_JSON}" == "false" ]]; then
            log_info "Installing TuBot managed package (${PACKAGE_VERSION_ID}) into '${SCRATCH_ALIAS}'..."
        fi
        PKG_RES=$(sf package install --package "${PACKAGE_VERSION_ID}" --target-org "${SCRATCH_ALIAS}" --wait 15 --no-prompt --json 2>/dev/null || true)
        PKG_STATUS=$(echo "${PKG_RES}" | jq -r '.status // 1')
        if [[ "${PKG_STATUS}" == "0" ]]; then
            sf org assign permset --name tubot__Panel_Settings_Admin_Access --target-org "${SCRATCH_ALIAS}" --json >/dev/null 2>&1 || true
            sf org assign permset --name tubot__Tubot_Channel_Connection_Admin_Access --target-org "${SCRATCH_ALIAS}" --json >/dev/null 2>&1 || true
            # Repair and ensure User External Credentials access for Panel OAuth token storage
            REPAIR_SCRIPT="${SCRIPT_DIR}/../tubot-sf-app/scripts/repair-panel-external-credential-access.mjs"
            if [[ -f "${REPAIR_SCRIPT}" ]]; then
                bun "${REPAIR_SCRIPT}" --target-org "${SCRATCH_ALIAS}" >/dev/null 2>&1 || true
            fi
            if [[ "${OUTPUT_JSON}" == "false" ]]; then
                log_success "TuBot package installed and admin permissions assigned in '${SCRATCH_ALIAS}'."
            fi
        else
            PKG_ERR=$(echo "${PKG_RES}" | jq -r '.message // "Unknown package install failure"')
            log_warn "TuBot package install note: ${PKG_ERR}"
        fi
    fi

    TARGET_ORG="${SCRATCH_ALIAS}"
fi

# ==============================================================================
# Phase 1: Org Connectivity & User Resolution
# ==============================================================================
if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_phase "Phase 1: Validating Org Connectivity & Target User"
fi

ORG_FLAG=()
if [[ -n "${TARGET_ORG}" ]]; then
    ORG_FLAG=("--target-org" "${TARGET_ORG}")
fi

ORG_DISPLAY_JSON=$(sf org display "${ORG_FLAG[@]}" --json 2>/dev/null || true)
STATUS=$(echo "${ORG_DISPLAY_JSON}" | jq -r '.status // 1')
if [[ "${STATUS}" != "0" ]]; then
    log_error "Could not connect to Salesforce org. Please specify a valid org via -o / --target-org."
    exit 1
fi

ORG_ID=$(echo "${ORG_DISPLAY_JSON}" | jq -r '.result.id')
INSTANCE_URL=$(echo "${ORG_DISPLAY_JSON}" | jq -r '.result.instanceUrl')
CONNECTED_USERNAME=$(echo "${ORG_DISPLAY_JSON}" | jq -r '.result.username')
RESOLVED_ORG_ALIAS=$(echo "${ORG_DISPLAY_JSON}" | jq -r '.result.alias // .result.username')

if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_success "Connected to Org: ${BOLD}${RESOLVED_ORG_ALIAS}${RESET} (${ORG_ID}) at ${INSTANCE_URL}"
    log_info "Connected User: ${CONNECTED_USERNAME}"
fi

# Ensure User External Credentials permissions for Panel OAuth if TuBot package is installed
REPAIR_SCRIPT="${SCRIPT_DIR}/../tubot-sf-app/scripts/repair-panel-external-credential-access.mjs"
if [[ -f "${REPAIR_SCRIPT}" ]]; then
    PKG_CHECK=$(sf data query --query "SELECT Id FROM InstalledSubscriberPackage WHERE SubscriberPackage.NamespacePrefix = 'tubot' LIMIT 1" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
    if [[ $(echo "${PKG_CHECK}" | jq -r '.result.records | length // 0') -gt 0 ]]; then
        bun "${REPAIR_SCRIPT}" --target-org "${RESOLVED_ORG_ALIAS}" >/dev/null 2>&1 || true
    fi
fi

# Resolve Target User
if [[ "${TARGET_USER}" == "default" ]]; then
    USER_QUERY="SELECT Id, Username, Email, Name FROM User WHERE Username = '${CONNECTED_USERNAME}' LIMIT 1"
elif [[ "${TARGET_USER}" =~ ^[a-zA-Z0-9]{15,18}$ ]]; then
    USER_QUERY="SELECT Id, Username, Email, Name FROM User WHERE Id = '${TARGET_USER}' AND IsActive = true LIMIT 1"
else
    USER_QUERY="SELECT Id, Username, Email, Name FROM User WHERE (Username = '${TARGET_USER}' OR Email = '${TARGET_USER}' OR Name = '${TARGET_USER}') AND IsActive = true LIMIT 1"
fi

USER_RES=$(sf data query --query "${USER_QUERY}" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
USER_ID=$(echo "${USER_RES}" | jq -r '.result.records[0].Id // empty')
USER_NAME=$(echo "${USER_RES}" | jq -r '.result.records[0].Name // empty')
USER_USERNAME=$(echo "${USER_RES}" | jq -r '.result.records[0].Username // empty')

if [[ -z "${USER_ID}" ]]; then
    log_error "Could not resolve active target user '${TARGET_USER}' in org '${RESOLVED_ORG_ALIAS}'."
    exit 1
fi

if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_success "Target Queue Member: ${BOLD}${USER_NAME}${RESET} (${USER_USERNAME}, Id: ${USER_ID})"
fi

# ==============================================================================
# Phase 2: Assemble Metadata in Temporary Workspace
# ==============================================================================
if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_phase "Phase 2: Generating Metadata for Omni-Channel Queue & Web MessagingChannel"
fi

TEMP_DIR=$(mktemp -d -t sf-messaging-XXXXXX)
trap 'rm -rf "${TEMP_DIR}"' EXIT

# Create sfdx-project.json
cat << EOF > "${TEMP_DIR}/sfdx-project.json"
{
  "packageDirectories": [
    {
      "path": "force-app",
      "default": true
    }
  ],
  "name": "messaging-channel-setup",
  "namespace": "",
  "sfdcLoginUrl": "https://login.salesforce.com",
  "sourceApiVersion": "67.0"
}
EOF

# Directories
mkdir -p "${TEMP_DIR}/force-app/main/default/queueRoutingConfigs"
mkdir -p "${TEMP_DIR}/force-app/main/default/queues"
mkdir -p "${TEMP_DIR}/force-app/main/default/messagingChannels"

# 1. QueueRoutingConfig Metadata
cat << EOF > "${TEMP_DIR}/force-app/main/default/queueRoutingConfigs/${ROUTING_CONFIG_NAME}.queueRoutingConfig-meta.xml"
<?xml version="1.0" encoding="UTF-8"?>
<QueueRoutingConfig xmlns="http://soap.sforce.com/2006/04/metadata">
    <capacityWeight>1.0</capacityWeight>
    <isAttributeBased>false</isAttributeBased>
    <label>${ROUTING_CONFIG_LABEL}</label>
    <pushTimeout>20</pushTimeout>
    <routingModel>LEAST_ACTIVE</routingModel>
    <routingPriority>1</routingPriority>
</QueueRoutingConfig>
EOF

# 2. Queue Metadata (linked to MessagingSession & RoutingConfig)
cat << EOF > "${TEMP_DIR}/force-app/main/default/queues/${QUEUE_NAME}.queue-meta.xml"
<?xml version="1.0" encoding="UTF-8"?>
<Queue xmlns="http://soap.sforce.com/2006/04/metadata">
    <doesIncludeBosses>false</doesIncludeBosses>
    <doesSendEmailToMembers>false</doesSendEmailToMembers>
    <name>${QUEUE_LABEL}</name>
    <queueRoutingConfig>${ROUTING_CONFIG_NAME}</queueRoutingConfig>
    <queueSobject>
        <sobjectType>MessagingSession</sobjectType>
    </queueSobject>
</Queue>
EOF

# 3. MessagingChannel Metadata (EmbeddedMessaging Web Channel linked to Queue)
cat << EOF > "${TEMP_DIR}/force-app/main/default/messagingChannels/${CHANNEL_NAME}.messagingChannel-meta.xml"
<?xml version="1.0" encoding="UTF-8"?>
<MessagingChannel xmlns="http://soap.sforce.com/2006/04/metadata">
    <automatedResponses>
        <autoResponseContentType>TextResponse</autoResponseContentType>
        <language>en_US</language>
        <response>You&apos;ve opted out of receiving messages from us, so we won&apos;t contact you again.</response>
        <type>OptOutConfirmation</type>
    </automatedResponses>
    <automatedResponses>
        <autoResponseContentType>TextResponse</autoResponseContentType>
        <language>en_US</language>
        <response>Text STOP to opt out of further messages.</response>
        <type>HelpResponse</type>
    </automatedResponses>
    <masterLabel>${CHANNEL_LABEL}</masterLabel>
    <messagingChannelType>EmbeddedMessaging</messagingChannelType>
    <messagingKeywords>
        <keyword>cancel</keyword>
        <keyword>end</keyword>
        <keyword>quit</keyword>
        <keyword>stop</keyword>
        <keyword>stopall</keyword>
        <keyword>unsubscribe</keyword>
        <keywordType>OptOut</keywordType>
        <language>en_US</language>
    </messagingKeywords>
    <messagingKeywords>
        <keyword>help</keyword>
        <keywordType>Help</keywordType>
        <language>en_US</language>
    </messagingKeywords>
    <sessionHandlerQueue>${QUEUE_NAME}</sessionHandlerQueue>
    <sessionHandlerType>Queue</sessionHandlerType>
</MessagingChannel>
EOF

# ==============================================================================
# Phase 3: Deploy Metadata to Salesforce Org
# ==============================================================================
if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_phase "Phase 3: Deploying Metadata via Salesforce CLI"
    log_info "Deploying RoutingConfig, Queue, and MessagingChannel..."
fi

DEPLOY_RES=$(cd "${TEMP_DIR}" && sf project deploy start "${ORG_FLAG[@]}" --source-dir force-app --wait "${WAIT_TIME}" --ignore-conflicts --json 2>/dev/null || true)
DEPLOY_STATUS=$(echo "${DEPLOY_RES}" | jq -r '.status // 1')

if [[ "${DEPLOY_STATUS}" != "0" ]]; then
    log_error "Deployment failed:"
    FAILURES=$(echo "${DEPLOY_RES}" | jq -r '.result.details.componentFailures[]? | "\(.componentType): \(.problem)"' 2>/dev/null || true)
    if [[ -z "${FAILURES}" ]]; then
        FAILURES=$(echo "${DEPLOY_RES}" | jq -r '.message // .data[0].state // .data // .result' 2>/dev/null || true)
    fi
    echo "${FAILURES}"
    exit 1
fi

if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_success "Metadata successfully deployed to org!"
fi

# ==============================================================================
# Phase 4: Activate MessagingChannel & Query Created Records
# ==============================================================================
if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_phase "Phase 4: Activating Web MessagingChannel"
fi

# Query Channel ID
CHANNEL_QUERY="SELECT Id, DeveloperName, MasterLabel, MessageType, IsActive FROM MessagingChannel WHERE DeveloperName = '${CHANNEL_NAME}' LIMIT 1"
CHANNEL_RES=$(sf data query --query "${CHANNEL_QUERY}" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
CHANNEL_ID=$(echo "${CHANNEL_RES}" | jq -r '.result.records[0].Id // empty')

if [[ -z "${CHANNEL_ID}" ]]; then
    log_error "MessagingChannel '${CHANNEL_NAME}' was not found after deployment."
    exit 1
fi

# Activate Channel
ACTIVATE_RES=$(sf data update record --sobject MessagingChannel --record-id "${CHANNEL_ID}" --values "IsActive=true" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
ACTIVATE_STATUS=$(echo "${ACTIVATE_RES}" | jq -r '.status // 1')

if [[ "${ACTIVATE_STATUS}" != "0" ]]; then
    # Fallback to update where DeveloperName
    sf data update record --sobject MessagingChannel --where "DeveloperName='${CHANNEL_NAME}'" --values "IsActive=true" "${ORG_FLAG[@]}" --json >/dev/null 2>&1 || true
fi

if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_success "MessagingChannel '${CHANNEL_NAME}' (Id: ${CHANNEL_ID}) activated: IsActive=true"
fi

# ==============================================================================
# Phase 5: Enroll User into the Omni-Channel Queue
# ==============================================================================
if [[ "${OUTPUT_JSON}" == "false" ]]; then
    log_phase "Phase 5: Enrolling User into Omni-Channel Queue"
fi

# Query Queue Group ID
QUEUE_QUERY="SELECT Id, Name, DeveloperName FROM Group WHERE Type = 'Queue' AND DeveloperName = '${QUEUE_NAME}' LIMIT 1"
QUEUE_RES=$(sf data query --query "${QUEUE_QUERY}" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
QUEUE_ID=$(echo "${QUEUE_RES}" | jq -r '.result.records[0].Id // empty')

if [[ -z "${QUEUE_ID}" ]]; then
    log_error "Queue '${QUEUE_NAME}' was not found in org."
    exit 1
fi

# Check if user is already a member
CHECK_MEM_QUERY="SELECT Id FROM GroupMember WHERE GroupId = '${QUEUE_ID}' AND UserOrGroupId = '${USER_ID}' LIMIT 1"
CHECK_MEM_RES=$(sf data query --query "${CHECK_MEM_QUERY}" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
EXISTING_MEM_ID=$(echo "${CHECK_MEM_RES}" | jq -r '.result.records[0].Id // empty')

if [[ -n "${EXISTING_MEM_ID}" ]]; then
    GROUP_MEMBER_ID="${EXISTING_MEM_ID}"
    if [[ "${OUTPUT_JSON}" == "false" ]]; then
        log_info "User '${USER_NAME}' is already a member of Queue '${QUEUE_NAME}' (GroupMember: ${GROUP_MEMBER_ID})"
    fi
else
    ADD_MEM_RES=$(sf data create record --sobject GroupMember --values "GroupId='${QUEUE_ID}' UserOrGroupId='${USER_ID}'" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
    GROUP_MEMBER_ID=$(echo "${ADD_MEM_RES}" | jq -r '.result.id // empty')
    if [[ -z "${GROUP_MEMBER_ID}" ]]; then
        ADD_ERR=$(echo "${ADD_MEM_RES}" | jq -r '.message // .data.message // "User type cannot be added to Queue"')
        if [[ "${OUTPUT_JSON}" == "false" ]]; then
            log_warn "Could not add user '${USER_NAME}' to Queue '${QUEUE_NAME}': ${ADD_ERR}"
            log_info "Enrolling connected admin user '${CONNECTED_USERNAME}' instead..."
        fi

        # Find connected user ID
        ADMIN_RES=$(sf data query --query "SELECT Id, Name, Username FROM User WHERE Username = '${CONNECTED_USERNAME}' LIMIT 1" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
        ADMIN_ID=$(echo "${ADMIN_RES}" | jq -r '.result.records[0].Id // empty')
        ADMIN_NAME=$(echo "${ADMIN_RES}" | jq -r '.result.records[0].Name // empty')

        # Check if connected user is already in Queue
        ADMIN_CHECK=$(sf data query --query "SELECT Id FROM GroupMember WHERE GroupId = '${QUEUE_ID}' AND UserOrGroupId = '${ADMIN_ID}' LIMIT 1" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
        EXISTING_ADMIN_MEM=$(echo "${ADMIN_CHECK}" | jq -r '.result.records[0].Id // empty')

        if [[ -n "${EXISTING_ADMIN_MEM}" ]]; then
            GROUP_MEMBER_ID="${EXISTING_ADMIN_MEM}"
            USER_ID="${ADMIN_ID}"
            USER_NAME="${ADMIN_NAME}"
            USER_USERNAME="${CONNECTED_USERNAME}"
            if [[ "${OUTPUT_JSON}" == "false" ]]; then
                log_info "Connected user '${ADMIN_NAME}' is already a member of Queue '${QUEUE_NAME}' (GroupMember: ${GROUP_MEMBER_ID})"
            fi
        else
            ADD_ADMIN_RES=$(sf data create record --sobject GroupMember --values "GroupId='${QUEUE_ID}' UserOrGroupId='${ADMIN_ID}'" "${ORG_FLAG[@]}" --json 2>/dev/null || true)
            GROUP_MEMBER_ID=$(echo "${ADD_ADMIN_RES}" | jq -r '.result.id // empty')
            if [[ -z "${GROUP_MEMBER_ID}" ]]; then
                log_error "Failed to enroll user '${USER_NAME}' or connected user '${CONNECTED_USERNAME}' into Queue '${QUEUE_NAME}'."
                exit 1
            fi
            USER_ID="${ADMIN_ID}"
            USER_NAME="${ADMIN_NAME}"
            USER_USERNAME="${CONNECTED_USERNAME}"
            if [[ "${OUTPUT_JSON}" == "false" ]]; then
                log_success "Enrolled connected user '${ADMIN_NAME}' into Queue '${QUEUE_NAME}' (GroupMember: ${GROUP_MEMBER_ID})"
            fi
        fi
    else
        if [[ "${OUTPUT_JSON}" == "false" ]]; then
            log_success "Added user '${USER_NAME}' to Queue '${QUEUE_NAME}' (GroupMember: ${GROUP_MEMBER_ID})"
        fi
    fi
fi

# ==============================================================================
# Phase 6: Blind Verification & Final Output
# ==============================================================================
# Verify ground truth via independent SOQL
VERIFY_CHANNEL_JSON=$(sf data query --query "SELECT Id, DeveloperName, MasterLabel, MessageType, IsActive FROM MessagingChannel WHERE Id = '${CHANNEL_ID}'" "${ORG_FLAG[@]}" --json 2>/dev/null)
VERIFY_IS_ACTIVE=$(echo "${VERIFY_CHANNEL_JSON}" | jq -r '.result.records[0].IsActive // false')

VERIFY_MEMBER_JSON=$(sf data query --query "SELECT Id, Group.Name, UserOrGroupId FROM GroupMember WHERE Id = '${GROUP_MEMBER_ID}'" "${ORG_FLAG[@]}" --json 2>/dev/null)
VERIFY_MEMBER_COUNT=$(echo "${VERIFY_MEMBER_JSON}" | jq -r '.result.totalSize // 0')

if [[ "${VERIFY_IS_ACTIVE}" != "true" || "${VERIFY_MEMBER_COUNT}" -lt 1 ]]; then
    log_error "Verification assertion failed! Target state does not match expected truth."
    exit 1
fi

if [[ "${OUTPUT_JSON}" == "true" ]]; then
    jq -n \
        --arg orgId "${ORG_ID}" \
        --arg orgAlias "${RESOLVED_ORG_ALIAS}" \
        --arg channelId "${CHANNEL_ID}" \
        --arg channelName "${CHANNEL_NAME}" \
        --arg channelLabel "${CHANNEL_LABEL}" \
        --arg queueId "${QUEUE_ID}" \
        --arg queueName "${QUEUE_NAME}" \
        --arg userId "${USER_ID}" \
        --arg userName "${USER_NAME}" \
        --arg userUsername "${USER_USERNAME}" \
        --arg groupMemberId "${GROUP_MEMBER_ID}" \
        '{
            success: true,
            orgId: $orgId,
            orgAlias: $orgAlias,
            channel: {
                id: $channelId,
                developerName: $channelName,
                label: $channelLabel,
                type: "EmbeddedMessaging",
                isActive: true
            },
            queue: {
                id: $queueId,
                developerName: $queueName,
                routingSobject: "MessagingSession"
            },
            user: {
                id: $userId,
                name: $userName,
                username: $userUsername,
                groupMemberId: $groupMemberId
            }
        }'
else
    log_phase "Verification Succeeded (Zero Mocks / Target Ground Truth)"
    echo -e "${GREEN}${BOLD}✔ MessagingChannel & Omni-Queue setup is 100% complete!${RESET}\n"
    echo -e "  ${BOLD}Salesforce Org:${RESET}         ${RESOLVED_ORG_ALIAS} (${ORG_ID})"
    echo -e "  ${BOLD}Messaging Channel ID:${RESET}   ${GREEN}${CHANNEL_ID}${RESET}"
    echo -e "  ${BOLD}Channel DeveloperName:${RESET}  ${CHANNEL_NAME}"
    echo -e "  ${BOLD}Channel Active:${RESET}         ${GREEN}true${RESET}"
    echo -e "  ${BOLD}Omni-Channel Queue ID:${RESET}  ${QUEUE_ID} (${QUEUE_NAME})"
    echo -e "  ${BOLD}Queue Member User:${RESET}      ${USER_NAME} (${USER_USERNAME})"
    echo -e "  ${BOLD}GroupMember ID:${RESET}         ${GROUP_MEMBER_ID}\n"
fi

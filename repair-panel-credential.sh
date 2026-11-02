#!/usr/bin/env bash
# TuBot Panel External Credential Repair
# Restores User External Credentials access required for Panel OAuth token storage.
#
# Usage:
#   curl -fsSL https://tubot-new-panel.emalteaproductions.workers.dev/cli/repair | bash -s -- -o <org-alias>
#   bash repair-panel-credential.sh -o <org-alias>
#
# Requirements: Salesforce CLI (sf) authenticated to the target org.
# This script does NOT read, print, or store any Panel token.

set -euo pipefail

# ── Colors ────────────────────────────────────────────────────────────────────
if [ -t 1 ] 2>/dev/null; then
  RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[0;33m'; CYAN='\033[0;36m'
  BOLD='\033[1m'; RESET='\033[0m'
else
  RED=''; GREEN=''; YELLOW=''; CYAN=''; BOLD=''; RESET=''
fi

info()    { printf "${CYAN}[INFO]${RESET} %s\n" "$*"; }
success() { printf "${GREEN}[OK]${RESET}   %s\n" "$*"; }
warn()    { printf "${YELLOW}[WARN]${RESET} %s\n" "$*"; }
error()   { printf "${RED}[ERR]${RESET}  %s\n" "$*" >&2; }

# ── Parse arguments ───────────────────────────────────────────────────────────
TARGET_ORG=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    -o|--target-org) TARGET_ORG="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 -o <org-alias-or-username>"
      echo ""
      echo "Deploys a small permission set to the Salesforce org that grants the"
      echo "current CLI user full CRUD + View All on UserExternalCredential, then"
      echo "assigns it. This resolves PANEL_CREDENTIAL_ACCESS_REQUIRED."
      echo ""
      echo "Requirements: Salesforce CLI (sf) authenticated to the target org."
      exit 0
      ;;
    *) error "Unknown option: $1"; exit 1 ;;
  esac
done

if [[ -z "$TARGET_ORG" ]]; then
  error "Missing required --target-org / -o argument."
  echo "Usage: $0 -o <org-alias-or-username>"
  exit 1
fi

# ── Verify sf CLI ─────────────────────────────────────────────────────────────
if ! command -v sf &>/dev/null; then
  error "Salesforce CLI (sf) is not installed or not in PATH."
  error "Install it: https://developer.salesforce.com/tools/salesforcecli"
  exit 1
fi

echo ""
printf "${BOLD}TuBot Panel External Credential Repair${RESET}\n"
printf "Target Org: ${BOLD}%s${RESET}\n\n" "$TARGET_ORG"

# ── Verify org is authenticated ───────────────────────────────────────────────
info "Verifying Salesforce CLI authentication for '$TARGET_ORG'..."
ORG_JSON=$(sf org display --target-org "$TARGET_ORG" --json 2>/dev/null || true)
if [[ -z "$ORG_JSON" ]] || ! echo "$ORG_JSON" | grep -q '"status": 0'; then
  error "Cannot display org '$TARGET_ORG'. Ensure it is authenticated:"
  error "  sf org login web --alias $TARGET_ORG"
  exit 1
fi

INSTANCE_URL=$(echo "$ORG_JSON" | grep -o '"instanceUrl": *"[^"]*"' | head -1 | sed 's/.*"instanceUrl": *"\([^"]*\)".*/\1/')
API_VERSION=$(echo "$ORG_JSON" | grep -o '"apiVersion": *"[^"]*"' | head -1 | sed 's/.*"apiVersion": *"\([^"]*\)".*/\1/')
API_VERSION=${API_VERSION:-67.0}
success "Org verified: $INSTANCE_URL (API v$API_VERSION)"

# ── Check for tubot__ namespaced ExternalCredential ───────────────────────────
info "Checking for packaged (tubot__) External Credential..."
HAS_PKG_EC="false"
EC_CHECK=$(sf data query --target-org "$TARGET_ORG" --use-tooling-api \
  --query "SELECT Id FROM ExternalCredential WHERE DeveloperName='Panel_External_Credential' AND NamespacePrefix='tubot' LIMIT 1" \
  --json 2>/dev/null || true)
if echo "$EC_CHECK" | grep -q '"totalSize": 1'; then
  HAS_PKG_EC="true"
  success "Found packaged tubot__Panel_External_Credential."
else
  info "No packaged External Credential found; will deploy unmanaged."
fi

# ── Create temp workspace ─────────────────────────────────────────────────────
WORKDIR=$(mktemp -d "${TMPDIR:-/tmp}/tubot-repair-XXXXXX")
trap 'rm -rf "$WORKDIR"' EXIT
info "Workspace: $WORKDIR"

cat > "$WORKDIR/sfdx-project.json" <<'SFDX_EOF'
{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"67.0"}
SFDX_EOF

# ── ExternalCredential ────────────────────────────────────────────────────────
EC_DIR="$WORKDIR/force-app/main/default/externalCredentials"
mkdir -p "$EC_DIR"
cat > "$EC_DIR/Panel_External_Credential.externalCredential-meta.xml" <<'XML_EOF'
<?xml version="1.0" encoding="UTF-8"?>
<ExternalCredential xmlns="http://soap.sforce.com/2006/04/metadata">
    <authenticationProtocol>Custom</authenticationProtocol>
    <externalCredentialParameters>
        <parameterGroup>DefaultGroup</parameterGroup>
        <parameterName>Panel_Principal</parameterName>
        <parameterType>NamedPrincipal</parameterType>
        <sequenceNumber>1</sequenceNumber>
    </externalCredentialParameters>
    <externalCredentialParameters>
        <parameterGroup>DefaultGroup</parameterGroup>
        <parameterName>Authorization</parameterName>
        <parameterType>AuthHeader</parameterType>
        <parameterValue>Bearer {!$Credential.Panel_External_Credential.token}</parameterValue>
        <sequenceNumber>2</sequenceNumber>
    </externalCredentialParameters>
    <label>Panel External Credential</label>
</ExternalCredential>
XML_EOF

# ── NamedCredential ───────────────────────────────────────────────────────────
NC_DIR="$WORKDIR/force-app/main/default/namedCredentials"
mkdir -p "$NC_DIR"
cat > "$NC_DIR/Panel_Named_Credential.namedCredential-meta.xml" <<'XML_EOF'
<?xml version="1.0" encoding="UTF-8"?>
<NamedCredential xmlns="http://soap.sforce.com/2006/04/metadata">
    <allowMergeFieldsInBody>false</allowMergeFieldsInBody>
    <allowMergeFieldsInHeader>true</allowMergeFieldsInHeader>
    <calloutStatus>Enabled</calloutStatus>
    <generateAuthorizationHeader>true</generateAuthorizationHeader>
    <label>Panel Named Credential</label>
    <namedCredentialParameters>
        <parameterName>Url</parameterName>
        <parameterType>Url</parameterType>
        <parameterValue>https://tubot-new-panel.emalteaproductions.workers.dev</parameterValue>
    </namedCredentialParameters>
    <namedCredentialParameters>
        <externalCredential>Panel_External_Credential</externalCredential>
        <parameterName>ExternalCredential</parameterName>
        <parameterType>Authentication</parameterType>
    </namedCredentialParameters>
    <namedCredentialType>SecuredEndpoint</namedCredentialType>
</NamedCredential>
XML_EOF

# ── RemoteSiteSetting ─────────────────────────────────────────────────────────
RS_DIR="$WORKDIR/force-app/main/default/remoteSiteSettings"
mkdir -p "$RS_DIR"
cat > "$RS_DIR/Panel_Tubot_Active.remoteSite-meta.xml" <<'XML_EOF'
<?xml version="1.0" encoding="UTF-8"?>
<RemoteSiteSetting xmlns="http://soap.sforce.com/2006/04/metadata">
    <description>Active remote site setting for TuBot Panel polling and callouts</description>
    <disableProtocolSecurity>false</disableProtocolSecurity>
    <isActive>true</isActive>
    <url>https://tubot-new-panel.emalteaproductions.workers.dev</url>
</RemoteSiteSetting>
XML_EOF

# ── PermissionSet ─────────────────────────────────────────────────────────────
PS_DIR="$WORKDIR/force-app/main/default/permissionsets"
mkdir -p "$PS_DIR"

PRINCIPALS_XML='    <externalCredentialPrincipalAccesses>
        <enabled>true</enabled>
        <externalCredentialPrincipal>Panel_External_Credential-Panel_Principal</externalCredentialPrincipal>
    </externalCredentialPrincipalAccesses>'

if [[ "$HAS_PKG_EC" == "true" ]]; then
  PRINCIPALS_XML="${PRINCIPALS_XML}
    <externalCredentialPrincipalAccesses>
        <enabled>true</enabled>
        <externalCredentialPrincipal>tubot__Panel_External_Credential-Panel_Principal</externalCredentialPrincipal>
    </externalCredentialPrincipalAccesses>"
fi

cat > "$PS_DIR/TuBot_Panel_External_Credential_Admin_Repair.permissionset-meta.xml" <<PERMSET_EOF
<?xml version="1.0" encoding="UTF-8"?>
<PermissionSet xmlns="http://soap.sforce.com/2006/04/metadata">
    <description>Provides User External Credential access required to connect Panel from TuBot Settings.</description>
    <hasActivationRequired>false</hasActivationRequired>
    <label>TuBot Panel External Credential Admin Repair</label>
${PRINCIPALS_XML}
    <objectPermissions>
        <allowCreate>true</allowCreate>
        <allowDelete>true</allowDelete>
        <allowEdit>true</allowEdit>
        <allowRead>true</allowRead>
        <modifyAllRecords>false</modifyAllRecords>
        <object>UserExternalCredential</object>
        <viewAllRecords>true</viewAllRecords>
    </objectPermissions>
</PermissionSet>
PERMSET_EOF

# ── Deploy ────────────────────────────────────────────────────────────────────
info "Deploying metadata to '$TARGET_ORG'..."
DEPLOY_OUT=$(sf project deploy start \
  --source-dir "$WORKDIR/force-app" \
  --target-org "$TARGET_ORG" \
  --ignore-conflicts \
  --wait 10 \
  --json 2>&1 || true)

if echo "$DEPLOY_OUT" | grep -q '"status": 0'; then
  success "Metadata deployed successfully."
else
  DEPLOY_ERR=$(echo "$DEPLOY_OUT" | grep -o '"message": *"[^"]*"' | head -1 || echo "$DEPLOY_OUT")
  warn "Deploy note: $DEPLOY_ERR"
fi

# ── Assign PermissionSet ──────────────────────────────────────────────────────
info "Assigning permission set 'TuBot_Panel_External_Credential_Admin_Repair'..."
ASSIGN_OUT=$(sf org assign permset \
  --name TuBot_Panel_External_Credential_Admin_Repair \
  --target-org "$TARGET_ORG" \
  --json 2>&1 || true)

if echo "$ASSIGN_OUT" | grep -q '"status": 0'; then
  success "Permission set assigned."
elif echo "$ASSIGN_OUT" | grep -qi 'Duplicate'; then
  info "Permission set already assigned."
else
  ASSIGN_ERR=$(echo "$ASSIGN_OUT" | grep -o '"message": *"[^"]*"' | head -1 || echo "$ASSIGN_OUT")
  warn "Assign note: $ASSIGN_ERR"
fi

# ── Verify ────────────────────────────────────────────────────────────────────
info "Verifying User External Credential access..."
VERIFY_OUT=$(sf data query --target-org "$TARGET_ORG" --use-tooling-api \
  --query "SELECT Id, ParentId, Parent.Name FROM ObjectPermissions WHERE SobjectType='UserExternalCredential' AND PermissionsRead=true AND PermissionsCreate=true AND PermissionsEdit=true AND PermissionsDelete=true" \
  --json 2>/dev/null || true)

if echo "$VERIFY_OUT" | grep -q 'UserExternalCredential\|"totalSize"'; then
  TOTAL=$(echo "$VERIFY_OUT" | grep -o '"totalSize": *[0-9]*' | head -1 | grep -o '[0-9]*')
  if [[ "${TOTAL:-0}" -gt 0 ]]; then
    success "Verified: $TOTAL permission set(s) grant UserExternalCredential access."
  else
    warn "No matching ObjectPermissions found; the permission set may need manual assignment in Setup."
  fi
else
  warn "Could not verify ObjectPermissions via Tooling API."
fi

echo ""
printf "${GREEN}${BOLD}Repair complete.${RESET} Return to Salesforce and click ${BOLD}Connect with Panel${RESET}.\n"
echo ""

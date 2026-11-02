#!/usr/bin/env bash
# Inspect a real org; optionally grant missing Send Email permission to its agent user.
# Usage: bash scripts/setup-agentforce-verification.sh ORG [AGENT_DEVELOPER_NAME] [--apply]
set -Eeuo pipefail
umask 077
org=${1:?Usage: $0 ORG [AGENT_DEVELOPER_NAME] [--apply]}
shift
agent=''
apply=false
for arg in "$@"; do
  if [[ $arg == --apply ]]; then apply=true
  elif [[ -z $agent && $arg =~ ^[A-Za-z][A-Za-z0-9_]*$ ]]; then agent=$arg
  else printf 'Invalid argument: %s\n' "$arg" >&2; exit 2; fi
done
for binary in sf jq; do command -v "$binary" >/dev/null || { printf 'Missing %s\n' "$binary" >&2; exit 1; }; done
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
query() {
  sf data query --target-org "$org" --query "$1" --json |
    jq -e 'if .status == 0 then .result else error(.message // "Salesforce query failed") end'
}
agents=$(query 'SELECT DeveloperName, BotUserId FROM BotDefinition')
printf '%s\n' "$agents" | jq '{agents:[.records[] | {name:.DeveloperName,hasExecutionUser:(.BotUserId != null)}]}'
addresses=$(query 'SELECT Id, IsAllowAllProfiles FROM OrgWideEmailAddress')
printf '%s\n' "$addresses" | jq '{orgWideSenderCount:.totalSize,senders:[.records[]|{Id,IsAllowAllProfiles}]}'
if [[ -z $agent ]]; then
  count=$(jq '[.records[] | select(.BotUserId != null)] | length' <<<"$agents")
  if [[ $count != 1 ]]; then
    printf 'Select an agent explicitly; %s agents have execution users. No changes made.\n' "$count" >&2
    exit 2
  fi
  agent=$(jq -r '.records[] | select(.BotUserId != null) | .DeveloperName' <<<"$agents")
fi
user_id=$(jq -er --arg agent "$agent" '.records[] | select(.DeveloperName == $agent) | .BotUserId // empty' <<<"$agents") || {
  printf 'Agent absent or no BotUserId configured: %s. Check the agent type and execution context.\n' "$agent" >&2; exit 1;
}
[[ $user_id =~ ^005[A-Za-z0-9]{12}([A-Za-z0-9]{3})?$ ]] || exit 1
user=$(query "SELECT IsActive, HasUserVerifiedEmail, ProfileId FROM User WHERE Id = '$user_id'")
printf '%s\n' "$user" | jq '{executionUser:[.records[]|{IsActive,HasUserVerifiedEmail}]}'
jq -e '.records[0].IsActive == true' <<<"$user" >/dev/null || { printf 'Execution user inactive\n' >&2; exit 1; }
# Profile permissions are represented by their owned PermissionSet as well.
profile_id=$(jq -er '.records[0].ProfileId' <<<"$user")
[[ $profile_id =~ ^00e[A-Za-z0-9]{12}([A-Za-z0-9]{3})?$ ]] || exit 1
permission_query="SELECT Id FROM PermissionSetAssignment WHERE AssigneeId = '$user_id' AND PermissionSet.PermissionsEmailSingle = true"
profile_permissions=$(query "SELECT Id FROM PermissionSet WHERE ProfileId = '$profile_id' AND PermissionsEmailSingle = true")
permissions=$(query "$permission_query")
permissions=$(jq --argjson profile "$profile_permissions" '.totalSize += $profile.totalSize' <<<"$permissions")
if [[ $(jq -r '.totalSize' <<<"$permissions") == 0 ]]; then
  if "$apply"; then
    mkdir -p "$work/permissionsets"
    cat >"$work/permissionsets/Agentforce_Send_Email_Access.permissionset-meta.xml" <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<PermissionSet xmlns="http://soap.sforce.com/2006/04/metadata">
    <label>Agentforce Send Email Access</label>
    <userPermissions><enabled>true</enabled><name>EmailSingle</name></userPermissions>
</PermissionSet>
XML
    cat >"$work/sfdx-project.json" <<'JSON'
{"packageDirectories":[{"path":".","default":true}],"namespace":"","sourceApiVersion":"68.0"}
JSON
    (cd "$work"; sf project deploy start --target-org "$org" --source-dir permissionsets --wait 10 --json |
      jq -e 'if .status == 0 and .result.success then {deployed:true} else error(.message // (.result.details.componentFailures|tostring)) end')
    permission_id=$(query "SELECT Id FROM PermissionSet WHERE Name = 'Agentforce_Send_Email_Access'" | jq -er '.records[0].Id')
    sf data create record --target-org "$org" --sobject PermissionSetAssignment --values "AssigneeId=$user_id PermissionSetId=$permission_id" --json |
      jq -e 'if .status == 0 and .result.success then {assigned:true} else error(.message // "Assignment failed") end'
    # Independent target query, never trust deployment/assignment success alone.
    permissions=$(query "$permission_query")
    jq -e '.totalSize > 0' <<<"$permissions" >/dev/null
  else
    printf 'Send Email permission missing; rerun with --apply to grant it.\n' >&2
  fi
fi
printf '%s\n' "$permissions" | jq '{sendEmailPermissionSources:.totalSize}'
printf '\nRemaining live checks in Salesforce Setup:\n'
printf '%s\n' \
  'Deliverability: set Access level to All email; run Test Deliverability.' \
  'Verify the execution user email and sender domain, or configure a verified org-wide sender.' \
  'Builder: map authenticationKey, customerId and customerType into Verify Customer; gate sensitive actions on isVerified.' \
  'Preview: capture the exact action error. Then request Email Log Files for the test window.' \
  'This script does not certify inbox delivery or change agent versions or topic mappings.'
if ! jq -e '.records[0].HasUserVerifiedEmail == true' <<<"$user" >/dev/null; then
  printf 'BLOCKED: execution user email is unverified. Complete mailbox verification in Setup.\n' >&2
  exit 3
fi
[[ $(jq -r '.totalSize' <<<"$permissions") -gt 0 ]] || exit 3

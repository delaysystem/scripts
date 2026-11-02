#Requires -Version 5.1
<#
.SYNOPSIS
  TuBot Panel External Credential Repair (Windows)
.DESCRIPTION
  Deploys a permission set granting User External Credential access required
  for Panel OAuth token storage. Resolves PANEL_CREDENTIAL_ACCESS_REQUIRED.
.PARAMETER TargetOrg
  Salesforce org alias or username (required).
.EXAMPLE
  irm https://tubot-new-panel.emalteaproductions.workers.dev/cli/repair.ps1 | iex
  Repair-PanelCredential -TargetOrg my-scratch-org
#>

function Repair-PanelCredential {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory=$true)]
        [Alias('o')]
        [string]$TargetOrg
    )

    $ErrorActionPreference = 'Stop'

    function Write-Info  { param($m) Write-Host "[INFO] $m" -ForegroundColor Cyan }
    function Write-Ok    { param($m) Write-Host "[OK]   $m" -ForegroundColor Green }
    function Write-Warn  { param($m) Write-Host "[WARN] $m" -ForegroundColor Yellow }
    function Write-Err   { param($m) Write-Host "[ERR]  $m" -ForegroundColor Red }

    # Verify sf CLI
    if (-not (Get-Command sf -ErrorAction SilentlyContinue)) {
        Write-Err "Salesforce CLI (sf) is not installed or not in PATH."
        Write-Err "Install it: https://developer.salesforce.com/tools/salesforcecli"
        return
    }

    Write-Host ""
    Write-Host "TuBot Panel External Credential Repair" -ForegroundColor White -NoNewline
    Write-Host ""
    Write-Host "Target Org: $TargetOrg" -ForegroundColor White
    Write-Host ""

    # Verify org
    Write-Info "Verifying Salesforce CLI authentication for '$TargetOrg'..."
    $orgRaw = sf org display --target-org $TargetOrg --json 2>$null
    $orgJson = $orgRaw | ConvertFrom-Json
    if ($orgJson.status -ne 0) {
        Write-Err "Cannot display org '$TargetOrg'. Ensure it is authenticated."
        return
    }
    $instanceUrl = $orgJson.result.instanceUrl
    $apiVersion = if ($orgJson.result.apiVersion) { $orgJson.result.apiVersion } else { '67.0' }
    Write-Ok "Org verified: $instanceUrl (API v$apiVersion)"

    # Check for packaged external credential
    Write-Info "Checking for packaged (tubot__) External Credential..."
    $hasPkgEc = $false
    try {
        $ecRaw = sf data query --target-org $TargetOrg --use-tooling-api `
            --query "SELECT Id FROM ExternalCredential WHERE DeveloperName='Panel_External_Credential' AND NamespacePrefix='tubot' LIMIT 1" `
            --json 2>$null
        $ecJson = $ecRaw | ConvertFrom-Json
        if ($ecJson.result.totalSize -gt 0) {
            $hasPkgEc = $true
            Write-Ok "Found packaged tubot__Panel_External_Credential."
        } else {
            Write-Info "No packaged External Credential found; will deploy unmanaged."
        }
    } catch {
        Write-Info "No packaged External Credential found; will deploy unmanaged."
    }

    # Create temp workspace
    $workDir = Join-Path ([System.IO.Path]::GetTempPath()) "tubot-repair-$([guid]::NewGuid().ToString('N').Substring(0,8))"
    New-Item -ItemType Directory -Path $workDir -Force | Out-Null

    try {
        Write-Info "Workspace: $workDir"

        # sfdx-project.json
        '{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"67.0"}' |
            Set-Content -Path (Join-Path $workDir 'sfdx-project.json') -Encoding UTF8

        # ExternalCredential
        $ecDir = Join-Path $workDir 'force-app/main/default/externalCredentials'
        New-Item -ItemType Directory -Path $ecDir -Force | Out-Null
        @'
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
'@ | Set-Content -Path (Join-Path $ecDir 'Panel_External_Credential.externalCredential-meta.xml') -Encoding UTF8

        # NamedCredential
        $ncDir = Join-Path $workDir 'force-app/main/default/namedCredentials'
        New-Item -ItemType Directory -Path $ncDir -Force | Out-Null
        @'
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
'@ | Set-Content -Path (Join-Path $ncDir 'Panel_Named_Credential.namedCredential-meta.xml') -Encoding UTF8

        # RemoteSiteSetting
        $rsDir = Join-Path $workDir 'force-app/main/default/remoteSiteSettings'
        New-Item -ItemType Directory -Path $rsDir -Force | Out-Null
        @'
<?xml version="1.0" encoding="UTF-8"?>
<RemoteSiteSetting xmlns="http://soap.sforce.com/2006/04/metadata">
    <description>Active remote site setting for TuBot Panel polling and callouts</description>
    <disableProtocolSecurity>false</disableProtocolSecurity>
    <isActive>true</isActive>
    <url>https://tubot-new-panel.emalteaproductions.workers.dev</url>
</RemoteSiteSetting>
'@ | Set-Content -Path (Join-Path $rsDir 'Panel_Tubot_Active.remoteSite-meta.xml') -Encoding UTF8

        # PermissionSet
        $psDir = Join-Path $workDir 'force-app/main/default/permissionsets'
        New-Item -ItemType Directory -Path $psDir -Force | Out-Null

        $principals = @'
    <externalCredentialPrincipalAccesses>
        <enabled>true</enabled>
        <externalCredentialPrincipal>Panel_External_Credential-Panel_Principal</externalCredentialPrincipal>
    </externalCredentialPrincipalAccesses>
'@
        if ($hasPkgEc) {
            $principals += @'

    <externalCredentialPrincipalAccesses>
        <enabled>true</enabled>
        <externalCredentialPrincipal>tubot__Panel_External_Credential-Panel_Principal</externalCredentialPrincipal>
    </externalCredentialPrincipalAccesses>
'@
        }

        @"
<?xml version="1.0" encoding="UTF-8"?>
<PermissionSet xmlns="http://soap.sforce.com/2006/04/metadata">
    <description>Provides User External Credential access required to connect Panel from TuBot Settings.</description>
    <hasActivationRequired>false</hasActivationRequired>
    <label>TuBot Panel External Credential Admin Repair</label>
$principals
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
"@ | Set-Content -Path (Join-Path $psDir 'TuBot_Panel_External_Credential_Admin_Repair.permissionset-meta.xml') -Encoding UTF8

        # Deploy
        Write-Info "Deploying metadata to '$TargetOrg'..."
        $deployRaw = sf project deploy start `
            --source-dir (Join-Path $workDir 'force-app') `
            --target-org $TargetOrg `
            --ignore-conflicts `
            --wait 10 `
            --json 2>&1
        $deployJson = $deployRaw | ConvertFrom-Json -ErrorAction SilentlyContinue
        if ($deployJson.status -eq 0) {
            Write-Ok "Metadata deployed successfully."
        } else {
            Write-Warn "Deploy note: $($deployJson.message)"
        }

        # Assign permset
        Write-Info "Assigning permission set..."
        $assignRaw = sf org assign permset `
            --name TuBot_Panel_External_Credential_Admin_Repair `
            --target-org $TargetOrg `
            --json 2>&1
        $assignJson = $assignRaw | ConvertFrom-Json -ErrorAction SilentlyContinue
        if ($assignJson.status -eq 0) {
            Write-Ok "Permission set assigned."
        } elseif ($assignRaw -match 'Duplicate') {
            Write-Info "Permission set already assigned."
        } else {
            Write-Warn "Assign note: $($assignJson.message)"
        }

    } finally {
        Remove-Item -Recurse -Force $workDir -ErrorAction SilentlyContinue
    }

    Write-Host ""
    Write-Ok "Repair complete. Return to Salesforce and click Connect with Panel."
    Write-Host ""
}

# If invoked directly (not dot-sourced), prompt for org
if ($MyInvocation.InvocationName -ne '.') {
    $org = if ($args.Count -ge 2 -and ($args[0] -eq '-o' -or $args[0] -eq '--target-org')) {
        $args[1]
    } else {
        Read-Host 'Enter Salesforce org alias or username'
    }
    Repair-PanelCredential -TargetOrg $org
}

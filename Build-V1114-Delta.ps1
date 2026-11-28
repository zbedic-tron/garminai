# Builds upload-ready v1.1.14 delta against the exact, inspected GitHub main files.
# READ-ONLY remote API calls. Does not modify GitHub, Render, Neon, Cloudflare or secrets.
[CmdletBinding()]
param(
    [string]$Repository = 'zbedic-tron/garminai',
    [string]$Ref = 'main'
)
$ErrorActionPreference = 'Stop'
if ($Repository -ne 'zbedic-tron/garminai' -or $Ref -ne 'main') {
    throw 'For safety this installer supports only the inspected zbedic-tron/garminai main baseline.'
}
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$OutputDir = Join-Path $PSScriptRoot 'ready-v1114'
if (Test-Path $OutputDir) { throw "Output directory already exists. Review/remove it first: $OutputDir" }

$files = [ordered]@{
    'public/garminai_public/http_server.py' = '753a9b2c9d875e2ba477b0c649b1b3c4aa2021b1'
    'public/garminai_public/mcp_oauth_demo.py' = '58699d34d0bb54ae9b991c688a61273247993689'
    'public/tests/test_garmin_operational_readiness_v1112.py' = '520e326c09cd430a4047b6eae6cbff18c1dadf30'
    'public/tests/test_garmin_sender_trust_v1113.py' = '9aa646a3aac9ee2535d7219180a499e41daeab2f'
}
$inputFiles = @{}
Write-Host 'Validating the inspected GitHub baseline (read-only)...'
foreach ($path in $files.Keys) {
    $url = "https://api.github.com/repos/$Repository/contents/$path" + '?ref=' + $Ref
    $r = Invoke-RestMethod -Uri $url -Headers @{ 'User-Agent' = 'GarminAI-v1114-read-only-builder'; 'Accept' = 'application/vnd.github+json' } -Method Get
    if ($r.type -ne 'file' -or $r.sha -ne $files[$path] -or $r.encoding -ne 'base64') {
        throw "STOP: GitHub $path is no longer the inspected baseline; no files changed. Revalidate first."
    }
    $raw = [Convert]::FromBase64String(($r.content -replace '\s+', ''))
    $inputFiles[$path] = [System.Text.Encoding]::UTF8.GetString($raw)
}

function Replace-One([string]$Source,[string]$Old,[string]$New,[string]$Label) {
    $n = ([regex]::Matches($Source,[regex]::Escape($Old))).Count
    if ($n -ne 1) { throw "STOP: Expected exactly one anchor ($Label), found $n" }
    return $Source.Replace($Old,$New)
}

$http = $inputFiles['public/garminai_public/http_server.py']
$http = Replace-One $http 'GarminAI Public v1.1.13:' 'GarminAI Public v1.1.14:' 'http-docstring'
$http = Replace-One $http 'from .garmin_sender_trust_v1113 import public_sender_trust' "from .garmin_sender_trust_v1113 import public_sender_trust`nfrom .garmin_sender_evidence_v1114 import public_sender_evidence" 'http-import'
$http = Replace-One $http 'Route("/garmin/ingress/sender-trust", public_sender_trust),' 'Route("/garmin/ingress/sender-trust", public_sender_trust), Route("/garmin/ingress/sender-evidence", public_sender_evidence),' 'http-route'
$countVersions = ([regex]::Matches($http,[regex]::Escape('"version":"1.1.13"'))).Count
if ($countVersions -ne 2) { throw "STOP: Expected two explicit HTTP version values, found $countVersions" }
$http = $http.Replace('"version":"1.1.13"', '"version":"1.1.14"')
$inputFiles['public/garminai_public/http_server.py'] = $http

$mcp = $inputFiles['public/garminai_public/mcp_oauth_demo.py']
if ($mcp.Contains('def get_garmin_sender_evidence_contract(')) { throw 'STOP: MCP evidence tool already exists.' }
$tool = @'


@staging_mcp.tool()
def get_garmin_sender_evidence_contract(ctx: Context) -> dict:
    """READ ONLY v1.1.14 Garmin sender trust evidence contract.

    Requires verified Neon OAuth principal. Does not authenticate incoming
    Garmin webhooks, accept activities, write data, schedule retries, or
    grant live production readiness. All evidence gates remain PENDING.
    """
    from .garmin_sender_evidence_v1114 import evidence_from_context
    return evidence_from_context(ctx)
'@
$inputFiles['public/garminai_public/mcp_oauth_demo.py'] = $mcp.TrimEnd([char[]]"`r`n") + $tool + "`n"

foreach ($path in @('public/tests/test_garmin_operational_readiness_v1112.py',
                    'public/tests/test_garmin_sender_trust_v1113.py')) {
    $source = $inputFiles[$path]
    $inputFiles[$path] = Replace-One $source '"version":"1.1.13"' '"version":"1.1.14"' $path
}

# No writes of any kind until all remote checks and patch anchors pass.
New-Item -Path $OutputDir -ItemType Directory -Force | Out-Null
foreach ($path in $inputFiles.Keys) {
    $destination = Join-Path $OutputDir ($path -replace '/', [IO.Path]::DirectorySeparatorChar)
    New-Item -Path (Split-Path $destination) -ItemType Directory -Force | Out-Null
    [IO.File]::WriteAllText($destination,$inputFiles[$path],$Utf8)
}
foreach ($path in @('public/garminai_public/garmin_sender_evidence_v1114.py',
                    'public/tests/test_garmin_sender_evidence_v1114.py',
                    'public/docs/V1114_SENDER_EVIDENCE_CONTRACT_SR.md',
                    'public/docs/PROJECT_CONTINUITY_SR.md',
                    'V1114_START_HERE_SR.md',
                    'V1114_MANIFEST.json')) {
    $source = Join-Path $PSScriptRoot ($path -replace '/', [IO.Path]::DirectorySeparatorChar)
    $destination = Join-Path $OutputDir ($path -replace '/', [IO.Path]::DirectorySeparatorChar)
    New-Item -Path (Split-Path $destination) -ItemType Directory -Force | Out-Null
    Copy-Item -LiteralPath $source -Destination $destination
}
$zip = Join-Path $PSScriptRoot 'GarminAI-Public-v1.1.14-Upload-Ready-Delta.zip'
if (Test-Path $zip) { throw "ZIP exists; inspect before overwriting: $zip" }
Compress-Archive -Path (Join-Path $OutputDir '*') -DestinationPath $zip
$total = (Get-ChildItem $OutputDir -Recurse -File | Measure-Object).Count
if ($total -gt 99) { throw "STOP: too many files in delta ($total)" }
Write-Host "PASS: Created $zip with $total changed/new files."
Write-Host 'No GitHub commit or Render deployment has been performed.'
Write-Host 'Next: run local tests on a full current checkout; then upload the delta files to the repo.'

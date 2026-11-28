# GarminAI Public v1.1.11. EXISTING Cloudflare Workers Free + D1 only.
# One additive synthetic-only table pair. Never rotate tokens, create a database,
# activate Garmin Endpoint Configuration, or enable any live Garmin push.
[CmdletBinding()]
param([switch]$Deploy)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest

function Invoke-SafeWrangler {
    param([string]$Stage,[string[]]$CliArgs)
    if (-not $CliArgs -or $CliArgs.Count -eq 0) { throw "${Stage}: missing arguments" }
    foreach($arg in $CliArgs) {
        if ($arg -notmatch '^[a-zA-Z0-9_.:/-]+$') { throw "${Stage}: invalid argument" }
    }
    $si=New-Object System.Diagnostics.ProcessStartInfo
    $si.FileName='cmd.exe'
    $si.Arguments='/d /s /c "npx.cmd --yes wrangler '+($CliArgs -join ' ')+'"'
    $si.WorkingDirectory=(Get-Location).Path
    $si.UseShellExecute=$false
    $si.CreateNoWindow=$true
    $si.RedirectStandardOutput=$true
    $si.RedirectStandardError=$true
    $proc=New-Object System.Diagnostics.Process
    $proc.StartInfo=$si
    try {
        if (-not $proc.Start()) { throw "${Stage}: cannot start Wrangler" }
        $outTask=$proc.StandardOutput.ReadToEndAsync()
        $errTask=$proc.StandardError.ReadToEndAsync()
        $proc.WaitForExit()
        $output=$outTask.GetAwaiter().GetResult()
        $errors=$errTask.GetAwaiter().GetResult()
        if ($proc.ExitCode -ne 0) {
            $safe=($output+[Environment]::NewLine+$errors).Trim()
            if ($safe.Length -gt 1100) { $safe=$safe.Substring(0,1100)+' [truncated]' }
            throw "${Stage} FAILED: Wrangler exit $($proc.ExitCode): $safe"
        }
        return [string]($output+[Environment]::NewLine+$errors)
    } finally { $proc.Dispose() }
}

if (-not $Deploy) { throw 'Read V1111_START_HERE_SR.md before running -Deploy.' }
if ((Read-Host 'Confirm existing WORKERS FREE, no paid upgrades. Type FREE') -cne 'FREE') {
    throw 'Cancelled before changes'
}
if ((Read-Host 'Confirm SYNTHETIC data ONLY. Type SYNTHETIC') -cne 'SYNTHETIC') {
    throw 'Cancelled before changes'
}
if (-not (Get-Command npx.cmd -ErrorAction SilentlyContinue)) { throw 'npx.cmd unavailable' }
$folder=Split-Path -Parent $MyInvocation.MyCommand.Path
$cfg=Join-Path $folder 'wrangler.toml'
if (-not (Test-Path -LiteralPath $cfg)) { throw 'STOP: missing existing wrangler.toml. Do not recreate Cloudflare D1.' }
foreach($name in @('worker.mjs','bridge_v117.mjs','recovery_v118.mjs','monitor_v1111.mjs','schema_monitor_v1111.sql')) {
    if (-not (Test-Path -LiteralPath (Join-Path $folder $name))) { throw "STOP: missing $name" }
}
$raw=Get-Content -LiteralPath $cfg -Raw
$uuid='[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
if (($raw -notmatch ('(?m)^\s*database_id\s*=\s*"'+$uuid+'"\s*$')) -or
    ($raw -notmatch '(?m)^\s*name\s*=\s*"garminai-synthetic-edge-v116"\s*$') -or
    ($raw -notmatch '(?m)^\s*database_name\s*=\s*"garminai-synthetic-edge-v116"\s*$') -or
    ($raw -notmatch '(?m)^\s*main\s*=\s*"worker.mjs"\s*$') -or
    ($raw -notmatch '(?m)^\s*LAB_SYNTHETIC_ONLY\s*=\s*"1"\s*$')) {
    throw 'STOP: unexpected existing Worker/D1 configuration; no changes.'
}
$stage='Init'
Push-Location $folder
try {
    $stage='Cloudflare login'
    Write-Host 'Checking existing Cloudflare authentication...'
    $null=Invoke-SafeWrangler -Stage $stage -CliArgs @('whoami')
    $stage='D1 synthetic monitor schema'
    Write-Host 'Applying additive v1.1.11 MONITOR tables to EXISTING D1...'
    $null=Invoke-SafeWrangler -Stage $stage -CliArgs @('d1','execute','garminai-synthetic-edge-v116','--remote','--file','schema_monitor_v1111.sql','--yes')
    $stage='Worker deployment'
    Write-Host 'Deploying synthetic-only monitor module (no token rotation)...'
    $deployment=Invoke-SafeWrangler -Stage $stage -CliArgs @('deploy')
    if ($deployment -notmatch 'https://garminai-synthetic-edge-v116\.zbedic\.workers\.dev') {
        throw 'Unexpected workers.dev URL. Do not recreate D1.'
    }
    $stage='Read-only monitor readiness'
    Write-Host 'Checking public configuration-only monitor readiness...'
    $ready=$false
    for($attempt=1;$attempt -le 35;$attempt++) {
        try {
            $r=Invoke-RestMethod -Uri 'https://garminai-synthetic-edge-v116.zbedic.workers.dev/_lab/monitor/status' -TimeoutSec 12 -ErrorAction Stop
            if($r.version -eq '1.1.11' -and $r.monitor_enabled -eq $true -and
               $r.d1_atomic_claim_limit -eq 4 -and $r.real_garmin_push_enabled -eq $false -and
               $r.outbounds_to_neon_or_render -eq $false -and $r.automatic_retry_enabled -eq $false) {
                $ready=$true;break
            }
        } catch { }
        if($attempt -lt 35) { Start-Sleep -Seconds 2 }
    }
    if (-not $ready) { throw 'Monitor status not ready; leave existing D1 and tokens untouched.' }
    Write-Host 'PASS: Existing synthetic Cloudflare Worker upgraded with v1.1.11 monitor.'
    Write-Host 'BRIDGE_TOKEN and LAB_TOKEN: UNCHANGED; existing D1 preserved.'
    Write-Host 'Next: Render health v1.1.11, then private MCP read-only monitor.'
    Write-Host 'For operator-approved synthetic scenarios ONLY, set GARMINAI_EDGE_MONITOR_STAGING_ENABLED=1 temporarily.'
    Write-Host 'All other staging flags remain 0. NEVER configure a Garmin push endpoint.'
} catch {
    Write-Host "STOP at stage: $stage"
    Write-Host ('Reason: '+$_.Exception.Message)
    throw
} finally { Pop-Location }

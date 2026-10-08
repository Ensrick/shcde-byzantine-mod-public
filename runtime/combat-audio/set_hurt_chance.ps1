[CmdletBinding()]
param(
    [ValidateRange(0,100)][int]$Percent = 10,
    [string]$GamePath,
    [string]$SourceCommit = 'HEAD',
    [string]$PlanPath,
    [string]$ApplyPlan,
    [string]$Session = 'Sol Hoplite audio AUD-01',
    [switch]$DryRun
)
# Committed config-only transaction; no shared plugin rebuild or game launch.
# Historical receipts remain immutable; each correction has a separate receipt.
$ErrorActionPreference = 'Stop'
if (-not $GamePath) {
    $historical = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'installed.json') -Raw | ConvertFrom-Json
    if ($historical.schema -notin @('byzantine_combat_audio/1','byzantine_combat_audio/2')) { throw 'Unknown historical receipt schema.' }
    $GamePath = Split-Path (Split-Path (Split-Path (Split-Path $historical.dll)))
}
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
$pythonExe = if ($env:BYZANTINE_PYTHON) { $env:BYZANTINE_PYTHON } elseif ($pythonCommand -and $pythonCommand.Source -notlike '*WindowsApps*') { $pythonCommand.Source } else { 'py' }
$pythonPrefix = if ($pythonExe -eq 'py') { @('-3') } else { @() }
$tool = Join-Path $PSScriptRoot 'configure_hurt.py'
if ($ApplyPlan) {
    if ($DryRun) { throw '-ApplyPlan and -DryRun cannot be combined.' }
    & $pythonExe @pythonPrefix $tool --game $GamePath --apply $ApplyPlan --session $Session
    if ($LASTEXITCODE -ne 0) { throw 'Hurt config deployment refused/failed; inspect preserved plan.' }
    return
}
if (-not $PlanPath) { $PlanPath = Join-Path $PSScriptRoot ('out/hurt-config-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')) }
& $pythonExe @pythonPrefix $tool --game $GamePath --plan $PlanPath --percent $Percent --source-commit $SourceCommit
if ($LASTEXITCODE -ne 0) { throw 'Hurt chance planning failed; no game config changed.' }
if (-not $DryRun) {
    & $pythonExe @pythonPrefix $tool --game $GamePath --apply $PlanPath --session $Session
    if ($LASTEXITCODE -ne 0) { throw 'Hurt config deployment refused/failed; no accepted installation claimed.' }
}

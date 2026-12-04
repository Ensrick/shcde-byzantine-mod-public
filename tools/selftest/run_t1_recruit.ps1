<#
.SYNOPSIS
    T1 recruit gate (Crusader DE Tweaker 2.11.13+, -cdt-selftest-only recruit) as the two-launch run it needs: one T1 run
    with [Compatibility] GameActionHook = Auto, then one with = Own, then their OUTCOME lines compared.

.DESCRIPTION
    The Tweaker's recruit stage (Tests/HeadlessSelfTest.Recruit.cs) checks which path carries its recruit gate (APIShared's
    GameAction or the Tweaker's own hook) for the hook mode bound in GlobalMultipliers.cfg; both modes must give the same
    recruit outcome. Each launch is an ordinary run of tools/selftest/run_headless.ps1 -Scenario T1 -TweakerOnly recruit
    -TweakerGameActionHook <Auto|Own> (claim, locks, memory admission, private desktop, restore: every safeguard of a
    single run), started with -Detach and waited for here. The runner writes the Tweaker's test values plus
    [CHIMP_TYPE_KNIGHT] MaxCount = 5 and the run's GameActionHook (crusader-de-tweaker fwp/tweaker-fixes 98e22e1).

    Verdict (recruit-<stamp>.txt next to the run folders): PASS when both runs are OVERALL PASS and their OUTCOME lines are
    identical and not empty; FAIL otherwise; REFUSED when a run is refused or aborted by the environment before the game
    ran (retry later). Exit code: 0 PASS, 1 FAIL, 3 REFUSED.

    Nothing here starts the game itself. Run it in the foreground (two short runs) or from a background shell.

.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_t1_recruit.ps1 -GamePath "D:\SHCDE-rig\game" -WorkLogClaim "<claim>"
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$WorkLogClaim,
    [string]$GamePath = "C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition",
    [ValidateRange(0, 3690)][int]$TimeoutSeconds = 0,
    [string]$EvidenceRoot = '',
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'RunnerLib.ps1')
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $EvidenceRoot) { $EvidenceRoot = Join-Path $repo '_work\selftest' }
$runner = Join-Path $PSScriptRoot 'run_headless.ps1'
$pwsh = (Get-Process -Id $PID).Path
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$runs = [ordered]@{}

foreach ($hook in @('Auto', 'Own')) {
    $a = @('-NoProfile', '-NonInteractive', '-File', $runner, '-Scenario', 'T1', '-TweakerOnly', 'recruit', '-TweakerGameActionHook', $hook,
        '-GamePath', $GamePath, '-WorkLogClaim', $WorkLogClaim, '-EvidenceRoot', $EvidenceRoot)
    if ($TimeoutSeconds) { $a += @('-TimeoutSeconds', [string]$TimeoutSeconds) }
    if ($DryRun) { $a += '-DryRun'; & $pwsh @a; continue }
    $a += '-Detach'
    Write-Host "Recruit run $hook ..."
    $out = @(& $pwsh @a 2>&1 | ForEach-Object { "$_" })
    $runDir = Get-DetachedRunFolder $out
    if (-not $runDir) {
        $why = @($out | Where-Object { $_ -match 'REFUSE' } | Select-Object -First 3) -join ' | '
        Write-Host "Recruit run $hook was not started: $why"
        $runs[$hook] = [pscustomobject]@{ Hook = $hook; Run = $null; Overall = 'REFUSED'; Outcomes = @(); Detail = $why }
        break
    }
    $overallPath = Join-Path $runDir 'overall.txt'
    $deadline = (Get-Date).AddSeconds($(if ($TimeoutSeconds) { $TimeoutSeconds } else { 1200 }) + 900)
    while (-not (Test-Path -LiteralPath $overallPath) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 10 }
    $overall = if (Test-Path -LiteralPath $overallPath) { [IO.File]::ReadAllLines($overallPath) } else { @('OVERALL MISSING') }
    $resultPath = Join-Path $runDir 'cdt-result.txt'
    $outcomes = @(if (Test-Path -LiteralPath $resultPath) { Get-RecruitOutcomes ([IO.File]::ReadAllText($resultPath)) })
    $runs[$hook] = [pscustomobject]@{ Hook = $hook; Run = $runDir; Overall = ($overall | Select-Object -First 1); Outcomes = $outcomes
        Detail = @($overall | Where-Object { $_ -match '^(FAIL|INCOMPLETE)|environment abort' } | Select-Object -First 3) -join ' | ' }
    Write-Host "Recruit run $hook`: $($runs[$hook].Overall) ($runDir); $(@($outcomes).Count) OUTCOME line(s)"
    if ($runs[$hook].Overall -notmatch '^OVERALL (PASS|FAIL|INCOMPLETE)$' -or $runs[$hook].Detail -match 'environment abort') { break }
}
if ($DryRun) { Write-Host 'DRY RUN: both launches previewed; nothing was run.'; exit 0 }

$v = Get-RecruitVerdict $runs['Auto'] $runs['Own']
$lines = @("RECRUIT $($v.Status)", "$($v.Status) [recruit] GameActionHook Auto and Own: $($v.Detail)")
foreach ($k in $runs.Keys) {
    $r = $runs[$k]
    $lines += "run $k`: $($r.Overall) $($r.Run)$(if ($r.Detail) { " ($($r.Detail))" })"
    foreach ($o in @($r.Outcomes)) { $lines += "  $k $o" }
}
New-Item -ItemType Directory -Path $EvidenceRoot -Force | Out-Null
$summary = Join-Path $EvidenceRoot "recruit-$stamp.txt"
Set-Content -LiteralPath $summary -Value $lines -Encoding utf8
$lines | ForEach-Object { Write-Host $_ }
Write-Host "Summary: $summary"
exit $(switch ($v.Status) { 'PASS' { 0 } 'REFUSED' { 3 } default { 1 } })

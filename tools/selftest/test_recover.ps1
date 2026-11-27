<#
.SYNOPSIS
    Offline end-to-end test of run_headless.ps1 -Recover on a FIXTURE game folder (never the real game): a runner
    that died while the game ran (no exit listing) left the test plugin installed, its lock held, the run's log over
    the author's, a plugin session log, two crash dumps trimmed by the Script Extender, and the author edited a
    config after the runner died. -Recover must archive the plugin, put back the run's changes only, restore the
    trimmed crash dumps, leave the author's edit in place (reported), release the lock and write overall.txt.
.EXAMPLE
    pwsh -NoProfile -File tools\selftest\test_recover.ps1 -WorkDir <empty scratch folder>
    Exit 0 when every case passes. The fixture is left in -WorkDir (nothing is deleted).
#>
param([string]$WorkDir = (Join-Path ([IO.Path]::GetTempPath()) ('byz-selftest-recover-' + [guid]::NewGuid().ToString('N').Substring(0, 8))))
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'RunnerLib.ps1')
$script:pass = 0; $script:fail = 0
function T([string]$name, [bool]$ok, [string]$detail = '') {
    if ($ok) { $script:pass++ } else { $script:fail++ }
    Write-Host ("{0} {1}{2}" -f $(if ($ok) { 'PASS' } else { 'FAIL' }), $name, $(if ($detail) { ": $detail" } else { '' }))
}
if ((Test-Path -LiteralPath $WorkDir) -and @(Get-ChildItem -LiteralPath $WorkDir -Force).Count) { throw "WorkDir must be new or empty: $WorkDir" }
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$game = Join-Path $WorkDir 'game'
$evidence = Join-Path $WorkDir 'evidence'
$run = Join-Path $evidence 'run-20261013-010000'
$before = Join-Path $run 'before'
function W([string]$rel, [string]$text, [datetime]$utc) { $p = Join-Path $game $rel; New-Item -ItemType Directory -Path (Split-Path -Parent $p) -Force | Out-Null; [IO.File]::WriteAllText($p, $text); (Get-Item -LiteralPath $p).LastWriteTimeUtc = $utc }
$tOld = [datetime]::UtcNow.AddHours(-3)
$tLaunch = [datetime]::UtcNow.AddMinutes(-15)
$tRun = [datetime]::UtcNow.AddMinutes(-13)
$tDeath = [datetime]::UtcNow.AddMinutes(-10)

# ---- the game folder before the run
W 'Stronghold Crusader Definitive Edition_Data/app.info' "ByzSelfTestFixtureCo`nByzSelfTestFixtureProduct" $tOld
W 'BepInEx/config/A.cfg' 'a = 1' $tOld
W 'BepInEx/config/Author.toml' 'author v1' $tOld
W 'BepInEx/plugins/P/P.json' '{"p":1}' $tOld
W 'BepInEx/LogOutput.log' "[Info   :   BepInEx] Loading [Byzantine SDK 1.0]`n[Info   :   BepInEx] Loading [Byzantine units 0.1.71]`n" $tOld
$webLog = 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/VuplexWebViewChromium/debug.log'
W $webLog 'author web view log' $tOld
W 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/VuplexWebViewChromium/libcef.dll' 'not a real dll' $tOld
New-Item -ItemType Directory -Path (Join-Path $game 'BepInEx/crashdumps') -Force | Out-Null
foreach ($i in 1..3) { W "BepInEx/crashdumps/SHCDESE-crash-old$i-pid100-tid1.log" "old $i" $tOld.AddMinutes($i) }
New-Item -ItemType Directory -Path $before -Force | Out-Null
Save-JsonAtomic (Join-Path $before 'hashes.json') (Get-ZoneSignatures -Root $game -Sub @('BepInEx/plugins', 'BepInEx/config') -Mode Hash)
$listingExclude = @('BepInEx/plugins_archive/*', 'BepInEx/crashdumps/*', 'BepInEx/plugins/ByzantineSelfTest/*', 'BepInEx/byzantine-install-journal.jsonl', 'BepInEx/byzantine-install.lock*')
Save-JsonAtomic (Join-Path $before 'listing-before.json') (Get-ZoneSignatures -Root $game -Sub @('') -Mode Listing -Exclude $listingExclude)
# installed test plugin, before-copies, crash-dump links, launch listing
W 'BepInEx/plugins/ByzantineSelfTest/ByzantineSelfTest.dll' 'not a real dll' $tLaunch.AddMinutes(-1)
$webCopies = @(Get-GameLogBeforeCopies (Get-ZoneSignatures -Root $game -Sub @('') -Mode Listing -Exclude $listingExclude))   # the runner's own selection
T 'fixture: the runner selects the web view debug.log for a before-copy' ($webCopies.Count -eq 1 -and $webCopies[0] -eq $webLog) ($webCopies -join ', ')
Backup-Files $game (@('BepInEx/config/A.cfg', 'BepInEx/config/Author.toml', 'BepInEx/plugins/P/P.json', 'BepInEx/LogOutput.log') + $webCopies) (Join-Path $before 'files') | Out-Null
$kept = Save-CrashDumps (Join-Path $game 'BepInEx/crashdumps') (Join-Path $before 'crashdumps')
Save-JsonAtomic (Join-Path $before 'crashdumps.json') $kept
Save-JsonAtomic (Join-Path $before 'listing-launch.json') (Get-ZoneSignatures -Root $game -Sub @('') -Mode Listing -Exclude $listingExclude)
Save-JsonAtomic (Join-Path $before 'user-launch.json') ([ordered]@{})
Set-Content -LiteralPath (Join-Path $before 'saves.txt') -Value '' -Encoding utf8

# ---- the run (game lifetime): its log, a plugin session log, a changed plugin file, the SE trim, its own dumps
W 'BepInEx/LogOutput.log' "[Info   :   BepInEx] Loading [Byzantine SDK 1.0]`n[Info   :   BepInEx] Loading [Byzantine self-test (never shipped) 0.1.0]`n[Info   :   BepInEx] Loading [Byzantine units 0.1.71]`n" $tRun
W 'BepInEx/plugins/P/diagnostics/session-1.log' 'session' $tRun
W 'BepInEx/plugins/P/P.json' '{"p":2}' $tRun
W $webLog 'run web view log (the skirmish embedded web view rewrote it)' $tRun
New-Item -ItemType Directory -Path (Join-Path $WorkDir 'trimmed') -Force | Out-Null
foreach ($i in 1..2) { Move-Item -LiteralPath (Join-Path $game "BepInEx/crashdumps/SHCDESE-crash-old$i-pid100-tid1.log") -Destination (Join-Path $WorkDir "trimmed/old$i.log") }   # the SE trim (moved: nothing is deleted)
W 'BepInEx/crashdumps/SHCDESE-crash-new-pid4242-tid9.log' 'run dump' $tRun

# ---- the runner died (its lock is still held); after that the author edited a config
$session = 'byz-selftest (byz-fixture-1)'
$token = (@(& py -3 -I (Join-Path $repo 'tools\game_install\install_lock.py') acquire --game $game --session $session --purpose 'fixture run' --minutes 30) | Select-Object -Last 1).Trim()
T 'fixture lock acquired' ($LASTEXITCODE -eq 0 -and $token.Length -gt 0) $token
W 'BepInEx/config/Author.toml' 'author v2 (edited after the runner died)' ([datetime]::UtcNow)
$state = [ordered]@{
    Schema = 'byz-selftest-runner/1'; RunId = 'byz-fixture-1'; Run = $run; Scenario = 'S1'; StallMs = 100; Session = 'byz-selftest'
    LockSession = $session; Token = $token; LockReleased = $false; LockReleaseDetail = ''
    RunnerPid = 999999; RunnerStartTicks = 1; Phase = 'launched'; PhaseLog = @("$($tLaunch.ToString('o')) launched"); HeartbeatUtc = $tDeath.ToString('o'); StartedAtUtc = $tLaunch.AddMinutes(-2).ToString('o')
    Installed = $true; Launched = $true; LaunchAtUtc = $tLaunch.ToString('o'); ExitAtUtc = $null; GamePid = 4242; EndReason = 'not launched'
    WindowHits = 0; PrivateWindows = @(); Foreign = $null; ForeignAtRestore = $null; Peak = 0; Cap = 0
    PluginSha = 'fixture'; AbiBefore = 'fixture'; ArchivedTo = $null; Recovery = $false; RecoveredFromPhase = $null
    StepsDone = @(); StepFailures = @(); StepsSkipped = @(); RestoreActions = @(); Outside = @(); OutsideRels = @()
    CrashOwn = @(); CrashOther = @(); CrashRestored = @(); CrashFailed = @(); HashDiff = @(); ListDiff = @(); HashCount = 0; ListCount = 0; Verified = $false; Runner = @()
}
Save-JsonAtomic (Join-Path $run 'run-state.json') $state
Set-Content -LiteralPath (Join-Path $run 'runner.log') -Value '[fixture] running' -Encoding utf8
(Get-Item -LiteralPath (Join-Path $run 'run-state.json')).LastWriteTimeUtc = $tDeath
(Get-Item -LiteralPath (Join-Path $run 'runner.log')).LastWriteTimeUtc = $tDeath
Save-JsonAtomic (Join-Path $evidence 'ACTIVE_RUN.json') ([ordered]@{ run = $run; runId = 'byz-fixture-1'; phase = 'launched' })

# ---- recover. The fixture's -Recover takes a fixture runner lock in the temp folder (BYZ_SELFTEST_RUNNER_LOCK_FIXTURE,
# accepted only for a fixture game there; this process only): it neither waits for nor disturbs a live runner.
$fixtureLock = Join-Path $WorkDir 'runner-lock\runner.lock'
$env:BYZ_SELFTEST_RUNNER_LOCK_FIXTURE = $fixtureLock
$out = @(& pwsh -NoProfile -File (Join-Path $PSScriptRoot 'run_headless.ps1') -Recover $run -GamePath $game -EvidenceRoot $evidence 2>&1 | ForEach-Object { "$_" })
$code = $LASTEXITCODE
$overall = if (Test-Path -LiteralPath (Join-Path $run 'overall.txt')) { @(Get-Content -LiteralPath (Join-Path $run 'overall.txt')) } else { @() }
$ov = $overall -join "`n"
T 'recover wrote overall.txt' ($overall.Count -gt 0) ($out | Select-Object -Last 3) -join ' | '
T 'overall is FAIL (author edit reported, no driver result, fixture AbiCheck)' ($overall.Count -gt 0 -and $overall[0] -eq 'OVERALL FAIL' -and $code -eq 1) "exit $code"
T 'test plugin archived' (-not (Test-Path -LiteralPath (Join-Path $game 'BepInEx/plugins/ByzantineSelfTest')) -and @(Get-ChildItem -LiteralPath (Join-Path $game 'BepInEx/plugins_archive') -Directory -Filter 'ByzantineSelfTest.bak.*').Count -eq 1)
T 'the run''s plugin change put back' ((Get-Content -LiteralPath (Join-Path $game 'BepInEx/plugins/P/P.json') -Raw) -eq '{"p":1}')
T 'the run''s session log moved into the run folder' (-not (Test-Path -LiteralPath (Join-Path $game 'BepInEx/plugins/P/diagnostics/session-1.log')) -and (Test-Path -LiteralPath (Join-Path $run 'game-created/BepInEx/plugins/P/diagnostics/session-1.log')))
T 'the author''s LogOutput.log put back, the run''s kept' ((Get-Content -LiteralPath (Join-Path $game 'BepInEx/LogOutput.log') -Raw) -like '*Loading `[Byzantine SDK 1.0`]*' -and (Get-Content -LiteralPath (Join-Path $game 'BepInEx/LogOutput.log') -Raw) -notlike '*self-test*' -and (Test-Path -LiteralPath (Join-Path $run 'LogOutput.log')))
T 'the web view debug.log put back from its before-copy, the run''s version kept' ((Get-Content -LiteralPath (Join-Path $game $webLog) -Raw) -eq 'author web view log' -and
    (Get-Content -LiteralPath (Join-Path $run "game-after/$webLog") -Raw) -like 'run web view log*')
T 'no restore action lacks its before-copy' ($ov -notmatch 'no before-copy') (@($overall | Where-Object { $_ -match 'restore action' }) -join ' | ')
$otherLine = @($overall | Where-Object { $_ -like '*Other game files equal to the before-state*' })
T 'the restored web view log is not reported as a game-file difference' ($otherLine.Count -eq 1 -and $otherLine[0] -notmatch 'VuplexWebViewChromium') ($otherLine -join ' | ')
T 'the author''s edit after the runner died is left in place' ((Get-Content -LiteralPath (Join-Path $game 'BepInEx/config/Author.toml') -Raw) -like 'author v2*')
T 'outside change reported as FAIL' ($ov -match 'FAIL \[runner\] No file changed outside the run: 1 change\(s\)' -and $ov -match 'Author\.toml')
T 'trimmed crash dumps restored' ((Test-Path -LiteralPath (Join-Path $game 'BepInEx/crashdumps/SHCDESE-crash-old1-pid100-tid1.log')) -and (Test-Path -LiteralPath (Join-Path $game 'BepInEx/crashdumps/SHCDESE-crash-old2-pid100-tid1.log')) -and $ov -match 'PASS \[runner\] Crash dumps the Script Extender trimmed at start-up are restored: 2 ')
T 'the run''s own crash dump moved to the run folder' ((Test-Path -LiteralPath (Join-Path $run 'crashdumps/SHCDESE-crash-new-pid4242-tid9.log')) -and -not (Test-Path -LiteralPath (Join-Path $game 'BepInEx/crashdumps/SHCDESE-crash-new-pid4242-tid9.log')))
T 'lock released' (-not (Test-Path -LiteralPath (Join-Path $game 'BepInEx/byzantine-install.lock')) -and $ov -match 'PASS \[runner\] Install lock released')
T 'hashes equal except the outside change' ($ov -match 'PASS \[runner\] plugins/\*\* and config/\*\* hash equal to the before-state')
T 'load order compared (the harness alone added)' ($ov -match 'PASS \[runner\] BepInEx load order equals the author''s last session')
T 'journal records the recovery' ((Get-Content -LiteralPath (Join-Path $game 'BepInEx/byzantine-install-journal.jsonl') -Raw) -match 'recovery of self-test run byz-fixture-1 started')
$st = Read-JsonFile (Join-Path $run 'run-state.json')
T 'state phase done' ($st['Phase'] -eq 'done') $st['Phase']
$again = @(& pwsh -NoProfile -File (Join-Path $PSScriptRoot 'run_headless.ps1') -Recover $run -GamePath $game -EvidenceRoot $evidence 2>&1 | ForEach-Object { "$_" })
T 'a second -Recover is refused (already done)' ($LASTEXITCODE -eq 3 -and ($again -join ' ') -match 'already done')
$fixtureRecord = Read-JsonFile "$fixtureLock.json"
T 'the -Recover held the runner lock for this run and released it' ($fixtureRecord -and $fixtureRecord['role'] -eq 'recover' -and $fixtureRecord['run'] -eq $run -and $fixtureRecord['released']) ($(if ($fixtureRecord) { $fixtureRecord | ConvertTo-Json -Compress } else { 'no record' }))
$realRecord = Read-JsonFile ((Get-RunnerLockPath) + '.json')
T 'the machine-wide runner lock record never names the fixture run' ($null -eq $realRecord -or $realRecord['run'] -ne $run)
$env:BYZ_SELFTEST_RUNNER_LOCK_FIXTURE = (Join-Path $WorkDir 'runner-lock-real-game\runner.lock')
$realGame = @(& pwsh -NoProfile -File (Join-Path $PSScriptRoot 'run_headless.ps1') -Recover $run -GamePath 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition' -EvidenceRoot $evidence 2>&1 | ForEach-Object { "$_" })
T 'the fixture lock override is refused for the real game folder (before anything is read or touched)' ($LASTEXITCODE -ne 0 -and ($realGame -join ' ') -match 'BYZ_SELFTEST_RUNNER_LOCK_FIXTURE refused' -and -not (Test-Path -LiteralPath (Join-Path $WorkDir 'runner-lock-real-game'))) (($realGame | Select-Object -First 2) -join ' | ')
Remove-Item Env:BYZ_SELFTEST_RUNNER_LOCK_FIXTURE

Write-Host "test_recover: $($script:pass) PASS, $($script:fail) FAIL (fixture left in $WorkDir)"
exit $(if ($script:fail) { 1 } else { 0 })

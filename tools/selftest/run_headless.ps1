<#
.SYNOPSIS
    Silent background verification run of the Byzantine mod (CONVENTIONS.md section 10): one windowless game
    launch with the test-only plugin byzantine.selftest, under the install lock, everything the run changed put
    back afterwards.

.DESCRIPTION
    Adapted from CrusaderDEHandicap hc/support 56c9488 scripts/test_headless.ps1. One whole cycle:
      1. Preflight (all refusals are listed; nothing is touched when any fails): the runner sits on the user's
         desktop (WinSta0\Default, so the window watch sees the user's windows); no earlier run is unfinished
         (_work\selftest\ACTIVE_RUN.json, a leftover ByzantineSelfTest folder or a byz-selftest lock: use -Recover);
         the game is not running; Steam is running; the BepInEx console is off; the install lock is free; a
         WORK_LOG.md claim names this run; the available RAM leaves the job at least -MinJobMemoryGB above
         -RamFloorGB; C: has -MinFreeDiskGB free; baseline AbiCheck --native PASS; the harness DLL links (AbiCheck
         --plugin) and was built from committed source. BindingCheck (the name-bound members the harness reaches,
         and that it declares no soft dependency) is reported.
      2. Takes the install lock (purpose names the runner PID and the run-state file); every game-folder change is
         journaled (install_lock.py record). run-state.json in the run folder records the phase before every
         game-folder change, so a killed runner can be finished with -Recover.
      3. Before-state: SHA-256 of BepInEx\plugins\** and BepInEx\config\**, a listing (length+time) of the whole
         game folder. Then the test plugin folder BepInEx\plugins\ByzantineSelfTest is installed, and right before
         the launch: before-copies (config\**, cache\**, diagnostics\**, small text files of plugins\**, game-root
         and BepInEx top-level files <= 8 MB, LogOutput.log, abi-guard.txt), hard links of every crash dump (the
         Script Extender deletes the oldest at start-up), copies of the game's user-folder top-level files
         (Player.log, Player-prev.log, *.cfg), the Saves listing, and the launch listing of all of it.
      4. Starts the game on a private desktop in a kill-on-close job with a memory cap (HiddenDesktopProcess.cs):
           -batchmode -nosound -silent-crashes -byz-selftest <run> -byz-run <id> -byz-scenario <S>
           -byz-deadline <TimeoutSeconds - 90> -byz-stall-ms <StallMs> -logFile <run>\unity.log
         environment SteamAppId=SteamGameId=3024040 and BYZ_SELFTEST_RUN=<id> for the child only.
      5. Every 250 ms: a visible window of any process of the run (job and descendants) on the user's desktop, or
         the game's MainWindowHandle, kills the run at once; so does a foreign Stronghold process, available RAM
         under -RamKillFloorGB, or -TimeoutSeconds. 60 s after the driver's END line the run is ended. The exit is
         awaited on the process handle; then the exit listing of the game and user folders is taken.
      6. Always afterwards, each step on its own (a failing step is recorded and the next one runs; a foreign
         Stronghold process appearing stops the remaining steps and journals what is left):
           the run's LogOutput.log/abi-guard.txt into the run folder; the test plugin folder to
           BepInEx\plugins_archive\ByzantineSelfTest.bak.<stamp> (journaled, also when it fails); crash dumps: the
           run's own moved into the run folder, the ones the Script Extender trimmed put back; game folder and user
           folder: ONLY differences that happened during the game's lifetime (launch listing != exit listing ==
           now) are put back or moved out; anything changed before the launch or after the exit is someone else's
           and is left in place and reported (FAIL); plugins\** and config\** must hash equal to the before-state
           except those and -HashAllowlist. The lock is released in an inner finally. AbiCheck --native again.
      7. overall.txt: OVERALL PASS / FAIL / INCOMPLETE (the driver's verdict: INCOMPLETE when a required check was
         SKIP), runner checks (window hits, restore steps, crash dumps, outside changes, hashes, load order,
         Unity exceptions in unity.log, AbiCheck before/after, peak job memory, duration) and the driver's result.txt.

    -DryRun: preflight and the plan only. Writes nothing, takes no lock, launches nothing.
    -Detach: preflight, then start the real run in a separate hidden process (WMI Win32_Process.Create of
             conhost.exe --headless pwsh, so neither the runner nor its py/dotnet children ever have a console
             window; it survives the agent's shell and its 10-minute tool limit) and return at once with the run
             folder. Watch <run>\runner.log; the run is over when <run>\overall.txt exists.
    -Recover <run folder>: finish a run whose runner was killed (state from <run>\run-state.json): archives the
             test plugin, restores what the run changed (exit listing, or the game's lifetime by file time when the
             runner died before taking it), puts back trimmed crash dumps, releases the lock, writes overall.txt.

    Evidence: _work\selftest\run-<stamp>\ (git-ignored). Summary: py -3 -I tools\selftest\summarize.py <run folder>.

.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S1 -DryRun
.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S1 -WorkLogClaim "selftest S1 run 2026-10-13" -Detach
.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Recover _work\selftest\run-20261013-101500
#>
[CmdletBinding()]
param(
    [ValidateSet('S0', 'S1')][string]$Scenario = 'S0',
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [string]$PluginBuild = '',
    [string]$Session = 'byz-selftest',
    [string]$WorkLogClaim = '',
    [ValidateRange(150, 3690)][int]$TimeoutSeconds = 480,
    [ValidateRange(20, 5000)][int]$StallMs = 100,
    [double]$RamFloorGB = 7,
    [double]$MinJobMemoryGB = 12,
    [double]$JobMemoryCapGB = 0,
    [double]$RamKillFloorGB = 3,
    [double]$MinFreeDiskGB = 15,
    [string[]]$HashAllowlist = @(),
    [string]$EvidenceRoot = '',
    [string]$LockTool = '',
    [string]$AbiCheckDll = '',
    [switch]$AllowUncommittedBuild,
    [switch]$Detach,
    [string]$Recover = '',
    [string]$DetachedArgs = '',
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'RunnerLib.ps1')

# A detached child (-Detach) gets its parameters and its run folder from the parent's JSON.
$runFromParent = $null
if ($DetachedArgs) {
    $da = Read-JsonFile $DetachedArgs
    foreach ($k in $da['Params'].Keys) { Set-Variable -Name $k -Value $da['Params'][$k] -Scope Script }
    $runFromParent = [string]$da['Run']
}

$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $PluginBuild) { $PluginBuild = Join-Path $repo 'runtime\selftest\bin\Release\net481' }
if (-not $EvidenceRoot) { $EvidenceRoot = Join-Path $repo '_work\selftest' }
if (-not $LockTool) { $LockTool = Join-Path $repo 'tools\game_install\install_lock.py' }
if (-not $AbiCheckDll) { $AbiCheckDll = Join-Path $repo 'tools\abi\AbiCheck\bin\Release\net9.0\AbiCheck.dll' }
$bindingCheckDll = Join-Path $PSScriptRoot 'BindingCheck\bin\Release\net9.0\BindingCheck.dll'
$processName = 'Stronghold Crusader Definitive Edition'
$exe = Join-Path $GamePath "$processName.exe"
$bepinex = Join-Path $GamePath 'BepInEx'
$plugins = Join-Path $bepinex 'plugins'
$archive = Join-Path $bepinex 'plugins_archive'
$testPlugin = Join-Path $plugins 'ByzantineSelfTest'
$crashDir = Join-Path $bepinex 'crashdumps'
$lockFile = Join-Path $bepinex 'byzantine-install.lock'
$pluginDll = Join-Path $PluginBuild 'ByzantineSelfTest.dll'
$pluginInfo = Join-Path $repo 'runtime\selftest\info.json'
$workLog = Join-Path $repo 'WORK_LOG.md'
$activeFile = Join-Path $EvidenceRoot 'ACTIVE_RUN.json'
$gib = 1GB

# Zones of the game folder (relative to the game root, '/' separators).
$hashZones = @('BepInEx/plugins', 'BepInEx/config')
$hashExclude = @('BepInEx/plugins/ByzantineSelfTest/*')
$listingExclude = @('BepInEx/plugins_archive/*', 'BepInEx/crashdumps/*', 'BepInEx/plugins/ByzantineSelfTest/*',
    'BepInEx/byzantine-install-journal.jsonl', 'BepInEx/byzantine-install.lock*')
$harnessLoadName = 'Byzantine self-test (never shipped)'

$runLog = $null
if ($runFromParent) { $runLog = Join-Path $runFromParent 'runner.log' }
function Say([string]$text) { Write-Host $text; if ($script:runLog) { Add-Content -LiteralPath $script:runLog -Value ("[{0:HH:mm:ss}] {1}" -f (Get-Date), $text) -Encoding utf8 } }

# ============================================================================ helpers shared by a run and -Recover
function Get-UserDataDir {
    $appInfo = Get-Content -LiteralPath (Join-Path $GamePath "$processName`_Data\app.info")
    return (Join-Path $env:USERPROFILE ("AppData\LocalLow\" + $appInfo[0] + "\" + $appInfo[1]))
}
function Get-GameListing { Get-ZoneSignatures -Root $GamePath -Sub @('') -Mode Listing -Exclude $listingExclude }
function Get-UserListing([string]$dir) { Get-ZoneSignatures -Root $dir -Sub @('') -Mode Listing -TopOnly }
function Get-SavesListing([string]$dir) {
    (Get-ChildItem -LiteralPath (Join-Path $dir 'Saves') -File -Recurse -ErrorAction SilentlyContinue | Sort-Object FullName |
        ForEach-Object { "$($_.FullName.Substring($dir.Length))|$($_.Length)|$($_.LastWriteTimeUtc.Ticks)" }) -join "`n"
}
function Get-ForeignGames { @(Get-Process -Name $processName -ErrorAction SilentlyContinue) }

function ConvertTo-UtcDate($value) {
    if ($null -eq $value -or "$value" -eq '') { return $null }
    if ($value -is [datetime]) { return $value.ToUniversalTime() }
    return [datetime]::Parse([string]$value, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind).ToUniversalTime()
}
function Save-State([string]$phase, [switch]$Beat) {
    $ctx.Phase = $phase
    if (-not $Beat) { $ctx.PhaseLog += "$((Get-Date).ToUniversalTime().ToString('o')) $phase" }
    $ctx.HeartbeatUtc = (Get-Date).ToUniversalTime().ToString('o')
    Save-JsonAtomic (Join-Path $ctx.Run 'run-state.json') $ctx
    Save-JsonAtomic $activeFile ([ordered]@{ run = $ctx.Run; runId = $ctx.RunId; phase = $phase; runnerPid = $ctx.RunnerPid; at = $ctx.HeartbeatUtc })
}
function Lock-Record([string]$summary) {
    & py -3 -I $LockTool record --game $GamePath --session $ctx.LockSession --summary $summary --receipt (Join-Path $ctx.Run 'overall.txt') | Out-Null
    Say "journal: $summary"
}
function Add-RunnerLine([string]$status, [string]$name, [string]$detail) {
    $line = if ($status -eq 'NOTE') { "NOTE [runner] $name" } else { "$status [runner] ${name}: $detail" }
    $ctx.Runner += $line
    Say $line
}

<#
  Every step after the game: each in its own try/catch; a foreign Stronghold process before a step stops the
  remaining steps (the author's session owns the logs and configs from then on) and journals what is left.
#>
function Invoke-Step([string]$name, [scriptblock]$body) {
    if ($script:stopRestore) { $ctx.StepsSkipped += $name; return }
    $foreign = Get-ForeignGames
    if ($foreign.Count -gt 0) {
        $script:stopRestore = $true
        $ctx.ForeignAtRestore = (($foreign | ForEach-Object Id) -join ', ')
        $ctx.StepsSkipped += $name
        Say "A Stronghold process (PID $($ctx.ForeignAtRestore)) is running: restore steps stop here; the author's session is never touched."
        return
    }
    try { & $body; $ctx.StepsDone += $name }
    catch {
        $msg = $_.Exception.Message
        $ctx.StepFailures += "${name}: $msg"
        Say "restore step '$name' FAILED: $msg"
        try { Lock-Record "self-test run $($ctx.RunId): restore step '$name' FAILED: $msg" } catch { }
    }
}

function Invoke-Afterwards {
    $script:stopRestore = $false
    $runDir = $ctx.Run
    $before = Join-Path $runDir 'before'
    $filesDir = Join-Path $before 'files'
    $keepDumps = Join-Path $before 'crashdumps'
    $userBackup = Join-Path $before 'userdata'
    $userData = Get-UserDataDir
    try {
        if ($ctx.Launched) {
            Invoke-Step "keep the run's LogOutput.log and abi-guard.txt" {
                foreach ($f in @('LogOutput.log', 'abi-guard.txt')) { $src = Join-Path $bepinex $f; if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $runDir $f) -Force } }
            }
        }
        if ($ctx.Installed) {
            Invoke-Step 'archive the test plugin' {
                if (Test-Path -LiteralPath $testPlugin) {
                    $dest = Join-Path $archive "ByzantineSelfTest.bak.$((Get-Date).ToString('yyyyMMdd-HHmmss'))"
                    try {
                        New-Item -ItemType Directory -Path $archive -Force | Out-Null
                        Move-Item -LiteralPath $testPlugin -Destination $dest
                    }
                    catch {
                        Lock-Record "self-test run $($ctx.RunId): moving BepInEx\plugins\ByzantineSelfTest to plugins_archive FAILED ($($_.Exception.Message)); the test plugin is STILL INSTALLED at $testPlugin (inert without the run's flags and environment)"
                        throw
                    }
                    $ctx.ArchivedTo = $dest
                    Lock-Record "moved BepInEx\plugins\ByzantineSelfTest to $dest (run $($ctx.RunId))"
                }
            }
        }
        if ($ctx.Launched) {
            Invoke-Step 'crash dumps' {
                $kept = Read-JsonFile (Join-Path $before 'crashdumps.json')
                if ($null -eq $kept) { throw 'no crash-dump before-state (crashdumps.json)' }
                $r = Restore-CrashDumps $crashDir $keepDumps $kept $ctx.GamePid (Join-Path $runDir 'crashdumps')
                $ctx.CrashOwn = @($r.Own); $ctx.CrashOther = @($r.Other); $ctx.CrashRestored = @($r.Restored); $ctx.CrashFailed = @($r.Failed)
                if ($r.Own.Count -or $r.Restored.Count -or $r.Failed.Count) {
                    Lock-Record "self-test run $($ctx.RunId) crash dumps: $($r.Own.Count) of the run's PID $($ctx.GamePid) moved to $runDir\crashdumps; $($r.Restored.Count) trimmed by the Script Extender at start-up put back ($($r.Restored -join ', ')); $($r.Failed.Count) not restorable"
                }
            }
            Invoke-Step 'game folder: put back what the run changed' {
                $atLaunch = Read-SignatureFile (Join-Path $before 'listing-launch.json')
                if ($null -eq $atLaunch) { throw 'no launch listing (listing-launch.json)' }
                $exit = Read-JsonFile (Join-Path $runDir 'game-exit.json')
                $atExit = if ($exit) { $m = [ordered]@{}; foreach ($k in $exit['game'].Keys) { $m[$k] = [string]$exit['game'][$k] }; $m } else { $null }
                $now = Get-GameListing
                $plan = @(Get-RestorePlan -AtLaunch $atLaunch -AtExit $atExit -Now $now -WindowStartUtc (ConvertTo-UtcDate $ctx.LaunchAtUtc) -WindowEndUtc $script:windowEndUtc)
                $acts = @(Invoke-RestorePlan -Root $GamePath -Plan $plan -BackupDir $filesDir -AfterDir (Join-Path $runDir 'game-after') -CreatedDir (Join-Path $runDir 'game-created') -Allowlist $HashAllowlist)
                $ctx.RestoreActions += @($acts | ForEach-Object { [ordered]@{ Text = "$($_.Kind) $($_.Rel) -> $($_.Action)"; Ok = $_.Ok; Outside = $_.Outside } })
                $ctx.Outside += @($acts | Where-Object Outside | ForEach-Object { "$($_.Kind) $($_.Rel) ($($_.Action))" })
                $ctx.OutsideRels += @($acts | Where-Object Outside | ForEach-Object Rel)
                if ($acts.Count) { Lock-Record "self-test run $($ctx.RunId) restore: $(@($acts | Where-Object { -not $_.Outside }).Count) file action(s), $(@($acts | Where-Object Outside).Count) outside change(s) left in place: $((@($acts | ForEach-Object { "$($_.Kind) $($_.Rel) -> $($_.Action)" }) | Select-Object -First 60) -join '; ')" }
            }
            Invoke-Step 'user folder: put back what the run changed' {
                $u1 = Read-SignatureFile (Join-Path $before 'user-launch.json')
                if ($null -eq $u1) { throw 'no user-folder launch listing (user-launch.json)' }
                $exit = Read-JsonFile (Join-Path $runDir 'game-exit.json')
                $u2 = if ($exit) { $m = [ordered]@{}; foreach ($k in $exit['user'].Keys) { $m[$k] = [string]$exit['user'][$k] }; $m } else { $null }
                $now = Get-UserListing $userData
                $plan = @(Get-RestorePlan -AtLaunch $u1 -AtExit $u2 -Now $now -WindowStartUtc (ConvertTo-UtcDate $ctx.LaunchAtUtc) -WindowEndUtc $script:windowEndUtc)
                # Created user files (logs the game started) are left in place; changed/removed ones are put back.
                $created = @($plan | Where-Object { $_.Kind -eq 'created' })
                $acts = @(Invoke-RestorePlan -Root $userData -Plan @($plan | Where-Object { $_.Kind -ne 'created' }) -BackupDir $userBackup -AfterDir (Join-Path $runDir 'userdata-after') -CreatedDir (Join-Path $runDir 'userdata-created'))
                $ctx.RestoreActions += @($acts | ForEach-Object { [ordered]@{ Text = "$($_.Kind) <user folder>/$($_.Rel) -> $($_.Action)"; Ok = $_.Ok; Outside = $_.Outside } })
                $ctx.RestoreActions += @($created | ForEach-Object { [ordered]@{ Text = "created <user folder>/$($_.Rel) -> left in place (user folder)"; Ok = $true; Outside = $false } })
                $ctx.Outside += @($acts | Where-Object Outside | ForEach-Object { "$($_.Kind) <user folder>/$($_.Rel) ($($_.Action))" })
            }
        }
        if ($ctx.Installed) { Invoke-Step 'verify' {
            $h0 = Read-SignatureFile (Join-Path $before 'hashes.json')
            $l0 = Read-SignatureFile (Join-Path $before 'listing-before.json')
            $l1 = Read-SignatureFile (Join-Path $before 'listing-launch.json')
            if ($null -eq $h0 -or $null -eq $l0) { throw 'no before-state (hashes.json / listing-before.json)' }
            # Changes between the before-state and the launch are someone else's (the run had installed only its own folder).
            if ($null -ne $l1) {
                $early = @(Compare-Signatures $l0 $l1)
                $ctx.Outside += @($early | ForEach-Object { "$($_.Kind) $($_.Rel) (changed between the before-state and the launch: left in place)" })
                $ctx.OutsideRels += @($early | ForEach-Object Rel)
            }
            $outsideRels = @($ctx.OutsideRels)
            $hf = Get-ZoneSignatures -Root $GamePath -Sub $hashZones -Mode Hash -Exclude $hashExclude
            Set-Content -LiteralPath (Join-Path $runDir 'hashes-after.txt') -Value (Format-Signatures $hf) -Encoding utf8
            $ctx.HashDiff = @(Compare-Signatures $h0 $hf | Where-Object { -not (Test-Allowlisted $_.Rel $HashAllowlist) -and $outsideRels -notcontains $_.Rel } | ForEach-Object { "$($_.Kind) $($_.Rel)" })
            $ctx.HashCount = $h0.Count
            $lf = Get-GameListing
            $nonHash = { param($m) $o = [ordered]@{}; foreach ($k in $m.Keys) { if ($k -notlike 'BepInEx/plugins/*' -and $k -notlike 'BepInEx/config/*') { $o[$k] = $m[$k] } }; $o }
            $ctx.ListDiff = @(Compare-Signatures (& $nonHash $l0) (& $nonHash $lf) | Where-Object { $outsideRels -notcontains $_.Rel } | ForEach-Object { "$($_.Kind) $($_.Rel)" })
            $ctx.ListCount = (& $nonHash $l0).Count
            $ctx.Verified = $true
        } }
        if ($ctx.StepsSkipped.Count) {
            $left = "restore steps not run: $($ctx.StepsSkipped -join '; ')$(if (Test-Path -LiteralPath $testPlugin) { "; the test plugin is STILL INSTALLED at $testPlugin (inert without the run's flags and environment)" })"
            try { Lock-Record "self-test run $($ctx.RunId) restores STOPPED: a Stronghold process (PID $($ctx.ForeignAtRestore)) appeared; $left. Finish with run_headless.ps1 -Recover $runDir once that game is closed" } catch { }
        }
    }
    finally {
        # The lock is released whatever happened above.
        try {
            if ($ctx.Token -and -not $ctx.LockReleased) {
                try { Lock-Record "self-test run $($ctx.RunId) ended ($($ctx.EndReason)); restore steps done: $($ctx.StepsDone.Count), failed: $($ctx.StepFailures.Count), not run: $($ctx.StepsSkipped.Count)" } catch { }
                $out = @(& py -3 -I $LockTool release --game $GamePath --token $ctx.Token 2>&1 | ForEach-Object { "$_" })
                $ctx.LockReleased = ($LASTEXITCODE -eq 0)
                $ctx.LockReleaseDetail = "exit $LASTEXITCODE $($out -join ' ')".Trim()
                Say "Lock release: $($ctx.LockReleaseDetail)"
            }
        }
        catch { $ctx.LockReleaseDetail = "release threw: $($_.Exception.Message)"; Say $ctx.LockReleaseDetail }
        try { Save-State $(if ($ctx.StepsSkipped.Count) { 'restore-stopped' } elseif ($ctx.LockReleased) { 'released' } else { 'release-failed' }) } catch { Say "state not saved: $($_.Exception.Message)" }
    }
}

function Write-Verdict {
    $runDir = $ctx.Run
    $before = Join-Path $runDir 'before'
    $result = Join-Path $runDir 'result.txt'
    $o = @(& dotnet $AbiCheckDll --game $GamePath --native 2>&1 | ForEach-Object { "$_" })
    $abiAfter = Read-AbiCheckResult $o $LASTEXITCODE
    $userData = Get-UserDataDir
    $savesNow = Get-SavesListing $userData
    $savesBefore = if (Test-Path -LiteralPath (Join-Path $before 'saves.txt')) { (Get-Content -LiteralPath (Join-Path $before 'saves.txt') -Raw).TrimEnd("`r", "`n") } else { $null }
    $driverDone = (Test-Path -LiteralPath $result) -and (Select-String -LiteralPath $result -Pattern '^END (PASS|FAIL|INCOMPLETE) ' -Quiet)

    if (-not $ctx.Installed) { Add-RunnerLine 'NOTE' "the run stopped before the test plugin was installed: nothing was installed or launched ($($ctx.EndReason))" }
    if ($ctx.Recovery) { Add-RunnerLine 'NOTE' "finished by -Recover $(Get-Date -Format o) (the runner had stopped at phase '$($ctx.RecoveredFromPhase)'; window end $(if ($script:windowEndUtc) { $script:windowEndUtc.ToString('o') } else { 'from the exit listing' }))" }
    Add-RunnerLine $(if ($ctx.WindowHits -eq 0) { 'PASS' } else { 'FAIL' }) 'No game window on the user''s desktop' "checks every 250 ms over the job and its descendants plus MainWindowHandle: $($ctx.WindowHits) hit(s); windows on the private desktop: $(if ($ctx.PrivateWindows.Count) { ($ctx.PrivateWindows | Sort-Object -Unique) -join '; ' } else { 'none seen' })"
    Add-RunnerLine $(if (-not $ctx.Foreign) { 'PASS' } else { 'FAIL' }) 'No foreign Stronghold process during the run' $(if ($ctx.Foreign) { "PID $($ctx.Foreign) appeared; the run was stopped (the foreign process was never touched)" } else { 'none appeared' })
    $normalEnd = $driverDone -and ($ctx.EndReason -like 'the game exited by itself*' -or $ctx.EndReason -like 'ended by the runner*')
    Add-RunnerLine $(if ($normalEnd) { 'PASS' } else { 'FAIL' }) 'The run ended normally' "$($ctx.EndReason); driver END line: $driverDone"
    if ($ctx.Installed) {
        $still = Test-Path -LiteralPath $testPlugin
        Add-RunnerLine $(if (-not $still) { 'PASS' } else { 'FAIL' }) 'Test plugin moved to plugins_archive' $(if ($still) { "STILL INSTALLED at $testPlugin (inert without the run's flags and environment)" } else { "$($ctx.ArchivedTo)" })
        Add-RunnerLine $(if ($ctx.StepFailures.Count -eq 0 -and $ctx.StepsSkipped.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'Every restore step ran' "done: $($ctx.StepsDone -join '; '); failed: $(if ($ctx.StepFailures.Count) { $ctx.StepFailures -join ' | ' } else { 'none' }); not run: $(if ($ctx.StepsSkipped.Count) { "$($ctx.StepsSkipped -join '; ') (a Stronghold process PID $($ctx.ForeignAtRestore) appeared; finish with -Recover $runDir when it is closed)" } else { 'none' })"
    }
    if ($ctx.Launched) {
        $restored = @($ctx.CrashRestored); $failedDumps = @($ctx.CrashFailed)
        Add-RunnerLine $(if ($failedDumps.Count -eq 0 -and $ctx.StepsDone -contains 'crash dumps') { 'PASS' } else { 'FAIL' }) 'Crash dumps the Script Extender trimmed at start-up are restored' "$($restored.Count) pre-existing file(s) removed by the SE trim and put back$(if ($restored.Count) { ': ' + ($restored -join ', ') }); not restorable: $(if ($failedDumps.Count) { $failedDumps -join ', ' } else { 'none' }); the run's own $(@($ctx.CrashOwn).Count) moved to the run folder$(if (@($ctx.CrashOwn).Count) { ' (' + ($ctx.CrashOwn -join ', ') + ')' }); $(@($ctx.CrashOther).Count) other new file(s) left in place$(if (@($ctx.CrashOther).Count) { ': ' + ($ctx.CrashOther -join ', ') })"
        $acts = @($ctx.RestoreActions)
        $bad = @($acts | Where-Object { -not $_.Ok })
        Add-RunnerLine $(if ($bad.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'Every restore action succeeded' "$($acts.Count) action(s)$(if ($bad.Count) { ", $($bad.Count) FAILED" }): $((@($acts | ForEach-Object { $_.Text }) | Select-Object -First 80) -join '; ')"
    }
    if ($ctx.Installed) {
        $outside = @($ctx.Outside | Sort-Object -Unique)
        Add-RunnerLine $(if ($outside.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'No file changed outside the run' $(if ($outside.Count) { "$($outside.Count) change(s) before the launch or after the game exited, LEFT IN PLACE (never reverted; check them): $((@($outside) | Select-Object -First 30) -join '; ')" } else { 'every difference fell inside the game''s lifetime' })
        if ($ctx.Verified) {
            Add-RunnerLine $(if ($ctx.HashDiff.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'plugins/** and config/** hash equal to the before-state' $(if ($ctx.HashDiff.Count -eq 0) { "$($ctx.HashCount) files compared (before\hashes.txt / hashes-after.txt); outside changes and allowlist excluded ($(if ($HashAllowlist.Count) { $HashAllowlist -join ', ' } else { 'no allowlist' }))" } else { "$($ctx.HashDiff.Count) difference(s): $((@($ctx.HashDiff) | Select-Object -First 30) -join '; ')" })
            Add-RunnerLine $(if ($ctx.ListDiff.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'Other game files equal to the before-state (length and time)' $(if ($ctx.ListDiff.Count -eq 0) { "$($ctx.ListCount) files compared; outside changes excluded" } else { "$($ctx.ListDiff.Count) difference(s): $((@($ctx.ListDiff) | Select-Object -First 30) -join '; ')" })
        }
        else { Add-RunnerLine 'FAIL' 'plugins/** and config/** hash equal to the before-state' 'not verified (the verify step did not run)' }
        Add-RunnerLine $(if ($null -ne $savesBefore -and $savesNow -eq $savesBefore) { 'PASS' } else { 'FAIL' }) 'The game''s Saves folder is untouched' 'files listed before and after (name, size, time)'
    }
    if ($ctx.Token) { Add-RunnerLine $(if ($ctx.LockReleased) { 'PASS' } else { 'FAIL' }) 'Install lock released' "$($ctx.LockReleaseDetail)" }
    # BepInEx load order: the run must boot the author's plugin order (the harness adds itself, nothing moves).
    $authorLog = Join-Path $before 'files\BepInEx\LogOutput.log'
    $runLogOut = Join-Path $runDir 'LogOutput.log'
    if ((Test-Path -LiteralPath $authorLog) -and (Test-Path -LiteralPath $runLogOut)) {
        $cmp = Compare-LoadOrder (Get-LoadOrder (Get-Content -LiteralPath $authorLog)) (Get-LoadOrder (Get-Content -LiteralPath $runLogOut)) @($harnessLoadName)
        if ($null -eq $cmp.Same) { Add-RunnerLine 'NOTE' "BepInEx load order not compared: $($cmp.Detail)" }
        else { Add-RunnerLine $(if ($cmp.Same) { 'PASS' } else { 'FAIL' }) 'BepInEx load order equals the author''s last session' $cmp.Detail }
    }
    elseif ($ctx.Launched) { Add-RunnerLine 'NOTE' 'BepInEx load order not compared: the author''s or the run''s LogOutput.log copy is missing' }
    # Unity log (-logFile): exceptions with a Byzantine frame (BepInEx keeps Unity log lines out of LogOutput.log).
    $unityLog = Join-Path $runDir 'unity.log'
    if (Test-Path -LiteralPath $unityLog) {
        $ex = Find-UnityExceptions @(Get-Content -LiteralPath $unityLog)
        if ($ex.Count) { Set-Content -LiteralPath (Join-Path $runDir 'unity-exceptions.txt') -Value (@($ex | ForEach-Object { "--- unity.log line $($_.Line)`n$($_.Text)" }) -join "`n") -Encoding utf8 }
        Add-RunnerLine $(if ($ex.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'No exception with a Byzantine frame in unity.log' $(if ($ex.Count) { "$($ex.Count) block(s) (unity-exceptions.txt); first at line $($ex[0].Line): $(($ex[0].Text -split "`n")[0])" } else { 'scanned the whole player log of the run' })
    }
    elseif ($ctx.Launched) { Add-RunnerLine 'FAIL' 'No exception with a Byzantine frame in unity.log' 'unity.log missing (the game wrote no player log)' }
    Add-RunnerLine $(if ($abiAfter.Ok) { 'PASS' } else { 'FAIL' }) 'AbiCheck --native after the run' "before: $(if ($ctx.AbiBefore) { $ctx.AbiBefore } else { 'n/a' }); after: $($abiAfter.Line)"
    $capHit = $ctx.Cap -gt 0 -and $ctx.Peak -ge ($ctx.Cap - 64MB)
    Add-RunnerLine 'NOTE' ("peak job memory {0:N2} GB of a {1:N1} GB cap{2}" -f ($ctx.Peak / $gib), ($ctx.Cap / $gib), $(if ($capHit) { ' - THE CAP WAS PROBABLY HIT (raise -JobMemoryCapGB only when the author is not using the PC)' } else { '' }))
    $ended = if ($ctx.ExitAtUtc) { ConvertTo-UtcDate $ctx.ExitAtUtc } else { (Get-Date).ToUniversalTime() }
    Add-RunnerLine 'NOTE' ("run started {0:o}; game {1:N0} s; scenario {2}; run id {3}; harness sha256 {4}; PERF-02 limit {5} ms" -f (ConvertTo-UtcDate $ctx.StartedAtUtc), $(if ($ctx.LaunchAtUtc) { ($ended - (ConvertTo-UtcDate $ctx.LaunchAtUtc)).TotalSeconds } else { 0 }), $ctx.Scenario, $ctx.RunId, $ctx.PluginSha, $ctx.StallMs)

    $driver = if (Test-Path -LiteralPath $result) { @(Get-Content -LiteralPath $result) } else { @('FAIL', 'FAIL the driver wrote no result file') }
    $runnerFail = [bool]($ctx.Runner | Where-Object { $_.StartsWith('FAIL') })
    $head = if ($runnerFail -or $driver.Count -eq 0 -or $driver[0] -eq 'FAIL' -or ($driver[0] -ne 'PASS' -and $driver[0] -ne 'INCOMPLETE')) { 'FAIL' } elseif ($driver[0] -eq 'INCOMPLETE') { 'INCOMPLETE' } else { 'PASS' }
    $overall = @("OVERALL $head") + $ctx.Runner + @('', '--- driver (result.txt) ---') + $driver
    Set-Content -LiteralPath (Join-Path $runDir 'overall.txt') -Value $overall -Encoding utf8
    $done = $ctx.StepsSkipped.Count -eq 0 -and (-not $ctx.Token -or $ctx.LockReleased) -and -not (Test-Path -LiteralPath $testPlugin)
    Save-State $(if ($done) { 'done' } else { $ctx.Phase })
    Say "OVERALL $head"
    Say "Evidence: $runDir"
    Say "Summary:  py -3 -I `"$(Join-Path $PSScriptRoot 'summarize.py')`" `"$runDir`""
    return $(switch ($head) { 'PASS' { 0 } 'INCOMPLETE' { 4 } default { 1 } })
}

function New-Context([string]$run, [string]$runId) {
    return [ordered]@{
        Schema = 'byz-selftest-runner/1'; RunId = $runId; Run = $run; Scenario = $Scenario; StallMs = $StallMs; Session = $Session
        LockSession = "$Session ($runId)"; Token = $null; LockReleased = $false; LockReleaseDetail = ''
        RunnerPid = $PID; RunnerStartTicks = (Get-Process -Id $PID).StartTime.ToUniversalTime().Ticks
        Phase = 'starting'; PhaseLog = @(); HeartbeatUtc = $null; StartedAtUtc = (Get-Date).ToUniversalTime().ToString('o')
        Installed = $false; Launched = $false; LaunchAtUtc = $null; ExitAtUtc = $null; GamePid = 0; EndReason = 'not launched'
        WindowHits = 0; PrivateWindows = @(); Foreign = $null; ForeignAtRestore = $null; Peak = [UInt64]0; Cap = [UInt64]0
        PluginSha = $null; AbiBefore = $null; ArchivedTo = $null; Recovery = $false; RecoveredFromPhase = $null
        StepsDone = @(); StepFailures = @(); StepsSkipped = @(); RestoreActions = @(); Outside = @(); OutsideRels = @()
        CrashOwn = @(); CrashOther = @(); CrashRestored = @(); CrashFailed = @()
        HashDiff = @(); ListDiff = @(); HashCount = 0; ListCount = 0; Verified = $false; Runner = @()
    }
}

# ============================================================================ -Recover
if ($Recover) {
    $runDir = (Resolve-Path -LiteralPath $Recover).Path
    $state = Read-JsonFile (Join-Path $runDir 'run-state.json')
    if ($null -eq $state) { Write-Host "REFUSED: no run-state.json in $runDir"; exit 3 }
    # The dead runner's last sign of life, read BEFORE this recovery writes anything into the run folder: without
    # an exit listing, the game's lifetime ended there (its job is kill-on-close, so the game died with the runner).
    $lastSign = @((Get-Item -LiteralPath (Join-Path $runDir 'run-state.json')).LastWriteTimeUtc)
    if (Test-Path -LiteralPath (Join-Path $runDir 'runner.log')) { $lastSign += (Get-Item -LiteralPath (Join-Path $runDir 'runner.log')).LastWriteTimeUtc }
    $lastSign = ($lastSign | Sort-Object | Select-Object -Last 1)
    $runLog = Join-Path $runDir 'runner.log'
    $ctx = New-Context $runDir ([string]$state['RunId'])
    foreach ($k in $state.Keys) { if ($ctx.Contains($k)) { $ctx[$k] = $state[$k] } }
    foreach ($k in @('PhaseLog', 'PrivateWindows', 'StepsDone', 'StepFailures', 'StepsSkipped', 'RestoreActions', 'Outside', 'OutsideRels', 'CrashOwn', 'CrashOther', 'CrashRestored', 'CrashFailed', 'HashDiff', 'ListDiff', 'Runner')) { $ctx[$k] = @($ctx[$k] | Where-Object { $null -ne $_ }) }
    $Scenario = $ctx.Scenario
    $refuse = @()
    if ($ctx.Phase -eq 'done') { $refuse += "the run is already done (phase 'done')" }
    $holder = Get-Process -Id ([int]$ctx.RunnerPid) -ErrorAction SilentlyContinue
    if ($holder -and $holder.StartTime.ToUniversalTime().Ticks -eq [long]$ctx.RunnerStartTicks) { $refuse += "its runner (PID $($ctx.RunnerPid)) is still running" }
    $foreign = Get-ForeignGames
    if ($foreign.Count) { $refuse += "a Stronghold process is running (PID $(($foreign | ForEach-Object Id) -join ', ')): close it first; nothing is touched while it runs" }
    $lock = if (Test-Path -LiteralPath $lockFile) { Get-Content -LiteralPath $lockFile -Raw | ConvertFrom-Json } else { $null }
    if ($lock -and $lock.session -ne $ctx.LockSession) { $refuse += "the install lock is held by another session: $($lock.session) since $($lock.since)" }
    if ($refuse.Count) { Write-Host "REFUSED -Recover: $($refuse -join '; '). Nothing was touched."; exit 3 }
    $ctx.Recovery = $true
    $ctx.RecoveredFromPhase = $ctx.Phase
    $ctx.Runner = @()
    $ctx.RunnerPid = $PID
    $ctx.RunnerStartTicks = (Get-Process -Id $PID).StartTime.ToUniversalTime().Ticks
    # A previous partial recovery's outside list is rebuilt from scratch (the steps are idempotent).
    $ctx.Outside = @(); $ctx.OutsideRels = @(); $ctx.RestoreActions = @(); $ctx.StepsDone = @(); $ctx.StepFailures = @(); $ctx.StepsSkipped = @()
    if (-not $lock) {
        $ctx.LockSession = "$Session ($($ctx.RunId) recovery)"
        $lockOut = @(& py -3 -I $LockTool acquire --game $GamePath --session $ctx.LockSession --purpose "Recovery of Byzantine self-test run $($ctx.RunId) (runner PID $PID; state $runDir\run-state.json)" --minutes 20 2>&1 | ForEach-Object { "$_" })
        if ($LASTEXITCODE -ne 0) { Write-Host "Install lock not acquired: $($lockOut -join ' ')"; exit 3 }
        $ctx.Token = $lockOut[$lockOut.Count - 1].Trim()
    }
    $ctx.LockReleased = $false
    Say "Recovering run $($ctx.RunId) from phase '$($ctx.Phase)' (runner PID $($ctx.RunnerPid) is gone)"
    Lock-Record "recovery of self-test run $($ctx.RunId) started (its runner stopped at phase '$($ctx.Phase)')"
    # Without an exit listing, the game's lifetime ends at the dead runner's last sign of life plus its 15 s
    # heartbeat period and a margin (captured above, before this recovery wrote anything).
    $script:windowEndUtc = $null
    if (-not (Test-Path -LiteralPath (Join-Path $runDir 'game-exit.json'))) { $script:windowEndUtc = $lastSign.AddSeconds(30) }
    if ($ctx.EndReason -eq 'not launched' -and $ctx.Launched) { $ctx.EndReason = 'the runner stopped while the game ran (recovered)' }
    Invoke-Afterwards
    exit (@(Write-Verdict)[-1])
}

# ============================================================================ preflight
$pre = New-Object System.Collections.Generic.List[object]
function Pre([string]$name, [bool]$ok, [string]$detail, [switch]$Info) {
    $status = if ($ok) { 'PASS' } elseif ($Info) { 'NOTE' } else { 'REFUSE' }
    $script:pre.Add([pscustomobject]@{ Status = $status; Name = $name; Detail = $detail })
}

if (-not ('HiddenDesktopProcess' -as [type])) {
    if ($DryRun -and $PSVersionTable.PSVersion.Major -lt 7) { Pre 'HiddenDesktopProcess.cs compiles' $false 'not compiled in a dry run under Windows PowerShell (Add-Type writes temp files); use pwsh 7' -Info }
    else {
        try { Add-Type -Path (Join-Path $PSScriptRoot 'HiddenDesktopProcess.cs'); Pre 'HiddenDesktopProcess.cs compiles' $true 'Add-Type (in memory under pwsh 7)' }
        catch { Pre 'HiddenDesktopProcess.cs compiles' $false $_.Exception.Message }
    }
}
if ('HiddenDesktopProcess' -as [type]) {
    $desk = [HiddenDesktopProcess]::CurrentStationAndDesktop()
    Pre 'Runner on the user''s desktop' ($desk -eq 'WinSta0\Default') "$desk (the window watch enumerates this desktop; it must be the user's WinSta0\Default)"
}
$active = Read-JsonFile $activeFile
$recoverHint = if ($active -and $active['phase'] -ne 'done') { " (run $($active['run']) stopped at phase '$($active['phase'])': pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Recover `"$($active['run'])`")" } else { '' }
Pre 'No unfinished earlier run' (-not ($active -and $active['phase'] -ne 'done')) $(if ($recoverHint) { "unfinished$recoverHint" } else { "$activeFile$(if ($active) { ": last run $($active['run']) done" } else { ': none recorded' })" })
$gameProcs = @(Get-Process -Name $processName -ErrorAction SilentlyContinue)
Pre 'Game not running' ($gameProcs.Count -eq 0) $(if ($gameProcs.Count) { "running: PID $(($gameProcs | ForEach-Object Id) -join ', ') (the author may be playing; never touched)" } else { 'no Stronghold process' })
Pre 'Steam running' ([bool](Get-Process -Name steam -ErrorAction SilentlyContinue)) 'the runner never starts Steam'
$bepCfgPath = Join-Path $bepinex 'config\BepInEx.cfg'
$consoleOn = $false
if (Test-Path -LiteralPath $bepCfgPath) {
    $bepCfg = Get-Content -LiteralPath $bepCfgPath -Raw
    $consoleBody = [regex]::Match($bepCfg, '(?ms)^\[Logging\.Console\]\s*\r?\n(?<body>.*?)(?=^\[|\z)').Groups['body'].Value
    $consoleOn = $consoleBody -match '(?m)^Enabled\s*=\s*true\s*$'
}
Pre 'BepInEx console off' (-not $consoleOn) $(if ($consoleOn) { '[Logging.Console] Enabled = true would open a window' } else { 'BepInEx.cfg [Logging.Console] Enabled = false' })
$lockHeld = Test-Path -LiteralPath $lockFile
$lockDetail = 'free'
$ownPrefix = $Session + ' ('
if ($lockHeld) {
    try {
        $l = Get-Content -LiteralPath $lockFile -Raw | ConvertFrom-Json
        $hint = if ([string]$l.session -and ([string]$l.session).StartsWith($ownPrefix)) { $recoverHint } else { '' }
        $lockDetail = "held by $($l.session) since $($l.since), expires $($l.expires): $($l.purpose)$hint"
    }
    catch { $lockDetail = 'held (lock file unreadable)' }
}
Pre 'Install lock free' (-not $lockHeld) $lockDetail
Pre 'WORK_LOG claim' (Test-WorkLogClaim $workLog $WorkLogClaim) $(if ($WorkLogClaim) { "WORK_LOG.md line containing '$WorkLogClaim'" } else { 'pass -WorkLogClaim "<text of your WORK_LOG.md claim line>" (CONVENTIONS.md section 10)' })
Pre 'No self-test plugin installed already' (-not (Test-Path -LiteralPath $testPlugin)) "$testPlugin$recoverHint"

$availBytes = if ('HiddenDesktopProcess' -as [type]) { [HiddenDesktopProcess]::AvailablePhysicalBytes() } else { [UInt64]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory * 1KB) }
$totalBytes = if ('HiddenDesktopProcess' -as [type]) { [HiddenDesktopProcess]::TotalPhysicalBytes() } else { [UInt64]((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory) }
$cap = Get-JobMemoryCap $availBytes $RamFloorGB $JobMemoryCapGB
$needGB = if ($JobMemoryCapGB -gt 0) { $JobMemoryCapGB } else { $MinJobMemoryGB }   # an explicit cap must also fit above the floor
Pre 'RAM' (($availBytes / $gib - $RamFloorGB) -ge $needGB) ("available {0:N1} GB of {1:N1} GB; floor kept free {2} GB; job memory cap {3:N1} GB (needs {4} GB above the floor){5}" -f ($availBytes / $gib), ($totalBytes / $gib), $RamFloorGB, ($cap / $gib), $needGB, $(if ($JobMemoryCapGB -gt 0) { '; cap set explicitly' } else { '' }))
foreach ($p in @(@($GamePath, $EvidenceRoot) | ForEach-Object { [IO.Path]::GetPathRoot([IO.Path]::GetFullPath($_)) } | Sort-Object -Unique)) {
    $free = (New-Object IO.DriveInfo $p).AvailableFreeSpace / $gib
    Pre "Disk $p free" ($free -ge $MinFreeDiskGB) ("{0:N1} GB free (minimum {1} GB)" -f $free, $MinFreeDiskGB)
}

$abiBefore = $null
if (Test-Path -LiteralPath $AbiCheckDll) {
    $o = @(& dotnet $AbiCheckDll --game $GamePath --native 2>&1 | ForEach-Object { "$_" })
    $abiBefore = Read-AbiCheckResult $o $LASTEXITCODE
    Pre 'Baseline AbiCheck --native' $abiBefore.Ok $abiBefore.Line
}
else { Pre 'Baseline AbiCheck --native' $false "not built: $AbiCheckDll (dotnet build tools/abi/AbiCheck/AbiCheck.csproj -c Release)" }

$buildOk = (Test-Path -LiteralPath $pluginDll) -and (Test-Path -LiteralPath $pluginInfo)
Pre 'Harness build present' $buildOk "$pluginDll + $pluginInfo"
$pluginSha = $null
if ($buildOk) {
    $pluginSha = Get-FileSha256 $pluginDll
    $prov = Test-BuildProvenance $repo $pluginDll 'runtime/selftest'
    if ($prov.Ok) { Pre 'Harness built from committed source' $true $prov.Detail }
    elseif ($AllowUncommittedBuild) { Pre 'Harness built from committed source' $false ("-AllowUncommittedBuild: " + $prov.Detail) -Info }
    else { Pre 'Harness built from committed source' $false ($prov.Detail + ' (AGENTS.md rule 3; -AllowUncommittedBuild only while developing the harness itself)') }
    if (Test-Path -LiteralPath $AbiCheckDll) {
        $o = @(& dotnet $AbiCheckDll --game $GamePath --plugin $pluginDll 2>&1 | ForEach-Object { "$_" })
        $r = Read-AbiCheckResult $o $LASTEXITCODE
        Pre 'Harness DLL links against the installed SE and game (AbiCheck --plugin)' $r.Ok $r.Line
    }
}
if (Test-Path -LiteralPath $bindingCheckDll) {
    $o = @($(if ($buildOk) { & dotnet $bindingCheckDll $GamePath --harness $pluginDll 2>&1 } else { & dotnet $bindingCheckDll $GamePath 2>&1 }) | ForEach-Object { "$_" })
    $bindingExit = $LASTEXITCODE
    $last = if ($o.Count) { $o[$o.Count - 1] } else { 'no output' }
    $missing = @($o | Where-Object { $_ -like 'FAIL *' })
    Pre 'Name-bound installed members and harness metadata (BindingCheck)' ($bindingExit -eq 0) ($last + $(if ($missing.Count) { ': ' + ($missing -join ' | ') } else { '' })) -Info
}
else { Pre 'Name-bound installed members and harness metadata (BindingCheck)' $false "not built: $bindingCheckDll (S1 reports missing members as SKIP)" -Info }

Say ''
Say "Preflight (scenario $Scenario$(if ($DryRun) { ', DRY RUN' })$(if ($runFromParent) { ', detached child' }))"
foreach ($p in $pre) { Say ("  {0,-6} {1}: {2}" -f $p.Status, $p.Name, $p.Detail) }
$refusals = @($pre | Where-Object { $_.Status -eq 'REFUSE' })

# ============================================================================ plan
$stampPlan = Get-Date -Format 'yyyyMMdd-HHmmss'
$runPlan = if ($runFromParent) { $runFromParent } else { Join-Path $EvidenceRoot "run-$stampPlan" }
$driverDeadline = [Math]::Max(60, [Math]::Min(3600, $TimeoutSeconds - 90))   # the driver writes its result before the runner's timeout
$lockMinutes = [int][Math]::Ceiling($TimeoutSeconds / 60) + 10                # game timeout + before-state, restores and verification
$plan = @(
    "Run folder (git-ignored): $runPlan  (run id byz-<stamp>-<6 hex>)",
    "Lock: py -3 -I $LockTool acquire --game <game> --session `"$Session (<run id>)`" --minutes $lockMinutes (purpose names the runner PID and run-state.json); every change below journaled with 'record'; run-state.json + $activeFile track the phase for -Recover",
    "Before-state: SHA-256 of $($hashZones -join ', ') ; listing of the whole game folder (excluding $($listingExclude -join ', '))",
    "Install: create $testPlugin with ByzantineSelfTest.dll (sha256 $(if ($pluginSha) { $pluginSha } else { 'n/a' })) and info.json",
    "Right before the launch: before-copies (config/**, cache/**, diagnostics/**, small text files of plugins/**, game-root and BepInEx top-level files <= 8 MB, LogOutput.log, abi-guard.txt); hard links of every crash dump; user-folder top-level copies; Saves listing; launch listings",
    "Launch on a private desktop (job: kill on close, no WER dialog, memory cap $([Math]::Round($cap / $gib, 1)) GB, below-normal priority): `"$exe`" -batchmode -nosound -silent-crashes -byz-selftest `"$runPlan`" -byz-run <run id> -byz-scenario $Scenario -byz-deadline $driverDeadline -byz-stall-ms $StallMs -logFile `"$runPlan\unity.log`"",
    "Child environment only: SteamAppId=3024040 SteamGameId=3024040 BYZ_SELFTEST_RUN=<run id>",
    "Watch every 250 ms: user-desktop windows of the job and its descendants, MainWindowHandle, foreign '$processName' process, available RAM < $RamKillFloorGB GB, timeout $TimeoutSeconds s; end the run 60 s after the driver's END line; await the exit on the process handle; exit listings",
    "Afterwards, each step on its own (a foreign Stronghold process stops the rest): keep the run's logs; move $testPlugin to $archive\ByzantineSelfTest.bak.<stamp>; crash dumps (run's own to the run folder, SE-trimmed ones put back); put back ONLY what changed during the game's lifetime, report anything else (left in place); verify plugins/** and config/** hashes (allowlist: $(if ($HashAllowlist.Count) { $HashAllowlist -join ', ' } else { 'none' })); release the lock (inner finally); AbiCheck --native again; load-order and unity.log checks; overall.txt",
    "Real runs take longer than an agent's 10-minute foreground call: use -Detach and watch $runPlan\runner.log; if a runner dies, finish it with -Recover <run folder>",
    "Summary afterwards: py -3 -I tools\selftest\summarize.py <run folder>"
)
Say ''
Say 'Plan'
foreach ($line in $plan) { Say "  - $line" }

if ($DryRun) {
    Say ''
    Say ("DRY RUN: nothing was written, no lock was taken, nothing was launched. {0}" -f $(if ($refusals.Count) { "A real run would be REFUSED ($($refusals.Count)): " + (($refusals | ForEach-Object Name) -join '; ') } else { 'A real run would start.' }))
    exit $(if ($refusals.Count) { 3 } else { 0 })
}
if ($refusals.Count) {
    Say ''
    Say "REFUSED: $(($refusals | ForEach-Object Name) -join '; '). Nothing was touched."
    if ($runFromParent) { Set-Content -LiteralPath (Join-Path $runFromParent 'overall.txt') -Value (@('OVERALL REFUSED') + @($pre | ForEach-Object { "$($_.Status) [preflight] $($_.Name): $($_.Detail)" })) -Encoding utf8 }
    exit 3
}

# ============================================================================ -Detach: the real run in a hidden, separate process
if ($Detach) {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $runDir = Join-Path $EvidenceRoot "run-$stamp"
    New-Item -ItemType Directory -Path $runDir -Force | Out-Null
    $params = [ordered]@{}
    foreach ($k in $PSBoundParameters.Keys) { if ($k -notin @('Detach', 'DryRun', 'DetachedArgs', 'Recover')) { $v = $PSBoundParameters[$k]; $params[$k] = if ($v -is [switch]) { [bool]$v } else { $v } } }
    $argsFile = Join-Path $runDir 'detach-args.json'
    Save-JsonAtomic $argsFile ([ordered]@{ Run = $runDir; Params = $params; ParentPid = $PID; At = (Get-Date).ToString('o') })
    $pwsh = (Get-Process -Id $PID).Path
    # conhost --headless: the runner gets a console that has no window, and py/dotnet children inherit it, so no
    # console window ever appears (also with Windows Terminal as the default terminal). WMI makes the process a
    # child of the WMI host, outside the agent's shell and its job. Probe 2026-10-12: desktop WinSta0\Default,
    # GetConsoleWindow() = 0 for the runner and for a py child.
    $cmd = "conhost.exe --headless `"$pwsh`" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$PSCommandPath`" -DetachedArgs `"$argsFile`""
    $si = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
    $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd; CurrentDirectory = $repo; ProcessStartupInformation = $si }
    if ($r.ReturnValue -ne 0) { Say "Detached start FAILED (Win32_Process.Create returned $($r.ReturnValue)); nothing was touched."; exit 3 }
    Say "DETACHED: launcher PID $($r.ProcessId) (conhost --headless: no window; the runner records its own PID in run-state.json). Run folder $runDir"
    Say "  progress: $runDir\runner.log   finished when: $runDir\overall.txt exists (first line OVERALL PASS|FAIL|INCOMPLETE|REFUSED)"
    Say "  if that runner dies: pwsh -NoProfile -File `"$PSCommandPath`" -Recover `"$runDir`""
    exit 0
}

# ============================================================================ run
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$run = if ($runFromParent) { $runFromParent } else { Join-Path $EvidenceRoot "run-$stamp" }
$runId = "byz-$stamp-" + [guid]::NewGuid().ToString('N').Substring(0, 6)
New-Item -ItemType Directory -Path $run -Force | Out-Null
$runLog = Join-Path $run 'runner.log'
if ($runFromParent) { try { Start-Transcript -LiteralPath (Join-Path $run 'transcript.txt') -Append | Out-Null } catch { } }
$beforeDir = Join-Path $run 'before'
$filesDir = Join-Path $beforeDir 'files'
$result = Join-Path $run 'result.txt'
New-Item -ItemType Directory -Path $beforeDir, $filesDir -Force | Out-Null
Set-Content -LiteralPath (Join-Path $run 'preflight.txt') -Value (($pre | ForEach-Object { "$($_.Status) $($_.Name): $($_.Detail)" }) + '' + $plan) -Encoding utf8
$ctx = New-Context $run $runId
$ctx.PluginSha = $pluginSha; $ctx.AbiBefore = $abiBefore.Line; $ctx.Cap = $cap
$script:windowEndUtc = $null
Say "Run $runId, scenario $Scenario, folder $run, runner PID $PID"
Save-State 'starting'

$lockOut = @(& py -3 -I $LockTool acquire --game $GamePath --session $ctx.LockSession --purpose "Byzantine windowless self-test $Scenario run $runId (runner PID $PID; state $run\run-state.json; install plugins\ByzantineSelfTest for one run, game on a private desktop, the run's changes put back; recover a dead runner with run_headless.ps1 -Recover)" --minutes $lockMinutes 2>&1 | ForEach-Object { "$_" })
if ($LASTEXITCODE -ne 0) { Say "Install lock not acquired: $($lockOut -join ' ')"; $ctx.EndReason = 'lock not acquired'; Save-State 'done'; Set-Content -LiteralPath (Join-Path $run 'overall.txt') -Value @('OVERALL REFUSED', "install lock not acquired: $($lockOut -join ' ')") -Encoding utf8; exit 3 }
$ctx.Token = $lockOut[$lockOut.Count - 1].Trim()
Save-State 'locked'
Say "Lock acquired ($($ctx.LockSession))"

$game = $null
$userData = Get-UserDataDir
try {
    if (Get-ForeignGames) { throw 'The game started while the lock was being taken; nothing was touched.' }

    # ---- before-state (nothing installed yet)
    Say 'Hashing BepInEx\plugins and BepInEx\config, listing the game folder ...'
    $h0 = Get-ZoneSignatures -Root $GamePath -Sub $hashZones -Mode Hash -Exclude $hashExclude
    Save-JsonAtomic (Join-Path $beforeDir 'hashes.json') $h0
    Set-Content -LiteralPath (Join-Path $beforeDir 'hashes.txt') -Value (Format-Signatures $h0) -Encoding utf8
    $l0 = Get-GameListing
    Save-JsonAtomic (Join-Path $beforeDir 'listing-before.json') $l0
    Save-State 'before-state'

    # ---- install the test plugin
    New-Item -ItemType Directory -Path $testPlugin | Out-Null
    $ctx.Installed = $true
    Save-State 'installed'
    Copy-Item -LiteralPath $pluginDll -Destination $testPlugin
    Copy-Item -LiteralPath $pluginInfo -Destination $testPlugin
    Lock-Record "installed test-only plugin folder BepInEx\plugins\ByzantineSelfTest (ByzantineSelfTest.dll sha256 $pluginSha + info.json) for self-test run $runId; moved to plugins_archive after the run"

    # ---- right before the launch: before-copies, crash-dump links, user folder, launch listings
    $copies = @()
    $copies += @($h0.Keys | Where-Object { $_ -like 'BepInEx/config/*' })
    $copies += @(Get-SmallTextFiles $GamePath 'BepInEx/plugins' 4MB | Where-Object { -not (Test-Allowlisted $_ $hashExclude) })
    $copies += @($l0.Keys | Where-Object { $_ -like 'BepInEx/cache/*' -or $_ -like 'BepInEx/diagnostics/*' })
    $copies += @(Get-ChildItem -LiteralPath $GamePath -File -Force | Where-Object { $_.Length -le 8MB } | ForEach-Object { ConvertTo-RelPath $GamePath $_.FullName })
    $copies += @(Get-ChildItem -LiteralPath $bepinex -File -Force | Where-Object { $_.Length -le 8MB -and $_.Name -notlike 'byzantine-install*' } | ForEach-Object { ConvertTo-RelPath $GamePath $_.FullName })
    $copies += @('BepInEx/LogOutput.log', 'BepInEx/abi-guard.txt')   # always, whatever their size (CONVENTIONS 9.11)
    $copies = @($copies | Where-Object { $_ } | Sort-Object -Unique)
    $copied = Backup-Files $GamePath $copies $filesDir
    $kept = Save-CrashDumps $crashDir (Join-Path $beforeDir 'crashdumps')
    Save-JsonAtomic (Join-Path $beforeDir 'crashdumps.json') $kept
    $userBackup = Join-Path $beforeDir 'userdata'
    New-Item -ItemType Directory -Path $userBackup -Force | Out-Null
    $userTop = @(Get-ChildItem -LiteralPath $userData -File -Force -ErrorAction SilentlyContinue | Where-Object { $_.Length -le 64MB -or $_.Name -like 'Player*.log' })
    foreach ($f in $userTop) { Copy-Item -LiteralPath $f.FullName -Destination $userBackup -Force }
    Set-Content -LiteralPath (Join-Path $beforeDir 'saves.txt') -Value (Get-SavesListing $userData) -Encoding utf8
    $l1 = Get-GameListing
    $resynced = Sync-BeforeCopies $GamePath $copies $filesDir $l1   # a file changed between its copy and this listing is copied again
    Save-JsonAtomic (Join-Path $beforeDir 'listing-launch.json') $l1
    Save-JsonAtomic (Join-Path $beforeDir 'user-launch.json') (Get-UserListing $userData)
    Say "Before-state: $($h0.Count) hashed files, $($l0.Count) listed files, $copied before-copies ($resynced re-copied), $($userTop.Count) user files, $($kept.Count) crash dumps kept ($(@($kept.Values | ForEach-Object { $_.How }) | Group-Object | ForEach-Object { "$($_.Count) $($_.Name)" }))"

    # ---- launch on a private desktop
    $arguments = "-batchmode -nosound -silent-crashes -byz-selftest `"$run`" -byz-run $runId -byz-scenario $Scenario -byz-deadline $driverDeadline -byz-stall-ms $StallMs -logFile `"$(Join-Path $run 'unity.log')`""
    $envOverrides = @{ SteamAppId = '3024040'; SteamGameId = '3024040'; BYZ_SELFTEST_RUN = $runId }
    $launchAt = Get-Date
    $ctx.LaunchAtUtc = $launchAt.ToUniversalTime().ToString('o')
    $ctx.Launched = $true
    Save-State 'launching'
    $game = [HiddenDesktopProcess]::Start($exe, $arguments, $GamePath, $envOverrides, $cap)
    $ctx.GamePid = $game.Pid
    Save-State 'launched'
    Lock-Record "launched the game windowless for self-test run $runId (PID $($ctx.GamePid), private desktop $($game.DesktopName), job memory cap $([Math]::Round($cap / $gib, 1)) GB)"
    Say "Game PID $($ctx.GamePid) on private desktop $($game.DesktopName); arguments: $arguments"
    $deadline = $launchAt.AddSeconds($TimeoutSeconds)
    $lastNote = Get-Date; $lastBeat = Get-Date; $finalAt = $null; $privateWindows = @{}
    while (-not $game.WaitForExit(250)) {
        $visible = $game.WindowsOnUserDesktop()
        if ($visible.Count -gt 0) {
            $ctx.WindowHits++
            Set-Content -LiteralPath (Join-Path $run 'windows.txt') -Value ("WINDOW ON THE USER'S DESKTOP at $(Get-Date -Format o):`n" + ($visible -join "`n")) -Encoding utf8
            $game.Kill(); $ctx.EndReason = 'killed: a window of the run appeared on the user''s desktop'; break
        }
        $main = Get-Process -Id $ctx.GamePid -ErrorAction SilentlyContinue
        if ($main -and $main.MainWindowHandle -ne [IntPtr]::Zero) {
            $ctx.WindowHits++
            Set-Content -LiteralPath (Join-Path $run 'windows.txt') -Value ("MAIN WINDOW ON THE USER'S DESKTOP at $(Get-Date -Format o): handle $($main.MainWindowHandle) '$($main.MainWindowTitle)'") -Encoding utf8
            $game.Kill(); $ctx.EndReason = 'killed: the game''s main window appeared on the user''s desktop'; break
        }
        $owned = $game.OwnedPids()
        $others = @(Get-Process -Name $processName -ErrorAction SilentlyContinue | Where-Object { -not $owned.Contains([uint32]$_.Id) })
        if ($others.Count -gt 0) {
            $ctx.Foreign = ($others | ForEach-Object Id) -join ', '
            $game.Kill(); $ctx.EndReason = "killed: a foreign Stronghold process appeared (PID $($ctx.Foreign); never touched)"; break
        }
        $avail = [HiddenDesktopProcess]::AvailablePhysicalBytes()
        if ($avail -gt 0 -and $avail / $gib -lt $RamKillFloorGB) {
            $game.Kill(); $ctx.EndReason = ("killed: available RAM {0:N1} GB under {1} GB" -f ($avail / $gib), $RamKillFloorGB); break
        }
        $p = $game.PeakJobMemoryBytes(); if ($p -gt $ctx.Peak) { $ctx.Peak = $p }
        foreach ($w in $game.WindowsOnPrivateDesktop()) { $privateWindows[$w] = $true }
        if ((Get-Date) -gt $deadline) { $game.Kill(); $ctx.EndReason = "killed: timeout after $TimeoutSeconds s"; break }
        if (-not $finalAt -and (Test-Path -LiteralPath $result) -and (Select-String -LiteralPath $result -Pattern '^END (PASS|FAIL|INCOMPLETE) ' -Quiet)) { $finalAt = Get-Date }
        if ($finalAt -and ((Get-Date) - $finalAt).TotalSeconds -ge 60) { $game.Kill(); $ctx.EndReason = 'ended by the runner 60 s after the driver''s END line (batch-mode quit is slow)'; break }
        if (((Get-Date) - $lastBeat).TotalSeconds -ge 15) { $lastBeat = Get-Date; $ctx.PrivateWindows = @($privateWindows.Keys); Save-State 'launched' -Beat }
        if (((Get-Date) - $lastNote).TotalSeconds -ge 60) {
            $lastNote = Get-Date
            $tail = if (Test-Path -LiteralPath $result) { @(Get-Content -LiteralPath $result -Tail 1)[0] } else { 'no result yet' }
            Say ("running {0:N0} s; peak job memory {1:N1} GB; last result line: {2}" -f ((Get-Date) - $launchAt).TotalSeconds, ($ctx.Peak / $gib), $tail)
        }
    }
    $ctx.PrivateWindows = @($privateWindows.Keys)
    # The exit is awaited on the process handle (never a PID poll: a reused PID could hide the author's new game).
    if (-not $game.WaitForExit(15000)) { $game.Kill(); [void]$game.WaitForExit(15000) }
    if ($ctx.EndReason -eq 'not launched') { $ctx.EndReason = "the game exited by itself (exit code $($game.ExitCode))" }
    $ctx.ExitAtUtc = (Get-Date).ToUniversalTime().ToString('o')
    Save-JsonAtomic (Join-Path $run 'game-exit.json') ([ordered]@{ at = $ctx.ExitAtUtc; game = (Get-GameListing); user = (Get-UserListing $userData) })
    Save-State 'exited'
    Say "Run ended: $($ctx.EndReason) after $([int]((Get-Date) - $launchAt).TotalSeconds) s"
}
catch {
    $ctx.EndReason = "runner error: $($_.Exception.Message)"
    Say $ctx.EndReason
    if ($game) { try { $game.Kill(); [void]$game.WaitForExit(15000) } catch { } }
    if ($ctx.Launched -and -not $ctx.ExitAtUtc) {
        $ctx.ExitAtUtc = (Get-Date).ToUniversalTime().ToString('o')
        try { Save-JsonAtomic (Join-Path $run 'game-exit.json') ([ordered]@{ at = $ctx.ExitAtUtc; game = (Get-GameListing); user = (Get-UserListing $userData) }) } catch { Say "exit listing not saved: $($_.Exception.Message)" }
    }
}
finally {
    if ($game) { try { $p = $game.PeakJobMemoryBytes(); if ($p -gt $ctx.Peak) { $ctx.Peak = $p } } catch { }; $game.Dispose() }   # closing the job ends anything left
    if ($ctx.Launched -and -not (Test-Path -LiteralPath (Join-Path $run 'game-exit.json'))) { $script:windowEndUtc = (Get-Date).ToUniversalTime() }
    Invoke-Afterwards
}
$code = @(Write-Verdict)[-1]
if ($runFromParent) { try { Stop-Transcript | Out-Null } catch { } }
exit $code

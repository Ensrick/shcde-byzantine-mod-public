<#
.SYNOPSIS
    Silent background verification run of the Byzantine mod (CONVENTIONS.md section 10): one windowless game
    launch with the test-only plugin byzantine.selftest, under the install lock, everything the run changed put
    back afterwards.

.DESCRIPTION
    Adapted from CrusaderDEHandicap hc/support 56c9488 scripts/test_headless.ps1. One whole cycle:
      0. One runner per PC (RunnerLib Enter-RunnerLock; RIG_COINSTALL_2026-11-27 finding 4): a real run or a -Recover
         holds an exclusive handle on a fixed per-machine file (%ProgramData%\ByzantineSelfTest\runner.lock), whatever
         -GamePath and -EvidenceRoot are, from the start of its preflight until after its restore and verdict; a second
         runner is REFUSED before it touches anything. A killed runner's handle closes with its process; its holder
         record (runner.lock.json) names its run, which must be finished (-Recover) before another runner starts. A
         dry run or a -Detach parent only probes the lock. The foreign Stronghold check is repeated right before the
         launch.
      1. Preflight (all refusals are listed; nothing is touched when any fails): the runner sits on the user's
         desktop (WinSta0\Default, so the window watch sees the user's windows); no earlier run is unfinished
         (_work\selftest\ACTIVE_RUN.json, a leftover ByzantineSelfTest folder or a byz-selftest lock: use -Recover);
         the game is not running; Steam is running; the BepInEx console is off; the install lock is free; a
         WORK_LOG.md claim names this run; the memory safety parameters are sane (Test-SafetyParameters: kill floors
         and commit margin at least 2 GB, an explicit cap within -JobMemoryMaxGB); at the start the available physical
         RAM covers the scenario's resident budget plus its reserve (or a larger -RamFloorGB), and commit headroom gives a job memory cap of at least
         -MinJobMemoryGB (both per scenario: Get-ScenarioMemoryNeed); C: has -MinFreeDiskGB free; baseline AbiCheck
         --native PASS; the harness DLL links (AbiCheck --plugin) and was built from committed source; the verdict
         inputs (known_issues.json, and s2_speed_targets.json for S2) are committed and clean, unless
         -AllowUncommittedInputs (then a NOTE). BindingCheck (the name-bound members the harness reaches, and that it
         declares no soft dependency) is reported.
      2. Takes the install lock (purpose names the runner PID and the run-state file); every game-folder change is
         journaled (install_lock.py record). run-state.json in the run folder records the phase before every
         game-folder change, so a killed runner can be finished with -Recover.
      3. Before-state: SHA-256 of BepInEx\plugins\** and BepInEx\config\**, a listing (length+time) of the whole
         game folder. Then the test plugin folder BepInEx\plugins\ByzantineSelfTest is installed, and right before
         the launch: before-copies (config\**, cache\**, diagnostics\**, small text files of plugins\**, game-root
         and BepInEx top-level files <= 8 MB, LogOutput.log, abi-guard.txt, the embedded web view's
         <data>\Plugins\x86_64\VuplexWebViewChromium\**\*.log <= 64 MB), hard links of every crash dump (the
         Script Extender deletes the oldest at start-up), copies of the game's user-folder top-level files
         (Player.log, Player-prev.log, *.cfg), the Saves listing, and the launch listing of all of it.
      4. Starts the game on a private desktop in a kill-on-close job with a commit cap (HiddenDesktopProcess.cs; the
         commit headroom minus -CommitMarginGB, at most -JobMemoryMaxGB, or -JobMemoryCapGB) and a native memory
         watchdog (every 100 ms from before the game's first instruction: ends the job when available RAM falls under
         -RamKillFloorGB or the commit headroom under -CommitKillFloorGB):
           -batchmode -nosound -silent-crashes -byz-selftest <run> -byz-run <id> -byz-scenario <S>
           -byz-deadline <TimeoutSeconds - 90> -byz-stall-ms <StallMs> -logFile <run>\unity.log
         environment SteamAppId=SteamGameId=3024040 and BYZ_SELFTEST_RUN=<id> for the child only.
         -S2CadenceObserver adds the exact-run BYZ_SELFTEST_S2_CADENCE_RUN token only for batch S2;
         without this switch the inherited child token is explicitly removed.
         -S1DdsBodyPreflight similarly controls BYZ_SELFTEST_S1_DDS_BODY_RUN for batch S1 only (no-Hook metadata).
         -S1DdsFactoryProfile separately controls BYZ_SELFTEST_DDS_PHASE_RUN for batch S1 factory profiling.
         -S1ColdReadDelayMs N (1-2000, batch S1 only) sets BYZ_SELFTEST_READ_DELAY_MS=N for the child only (the
         Byzantine page loader sleeps N ms before every page-file read under the self-test gate); otherwise the
         inherited value is explicitly removed. S1/S5 record system uptime and the page files' last-access age
         (page-cache-state.json, a NOTE in overall.txt) before the before-state hash.
      5. Every 250 ms: a visible window of any process of the run (job and descendants) on the user's desktop, or
         the game's MainWindowHandle, kills the run at once; so does a foreign Stronghold process, available RAM
         under -RamKillFloorGB, commit headroom under -CommitKillFloorGB (the second layer behind the watchdog), or
         -TimeoutSeconds. A memory-floor kill is an environment abort (the author's own programs needed the memory):
         OVERALL INCOMPLETE, never FAIL by itself. 60 s after the driver's END line the run is ended. The exit is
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
      Scenarios: S4 finite ordinary/Garrison editor handler and native-identity probe; S3 native economic setup/employment only (no Medium delivery coverage); S0 boot census; S1 placement timing and stat readback; S2 measured travel speed (the probe, eight move
         legs, per-unit pace, ratios and speed-field change series; reads tools\selftest\s2_speed_targets.json, copied
         into the run folder before the launch); S5 skirmish AI/unit stress (-S5Opponents 1-7 computer lords; staged
         military spawns, mass move/attack, save + load into the run folder; reads tools\selftest\s5_stress_plan.json,
         copied into the run folder; -S5MaxUnits <n> runs only the plan steps at or below n; explicit -S5ExtremeTroops
         selects the stock Extreme Troops setup with pre-staging native readback); N1 the S0 census, then
         ByzantineNaval's own movement fixture (0.2.9.4+, armed by -naval-movement-test -naval-test-result
         <run>\naval-result.txt; its editor map, units, clicks and save stay in the fixture and the run folder), mapped
         into checks by ScenarioN1Naval; H1/T1 (0.1.66) the S0 census, then a companion's own self-test, unchanged: H1
         Crusader DE Handicap's test-only driver (installed into the test plugin folder, its test configs written right
         before the launch, -hc-selftest <run>\hc-result.txt), T1 the installed Crusader DE Tweaker's -cdt-selftest
         (its test values written right before the launch; -TweakerOnly <stage> / -TweakerQuick); the author's configs
         go back from their before-copies. Default -TimeoutSeconds: 480 s for S0/S1/S4, 900 s for S2/S3/N1/M1, 1200 s for
         L1/H1 and T1 speed/economy/quick, 2400 s for T1 engines/engage and S5, 3690 s for T1 pools/skirmish and a full T1
         (measured 908 s, run-20261204-120854).
      7. overall.txt: OVERALL PASS / FAIL / INCOMPLETE (the driver's verdict: INCOMPLETE when a required check was
         SKIP or a memory floor ended the run), runner checks (window hits, restore steps, crash dumps, outside changes,
         hashes, load order, Unity exceptions in unity.log, AbiCheck before/after, peak job memory and working sets,
         the copied inputs' SHA-256 and commit state, duration) and the driver's result.txt. Exit code: 0 PASS,
         1 FAIL, 4 INCOMPLETE, 3 REFUSED (preflight, lock or run inputs).

    -S2CadenceObserver: explicit temporary native cadence diagnostic; batch S2 only, default off.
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
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S2 -WorkLogClaim "selftest S2 run 2026-10-13" -Detach
.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S5 -S5Opponents 4 -S5MaxUnits 2000 -DryRun
.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Recover _work\selftest\run-20261013-101500
#>
[CmdletBinding()]
param(
    [ValidateSet('S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'N1', 'L1', 'M1', 'M2', 'H1', 'T1')][string]$Scenario = 'S0',
    [string]$MapperFixture = '',     # 0.1.51, M1/M2: built #204 fixture DLL; default runtime\selftest-mapperstart\bin\Release\net481\ByzantineSelfTest.MapperStart.dll
    [switch]$M1Baseline,             # 0.1.74, M1 only: the A/B baseline control on the rig's own stack, without the #204 fixture
    [switch]$L1AcceptedCells,        # L1 only (APIShared #203 profile): require the accepted-cell broker line, refuse an already-modified site
    [string]$HandicapDriver = '',    # 0.1.66, H1: the Handicap self-test driver DLL; default <repos>\CrusaderDEHandicap\tests\CrusaderDEHandicap.SelfTest\bin\Release\CrusaderDEHandicap.SelfTest.dll
    [switch]$HandicapApiSharedLifecycle,   # H1 only: UseApiSharedLifecycle = true in the run's Handicap settings (Handicap 1.3.10+)
    [ValidateSet('', 'economy', 'pools', 'engines', 'engage', 'speed', 'skirmish', 'recruit', 'unitpatches')][string]$TweakerOnly = '',   # T1 only: -cdt-selftest-only <stage> (speed: Tweaker 2.11.3+, skirmish: 2.11.14+, recruit: 2.11.13+, unitpatches: 2.12.0+)
    [ValidateSet('', 'Auto', 'Own')][string]$TweakerGameActionHook = '',   # T1 recruit only: this launch's [Compatibility] GameActionHook (tools\selftest\run_t1_recruit.ps1 runs Auto, then Own)
    [switch]$TweakerQuick,           # T1 only: -cdt-selftest-quick (unit limit and gameplay options stages)
    [ValidateRange(0, 7)][int]$S5Opponents = 0,   # S5 only and required there: computer opponents of the skirmish (1-7)
    [ValidateRange(0, 20000)][int]$S5MaxUnits = 0, # S5 only: run only the plan steps at or below this many military units (0: every step)
    [switch]$S5ExtremeTroops,      # default off; batch S5 only: stock setup option, with native readback before staging
    [switch]$NavalReachabilityCensus,   # 0.1.43, default off; batch S5 only: passes -naval-reachability-census to ByzantineNaval 0.2.9.11+ (test-only census)
    [ValidateSet('None','Purchase','Reload')][string]$S5PaidRecruitment = 'None',
    [switch]$GraphicsStartup,       # opt-in G0: normal graphics on a never-switched private desktop; S0 boot only
    [switch]$S2CadenceObserver,     # default off; temporary native decision observer, batch S2 only
    [switch]$S1DdsBodyPreflight,    # default off; already-loaded Mono metadata only, batch S1 only
    [switch]$S1DdsFactoryProfile,   # default off; separate factory profiling opt-in, batch S1 only
    [ValidateRange(0, 2000)][int]$S1ColdReadDelayMs = 0,   # default 0 (off); batch S1 only: page-file read delay in the child
    [switch]$S3PrepareOnly,         # default off; boot-only typed prepare identity, no capture/calls/Enable
    [switch]$S3StorageSnapshot,     # separate default-off S0 raw7cells diagnostic; excludes S3PrepareOnly
    [ValidateSet('KeepProbe', 'Full', 'MakeMap', 'MakeSkirmishMap')][string]$S3Stage = 'KeepProbe',   # batch S3 only: KeepProbe = the single diagnostic Keep call (default); Full = setup + employment (0.1.35); MakeMap = generate the fixture map in the editor (0.1.36)
    [switch]$S3RetainedCargo,       # 0.1.35, batch S3 only (implies -S3Stage Full): APIShared #170 retained-cargo stages; rig profile only
    [switch]$S3CargoDemolishFaded,  # 0.1.49, requires -S3RetainedCargo: demolish while the carrier is still faded inside (AI 109), watch 120 ticks
    [switch]$S3CargoNoReload,       # 0.1.58, requires -S3RetainedCargo: no checkpoint save or reload; the same world runs to the credit
    [switch]$S3CargoVanilla,        # 0.1.61, requires -S3CargoNoReload: the vanilla twin (stock metal armour recipe, no #170 selection)
    [string]$S3CargoFixture = '',   # 0.1.35: built fixture DLL; default runtime\selftest-s3cargo\bin\Release\net481\ByzantineSelfTest.S3Cargo.dll
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [string]$PluginBuild = '',
    [string]$Session = 'byz-selftest',
    [string]$WorkLogClaim = '',
    [ValidateRange(0, 3690)][int]$TimeoutSeconds = 0,   # 0: the scenario default (Get-ScenarioTimeout: S0/S1/S4 480 s, S2/S3 900 s, S5 2400 s); else 150-3690
    [ValidateRange(20, 5000)][int]$StallMs = 100,
    [double]$RamFloorGB = 0,          # 0: scenario reserve (G0/S1/S2/S4, G0-based S5, and S3/N1 until measured: 4 GiB; unmeasured S0 7); positive: larger author reserve
    [double]$MinJobMemoryGB = 0,      # 0: scenario commitment budget (G0/S0/S1/S4/S5 12 GiB; S2/S3 16)
    [double]$MinWorkingSetGB = 0,     # 0: resident budget (G0 4.5 GiB; S1/S2/S4/S5/N1 5.5; S3 6; unmeasured S0 4)
    [double]$CommitMarginGB = 8,      # commit headroom left to the rest of the system when the cap is sized (at least 2)
    [double]$JobMemoryMaxGB = 32,     # the commit cap never exceeds this
    [double]$JobMemoryCapGB = 0,      # explicit commit cap (overrides the headroom sizing; at most -JobMemoryMaxGB)
    [double]$RamKillFloorGB = 4,      # the run is killed when available physical RAM falls under this (at least 2)
    [double]$CommitKillFloorGB = 8,   # the run is killed when the system's commit headroom falls under this (at least 2)
    [double]$MinFreeDiskGB = 15,
    [string[]]$HashAllowlist = @(),
    [string]$EvidenceRoot = '',
    [string]$LockTool = '',
    [string]$AbiCheckDll = '',
    [switch]$AllowUncommittedBuild,
    [switch]$AllowUncommittedInputs,  # only while developing known_issues.json / s2_speed_targets.json themselves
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

if ($NavalReachabilityCensus -and ($Recover -or $Scenario -ne 'S5' -or $GraphicsStartup)) {
    throw '-NavalReachabilityCensus permits only batch scenario S5 without -GraphicsStartup or -Recover.'
}
if ($S5ExtremeTroops -and ($Recover -or $Scenario -ne 'S5' -or $GraphicsStartup)) {
    throw '-S5ExtremeTroops permits only batch scenario S5 without -GraphicsStartup or -Recover.'
}
if ($S3PrepareOnly -and $S3StorageSnapshot) { throw '-S3PrepareOnly and -S3StorageSnapshot are mutually exclusive.' }
if (($S3PrepareOnly -or $S3StorageSnapshot) -and ($Recover -or $Scenario -ne 'S0' -or $GraphicsStartup -or $AllowUncommittedBuild -or $AllowUncommittedInputs)) {
    throw '-S3PrepareOnly requires committed harness/inputs and batch S0 without GraphicsStartup or Recover.'
}
if ($S3RetainedCargo) { $S3Stage = 'Full' }
if (($S3Stage -ne 'KeepProbe' -or $S3RetainedCargo -or $S3CargoFixture) -and ($Recover -or $Scenario -ne 'S3' -or $GraphicsStartup)) {
    throw '-S3Stage Full, -S3RetainedCargo and -S3CargoFixture permit only batch scenario S3 without -GraphicsStartup or -Recover.'
}
if ($S3CargoFixture -and -not $S3RetainedCargo) { throw '-S3CargoFixture requires -S3RetainedCargo.' }
if ($S3CargoDemolishFaded -and -not $S3RetainedCargo) { throw '-S3CargoDemolishFaded requires -S3RetainedCargo.' }
if ($S3CargoNoReload -and -not $S3RetainedCargo) { throw '-S3CargoNoReload requires -S3RetainedCargo.' }
if ($S3CargoNoReload -and $S3CargoDemolishFaded) { throw '-S3CargoNoReload and -S3CargoDemolishFaded are mutually exclusive.' }
if ($S3CargoVanilla -and -not $S3CargoNoReload) { throw '-S3CargoVanilla requires -S3CargoNoReload.' }
if ($S3Stage -in @('MakeMap', 'MakeSkirmishMap') -and $S3RetainedCargo) { throw "-S3Stage $S3Stage excludes -S3RetainedCargo." }
if ($L1AcceptedCells -and ($Recover -or $Scenario -ne 'L1')) { throw '-L1AcceptedCells permits only -Scenario L1.' }
if ($Scenario -eq 'L1' -and $GraphicsStartup) { throw '-Scenario L1 is batch only (Landscape Framework''s self-test requires -batchmode).' }
if ($Scenario -in @('M1', 'M2') -and $GraphicsStartup) { throw '-Scenario M1/M2 are batch only.' }
if ($MapperFixture -and ($Recover -or $Scenario -notin @('M1', 'M2'))) { throw '-MapperFixture permits only -Scenario M1 or M2.' }
if ($M1Baseline -and ($Recover -or $Scenario -ne 'M1' -or $MapperFixture)) { throw '-M1Baseline permits only -Scenario M1, without -MapperFixture.' }
if (($HandicapDriver -or $HandicapApiSharedLifecycle) -and ($Recover -or $Scenario -ne 'H1')) { throw '-HandicapDriver and -HandicapApiSharedLifecycle permit only -Scenario H1.' }
if (($TweakerOnly -or $TweakerQuick -or $TweakerGameActionHook) -and ($Recover -or $Scenario -ne 'T1')) { throw '-TweakerOnly, -TweakerQuick and -TweakerGameActionHook permit only -Scenario T1.' }
if ($TweakerOnly -and $TweakerQuick) { throw '-TweakerOnly and -TweakerQuick are mutually exclusive.' }
if ($TweakerOnly -eq 'recruit' -and -not $TweakerGameActionHook -and -not $Recover) { throw '-TweakerOnly recruit is a two-launch run (GameActionHook Auto, then Own, OUTCOME lines compared): run tools\selftest\run_t1_recruit.ps1, which passes -TweakerGameActionHook to each launch.' }
if ($TweakerGameActionHook -and $TweakerOnly -ne 'recruit') { throw '-TweakerGameActionHook permits only -Scenario T1 -TweakerOnly recruit.' }
if ($Scenario -in @('H1', 'T1') -and $GraphicsStartup) { throw '-Scenario H1/T1 are batch only (both companion self-tests require -batchmode).' }
if ($S2CadenceObserver -and ($Recover -or $Scenario -ne 'S2' -or $GraphicsStartup)) {
    throw '-S2CadenceObserver permits only batch scenario S2 without -GraphicsStartup or -Recover.'
}
if ($S1DdsBodyPreflight -and ($Recover -or $Scenario -ne 'S1' -or $GraphicsStartup)) {
    throw '-S1DdsBodyPreflight permits only batch scenario S1 without -GraphicsStartup or -Recover.'
}
if ($S1DdsFactoryProfile -and $S1DdsBodyPreflight) {
    throw '-S1DdsFactoryProfile and metadata-only -S1DdsBodyPreflight are mutually exclusive.'
}
if ($S1DdsFactoryProfile -and ($Recover -or $Scenario -ne 'S1' -or $GraphicsStartup)) {
    throw '-S1DdsFactoryProfile permits only batch scenario S1 without -GraphicsStartup or -Recover.'
}
$readDelayProblem = Get-ReadDelayRequestProblem $S1ColdReadDelayMs $Scenario ([bool]$GraphicsStartup) ([bool]$Recover)
if ($readDelayProblem) { throw $readDelayProblem }
if (-not $Recover) { $TimeoutSeconds = Get-ScenarioTimeout $Scenario $TimeoutSeconds ([bool]$S3RetainedCargo) $(if ($TweakerQuick) { 'quick' } else { $TweakerOnly }) }   # throws outside 150-3690
$launchFlags = Get-SelfTestLaunchFlags ([bool]$GraphicsStartup) $Scenario
if ($GraphicsStartup -and ($S5Opponents -ne 0 -or $S5MaxUnits -ne 0)) { throw '-S5Opponents and -S5MaxUnits are permitted only with batch -Scenario S5.' }
$scenarioArgs = if ($Recover) { '' } else { Get-ScenarioArguments $Scenario $S5Opponents $S5MaxUnits ([bool]$S5ExtremeTroops) }   # throws: S5 without 1-7, or an S5 option elsewhere
$scenarioArgsText = if ($scenarioArgs) { " $scenarioArgs" } else { '' }
# 0.1.43 (naval-broker, #202 item 2): ByzantineNaval's test-only reachability census reads this game argument itself.
$scenarioArgsText += Get-NavalCensusArgument ([bool]$NavalReachabilityCensus)
# 0.1.74 (lead's A/B for #204): the harness runs M1 without the #204 fixture and its order checks.
if ($M1Baseline) { $scenarioArgsText += ' -byz-m1-baseline' }
# Actual runner only: capture before preflight/preparation, not its detached launcher or recovery.
$runnerPreparationEntry = if (-not $Detach -and -not $Recover -and -not $DryRun) { Get-RunnerProcessMemorySnapshot } else { $null }

$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$paidSpecRel = $null
$paidSpecSha = $null
if ($S5PaidRecruitment -ne 'None') {
    if ($Recover -or $Scenario -ne 'S5' -or $GraphicsStartup -or -not $S5ExtremeTroops) {
        throw '-S5PaidRecruitment requires batch S5 with -S5ExtremeTroops and without -Recover.'
    }
    if ($AllowUncommittedBuild -or $AllowUncommittedInputs) { throw 'S5 paid recruitment requires committed harness and verdict inputs.' }
    if ($S5MaxUnits -gt 0 -and $S5MaxUnits -lt 2000) { throw 'The paid role needs the planned 2000 step.' }
    $paidSpecRel = if ($S5PaidRecruitment -eq 'Reload') { 'tools/selftest/s5_paid_recruitment_reload.txt' } else { 'tools/selftest/s5_paid_recruitment_purchase.txt' }
    $paidSpecPath = Join-Path $repo $paidSpecRel
    if (-not (Test-Path -LiteralPath $paidSpecPath -PathType Leaf)) { throw "Paid recruitment spec missing: $paidSpecRel" }
    $paidSpecSha = Get-FileSha256 $paidSpecPath
    if ($paidSpecSha -cnotmatch '\A[0-9a-f]{64}\z') { throw "Paid recruitment spec digest unavailable: $paidSpecRel" }
    $scenarioArgsText += " -byz-s5-paid-recruitment $paidSpecSha"
}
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
$s3CargoDll = if ($S3CargoFixture) { [IO.Path]::GetFullPath($S3CargoFixture) } else { Join-Path $repo 'runtime\selftest-s3cargo\bin\Release\net481\ByzantineSelfTest.S3Cargo.dll' }
$s3CargoSha = $null
$handicapDriverDll = if ($HandicapDriver) { [IO.Path]::GetFullPath($HandicapDriver) } else { Join-Path (Split-Path -Parent $repo) 'CrusaderDEHandicap\tests\CrusaderDEHandicap.SelfTest\bin\Release\CrusaderDEHandicap.SelfTest.dll' }
$handicapDriverSha = $null
$mapperDll = if ($MapperFixture) { [IO.Path]::GetFullPath($MapperFixture) } else { Join-Path $repo 'runtime\selftest-mapperstart\bin\Release\net481\ByzantineSelfTest.MapperStart.dll' }
$mapperSha = $null
$workLog = Join-Path $repo 'WORK_LOG.md'
$activeFile = Join-Path $EvidenceRoot 'ACTIVE_RUN.json'
# One lock per machine, whatever -GamePath and -EvidenceRoot say (RunnerLib Enter-RunnerLock; no parameter overrides it).
$runnerLockPath = Get-RunnerLockPath
$runnerLockFixture = [Environment]::GetEnvironmentVariable('BYZ_SELFTEST_RUNNER_LOCK_FIXTURE')
if ($runnerLockFixture) {
    # Offline tests only (test_recover.ps1): accepted only for a fixture game and lock under the temp folder.
    $fixtureProblem = Test-RunnerLockOverride $runnerLockFixture $GamePath
    if ($fixtureProblem) { throw "BYZ_SELFTEST_RUNNER_LOCK_FIXTURE refused: $fixtureProblem" }
    $runnerLockPath = $runnerLockFixture
}
$runnerLock = $null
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
function Get-SavesListing([string]$dir) { Get-UserSubfolderListing $dir 'Saves' }
# 0.1.36 (lead): the author's user maps folder (ConfigSettings.GetUserMapsPath = persistentDataPath\Maps), where the stock
# editor map save writes; S3 MakeMap saves into the run folder instead, and this listing proves nothing landed here.
function Get-MapsListing([string]$dir) { Get-UserSubfolderListing $dir 'Maps' }
function Get-ForeignGames { @(Get-Process -Name $processName -ErrorAction SilentlyContinue) }

# The public native helpers return zero on a failed OS read. Zero headroom also
# requires abort; neither case is permission to continue the owned run.
function Test-RunningMemorySample([UInt64]$AvailablePhysicalBytes, [UInt64]$AvailableCommitBytes) {
    return $AvailablePhysicalBytes -gt 0 -and $AvailableCommitBytes -gt 0
}

# Called after the before-copies and final foreign-game census, before Start. Persist the actual fresh
# observations before making the decision; failed persistence is a runner error, never permission to start.
# The cancellation path leaves Launched false so the existing finally archives our test plugin and verifies
# the unchanged install without attributing a game lifetime or restoring somebody else's file changes.
function Assert-PreLaunchMemoryAdmission([UInt64]$AvailablePhysicalBytes, [UInt64]$AvailableCommitBytes, [datetime]$MeasuredAtUtc) {
    $ctx.PreLaunchMemoryAdmission = Get-PreLaunchMemoryAdmission $AvailablePhysicalBytes $AvailableCommitBytes $memNeed $cap $CommitMarginGB $RamFloorGB $RamKillFloorGB $CommitKillFloorGB $MeasuredAtUtc
    # Optional own-runner evidence is separate from system headroom/admission. Its two UTC windows
    # can bound new preparation growth; they do not attribute earlier runs or other processes.
    $ctx.PreLaunchMemoryAdmission | Add-Member -NotePropertyName RunnerProcessMemory -NotePropertyValue ([ordered]@{
        PreparationEntry = $ctx.PreparationEntryRunnerProcess; PreLaunch = (Get-RunnerProcessMemorySnapshot)
    })
    Save-JsonAtomic (Join-Path $ctx.Run 'prelaunch-memory.json') $ctx.PreLaunchMemoryAdmission
    if (-not $ctx.PreLaunchMemoryAdmission.TelemetryOk) {
        # Zero can mean a failed native OS read: preserve the observation, but do not certify low resources.
        throw [InvalidOperationException]::new('Fresh memory telemetry is unavailable or zero; game launch is not admitted.')
    }
    if (-not $ctx.PreLaunchMemoryAdmission.Ok) {
        $ctx.EndReason = 'not launched: fresh memory admission: ' + ($ctx.PreLaunchMemoryAdmission.Problems -join '; ')
        Save-State 'launch-refused-memory'
        # Set only after successful receipt/state writes; unexpected I/O errors remain runner failures.
        $ctx.MemoryFloor = 'pre-launch admission: ' + ($ctx.PreLaunchMemoryAdmission.Problems -join '; ')
        throw [OperationCanceledException]::new($ctx.EndReason)
    }
}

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
        # 0.1.66 H1/T1: the companion test configs go back whatever happened to the launch (once: a -Recover after this
        # step keeps the first record, whose ShaAtExit is the #9 evidence).
        $companionWrites = @(if ($ctx.Contains('CompanionWrites')) { @($ctx.CompanionWrites) | Where-Object { $_ } })
        $companionDone = @(if ($ctx.Contains('CompanionRestore')) { @($ctx.CompanionRestore) | Where-Object { $_ } })
        if ($companionWrites.Count -and -not $companionDone.Count) {
            Invoke-Step 'companion test configs: put back the author''s files' {
                $recs = @(Restore-CompanionWrites $GamePath $companionWrites $filesDir $runDir)
                $ctx.CompanionRestore = @($recs | ForEach-Object { [ordered]@{ Rel = $_.Rel; ShaWritten = $_.ShaWritten; ShaAtExit = $_.ShaAtExit; Action = $_.Action; Ok = $_.Ok } })
                $ctx.RestoreActions += @($recs | ForEach-Object { [ordered]@{ Text = "companion config $($_.Rel) -> $($_.Action)"; Ok = $_.Ok; Outside = $false } })
                Lock-Record "self-test run $($ctx.RunId) companion test configs: $((@($recs | ForEach-Object { "$($_.Rel) $($_.Action)" })) -join '; ')"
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
            # 0.1.69: APIShared's data folder (Documents\SHCDE); only what changed inside the game's lifetime is the run's.
            $sharedDir = if ($ctx.Contains('SharedDataDir')) { [string]$ctx.SharedDataDir } else { '' }
            if ($sharedDir) {
                Invoke-Step 'APIShared data folder (Documents\SHCDE): put back what the run changed' {
                    $s1 = Read-SignatureFile (Join-Path $before 'shared-launch.json')
                    if ($null -eq $s1) { throw 'no launch listing of the APIShared data folder (shared-launch.json)' }
                    $exit = Read-JsonFile (Join-Path $runDir 'game-exit.json')
                    $s2 = if ($exit -and $null -ne $exit['shared']) { $m = [ordered]@{}; foreach ($k in $exit['shared'].Keys) { $m[$k] = [string]$exit['shared'][$k] }; $m } else { $null }
                    $now = Get-SharedListing $sharedDir
                    $plan = @(Get-RestorePlan -AtLaunch $s1 -AtExit $s2 -Now $now -WindowStartUtc (ConvertTo-UtcDate $ctx.LaunchAtUtc) -WindowEndUtc $script:windowEndUtc)
                    $acts = @(Invoke-RestorePlan -Root $sharedDir -Plan $plan -BackupDir (Join-Path $before 'shared-data') -AfterDir (Join-Path $runDir 'apishared-after') -CreatedDir (Join-Path $runDir 'apishared-created'))
                    $ctx.RestoreActions += @($acts | ForEach-Object { [ordered]@{ Text = "$($_.Kind) <Documents\SHCDE>/$($_.Rel) -> $($_.Action)"; Ok = $_.Ok; Outside = $_.Outside } })
                    $ctx.Outside += @($acts | Where-Object Outside | ForEach-Object { "$($_.Kind) <Documents\SHCDE>/$($_.Rel) ($($_.Action))" })
                    $sharedOutside = @($acts | Where-Object Outside | ForEach-Object Rel)
                    $ctx.SharedDiff = @(Compare-Signatures $s1 (Get-SharedListing $sharedDir) | Where-Object { $sharedOutside -notcontains $_.Rel } | ForEach-Object { "$($_.Kind) $($_.Rel)" })
                    $ctx.SharedCount = $s1.Count
                    $ctx.SharedMoved = @($acts | Where-Object { $_.Kind -eq 'created' -and $_.Ok -and -not $_.Outside }).Count
                    $ctx.SharedPutBack = @($acts | Where-Object { $_.Kind -ne 'created' -and $_.Ok -and -not $_.Outside }).Count
                    if ($acts.Count) { Lock-Record "self-test run $($ctx.RunId) APIShared data folder $sharedDir`: $(@($acts | Where-Object { -not $_.Outside }).Count) file action(s), $(@($acts | Where-Object Outside).Count) outside change(s) left in place" }
                }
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
    $mapsNow = Get-MapsListing $userData
    $mapsBeforePath = Join-Path $before 'maps.txt'
    $mapsBefore = if (Test-Path -LiteralPath $mapsBeforePath) { (Get-Content -LiteralPath $mapsBeforePath -Raw).TrimEnd("`r", "`n") } else { $null }
    $resultSnapshot = Read-DriverResult $result
    $driverDone = $resultSnapshot.Complete
    if ($ctx.Contains('PaidRecruitmentSpecSha') -and $ctx.PaidRecruitmentSpecSha -and $driverDone -and -not $ctx.MemoryFloor) {
        try {
            $path = Join-Path $runDir 's5-paid-recruitment-result.json'
            $file = Get-Item -LiteralPath $path
            if ($file.Length -lt 1 -or $file.Length -gt 16384) { throw 'Paid recruitment witness length is invalid.' }
            $witness = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json -AsHashtable
            $wantedReload = $ctx.PaidRecruitment -eq 'Reload'
            if ($witness.schema -cne 'byz-s5-paid-recruitment/1' -or $witness.run -cne $ctx.RunId -or
                $witness.spec_sha256 -cne $ctx.PaidRecruitmentSpecSha -or $witness.purchase_passed -isnot [bool] -or
                -not $witness.purchase_passed -or $witness.reload_requested -isnot [bool] -or
                $witness.reload_requested -ne $wantedReload -or ($wantedReload -and
                    ($witness.reload_passed -isnot [bool] -or -not $witness.reload_passed))) {
                throw 'Paid recruitment witness did not prove the exact requested role.'
            }
            $checks = @('S5 genuine paid Varangian recruitment and custom identity under pressure')
            if ($wantedReload) { $checks += 'S5 native reload preserved paid Varangian and custom origin identities' }
            $sha = Get-FileSha256 $path
            foreach ($check in $checks) {
                $escaped = [regex]::Escape($check)
                $lines = @($resultSnapshot.Lines | Where-Object { $_ -cmatch "^(?:PASS|FAIL|SKIP) ${escaped}:" })
                if ($lines.Count -ne 1 -or -not $lines[0].StartsWith("PASS ${check}:", [StringComparison]::Ordinal) -or
                    -not $lines[0].EndsWith(" (witness sha256 $sha)", [StringComparison]::Ordinal)) {
                    throw "Expected exactly one matching paid role check and witness digest: $check"
                }
            }
            Add-RunnerLine 'PASS' 'S5 paid recruitment witness' "requested role $($ctx.PaidRecruitment), sha256 $sha"
        }
        catch { Add-RunnerLine 'FAIL' 'S5 paid recruitment witness' $_.Exception.Message }
    }
    # 0.1.51 (APIShared #204 step 1): the SDK observes APIShared's shared StartMapperItem hook and owns no detour on it.
    $m1BaselineRun = $ctx.Contains('M1Baseline') -and $ctx.M1Baseline
    if ($ctx.Scenario -eq 'M1' -and $m1BaselineRun) {
        # 0.1.74 baseline control: the rig's own stack, so the SDK must own its StartMapperItem detour and not observe #204
        $ms = Get-MapperStartupFindings (Join-Path $runDir 'LogOutput.log')
        Add-RunnerLine $(if (-not $ms.Observing) { 'PASS' } else { 'FAIL' }) 'M1 baseline: the SDK does not observe a shared #204 hook' $(if ($ms.Observing) { 'LogOutput.log has the SDK''s "observing APIShared''s shared StartMapperItem hook" line: not the baseline stack' } else { 'no SDK "observing" line in LogOutput.log' })
        if ($ms.ProbeSeen) { Add-RunnerLine $(if ($ms.SdkHooks.Count -ge 1) { 'PASS' } else { 'FAIL' }) 'M1 baseline: ByzantineSdk owns its own StartMapperItem hook (rig hook-chain probe)' $(if ($ms.SdkHooks.Count -ge 1) { "StartMapperItem hook owners: $($ms.Owners -join ', ')" } else { "no ByzantineSdk owner; owners: $(if ($ms.Owners.Count) { $ms.Owners -join ', ' } else { 'none recorded' })" }) }
        else { Add-RunnerLine 'NOTE' 'M1 baseline hook-chain owners not checked: no rig hook-chain probe lines in LogOutput.log (rig profile only)' }
    }
    elseif ($ctx.Scenario -in @('M1', 'M2')) {
        $ms = Get-MapperStartupFindings (Join-Path $runDir 'LogOutput.log')
        Add-RunnerLine $(if ($ms.Observing -and -not $ms.Detour) { 'PASS' } else { 'FAIL' }) 'M1/M2 SDK observes APIShared''s shared StartMapperItem hook (startup proof)' $(if ($ms.Observing -and -not $ms.Detour) { 'LogOutput.log has "Mapper start: observing APIShared''s shared StartMapperItem hook (no SDK detour)"' } elseif ($ms.Detour) { 'the SDK fell back to its own StartMapperItem detour (APIShared MapperStartEvents unavailable)' } else { 'no SDK "Mapper start:" line in LogOutput.log (SDK 1.0.0.4 candidate installed?)' })
        if ($ms.ProbeSeen) { Add-RunnerLine $(if ($ms.SdkHooks.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'M1/M2 no ByzantineSdk hook on StartMapperItem (rig hook-chain probe)' $(if ($ms.SdkHooks.Count -eq 0) { "StartMapperItem hook owners: $(if ($ms.Owners.Count) { $ms.Owners -join ', ' } else { 'none recorded' })" } else { $ms.SdkHooks -join ' | ' }) }
        else { Add-RunnerLine 'NOTE' 'M1/M2 hook-chain owners not checked: no rig hook-chain probe lines in LogOutput.log (rig profile only)' }
    }
    # 0.1.43: Naval's reachability census (S5 -NavalReachabilityCensus): PASS on the last summary's criterion, else a NOTE.
    if ($ctx.Contains('NavalReachabilityCensus') -and $ctx.NavalReachabilityCensus) {
        $census = Get-NavalCensusVerdict (Join-Path $runDir 'LogOutput.log')
        if ($census.Pass) { Add-RunnerLine 'PASS' 'S5 Naval reachability census: last REACHABILITY-CENSUS has outside > 0, outside_changed 0, control_seen 3/3' $census.Detail }
        else { Add-RunnerLine 'NOTE' "S5 Naval reachability census INFO (criterion outside > 0, outside_changed 0, control_seen 3/3 not met): $($census.Detail)" }
    }
    # L1: Landscape Framework's own log lines (a refusal is a FAIL reason; -L1AcceptedCells adds the #203 broker checks).
    if ($ctx.Scenario -eq 'L1') {
        $lf = Get-LandscapeLogFindings (Join-Path $runDir 'LogOutput.log')
        if ($lf.Refused.Count) { Add-RunnerLine 'FAIL' 'L1 Landscape Framework self-test not refused' ($lf.Refused -join ' | ') }
        elseif ($lf.Scheduled) { Add-RunnerLine $(if ($lf.Scheduled -match 'exit=runner') { 'PASS' } else { 'FAIL' }) 'L1 Landscape Framework self-test scheduled with the exit left to the runner' "LF_TEST stage=scheduled $($lf.Scheduled)" }
        else { Add-RunnerLine 'FAIL' 'L1 Landscape Framework self-test scheduled with the exit left to the runner' 'no LF_TEST stage=scheduled line in the run''s LogOutput.log' }
        if ($ctx.Contains('L1AcceptedCells') -and $ctx.L1AcceptedCells) {
            Add-RunnerLine $(if ($lf.BrokerReady) { 'PASS' } else { 'FAIL' }) 'L1 accepted-cell observation ready through APIShared TerrainCellEditBroker' $(if ($lf.BrokerReady) { 'LogOutput.log has the broker line' } else { 'no "Landscape accepted-cell observation ready through APIShared TerrainCellEditBroker; no private patch." line' })
            Add-RunnerLine $(if ($lf.SiteModified.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'L1 no accepted-cell site already modified' $(if ($lf.SiteModified.Count -eq 0) { 'none in LogOutput.log' } else { $lf.SiteModified -join ' | ' })
        }
    }
    # 0.1.66 H1/T1: the companion configs were written and went back; H1 #9: the Upkeep file with a syntax error is not
    # rewritten by the Handicap (its own runner's check, CrusaderDEHandicap scripts/test_headless.ps1).
    if ($ctx.Scenario -in @('H1', 'T1')) {
        $cr = @(if ($ctx.Contains('CompanionRestore')) { @($ctx.CompanionRestore) | Where-Object { $_ } })
        $crBad = @($cr | Where-Object { -not $_.Ok })
        Add-RunnerLine $(if ($cr.Count -and -not $crBad.Count) { 'PASS' } else { 'FAIL' }) "$($ctx.Scenario) companion test configs written and the author's files put back" $(if (-not $cr.Count) { 'no restore record (the configs were not written, or the restore step did not run)' } else { (@($cr | ForEach-Object { "$($_.Rel): $($_.Action)" })) -join '; ' })
        if ($ctx.Scenario -eq 'H1') {
            $up = $null; $prod = $null
            foreach ($x in $cr) { if ("$($x.Rel)" -like '*/CrusaderDEHandicap_Upkeep.toml') { $up = $x } elseif ("$($x.Rel)" -like '*/CrusaderDEHandicap_ProductionCosts.toml') { $prod = $x } }
            # 0.1.69: a run that never launched (a pre-launch admission abort, run-20261204-123705) did not measure #9: NOTE.
            if (-not $ctx.Launched) { Add-RunnerLine 'NOTE' 'H1 #9 not measured: the game never launched (the test configs were written and put back)' }
            else {
                $nineOk = $up -and $up.ShaAtExit -and $up.ShaAtExit -eq $up.ShaWritten
                Add-RunnerLine $(if ($nineOk) { 'PASS' } else { 'FAIL' }) 'H1 #9 the Upkeep file with a syntax error is not rewritten' $(if ($up) { "SHA-256 as written by the runner $($up.ShaWritten), at the end of the run $($up.ShaAtExit)" } else { 'no record of the Upkeep file' })
            }
            if ($prod) { Add-RunnerLine 'NOTE' "H1 production costs TOML (valid for 1.3.7+): $(if ($prod.ShaAtExit -and $prod.ShaAtExit -ne $prod.ShaWritten) { 'rewritten by the Handicap (comments refreshed)' } else { 'not rewritten' })" }
        }
    }
    # The Script Extender's mod compatibility check: an unmet dependency is a FAIL reason (lead, 2026-12-04, N1 run A).
    $unmet = @(Get-SeUnmetDependencies (Join-Path $runDir 'LogOutput.log'))
    if ($unmet.Count) { Add-RunnerLine 'FAIL' 'Script Extender mod compatibility check: no unmet dependency' ("$($unmet.Count) unmet: " + ($unmet -join ' | ')) }
    # 0.1.35 S3 retained cargo: the two run-folder saves' Workshop rows (tools/selftest/s3cargo_archive.py). The check
    # can only be skipped while the driver's own final-save check did not pass; a PASSed final save must be readable.
    if ($ctx.Contains('S3RetainedCargo') -and $ctx.S3RetainedCargo) {
        $prodFaults = @(Get-ApiSharedProductionFaults (Join-Path $runDir 'LogOutput.log'))
        Add-RunnerLine $(if ($prodFaults.Count) { 'FAIL' } else { 'PASS' }) 'S3 cargo: APIShared weapon/worker production logged no fault' $(if ($prodFaults.Count) { $prodFaults -join ' | ' } else { 'no "Weapon production adapter failed" or WorkerProductionWorldSafety line in LogOutput.log' })
    }
    if ($ctx.Contains('S3CargoNoReload') -and $ctx.S3CargoNoReload) {
        Add-RunnerLine 'NOTE' 'S3 cargo archive rows: not read in the no-reload variant (-S3CargoNoReload writes no checkpoint; its verdict is the driver''s credit and final-save checks)'
    }
    elseif ($ctx.Contains('S3CargoDemolishFaded') -and $ctx.S3CargoDemolishFaded) {
        Add-RunnerLine 'NOTE' 'S3 cargo archive rows: not read in the faded-carrier variant (-S3CargoDemolishFaded writes no saves; its verdict is the driver''s faded-carrier checks)'
    }
    elseif ($ctx.Contains('S3RetainedCargo') -and $ctx.S3RetainedCargo -and $driverDone -and -not $ctx.MemoryFloor) {
        $cargoArchive = Get-S3CargoArchiveVerdict $runDir (Join-Path $PSScriptRoot 's3cargo_archive.py')
        $finalSaved = @($resultSnapshot.Lines | Where-Object { "$_".StartsWith('PASS S3 cargo final save written', [StringComparison]::Ordinal) }).Count -eq 1
        $cargoStatus = if ($cargoArchive.Status -eq 'SKIP' -and $finalSaved) { 'FAIL' } else { $cargoArchive.Status }
        Add-RunnerLine $cargoStatus 'S3 cargo archive rows: the checkpoint names the carrier with home-removed custody, the final save has no row for it' $cargoArchive.Detail
    }

    if (-not $ctx.Installed) { Add-RunnerLine 'NOTE' "the run stopped before the test plugin was installed: nothing was installed or launched ($($ctx.EndReason))" }
    if ($ctx.Recovery) { Add-RunnerLine 'NOTE' "finished by -Recover $(Get-Date -Format o) (the runner had stopped at phase '$($ctx.RecoveredFromPhase)'; window end $(if ($script:windowEndUtc) { $script:windowEndUtc.ToString('o') } else { 'from the exit listing' }))" }
    Add-RunnerLine $(if ($ctx.WindowHits -eq 0) { 'PASS' } else { 'FAIL' }) 'No game window on the user''s desktop' "checks every 250 ms over the job and its descendants plus MainWindowHandle: $($ctx.WindowHits) hit(s); windows on the private desktop: $(if ($ctx.PrivateWindows.Count) { ($ctx.PrivateWindows | Sort-Object -Unique) -join '; ' } else { 'none seen' })"
    Add-RunnerLine $(if (-not $ctx.Foreign) { 'PASS' } else { 'FAIL' }) 'No foreign Stronghold process during the run' $(if ($ctx.Foreign) { "PID $($ctx.Foreign) appeared; the run was stopped (the foreign process was never touched)" } else { 'none appeared' })
    $g0 = $ctx.Contains('GraphicsStartup') -and $ctx.GraphicsStartup
    $exitCode = if ($ctx.Contains('GameExitCode')) { $ctx.GameExitCode } else { $null }
    $normalEnd = Test-SelfTestNormalExit $g0 $driverDone $ctx.EndReason $exitCode
    # A memory kill floor (the runner's poll or the native watchdog) is an environment abort: the author's own programs
    # can trigger it, so it is not a harness or mod failure; the run is at most INCOMPLETE (Get-OverallVerdict).
    if ($ctx.MemoryFloor) {
        if ($ctx.Launched) { Add-RunnerLine 'NOTE' "environment abort: memory floor ($($ctx.MemoryFloor)): the game was killed to keep memory free for the author's programs, not a harness or mod failure; OVERALL is at most INCOMPLETE; run again when more memory is free (driver END line: $driverDone)" }
        else { Add-RunnerLine 'NOTE' "environment abort: $($ctx.MemoryFloor); the game was not launched; the test-plugin restoration and verification still apply; OVERALL is at most INCOMPLETE" }
    }
    else { Add-RunnerLine $(if ($normalEnd) { 'PASS' } else { 'FAIL' }) 'The run ended normally' "$($ctx.EndReason); driver END line: $driverDone; raw exit: $exitCode; graphics mode: $g0" }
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
        if ($null -eq $mapsBefore) { Add-RunnerLine 'NOTE' "the user Maps folder was not listed before the launch (a runner before 0.1.36 started this run)" }
        else { Add-RunnerLine $(if ($mapsNow -eq $mapsBefore) { 'PASS' } else { 'FAIL' }) 'The game''s user Maps folder is untouched' "files listed before and after (name, size, time)$(if ($mapsNow -ne $mapsBefore) { ': before [' + ($mapsBefore -replace "`n", '; ') + '] after [' + ($mapsNow -replace "`n", '; ') + ']' })" }
        Add-RunnerLine $(if ($null -ne $savesBefore -and $savesNow -eq $savesBefore) { 'PASS' } else { 'FAIL' }) 'The game''s Saves folder is untouched' 'files listed before and after (name, size, time)'
        # 0.1.69: APIShared's data folder (Documents\SHCDE), compared with its launch listing after the restore.
        $sharedDirV = if ($ctx.Contains('SharedDataDir')) { [string]$ctx.SharedDataDir } else { '' }
        if (-not $sharedDirV) { Add-RunnerLine 'NOTE' 'APIShared data folder (Documents\SHCDE): not present at the launch (or a runner before 0.1.69 started this run)' }
        elseif (-not $ctx.Contains('SharedDiff')) { Add-RunnerLine 'FAIL' 'APIShared data folder (Documents\SHCDE) equals its launch state' 'not verified (its restore step did not run)' }
        else { Add-RunnerLine $(if (@($ctx.SharedDiff).Count -eq 0) { 'PASS' } else { 'FAIL' }) 'APIShared data folder (Documents\SHCDE) equals its launch state' $(if (@($ctx.SharedDiff).Count -eq 0) { "$($ctx.SharedCount) files listed at the launch; $($ctx.SharedMoved) run-created file(s) moved to <run>\apishared-created, $($ctx.SharedPutBack) changed file(s) put back from their before-copies; changes outside the game's lifetime left in place; empty folders left" } else { "$(@($ctx.SharedDiff).Count) difference(s): $((@($ctx.SharedDiff) | Select-Object -First 10) -join '; ')" }) }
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
    # Cold read delay (-S1ColdReadDelayMs): the page loader's acknowledgement rows; an unrequested active delay FAILs.
    $requestedDelay = [int]$ctx.S1ColdReadDelayMs
    if ($ctx.Launched -and (Test-Path -LiteralPath $runLogOut)) {
        $ack = Get-ReadDelayAcknowledgement @(Select-String -LiteralPath $runLogOut -SimpleMatch 'event=read-delay' | ForEach-Object { $_.Line }) $requestedDelay
        if ($ack -and $ack.Status -eq 'FAIL') { Add-RunnerLine 'FAIL' 'No page read delay without -S1ColdReadDelayMs' $ack.Detail }
        elseif ($ack) { Add-RunnerLine 'NOTE' $ack.Detail }
    }
    elseif ($requestedDelay -gt 0) { Add-RunnerLine 'NOTE' "S1 cold read delay $requestedDelay ms requested; acknowledgement not checked (the run's LogOutput.log copy is missing)" }
    # Unity log (-logFile): exceptions with a Byzantine frame (BepInEx keeps Unity log lines out of LogOutput.log).
    $unityLog = Join-Path $runDir 'unity.log'
    if (Test-Path -LiteralPath $unityLog) {
        $ex = Find-UnityExceptions @(Get-Content -LiteralPath $unityLog)
        if ($ex.Count) { Set-Content -LiteralPath (Join-Path $runDir 'unity-exceptions.txt') -Value (@($ex | ForEach-Object { "--- unity.log line $($_.Line)`n$($_.Text)" }) -join "`n") -Encoding utf8 }
        Add-RunnerLine $(if ($ex.Count -eq 0) { 'PASS' } else { 'FAIL' }) 'No exception with a Byzantine frame in unity.log' $(if ($ex.Count) { "$($ex.Count) block(s) (unity-exceptions.txt); first at line $($ex[0].Line): $(($ex[0].Text -split "`n")[0])" } else { 'scanned the whole player log of the run' })
    }
    elseif ($ctx.Launched) { Add-RunnerLine 'FAIL' 'No exception with a Byzantine frame in unity.log' 'unity.log missing (the game wrote no player log)' }
    if ($ctx.Contains('GraphicsStartup') -and $ctx.GraphicsStartup -and $ctx.Launched) {
        try {
        $graphicsErrors = @()
        foreach ($logPath in @($runLogOut, $unityLog)) {
            if (Test-Path -LiteralPath $logPath) {
                $graphicsErrors += @(Select-String -LiteralPath $logPath -Pattern '^\[(Error|Fatal)\s*:\s*UU-ImGUI API\]' | Select-Object -First 20 | ForEach-Object { $_.Line })
            }
        }
        Add-RunnerLine $(if ($graphicsErrors.Count) { 'FAIL' } else { 'PASS' }) 'No UU graphics Error/Fatal during G0' "$($graphicsErrors.Count) captured line(s) after full process exit; no exception suppression"
        $allUnityExceptions = if (Test-Path -LiteralPath $unityLog) { @(Find-UnityExceptions @(Get-Content -LiteralPath $unityLog) '.') } else { @() }
        Add-RunnerLine $(if ($allUnityExceptions.Count) { 'FAIL' } else { 'PASS' }) 'No Unity exception block during G0' "$($allUnityExceptions.Count) block(s); all-source graphics startup review, separate from the existing Byzantine-only check"
        $nativeFiles = @()
        $ownedDumpRoot = Join-Path $runDir 'crashdumps'
        if (Test-Path -LiteralPath $ownedDumpRoot) { $nativeFiles = @(Get-ChildItem -LiteralPath $ownedDumpRoot -File) }
        $reportStates = @()
        foreach ($report in @($nativeFiles | Where-Object { $_.Extension -in @('.log', '.txt') })) {
            $text = if ($report.Length -le 8MB) { [IO.File]::ReadAllText($report.FullName) } else { '' }
            # SE log/dump timestamps differ. Associate only the exact published basename, never by extension.
            $published = @($text -split '\r?\n' | Where-Object { $_.StartsWith('Minidump: ', [StringComparison]::Ordinal) })
            $dumpPath = $null
            if ($published.Count -eq 1) {
                $leaf = [IO.Path]::GetFileName($published[0].Substring('Minidump: '.Length).Trim().Trim('"'))
                if ($leaf -match '^[A-Za-z0-9_.-]+\.dmp$') { $dumpPath = Join-Path $ownedDumpRoot $leaf }
            }
            $prefix = $null; $dumpLength = 0L
            if ($dumpPath -and (Test-Path -LiteralPath $dumpPath)) {
                $stream = [IO.File]::OpenRead($dumpPath)
                try {
                    $dumpLength = $stream.Length
                    $prefix = [byte[]]::new([int][Math]::Min(65536L, $dumpLength))
                    $read = 0
                    while ($read -lt $prefix.Length) { $n = $stream.Read($prefix, $read, $prefix.Length - $read); if ($n -eq 0) { break }; $read += $n }
                    if ($read -ne $prefix.Length) { $prefix = $null }
                } finally { $stream.Dispose() }
            }
            $state = Get-NativeCrashCompletion $text $prefix $dumpLength
            $reportStates += [ordered]@{ File = $report.Name; Bytes = $report.Length; CompleteText = $state.CompleteText; DumpState = $state.DumpState; TextReadCapped = $report.Length -gt 8MB }
        }
        Add-RunnerLine $(if ($nativeFiles.Count) { 'NOTE' } else { 'PASS' }) 'Native diagnostic artifacts recorded after G0' "$($nativeFiles.Count) owned artifact(s); handled first-chance reports do not imply fatality or end the run; completion states require review in graphics-capture.json"
        Save-JsonAtomic (Join-Path $runDir 'graphics-capture.json') ([ordered]@{
            Schema = 'byz-private-graphics-startup-capture/1'; Mode = $ctx.LaunchMode; Arguments = $ctx.LaunchArguments
            PrivateDesktop = $ctx.PrivateDesktop; InstalledSelfTestSha256 = $ctx.InstalledPluginSha
            InstalledDependencyHashes = 'before/hashes.txt'; DriverEvidence = 'result.jsonl'; GraphicsErrors = $graphicsErrors
            UnityExceptionBlocks = $allUnityExceptions; NativeReportReviewRequired = $nativeFiles.Count -gt 0
            NativeArtifacts = @($nativeFiles | ForEach-Object { [ordered]@{ Name = $_.Name; Bytes = $_.Length } }); NativeReports = $reportStates
            PixelsVerified = $false; PresentCompletionVerified = $false
        })
        } catch { Add-RunnerLine 'FAIL' 'G0 post-run capture review' $_.Exception.Message }
    }
    Add-RunnerLine $(if ($abiAfter.Ok) { 'PASS' } else { 'FAIL' }) 'AbiCheck --native after the run' "before: $(if ($ctx.AbiBefore) { $ctx.AbiBefore } else { 'n/a' }); after: $($abiAfter.Line)"
    if ($ctx.JobCapAdjustment) { Add-RunnerLine 'NOTE' $ctx.JobCapAdjustment }
    $capHit = $ctx.Cap -gt 0 -and $ctx.Peak -ge ($ctx.Cap - 64MB)
    Add-RunnerLine 'NOTE' ("peak job memory {0:N2} GB (committed) of a {1:N1} GB cap; game peak working set {2:N2} GB (physical); job-wide peak working set {3:N2} GB (sum over the job's processes, polled every 250 ms){4}" -f ($ctx.Peak / $gib), ($ctx.Cap / $gib), ([double]$ctx.PeakWs / $gib), ([double]$ctx.PeakJobWs / $gib), $(if ($capHit) { ' - THE CAP WAS PROBABLY HIT (raise -JobMemoryCapGB only when the author is not using the PC)' } else { '' }))
    foreach ($i in @($ctx.Inputs)) { Add-RunnerLine 'NOTE' $i }
    if ($ctx.PageCacheState) { Add-RunnerLine 'NOTE' "page cache before the run (taken before the before-state hash, which then reads every plugin file): $($ctx.PageCacheState)" }
    $ended = if ($ctx.ExitAtUtc) { ConvertTo-UtcDate $ctx.ExitAtUtc } else { (Get-Date).ToUniversalTime() }
    Add-RunnerLine 'NOTE' ("run started {0:o}; game {1:N0} s; scenario {2}; run id {3}; harness sha256 {4}; PERF-02 limit {5} ms" -f (ConvertTo-UtcDate $ctx.StartedAtUtc), $(if ($ctx.LaunchAtUtc) { ($ended - (ConvertTo-UtcDate $ctx.LaunchAtUtc)).TotalSeconds } else { 0 }), $ctx.Scenario, $ctx.RunId, $ctx.PluginSha, $ctx.StallMs)

    $haveResult = $resultSnapshot.Available
    $driver = if ($haveResult) { $resultSnapshot.Lines } else { @('FAIL', "FAIL the driver wrote no readable result file ($($resultSnapshot.Unavailable))") }
    $head = Get-OverallVerdict @($ctx.Runner) $driver $haveResult ([string]$ctx.MemoryFloor)
    $overall = @("OVERALL $head") + $ctx.Runner + @('', '--- driver (result.txt) ---') + $driver
    Set-Content -LiteralPath (Join-Path $runDir 'overall.txt') -Value $overall -Encoding utf8
    $done = $ctx.StepsSkipped.Count -eq 0 -and (-not $ctx.Token -or $ctx.LockReleased) -and -not (Test-Path -LiteralPath $testPlugin)
    Save-State $(if ($done) { 'done' } else { $ctx.Phase })
    Say "OVERALL $head"
    Say "Evidence: $runDir"
    Say "Summary:  py -3 -I `"$(Join-Path $PSScriptRoot 'summarize.py')`" `"$runDir`""
    return (Get-VerdictExitCode $head)
}

function New-Context([string]$run, [string]$runId) {
    return [ordered]@{
        Schema = 'byz-selftest-runner/1'; RunId = $runId; Run = $run; Scenario = $Scenario; StallMs = $StallMs; Session = $Session
        GraphicsStartup = [bool]$GraphicsStartup; LaunchMode = $(if ($GraphicsStartup) { 'G0-private-desktop-graphics-startup' } else { 'batch' }); LaunchArguments = $null; PrivateDesktop = $null
        PaidRecruitment = $S5PaidRecruitment; PaidRecruitmentSpecSha = $paidSpecSha
        M1Baseline = [bool]$M1Baseline
        S2CadenceObserver = [bool]$S2CadenceObserver; S2CadenceRun = $(if ($S2CadenceObserver) { $runId } else { $null })
        S1DdsBodyPreflight = [bool]$S1DdsBodyPreflight; S1DdsBodyRun = $(if ($S1DdsBodyPreflight) { $runId } else { $null })
        S1DdsFactoryProfile = [bool]$S1DdsFactoryProfile; S1DdsFactoryRun = $(if ($S1DdsFactoryProfile) { $runId } else { $null })
        S3PrepareOnly = [bool]$S3PrepareOnly; S3PrepareRun = $(if ($S3PrepareOnly) { $runId } else { $null })
        S3StorageSnapshot = [bool]$S3StorageSnapshot; S3StorageSnapshotRun = $(if ($S3StorageSnapshot) { $runId } else { $null })
        S1ColdReadDelayMs = $S1ColdReadDelayMs; PageCacheState = $null; JobCapAdjustment = $null
        LockSession = "$Session ($runId)"; Token = $null; LockReleased = $false; LockReleaseDetail = ''
        RunnerPid = $PID; RunnerStartTicks = (Get-Process -Id $PID).StartTime.ToUniversalTime().Ticks
        Phase = 'starting'; PhaseLog = @(); HeartbeatUtc = $null; StartedAtUtc = (Get-Date).ToUniversalTime().ToString('o')
        Installed = $false; Launched = $false; LaunchAtUtc = $null; ExitAtUtc = $null; GamePid = 0; GameExitCode = $null; EndReason = 'not launched'
        WindowHits = 0; PrivateWindows = @(); Foreign = $null; ForeignAtRestore = $null; Peak = [UInt64]0; PeakWs = [UInt64]0; PeakJobWs = [UInt64]0; Cap = [UInt64]0
        MemoryFloor = $null; PreLaunchMemoryAdmission = $null; PreparationEntryRunnerProcess = $runnerPreparationEntry; Inputs = @()
        PluginSha = $null; InstalledPluginSha = $null; AbiBefore = $null; ArchivedTo = $null; Recovery = $false; RecoveredFromPhase = $null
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
    foreach ($k in @('PhaseLog', 'PrivateWindows', 'StepsDone', 'StepFailures', 'StepsSkipped', 'RestoreActions', 'Outside', 'OutsideRels', 'CrashOwn', 'CrashOther', 'CrashRestored', 'CrashFailed', 'HashDiff', 'ListDiff', 'Runner', 'Inputs')) { $ctx[$k] = @($ctx[$k] | Where-Object { $null -ne $_ }) }
    $Scenario = $ctx.Scenario
    $refuse = @()
    if ($ctx.Phase -eq 'done') { $refuse += "the run is already done (phase 'done')" }
    $holder = Get-Process -Id ([int]$ctx.RunnerPid) -ErrorAction SilentlyContinue
    if ($holder -and $holder.StartTime.ToUniversalTime().Ticks -eq [long]$ctx.RunnerStartTicks) { $refuse += "its runner (PID $($ctx.RunnerPid)) is still running" }
    $foreign = Get-ForeignGames
    if ($foreign.Count) { $refuse += "a Stronghold process is running (PID $(($foreign | ForEach-Object Id) -join ', ')): close it first; nothing is touched while it runs" }
    $lock = if (Test-Path -LiteralPath $lockFile) { Get-Content -LiteralPath $lockFile -Raw | ConvertFrom-Json } else { $null }
    if ($lock -and $lock.session -ne $ctx.LockSession) { $refuse += "the install lock is held by another session: $($lock.session) since $($lock.since)" }
    if (-not $refuse.Count) {
        $runnerLock = Enter-RunnerLock $runnerLockPath ([ordered]@{ role = 'recover'; scenario = $Scenario; gamePath = $GamePath; evidenceRoot = $EvidenceRoot; run = $runDir }) $runDir
        if (-not $runnerLock.Ok) { $refuse += $runnerLock.Detail }
    }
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
    $recoverCode = @(Write-Verdict)[-1]
    Exit-RunnerLock $runnerLock
    exit $recoverCode
}

# ============================================================================ preflight
$pre = New-Object System.Collections.Generic.List[object]
function Pre([string]$name, [bool]$ok, [string]$detail, [switch]$Info) {
    $status = if ($ok) { 'PASS' } elseif ($Info) { 'NOTE' } else { 'REFUSE' }
    $script:pre.Add([pscustomobject]@{ Status = $status; Name = $name; Detail = $detail })
}

# Machine-wide runner lock, before every other check: a real run (also a detached child) holds it from here until after
# its restore and verdict; a dry run or a -Detach parent only probes it and writes nothing.
if (-not $DryRun -and -not $Detach) {
    $runnerLock = Enter-RunnerLock $runnerLockPath ([ordered]@{ role = 'run'; scenario = $Scenario; gamePath = $GamePath; evidenceRoot = $EvidenceRoot; run = $runFromParent })
    Pre 'No other self-test runner on this PC' $runnerLock.Ok $runnerLock.Detail
}
else {
    $runnerProbe = Test-RunnerLock $runnerLockPath
    Pre 'No other self-test runner on this PC' $runnerProbe.Free $runnerProbe.Detail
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
$commitAvail = if ('HiddenDesktopProcess' -as [type]) { [HiddenDesktopProcess]::AvailableCommitBytes() } else { [UInt64]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory * 1KB) }
$commitLimit = if ('HiddenDesktopProcess' -as [type]) { [HiddenDesktopProcess]::CommitLimitBytes() } else { [UInt64]((Get-CimInstance Win32_OperatingSystem).TotalVirtualMemorySize * 1KB) }
$memNeed = $null; $physicalAdmission = $null; $physicalParameterError = $null
try {
    $memNeed = Get-ScenarioMemoryNeed $Scenario $MinJobMemoryGB $MinWorkingSetGB ([bool]$GraphicsStartup) ([bool]$S3RetainedCargo)
    $physicalAdmission = Get-PhysicalMemoryAdmission $availBytes $memNeed $RamFloorGB $RamKillFloorGB
} catch { $physicalParameterError = $_.Exception.Message }
$cap = Get-JobMemoryCap $commitAvail $CommitMarginGB $JobMemoryCapGB $JobMemoryMaxGB
$safety = @(Test-SafetyParameters $RamKillFloorGB $CommitKillFloorGB $CommitMarginGB $JobMemoryMaxGB $JobMemoryCapGB)
Pre 'Memory safety parameters' ($safety.Count -eq 0) $(if ($safety.Count) { ($safety -join '; ') + ' (kill floors and the commit margin must be at least 2 GB; an explicit -JobMemoryCapGB at most -JobMemoryMaxGB)' } else { "-RamKillFloorGB $RamKillFloorGB, -CommitKillFloorGB $CommitKillFloorGB, -CommitMarginGB $CommitMarginGB, -JobMemoryMaxGB $JobMemoryMaxGB, -JobMemoryCapGB $(if ($JobMemoryCapGB -gt 0) { $JobMemoryCapGB } else { '0 (sized from the commit headroom)' })" })
Pre 'Available physical RAM (resident capacity)' ($null -ne $physicalAdmission -and $physicalAdmission.Ok) $(if ($physicalParameterError) { $physicalParameterError } else { "{0} profile: available {1:N2} GiB of {2:N2}; requires {3:N2} GiB = resident budget {4:N2} + reserve {5:N2}; shortfall {6:N2} GiB. Basis: {7}. Available includes reusable standby memory. Runtime kill floors unchanged: physical {8} / commit {9} GiB (100 ms native watchdog and 250 ms runner)." -f $physicalAdmission.Profile, $physicalAdmission.AvailableGB, ($totalBytes / $gib), $physicalAdmission.RequiredGB, $physicalAdmission.WorkingSetGB, $physicalAdmission.ReserveGB, $physicalAdmission.ShortfallGB, $physicalAdmission.Basis, $RamKillFloorGB, $CommitKillFloorGB })
$capFits = ($cap / $gib) -ge $memNeed.JobGB -and ($JobMemoryCapGB -le 0 -or $cap -le ($commitAvail - $CommitMarginGB * 1GB))   # an explicit cap must also fit in the headroom
Pre 'Available system commitment (job cap)' ($null -ne $memNeed -and $capFits) ("commit headroom {0:N1} GiB of a {1:N1} GiB commit limit; job commit cap {2:N1} GiB ({3}); scenario {4} needs {5} GiB. Commitment is distinct from resident RAM; cap plus margin must fit the commitment headroom." -f ($commitAvail / $gib), ($commitLimit / $gib), ($cap / $gib), $(if ($JobMemoryCapGB -gt 0) { 'set explicitly' } else { "headroom - $CommitMarginGB GiB margin, at most $JobMemoryMaxGB GiB" }), $Scenario, $memNeed.JobGB)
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
# Verdict inputs copied into the run folder: a real run uses committed versions only (review 2026-10-13: they failed
# open). A missing file fails closed (every Error/Fatal line counts; every S2 target SKIP), so it is only a NOTE.
$runInputs = @([pscustomobject]@{ Name = 'Known-issue list'; Rel = 'tools/selftest/known_issues.json'; As = 'known-issues.json'
        Use = 'a listed Error/Fatal line is reported KNOWN <row> and does not fail the run'; Missing = 'every Byzantine Error/Fatal line fails the run' })
if ($Scenario -eq 'S3' -and $S3Stage -eq 'Full') {
    $runInputs += [pscustomobject]@{ Name = 'S3 fixture map'; Rel = 'tools/selftest/s3_fixture/S3 Free Build Fixture.map'; As = 's3-map\S3 Free Build Fixture.map'
        Use = 'S3 Full loads it as a user map by the stock Free Build route and reuses its player-1 Keep (the harness checks its pinned SHA-256)'; Missing = 'S3 Full refuses before the map load' }
}
if ($Scenario -eq 'S2') {
    $runInputs += [pscustomobject]@{ Name = 'S2 target table'; Rel = 'tools/selftest/s2_speed_targets.json'; As = 's2-speed-targets.json'
        Use = 'unconfirmed targets are SKIP (INCOMPLETE)'; Missing = 'every S2 target would be SKIP' }
}
if ($Scenario -eq 'S5') {
    $runInputs += [pscustomobject]@{ Name = 'S5 stress plan'; Rel = 'tools/selftest/s5_stress_plan.json'; As = 's5-stress-plan.json'
        Use = 'steps, map candidates, unit mix, windows and soft floors (the driver refuses an invalid plan: S5 FAIL)'; Missing = 'S5 refuses to start' }
    $s5PlanSha256 = $null
    $admittedS5Plan = $null
    $s5Problems = @(Test-S5Plan (Join-Path $repo 'tools/selftest/s5_stress_plan.json') $S5Opponents $RamKillFloorGB $CommitKillFloorGB $S5MaxUnits ([ref]$s5PlanSha256) ([ref]$admittedS5Plan))
    Pre 'S5 plan: lords, steps and soft memory floors' ($s5Problems.Count -eq 0) $(if ($s5Problems.Count) { $s5Problems -join '; ' } else { "-S5Opponents $S5Opponents, -S5MaxUnits $(if ($S5MaxUnits -gt 0) { $S5MaxUnits } else { '0 (every plan step)' }), -S5ExtremeTroops $([bool]$S5ExtremeTroops); the plan's soft floors end a step at least 1 GiB above the runtime kill floors ($RamKillFloorGB GiB RAM / $CommitKillFloorGB GiB commit); every step is admitted in the game only by its memory projection (stopped-by-headroom otherwise)" })
}
if ($Scenario -eq 'H1') {
    foreach ($n in @('CrusaderDEHandicap_Upkeep.toml', 'CrusaderDEHandicap_ProductionCosts.toml', 'CrusaderDEHandicap_Settings.cfg')) {
        $runInputs += [pscustomobject]@{ Name = "H1 Handicap test config $n"; Rel = "tools/selftest/h1_handicap/$n"; As = "h1-configs\$n"
            Use = 'written into BepInEx\config\CrusaderDEHandicap right before the launch (the author''s file goes back after the run)'; Missing = 'H1 refuses before the launch' }
    }
}
if ($S3RetainedCargo) {
    $s3CargoProblems = @(Get-S3CargoPreflightProblems $GamePath $s3CargoDll $pluginSha)
    if (Test-Path -LiteralPath $s3CargoDll -PathType Leaf) { $s3CargoSha = Get-FileSha256 $s3CargoDll }
    # 0.1.43: the cargo world is the stock map The Killing Plains in the game's own Maps folder (pin in S3EconomicContract.cs).
    $s3CargoMapProblem = Get-S3CargoMapProblem $GamePath (Get-S3CargoMapPin (Join-Path $repo 'runtime/selftest/src/S3EconomicContract.cs'))
    Pre 'S3 cargo world: the stock map The Killing Plains with the pinned SHA-256' (-not $s3CargoMapProblem) $(if ($s3CargoMapProblem) { $s3CargoMapProblem } else { "StreamingAssets\Maps\The Killing Plains.map matches S3EconomicContract.CargoSkirmishMapSha256 (started by the stock RestartSkirmishGame route as S5)" })
    Pre 'S3 cargo: #170 fixture built against this harness and the installed APIShared; ByzantineArmorerUI absent' ($s3CargoProblems.Count -eq 0) $(if ($s3CargoProblems.Count) { $s3CargoProblems -join '; ' } else { "$s3CargoDll (sha256 $s3CargoSha)" })
    if ($s3CargoSha) {
        $cargoProv = Test-BuildProvenance $repo $s3CargoDll 'runtime/selftest-s3cargo'
        if ($cargoProv.Ok) { Pre 'S3 cargo fixture built from committed source' $true $cargoProv.Detail }
        elseif ($AllowUncommittedBuild) { Pre 'S3 cargo fixture built from committed source' $false ("-AllowUncommittedBuild: " + $cargoProv.Detail) -Info }
        else { Pre 'S3 cargo fixture built from committed source' $false ($cargoProv.Detail + ' (AGENTS.md rule 3)') }
    }
}
if ($M1Baseline) {
    # 0.1.74: no fixture is installed; the harness checks the loaded APIShared has no MapperStartEvents, the runner the SDK's own hook
    Pre 'M1 baseline: the #204 fixture is not installed (A/B control on the rig''s own stack)' $false 'ByzantineSelfTest.MapperStart.dll is neither required nor copied; the harness and the post-run lines check the stack' -Info
}
if ($Scenario -in @('M1', 'M2') -and -not $M1Baseline) {
    $mapperProblems = @(Get-MapperFixtureProblems $GamePath $mapperDll $pluginSha)
    if (Test-Path -LiteralPath $mapperDll -PathType Leaf) { $mapperSha = Get-FileSha256 $mapperDll }
    Pre 'M1/M2: #204 fixture built against this harness, the installed APIShared and the installed ByzantineSdk' ($mapperProblems.Count -eq 0) $(if ($mapperProblems.Count) { $mapperProblems -join '; ' } else { "$mapperDll (sha256 $mapperSha)" })
    if ($mapperSha) {
        $mapperProv = Test-BuildProvenance $repo $mapperDll 'runtime/selftest-mapperstart'
        if ($mapperProv.Ok) { Pre 'M1/M2 fixture built from committed source' $true $mapperProv.Detail }
        elseif ($AllowUncommittedBuild) { Pre 'M1/M2 fixture built from committed source' $false ("-AllowUncommittedBuild: " + $mapperProv.Detail) -Info }
        else { Pre 'M1/M2 fixture built from committed source' $false ($mapperProv.Detail + ' (AGENTS.md rule 3)') }
    }
}
if ($Scenario -eq 'M1') {
    $m1MapProblem = Get-S3CargoMapProblem $GamePath (Get-S3CargoMapPin (Join-Path $repo 'runtime/selftest/src/S3EconomicContract.cs'))
    Pre 'M1 skirmish world: the stock map The Killing Plains with the pinned SHA-256' (-not $m1MapProblem) $(if ($m1MapProblem) { $m1MapProblem } else { 'StreamingAssets\Maps\The Killing Plains.map matches S3EconomicContract.CargoSkirmishMapSha256' })
}
if ($Scenario -eq 'L1') {
    $lfProblem = Get-LandscapeFixtureProblem $GamePath
    Pre 'L1: Landscape Framework 0.3.10+ editor self-test installed (leaves the exit to the runner)' (-not $lfProblem) $(if ($lfProblem) { $lfProblem } else { 'BepInEx\plugins\LandscapeFramework\LandscapeFramework.Game.dll carries the LF_TEST refusal line added with the no-quit switch' })
}
if ($Scenario -eq 'N1') {
    $navalProblem = Get-NavalFixtureProblem $GamePath
    Pre 'N1: ByzantineNaval with the 0.2.9.4 movement fixture installed' (-not $navalProblem) $(if ($navalProblem) { $navalProblem } else { 'BepInEx\plugins\ByzantineNaval\ByzantineNaval.dll carries the SPEECH-SHIP-ORDER verdict line' })
}
if ($Scenario -eq 'H1') {
    $hcProblems = @(Get-HandicapProblems $GamePath $handicapDriverDll)
    if (Test-Path -LiteralPath $handicapDriverDll -PathType Leaf) { $handicapDriverSha = Get-FileSha256 $handicapDriverDll }
    Pre 'H1: Crusader DE Handicap 1.3.6+ installed, its self-test driver present, the Crusader DE Tweaker absent' ($hcProblems.Count -eq 0) $(if ($hcProblems.Count) { $hcProblems -join '; ' } else { "Handicap $(Get-InstalledPluginVersion $GamePath 'CrusaderDEHandicap'); driver $handicapDriverDll (sha256 $handicapDriverSha)$(if ($HandicapApiSharedLifecycle) { '; UseApiSharedLifecycle = true for this run' })" })
    if ($handicapDriverSha) {
        if (Test-Path -LiteralPath $AbiCheckDll) {
            $o = @(& dotnet $AbiCheckDll --game $GamePath --plugin $handicapDriverDll --only ([IO.Path]::GetFileNameWithoutExtension($handicapDriverDll)) 2>&1 | ForEach-Object { "$_" })
            $r = Read-AbiCheckResult $o $LASTEXITCODE
            Pre 'H1: the Handicap driver links against the installed SE and game (AbiCheck --plugin)' $r.Ok $r.Line
        }
        $hcTop = @(& git --no-optional-locks -C (Split-Path -Parent $handicapDriverDll) rev-parse --show-toplevel 2>$null)
        $hcSource = if ($LASTEXITCODE -eq 0 -and $hcTop.Count) {
            $hcHead = @(& git --no-optional-locks -C $hcTop[0] log -1 --format='%h %cs' -- tests/CrusaderDEHandicap.SelfTest 2>$null)
            $hcDirty = @(& git --no-optional-locks -C $hcTop[0] status --porcelain -- tests/CrusaderDEHandicap.SelfTest 2>$null)
            "$($hcTop[0]): tests/CrusaderDEHandicap.SelfTest last changed in $(if ($hcHead.Count) { $hcHead[0] } else { 'unknown' }), $(if ($hcDirty.Count) { "uncommitted changes: $($hcDirty -join '; ')" } else { 'clean' }); DLL written $((Get-Item -LiteralPath $handicapDriverDll).LastWriteTime.ToString('yyyy-MM-dd HH:mm'))"
        } else { 'not inside a git checkout' }
        Pre 'H1: Handicap driver source (the companion''s own build; recorded, not gated)' $true $hcSource -Info
    }
}
if ($Scenario -eq 'T1') {
    $cdtProblems = @(Get-TweakerProblems $GamePath $TweakerOnly ([bool]$TweakerQuick) $TweakerGameActionHook)
    Pre 'T1: Crusader DE Tweaker installed with its -cdt-selftest and its four config files' ($cdtProblems.Count -eq 0) $(if ($cdtProblems.Count) { $cdtProblems -join '; ' } else { "Tweaker $(Get-InstalledPluginVersion $GamePath 'CrusaderDETweaker'); $(if ($TweakerOnly) { "-cdt-selftest-only $TweakerOnly$(if ($TweakerGameActionHook) { ", [Compatibility] GameActionHook = $TweakerGameActionHook, Knight MaxCount 5" })" } elseif ($TweakerQuick) { '-cdt-selftest-quick' } else { 'full run' }); test values from crusader-de-tweaker v2.11.3 scripts/test_headless.ps1" })
}
if ($paidSpecRel) {
    $st = Test-InputCommitted $repo $paidSpecRel
    Pre 'S5 paid recruitment spec committed' $st.Ok "$($st.Detail); admitted sha256 $paidSpecSha"
    try {
        if ($null -eq $admittedS5Plan) { throw 'The S5 stress plan was not admitted.' }
        $s5PaidPlan = $admittedS5Plan
        $stepOk = 2000 -in $s5PaidPlan['steps']
        $reloadOk = $S5PaidRecruitment -ne 'Reload' -or 2000 -in $s5PaidPlan['save_load_after_steps']
        Pre 'S5 paid recruitment step and stock reload' ($stepOk -and $reloadOk) "stock 2000 step $stepOk; selected $S5PaidRecruitment role and native reload schedule $reloadOk"
    }
    catch { Pre 'S5 paid recruitment step and stock reload' $false $_.Exception.Message }
}
foreach ($in in $runInputs) {
    $full = Join-Path $repo $in.Rel
    $st = Test-InputCommitted $repo $in.Rel
    if ($st.State -eq 'missing') { Pre $in.Name $false "$full missing: $($in.Missing)" -Info; continue }
    $d = "$full sha256 $(Get-FileSha256 $full) ($($st.Detail)); copied into the run folder as $($in.As); $($in.Use)"
    if ($st.Ok) { Pre $in.Name $true $d }
    elseif ($AllowUncommittedInputs) { Pre $in.Name $false ("-AllowUncommittedInputs: " + $d) -Info }
    else { Pre $in.Name $false ($d + ' (a verdict input must be committed; -AllowUncommittedInputs only while developing the list itself)') }
}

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
    "Install: create $testPlugin with ByzantineSelfTest.dll (sha256 $(if ($pluginSha) { $pluginSha } else { 'n/a' })) and info.json$(if ($S3RetainedCargo) { " plus the #170 fixture ByzantineSelfTest.S3Cargo.dll (sha256 $(if ($s3CargoSha) { $s3CargoSha } else { 'n/a' }))" })",
    "S3 stage: $(if ($Scenario -eq 'S3') { "$S3Stage$(if ($S3RetainedCargo) { ' + retained cargo (#170): select, issue, stock demolish, checkpoint save, reload, credits, final save; saves in <run>\s3-saves\ (never the game''s Saves folder); after the game the runner reads both saves'' Workshop rows (tools\selftest\s3cargo_archive.py)' }); child BYZ_SELFTEST_S3_FULL_RUN $(if ($S3Stage -eq 'Full') { '= exact run id' } else { 'removed' }), BYZ_SELFTEST_S3_CARGO_RUN $(if ($S3RetainedCargo) { '= exact run id' } else { 'removed' })" } else { 'not S3; both S3 tokens removed from the child environment' })",
    $(if ($Scenario -eq 'S5') { "Run folder input: tools\selftest\s5_stress_plan.json -> <run>\s5-stress-plan.json and tools\selftest\known_issues.json -> <run>\known-issues.json (the game reads them there); S5 writes its saves into <run>\s5-saves\ (never the game's Saves folder, which the runner still compares) and <run>\s5-result.json; their commit state is checked again at the copy (REFUSED when uncommitted$(if ($AllowUncommittedInputs) { ', allowed here by -AllowUncommittedInputs' })) and each copy's sha256 and state is a NOTE in overall.txt" }
      elseif ($Scenario -eq 'S2') { "Run folder input: tools\selftest\s2_speed_targets.json -> <run>\s2-speed-targets.json and tools\selftest\known_issues.json -> <run>\known-issues.json (the game reads them there; nothing else is written); their commit state is checked again at the copy (REFUSED when uncommitted$(if ($AllowUncommittedInputs) { ', allowed here by -AllowUncommittedInputs' })) and each copy's sha256 and state is a NOTE in overall.txt" } else { "Run folder input: tools\selftest\known_issues.json -> <run>\known-issues.json (the game reads it there; nothing else is written); its commit state is checked again at the copy (REFUSED when uncommitted$(if ($AllowUncommittedInputs) { ', allowed here by -AllowUncommittedInputs' })) and the copy's sha256 and state is a NOTE in overall.txt" }),
    $(if ($Scenario -eq 'H1') { "H1 (0.1.66): install the Handicap self-test driver $handicapDriverDll (sha256 $handicapDriverSha) into $testPlugin; after the before-copies write the three tools\selftest\h1_handicap files (from the run folder copies) into BepInEx\config\CrusaderDEHandicap$(if ($HandicapApiSharedLifecycle) { ' with UseApiSharedLifecycle = true' }); launch with -hc-selftest <run>\hc-result.txt; afterwards the author's files back from their before-copies, #9 (the Upkeep file with a syntax error not rewritten)" } elseif ($Scenario -eq 'T1') { "T1 (0.1.66): after the before-copies apply the Tweaker's test values to its four files in BepInEx\config\CrusaderDETweaker; launch with -cdt-selftest <run>\cdt-result.txt$(if ($TweakerOnly) { " -cdt-selftest-only $TweakerOnly" })$(if ($TweakerQuick) { ' -cdt-selftest-quick' }); afterwards the author's files back from their before-copies" } else { 'Companion self-test (H1/T1): not this scenario' }),
    "Right before the launch: before-copies (config/**, cache/**, diagnostics/**, small text files of plugins/**, game-root and BepInEx top-level files <= 8 MB, LogOutput.log, abi-guard.txt, the web view's <data>/Plugins/x86_64/VuplexWebViewChromium/**/*.log <= 64 MB); hard links of every crash dump; user-folder top-level copies; Saves listing; launch listings",
    "Launch on a private desktop (job: kill on close, no WER dialog, memory cap $([Math]::Round($cap / $gib, 1)) GB, native memory watchdog every 100 ms (available RAM < $RamKillFloorGB GB or commit headroom < $CommitKillFloorGB GB ends the job), below-normal priority; graphics startup $([bool]$GraphicsStartup)): `"$exe`" $launchFlags -byz-selftest `"$runPlan`" -byz-run <run id> -byz-scenario $Scenario$scenarioArgsText$(Get-NavalFixtureArguments $Scenario $runPlan)$(Get-LandscapeFixtureArguments $Scenario $runPlan) -byz-deadline $driverDeadline -byz-stall-ms $StallMs -logFile `"$runPlan\unity.log`"",
    "Child environment only: SteamAppId=3024040 SteamGameId=3024040 BYZ_SELFTEST_RUN=<run id>",
    "S2 cadence observer: $([bool]$S2CadenceObserver); child BYZ_SELFTEST_S2_CADENCE_RUN $(if ($S2CadenceObserver) { '= exact generated run id (batch S2 only)' } else { 'explicitly removed, including any inherited value' }); the parent environment is unchanged",
    "S1 DDS body preflight: $([bool]$S1DdsBodyPreflight); child BYZ_SELFTEST_S1_DDS_BODY_RUN $(if ($S1DdsBodyPreflight) { '= exact generated run id (batch S1 only)' } else { 'explicitly removed, including any inherited value' }); metadata only, no Hook construction/application or target invocation",
    "S1 cold read delay: $(if ($S1ColdReadDelayMs -gt 0) { "$S1ColdReadDelayMs ms; child BYZ_SELFTEST_READ_DELAY_MS = $S1ColdReadDelayMs (batch S1 only; the page loader's event=read-delay row is reported as a NOTE)" } else { 'off; child BYZ_SELFTEST_READ_DELAY_MS explicitly removed, including any inherited value' })",
    $(if ($Scenario -in @('S1', 'S5')) { 'Page cache label: system uptime and the Byzantine page files'' newest last access (metadata only) -> <run>\page-cache-state.json and a NOTE in overall.txt, taken before the before-state hash' } else { 'Page cache label: not recorded (S1 and S5 only)' }),
    "S1 DDS factory profiling: $([bool]$S1DdsFactoryProfile); child BYZ_SELFTEST_DDS_PHASE_RUN $(if ($S1DdsFactoryProfile) { '= exact generated run id (batch S1 only)' } else { 'explicitly removed, including any inherited value' }); independent of metadata-only preflight; the parent environment is unchanged",
    "Watch every 250 ms: user-desktop windows of the job and its descendants, MainWindowHandle, foreign '$processName' process, available RAM < $RamKillFloorGB GB, commit headroom < $CommitKillFloorGB GB (a memory-floor kill is an environment abort: INCOMPLETE), timeout $TimeoutSeconds s; peak job memory, game and job-wide working sets; end the run 60 s after the driver's END line; await the exit on the process handle; exit listings",
    "APIShared data folder (0.1.69): $(Get-SharedDataDir) listed with before-copies of its small files right before the launch and at exit; afterwards run-created files move to <run>\apishared-created and changed ones come back from their before-copies (only changes inside the game's lifetime; empty folders stay)",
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
    Exit-RunnerLock $runnerLock
    exit 3
}

# ============================================================================ -Detach: the real run in a hidden, separate process
if ($Detach) {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $runDir = Join-Path $EvidenceRoot "run-$stamp"
    New-Item -ItemType Directory -Path $runDir -Force | Out-Null
    $params = [ordered]@{}
    foreach ($k in $PSBoundParameters.Keys) { if ($k -notin @('Detach', 'DryRun', 'DetachedArgs', 'Recover')) { $v = $PSBoundParameters[$k]; $params[$k] = if ($v -is [switch]) { [bool]$v } else { $v } } }
    # Preserve the selected observer choice explicitly, including its default-off value.
    $params['S2CadenceObserver'] = [bool]$S2CadenceObserver
    $params['S1DdsBodyPreflight'] = [bool]$S1DdsBodyPreflight
    $params['S1DdsFactoryProfile'] = [bool]$S1DdsFactoryProfile
    $params['S1ColdReadDelayMs'] = $S1ColdReadDelayMs
    $params['S3PrepareOnly'] = [bool]$S3PrepareOnly
    $params['S3StorageSnapshot'] = [bool]$S3StorageSnapshot
    $params['S3Stage'] = $S3Stage
    $params['S3RetainedCargo'] = [bool]$S3RetainedCargo
    $params['S3CargoDemolishFaded'] = [bool]$S3CargoDemolishFaded
    $params['S3CargoNoReload'] = [bool]$S3CargoNoReload
    $params['S3CargoVanilla'] = [bool]$S3CargoVanilla
    $params['L1AcceptedCells'] = [bool]$L1AcceptedCells
    $params['HandicapApiSharedLifecycle'] = [bool]$HandicapApiSharedLifecycle
    $params['TweakerQuick'] = [bool]$TweakerQuick
    $params['S5ExtremeTroops'] = [bool]$S5ExtremeTroops
    $params['NavalReachabilityCensus'] = [bool]$NavalReachabilityCensus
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
Update-RunnerLock $runnerLock 'run' $run
if ($runFromParent) { try { Start-Transcript -LiteralPath (Join-Path $run 'transcript.txt') -Append | Out-Null } catch { } }
$beforeDir = Join-Path $run 'before'
$filesDir = Join-Path $beforeDir 'files'
$result = Join-Path $run 'result.txt'
New-Item -ItemType Directory -Path $beforeDir, $filesDir -Force | Out-Null
Set-Content -LiteralPath (Join-Path $run 'preflight.txt') -Value (($pre | ForEach-Object { "$($_.Status) $($_.Name): $($_.Detail)" }) + '' + $plan) -Encoding utf8
$ctx = New-Context $run $runId
$ctx.PluginSha = $pluginSha; $ctx.AbiBefore = $abiBefore.Line; $ctx.Cap = $cap
$ctx.S3Stage = $(if ($Scenario -eq 'S3') { $S3Stage } else { $null }); $ctx.S3RetainedCargo = [bool]$S3RetainedCargo; $ctx.S3CargoFixtureSha = $s3CargoSha
$ctx.NavalReachabilityCensus = [bool]$NavalReachabilityCensus
$ctx.S3CargoDemolishFaded = [bool]$S3CargoDemolishFaded
$ctx.S3CargoNoReload = [bool]$S3CargoNoReload
$ctx.L1AcceptedCells = [bool]$L1AcceptedCells
$ctx.HandicapDriverSha = $handicapDriverSha; $ctx.HandicapApiSharedLifecycle = [bool]$HandicapApiSharedLifecycle
$ctx.TweakerOnly = $TweakerOnly; $ctx.TweakerQuick = [bool]$TweakerQuick; $ctx.TweakerGameActionHook = $TweakerGameActionHook
$ctx.CompanionWrites = @(); $ctx.CompanionRestore = @()
$script:windowEndUtc = $null
Say "Run $runId, scenario $Scenario, folder $run, runner PID $PID"
Save-State 'starting'

# ---- verdict inputs into the run folder (after the state file exists: a failure here is a REFUSED run with an
# overall.txt, never a detached child that left nothing). Their commit state is checked again at the copy.
function Add-RunInput([string]$rel, [string]$copiedAs, [string]$ifMissing, [scriptblock]$copy) {
    $st = Test-InputCommitted $repo $rel
    if ($st.State -eq 'missing') { $ctx.Inputs += "run input $copiedAs not copied: $rel missing ($ifMissing)"; Say "Run input: $rel missing; $ifMissing"; return }
    if (-not $st.Ok -and -not $AllowUncommittedInputs) { throw "$rel is not committed at the copy ($($st.Detail)); a verdict input must be committed (-AllowUncommittedInputs only while developing it)" }
    $sha = & $copy
    if (-not $sha) { throw "$rel was not copied into the run folder" }
    $ctx.Inputs += "run input $copiedAs sha256 $sha from ${rel}: $(if ($st.Ok) { $st.Detail } else { "UNCOMMITTED, allowed by -AllowUncommittedInputs ($($st.Detail))" })"
    Say "Run input: $copiedAs sha256 $sha in the run folder ($(if ($st.Ok) { 'committed' } else { 'UNCOMMITTED' }))"
}
try {
    if ($Scenario -eq 'S2') { Add-RunInput 'tools/selftest/s2_speed_targets.json' 's2-speed-targets.json' 'every S2 target is SKIP' { Copy-ScenarioInputs $Scenario $PSScriptRoot $run } }
    if ($Scenario -eq 'S5') {
        if (-not $s5PlanSha256) { throw 'The S5 stress plan has no admitted digest.' }
        Add-RunInput 'tools/selftest/s5_stress_plan.json' 's5-stress-plan.json' 'S5 refuses to start' {
            Copy-ScenarioInputs $Scenario $PSScriptRoot $run -ExpectedSha256 $s5PlanSha256
        }
        if (-not (Test-Path -LiteralPath (Join-Path $run 's5-stress-plan.json'))) { throw 'The S5 stress plan was not copied.' }
        if ($paidSpecRel) {
            Add-RunInput $paidSpecRel 's5-paid-recruitment.txt' 'paid role refuses without the pinned spec' {
                $target = Join-Path $run 's5-paid-recruitment.txt'
                Copy-Item -LiteralPath (Join-Path $repo $paidSpecRel) -Destination $target
                Get-FileSha256 $target
            }
            $copiedSpec = Join-Path $run 's5-paid-recruitment.txt'
            if (-not (Test-Path -LiteralPath $copiedSpec -PathType Leaf) -or (Get-FileSha256 $copiedSpec) -cne $paidSpecSha) {
                throw 'The copied S5 paid recruitment role does not match its admitted digest.'
            }
        }
    }
    Add-RunInput 'tools/selftest/known_issues.json' 'known-issues.json' 'every Byzantine Error/Fatal line counts' { Copy-KnownIssues $PSScriptRoot $run }
    if ($Scenario -eq 'S3' -and $S3Stage -eq 'Full') {
        Add-RunInput 'tools/selftest/s3_fixture/S3 Free Build Fixture.map' 's3-map\S3 Free Build Fixture.map' 'S3 Full refuses before the map load' {
            $target = Join-Path $run 's3-map\S3 Free Build Fixture.map'
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
            Copy-Item -LiteralPath (Join-Path $repo 'tools/selftest/s3_fixture/S3 Free Build Fixture.map') -Destination $target
            Get-FileSha256 $target
        }
    }
    if ($Scenario -eq 'H1') {
        foreach ($n in @('CrusaderDEHandicap_Upkeep.toml', 'CrusaderDEHandicap_ProductionCosts.toml', 'CrusaderDEHandicap_Settings.cfg')) {
            Add-RunInput "tools/selftest/h1_handicap/$n" "h1-configs\$n" 'H1 refuses before the launch' {
                $target = Join-Path $run "h1-configs\$n"
                New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
                Copy-Item -LiteralPath (Join-Path $repo "tools/selftest/h1_handicap/$n") -Destination $target
                Get-FileSha256 $target
            }
            if (-not (Test-Path -LiteralPath (Join-Path $run "h1-configs\$n"))) { throw "H1 test config $n was not copied into the run folder." }
        }
    }
    if ($S3PrepareOnly -or $S3StorageSnapshot) {
        Add-RunInput 'tools/selftest/s3_prepare_cohort.txt' 's3-prepare-cohort.txt' 'prepare-only refuses without cohort authority' {
            $target = Join-Path $run 's3-prepare-cohort.txt'
            Copy-Item -LiteralPath (Join-Path $PSScriptRoot 's3_prepare_cohort.txt') -Destination $target
            Get-FileSha256 $target
        }
        if (-not (Test-Path -LiteralPath (Join-Path $run 's3-prepare-cohort.txt'))) { throw 'Prepare-only cohort was not copied.' }
        $s3PrepareCohortSha = Get-FileSha256 (Join-Path $run 's3-prepare-cohort.txt')
    }
}
catch {
    $why = "run inputs not copied: $($_.Exception.Message)"
    Say $why; $ctx.EndReason = $why
    try { Save-State 'done' } catch { Say "state not saved: $($_.Exception.Message)" }
    Set-Content -LiteralPath (Join-Path $run 'overall.txt') -Value @('OVERALL REFUSED', $why) -Encoding utf8
    exit 3
}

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
    # Cold/warm label (S1, S5): metadata only, before the hash below reads every plugin file.
    if ($Scenario -in @('S1', 'S5')) {
        try {
            $bootUtc = ([datetime](Get-CimInstance -ClassName Win32_OperatingSystem -ErrorAction Stop).LastBootUpTime).ToUniversalTime()
            $lastAccessSetting = try { (Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name 'NtfsDisableLastAccessUpdate' -ErrorAction Stop).NtfsDisableLastAccessUpdate } catch { $null }
            $pageCache = Get-PageCacheState $GamePath (Get-Date).ToUniversalTime() $bootUtc $lastAccessSetting
            Save-JsonAtomic (Join-Path $run 'page-cache-state.json') $pageCache
            $ctx.PageCacheState = "$($pageCache.Label): $($pageCache.Detail)"
        }
        catch { $ctx.PageCacheState = "unknown: not read ($($_.Exception.Message))" }
        Say "Page cache before the before-state hash: $($ctx.PageCacheState)"
    }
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
    $ctx.InstalledPluginSha = Get-FileSha256 (Join-Path $testPlugin 'ByzantineSelfTest.dll')
    if ($ctx.InstalledPluginSha -cne $pluginSha) { throw 'Installed test plugin differs from the preflight-qualified DLL.' }
    if ($Scenario -in @('M1', 'M2') -and -not $M1Baseline) {
        Copy-Item -LiteralPath $mapperDll -Destination $testPlugin
        if ((Get-FileSha256 (Join-Path $testPlugin 'ByzantineSelfTest.MapperStart.dll')) -cne $mapperSha) { throw 'Installed #204 mapper fixture differs from the preflight-qualified DLL.' }
        Lock-Record "installed the test-only #204 fixture ByzantineSelfTest.MapperStart.dll (sha256 $mapperSha) into BepInEx\plugins\ByzantineSelfTest for self-test run $runId; archived with that folder after the run"
    }
    if ($Scenario -eq 'H1') {
        Copy-Item -LiteralPath $handicapDriverDll -Destination $testPlugin
        if ((Get-FileSha256 (Join-Path $testPlugin (Split-Path -Leaf $handicapDriverDll))) -cne $handicapDriverSha) { throw 'Installed Handicap self-test driver differs from the preflight-qualified DLL.' }
        Lock-Record "installed the test-only Crusader DE Handicap self-test driver $(Split-Path -Leaf $handicapDriverDll) (sha256 $handicapDriverSha) into BepInEx\plugins\ByzantineSelfTest for self-test run $runId; archived with that folder after the run"
    }
    if ($S3RetainedCargo) {
        Copy-Item -LiteralPath $s3CargoDll -Destination $testPlugin
        if ((Get-FileSha256 (Join-Path $testPlugin 'ByzantineSelfTest.S3Cargo.dll')) -cne $s3CargoSha) { throw 'Installed S3 cargo fixture differs from the preflight-qualified DLL.' }
        Lock-Record "installed the test-only #170 fixture ByzantineSelfTest.S3Cargo.dll (sha256 $s3CargoSha) into BepInEx\plugins\ByzantineSelfTest for self-test run $runId; archived with that folder after the run"
    }
    Lock-Record "installed test-only plugin folder BepInEx\plugins\ByzantineSelfTest (ByzantineSelfTest.dll sha256 $pluginSha + info.json) for self-test run $runId; moved to plugins_archive after the run"

    # ---- right before the launch: before-copies, crash-dump links, user folder, launch listings
    $copies = @()
    $copies += @($h0.Keys | Where-Object { $_ -like 'BepInEx/config/*' })
    $copies += @(Get-SmallTextFiles $GamePath 'BepInEx/plugins' 4MB | Where-Object { -not (Test-Allowlisted $_ $hashExclude) })
    $copies += @($l0.Keys | Where-Object { $_ -like 'BepInEx/cache/*' -or $_ -like 'BepInEx/diagnostics/*' })
    $copies += @(Get-ChildItem -LiteralPath $GamePath -File -Force | Where-Object { $_.Length -le 8MB } | ForEach-Object { ConvertTo-RelPath $GamePath $_.FullName })
    $copies += @(Get-ChildItem -LiteralPath $bepinex -File -Force | Where-Object { $_.Length -le 8MB -and $_.Name -notlike 'byzantine-install*' } | ForEach-Object { ConvertTo-RelPath $GamePath $_.FullName })
    $copies += @('BepInEx/LogOutput.log', 'BepInEx/abi-guard.txt')   # always, whatever their size (CONVENTIONS 9.11)
    $copies += @(Get-GameLogBeforeCopies $l0 "$processName`_Data")   # the embedded web view's own logs (VuplexWebViewChromium/*.log, S5 run-20261127-130958)
    $copies = @($copies | Where-Object { $_ } | Sort-Object -Unique)
    $copied = Backup-Files $GamePath $copies $filesDir
    $kept = Save-CrashDumps $crashDir (Join-Path $beforeDir 'crashdumps')
    Save-JsonAtomic (Join-Path $beforeDir 'crashdumps.json') $kept
    $userBackup = Join-Path $beforeDir 'userdata'
    New-Item -ItemType Directory -Path $userBackup -Force | Out-Null
    $userTop = @(Get-ChildItem -LiteralPath $userData -File -Force -ErrorAction SilentlyContinue | Where-Object { $_.Length -le 64MB -or $_.Name -like 'Player*.log' })
    foreach ($f in $userTop) { Copy-Item -LiteralPath $f.FullName -Destination $userBackup -Force }
    Set-Content -LiteralPath (Join-Path $beforeDir 'saves.txt') -Value (Get-SavesListing $userData) -Encoding utf8
    Set-Content -LiteralPath (Join-Path $beforeDir 'maps.txt') -Value (Get-MapsListing $userData) -Encoding utf8
    $l1 = Get-GameListing
    $resynced = Sync-BeforeCopies $GamePath $copies $filesDir $l1   # a file changed between its copy and this listing is copied again
    Save-JsonAtomic (Join-Path $beforeDir 'listing-launch.json') $l1
    Save-JsonAtomic (Join-Path $beforeDir 'user-launch.json') (Get-UserListing $userData)
    # 0.1.69: APIShared's data folder (Documents\SHCDE): before-copies of its small files, then its launch listing.
    $sharedData = Get-SharedDataDir
    if ($sharedData -and (Test-Path -LiteralPath $sharedData -PathType Container)) {
        $sharedBackup = Join-Path $beforeDir 'shared-data'
        $sharedCopies = @(Get-SmallListedFiles (Get-SharedListing $sharedData))
        $sharedCopied = Backup-Files $sharedData $sharedCopies $sharedBackup
        $s1 = Get-SharedListing $sharedData
        $null = Sync-BeforeCopies $sharedData $sharedCopies $sharedBackup $s1
        Save-JsonAtomic (Join-Path $beforeDir 'shared-launch.json') $s1
        $ctx.SharedDataDir = $sharedData
        Say "APIShared data folder $sharedData`: $($s1.Count) listed files, $sharedCopied before-copies"
    }
    Say "Before-state: $($h0.Count) hashed files, $($l0.Count) listed files, $copied before-copies ($resynced re-copied), $($userTop.Count) user files, $($kept.Count) crash dumps kept ($(@($kept.Values | ForEach-Object { $_.How }) | Group-Object | ForEach-Object { "$($_.Count) $($_.Name)" }))"

    # 0.1.66 H1/T1: the companion's test configs are written after the before-copies and the launch listings (before the
    # foreign and memory rechecks, which must stay last), so the author's versions are what Restore-CompanionWrites puts back (also when the launch itself fails).
    if ($Scenario -in @('H1', 'T1')) {
        $companionTexts = if ($Scenario -eq 'H1') { Get-HandicapTestConfigs (Join-Path $run 'h1-configs') ([bool]$HandicapApiSharedLifecycle) } else { Get-TweakerTestConfigs $GamePath $TweakerOnly $TweakerGameActionHook }
        $ctx.CompanionWrites = @(Get-CompanionWritePlan $GamePath $companionTexts $filesDir)
        Save-State 'companion-configs'
        Write-CompanionConfigs $GamePath $companionTexts (Join-Path $run 'companion-written')
        Lock-Record "wrote the $Scenario test configs for self-test run $runId ($(@($ctx.CompanionWrites | ForEach-Object { $_.Rel }) -join ', ')); the author's versions are in $filesDir and go back after the run"
    }
    # ---- launch on a private desktop
    $arguments = "$launchFlags -byz-selftest `"$run`" -byz-run $runId -byz-scenario $Scenario$scenarioArgsText$(Get-NavalFixtureArguments $Scenario $run)$(Get-LandscapeFixtureArguments $Scenario $run)$(Get-CompanionFixtureArguments $Scenario $run $TweakerOnly ([bool]$TweakerQuick)) -byz-deadline $driverDeadline -byz-stall-ms $StallMs -logFile `"$(Join-Path $run 'unity.log')`""
    $envOverrides = @{ SteamAppId = '3024040'; SteamGameId = '3024040'; BYZ_SELFTEST_RUN = $runId }
    # A null override removes an inherited token from the copied child environment block.
    $envOverrides['BYZ_SELFTEST_S2_CADENCE_RUN'] = $(if ($S2CadenceObserver) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S1_DDS_BODY_RUN'] = $(if ($S1DdsBodyPreflight) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_DDS_PHASE_RUN'] = $(if ($S1DdsFactoryProfile) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_READ_DELAY_MS'] = Get-ReadDelayEnvValue $S1ColdReadDelayMs
    $envOverrides['BYZ_SELFTEST_S3_PREPARE_RUN'] = $(if ($S3PrepareOnly) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_STORAGE_SNAPSHOT_RUN'] = $(if ($S3StorageSnapshot) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_PREPARE_COHORT_SHA'] = $(if ($S3PrepareOnly -or $S3StorageSnapshot) { $s3PrepareCohortSha } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_FULL_RUN'] = $(if ($Scenario -eq 'S3' -and $S3Stage -eq 'Full') { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_CARGO_RUN'] = $(if ($S3RetainedCargo) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_CARGO_FADED_RUN'] = $(if ($S3CargoDemolishFaded) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_CARGO_NORELOAD_RUN'] = $(if ($S3CargoNoReload) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_CARGO_VANILLA_RUN'] = $(if ($S3CargoVanilla) { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_MAKE_MAP_RUN'] = $(if ($Scenario -eq 'S3' -and $S3Stage -eq 'MakeMap') { $runId } else { $null })
    $envOverrides['BYZ_SELFTEST_S3_MAKE_SKIRMISH_MAP_RUN'] = $(if ($Scenario -eq 'S3' -and $S3Stage -eq 'MakeSkirmishMap') { $runId } else { $null })
    if ($GraphicsStartup) { $envOverrides['BYZ_SELFTEST_GRAPHICS'] = '1' }
    # Right before the launch (RIG_COINSTALL finding 4: the previous last check, after the lock, was about 70 s earlier).
    $foreignNow = @(Get-ForeignGames)
    $foreignProblem = Get-PreLaunchForeignProblem $foreignNow
    if ($foreignProblem) { $ctx.Foreign = ($foreignNow | ForEach-Object Id) -join ', '; throw $foreignProblem }
    # The preflight reading predates hashing/backups. Re-admit against the same budgets and selected cap now.
    Assert-PreLaunchMemoryAdmission ([HiddenDesktopProcess]::AvailablePhysicalBytes()) ([HiddenDesktopProcess]::AvailableCommitBytes()) ([datetime]::UtcNow)
    # Headroom moved since preflight (run-20261203-164702): the job gets the cap the fresh recheck admitted.
    if ($ctx.PreLaunchMemoryAdmission.JobCapShrunk) {
        $cap = [UInt64]$ctx.PreLaunchMemoryAdmission.EffectiveJobCapBytes
        $ctx.Cap = $cap
        $ctx.JobCapAdjustment = [string]$ctx.PreLaunchMemoryAdmission.JobCapAdjustment   # NOTE in overall.txt; the journal's launch line names the cap
    }
    $ctx.LaunchArguments = $arguments
    $launchAt = Get-Date
    $ctx.LaunchAtUtc = $launchAt.ToUniversalTime().ToString('o')
    $ctx.Launched = $true
    try { Save-State 'launching' }
    catch {
        # Start has not been called: do not attribute an owned game lifetime during this failure's cleanup.
        # Leave the persisted launch-intent ordering intact for recovery after ambiguous process death.
        $ctx.Launched = $false
        throw
    }
    $game = [HiddenDesktopProcess]::Start($exe, $arguments, $GamePath, $envOverrides, $cap, [UInt64]($RamKillFloorGB * 1GB), [UInt64]($CommitKillFloorGB * 1GB))
    $ctx.GamePid = $game.Pid
    $ctx.PrivateDesktop = $game.DesktopName
    Save-State 'launched'
    Lock-Record "launched the game windowless for self-test run $runId (PID $($ctx.GamePid), private desktop $($game.DesktopName), job memory cap $([Math]::Round($cap / $gib, 1)) GB, memory kill floors $RamKillFloorGB GB RAM / $CommitKillFloorGB GB commit)"
    Say "Game PID $($ctx.GamePid) on private desktop $($game.DesktopName); arguments: $arguments"
    $deadline = $launchAt.AddSeconds($TimeoutSeconds)
    $lastNote = Get-Date; $lastBeat = Get-Date; $finalAt = $null; $privateWindows = @{}; $dialogsSeen = @{}
    while (-not $game.WaitForExit(250)) {
        $nativeMemoryAbort = $game.WatchdogReason
        if ($nativeMemoryAbort) {
            $ctx.MemoryFloor = $nativeMemoryAbort; $ctx.EndReason = "aborted: native memory watchdog requested owned Job cancellation ($nativeMemoryAbort)"
            $game.Kill(); break
        }
        $visible = $game.WindowsOnUserDesktop()
        if ($visible.Count -gt 0) {
            $ctx.WindowHits++
            Set-Content -LiteralPath (Join-Path $run 'windows.txt') -Value ("WINDOW ON THE USER'S DESKTOP at $(Get-Date -Format o):`n" + ($visible -join "`n")) -Encoding utf8
            $game.Kill(); $ctx.EndReason = 'killed: a window of the run appeared on the user''s desktop'; break
        }
        $main = Get-Process -Id $ctx.GamePid -ErrorAction SilentlyContinue
        if (-not $GraphicsStartup -and $main -and $main.MainWindowHandle -ne [IntPtr]::Zero) {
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
        # The memory kill floors (second layer behind the native watchdog): an environment abort, never a FAIL by itself.
        $avail = [HiddenDesktopProcess]::AvailablePhysicalBytes()
        $commit = [HiddenDesktopProcess]::AvailableCommitBytes()
        if (-not (Test-RunningMemorySample $avail $commit)) {
            $game.Kill(); $ctx.MemoryFloor = 'memory telemetry unavailable or zero headroom'; $ctx.EndReason = "aborted: $($ctx.MemoryFloor); owned Job cancellation requested"; break
        }
        if ($avail / $gib -lt $RamKillFloorGB) {
            $game.Kill(); $ctx.MemoryFloor = ("available RAM {0:N1} GB under {1} GB" -f ($avail / $gib), $RamKillFloorGB); $ctx.EndReason = "killed: $($ctx.MemoryFloor)"; break
        }
        if ($commit / $gib -lt $CommitKillFloorGB) {
            $game.Kill(); $ctx.MemoryFloor = ("commit headroom {0:N1} GB under {1} GB" -f ($commit / $gib), $CommitKillFloorGB); $ctx.EndReason = "killed: $($ctx.MemoryFloor)"; break
        }
        $p = $game.PeakJobMemoryBytes(); if ($p -gt $ctx.Peak) { $ctx.Peak = $p }
        $pw = $game.PeakWorkingSetBytes(); if ($pw -gt [UInt64]$ctx.PeakWs) { $ctx.PeakWs = $pw }
        $jw = $game.JobWorkingSetBytes($owned); if ($jw -gt [UInt64]$ctx.PeakJobWs) { $ctx.PeakJobWs = $jw }
        foreach ($w in $game.WindowsOnPrivateDesktop()) { $privateWindows[$w] = $true }
        # A modal dialog on the private desktop waits for a button nobody can press: fail fast after 20 s, with its text.
        $blocking = Update-ModalDialogWatch $dialogsSeen @($game.VisibleDialogsOfRun()) (Get-Date) 20
        if ($blocking) {
            $parts = $blocking -split '\|', 3
            $dialogText = try { [HiddenDesktopProcess]::DialogText([Convert]::ToInt64($parts[0].Substring(2), 16)) } catch { "unreadable: $($_.Exception.Message)" }
            $ctx.ModalDialog = [ordered]@{ Window = $blocking; Title = $(if ($parts.Count -ge 3) { $parts[2] } else { '' }); Text = $dialogText; SeenSince = $dialogsSeen[$blocking].ToString('o'); At = (Get-Date).ToString('o') }
            Save-JsonAtomic (Join-Path $run 'modal-dialog.json') $ctx.ModalDialog
            $game.Kill(); $ctx.EndReason = "blocked by a modal dialog: '$($ctx.ModalDialog.Title)': $(if ($dialogText) { $dialogText } else { '(no static text read)' }) (visible 20 s on the private desktop, $($parts[1]))"; break
        }
        if ((Get-Date) -gt $deadline) { $game.Kill(); $ctx.EndReason = "killed: timeout after $TimeoutSeconds s"; break }
        $resultSnapshot = $null
        if (-not $finalAt) {
            $resultSnapshot = Read-DriverResult $result
            if ($resultSnapshot.Complete) { $finalAt = Get-Date }
        }
        if ($finalAt -and ((Get-Date) - $finalAt).TotalSeconds -ge 60) { $game.Kill(); $ctx.EndReason = 'ended by the runner 60 s after the driver''s END line (batch-mode quit is slow)'; break }
        if (((Get-Date) - $lastBeat).TotalSeconds -ge 15) { $lastBeat = Get-Date; $ctx.PrivateWindows = @($privateWindows.Keys); Save-State 'launched' -Beat }
        if (((Get-Date) - $lastNote).TotalSeconds -ge 60) {
            $lastNote = Get-Date
            if ($null -eq $resultSnapshot) { $resultSnapshot = Read-DriverResult $result }
            $tail = if ($resultSnapshot.Available) { $resultSnapshot.LastLine } else { "result unavailable: $($resultSnapshot.Unavailable)" }
            Say ("running {0:N0} s; peak job memory {1:N1} GB, game peak working set {2:N1} GB, job-wide peak working set {3:N1} GB (now {4:N1}); last result line: {5}" -f ((Get-Date) - $launchAt).TotalSeconds, ($ctx.Peak / $gib), ([double]$ctx.PeakWs / $gib), ([double]$ctx.PeakJobWs / $gib), ([double]$jw / $gib), $tail)
        }
    }
    # Preserve every watchdog cancellation attempt/result, including FAILED and a
    # concurrent natural/non123 root exit. Root exit alone does not prove Job or
    # descendant closure; retained-handle checks remain mandatory.
    $wd = $game.WatchdogReason
    if ($wd) {
        $ctx.MemoryFloor = $wd
        if ($ctx.EndReason -eq 'not launched') { $ctx.EndReason = "aborted: native memory watchdog requested owned Job cancellation ($wd); observed root exit $($game.ExitCode)" }
    }
    if ($ctx.MemoryFloor) { Say "Memory floor: $($ctx.MemoryFloor) (environment abort)"; Save-State 'launched' -Beat }
    $ctx.PrivateWindows = @($privateWindows.Keys)
    # The exit is awaited on the process handle (never a PID poll: a reused PID could hide the author's new game).
    if (-not $game.WaitForExit(15000)) { $game.Kill(); [void]$game.WaitForExit(15000) }
    $ctx.GameExitCode = $game.ExitCode
    if ($ctx.EndReason -eq 'not launched') { $ctx.EndReason = "the game exited by itself (exit code $($game.ExitCode))" }
    $ctx.ExitAtUtc = (Get-Date).ToUniversalTime().ToString('o')
    Save-JsonAtomic (Join-Path $run 'game-exit.json') ([ordered]@{ at = $ctx.ExitAtUtc; game = (Get-GameListing); user = (Get-UserListing $userData); shared = $(if ($ctx.SharedDataDir) { Get-SharedListing $ctx.SharedDataDir } else { $null }) })
    Save-State 'exited'
    Say "Run ended: $($ctx.EndReason) after $([int]((Get-Date) - $launchAt).TotalSeconds) s"
}
catch {
    if (-not ($_.Exception -is [OperationCanceledException] -and $ctx.MemoryFloor -and -not $ctx.Launched)) {
        $ctx.EndReason = "runner error: $($_.Exception.Message)"
    }
    Say $ctx.EndReason
    if ($game) { try { $game.Kill(); [void]$game.WaitForExit(15000) } catch { } }
    if ($ctx.Launched -and -not $ctx.ExitAtUtc) {
        $ctx.ExitAtUtc = (Get-Date).ToUniversalTime().ToString('o')
        try { Save-JsonAtomic (Join-Path $run 'game-exit.json') ([ordered]@{ at = $ctx.ExitAtUtc; game = (Get-GameListing); user = (Get-UserListing $userData); shared = $(if ($ctx.SharedDataDir) { Get-SharedListing $ctx.SharedDataDir } else { $null }) }) } catch { Say "exit listing not saved: $($_.Exception.Message)" }
    }
}
finally {
    if ($game) { try { $p = $game.PeakJobMemoryBytes(); if ($p -gt $ctx.Peak) { $ctx.Peak = $p }; $pw = $game.PeakWorkingSetBytes(); if ($pw -gt [UInt64]$ctx.PeakWs) { $ctx.PeakWs = $pw } } catch { }; $game.Dispose() }   # closing the job ends anything left
    if ($ctx.Launched -and -not (Test-Path -LiteralPath (Join-Path $run 'game-exit.json'))) { $script:windowEndUtc = (Get-Date).ToUniversalTime() }
    Invoke-Afterwards
}
$code = @(Write-Verdict)[-1]
Exit-RunnerLock $runnerLock   # after the restore (Invoke-Afterwards) and the verdict
if ($runFromParent) { try { Stop-Transcript | Out-Null } catch { } }
exit $code

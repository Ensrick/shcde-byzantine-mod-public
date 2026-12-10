#Requires -Version 7.2
<#
.SYNOPSIS
    One command on the SHCDE test rig: every SHCDE repository's automated tests, one dated scorecard.

.DESCRIPTION
    TESTING_STANDARD.md (shcde-framework-plan) work item 4. Layers:
      L1  unit tests (no game files)
      L2  contract tests against the rig's pinned game binary, plus AbiCheck
      L3  headless in-game self-tests through tools/selftest/run_headless.ps1 (only with -WithL3)

    Every L1/L2 suite runs from a fresh tree made from a COMMITTED ref, never from a shared working copy:
    a detached `git worktree` per repository under -WorktreeRoot, or for Byzantine (10+ GiB of art) a
    `git archive` export of only the paths its tests read. The trees are removed at the end (-KeepWorktrees
    keeps them). Every dotnet child gets DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=false and
    DOTNET_GENERATE_ASPNET_CERTIFICATE=false in its own copied environment; nothing persistent changes.
    Every build that reads game assemblies gets -p:GameDir=<GamePath> / SHCDE_GAME_DIR=<GamePath>, because
    several projects default to the live Steam install.

    L3 runs one scenario at a time through the existing private-desktop runner (-Detach), after a -DryRun
    preflight. A scenario whose preflight refuses (for example the rig lacks the plugin build the scenario
    needs) is BLOCKED with the runner's reason. Before each launch the script holds while the author's game
    ("Stronghold Crusader Definitive Edition") runs or available RAM is under -L3MinAvailableGB, never closes
    anything, and never lowers the runner's kill floors. With Bugfixes and QoL in the rig profile it sets its
    sprite-sheet merge Off for the run and restores the settings file to its recorded hash afterwards.

    Output: <ScorecardRoot>\<yyyyMMdd-HHmmss>\SCORECARD.md, scorecard.json and logs\<suite>.log.
    Exit: 0 every requested suite PASS (or SKIP with a reason); 1 any FAIL; 2 no FAIL but something
    BLOCKED or INCOMPLETE; 3 refused before any suite ran.

.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_all_suites.ps1
.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_all_suites.ps1 -WithL3 -WorkLogClaim "<text of your WORK_LOG.md claim line>"
.EXAMPLE
    pwsh -NoProfile -File tools\selftest\run_all_suites.ps1 -List
#>
[CmdletBinding()]
param(
    [switch]$WithL3,
    [string]$GamePath = 'D:\SHCDE-rig\game',
    [string]$ScorecardRoot = 'D:\SHCDE-rig\scorecards',
    [string]$ReposRoot = '',            # default: the folder holding shcde-byzantine-mod
    [string]$WorktreeRoot = '',         # default: %USERPROFILE%\.claude\worktrees (short: .NET Framework tools fail past 260 chars)
    [string[]]$Only = @(),              # suite ids or layer names (L1, L2, L3); see -List
    [string[]]$Ref = @(),               # repo=ref overrides, e.g. apishared=origin/develop,handicap=main
    [string]$WorkLogClaim = '',         # -WithL3: passed to run_headless.ps1 (CONVENTIONS.md section 10)
    [double]$L3MinAvailableGB = 9.8,    # RAM admission before each L3 launch (the runner applies its own profile too)
    [int]$L3HoldMinutes = 45,           # how long to hold for the author's game / RAM before BLOCKED
    [int]$RigClaimMaxAgeDays = 1,       # open foreign rig claims in WORK_LOG.md older than this many days are stale (noted, not blocking)
    [switch]$AcceptForeignRigState,     # run L3 although the rig holds another session's open install or claim (recorded in each row)
    [ValidateSet('S0', 'S1', 'S2')][string]$ByzantineScenario = 'S1',
    [switch]$NoFetch,
    [switch]$KeepWorktrees,
    [switch]$List
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 3.0

$ByzRepo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $ReposRoot) { $ReposRoot = Split-Path -Parent $ByzRepo }
if (-not $WorktreeRoot) { $WorktreeRoot = Join-Path $env:USERPROFILE '.claude\worktrees' }
$AuthorGame = 'Stronghold Crusader Definitive Edition'
$RunnerPath = Join-Path $ByzRepo 'tools\selftest\run_headless.ps1'

# ------------------------------------------------------------------ process runner and memory probe
if (-not ('ScRun' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

public static class ScRun
{
    public sealed class Result { public int ExitCode; public bool TimedOut; public double Seconds; }

    // Runs one child with its own environment; stdout and stderr go line by line to logPath. A timeout kills
    // the child's whole process tree. Orphaned grandchildren that keep the pipes open cannot hang the caller:
    // after the child exits, the readers get at most 15 s to drain.
    public static Result Run(string exe, string[] args, string cwd, IDictionary<string, string> env, int timeoutSec, string logPath)
    {
        var psi = new ProcessStartInfo(exe)
        {
            WorkingDirectory = cwd, UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardOutput = true, RedirectStandardError = true, RedirectStandardInput = true,
            StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8,
        };
        foreach (var a in args) psi.ArgumentList.Add(a);
        if (env != null)
            foreach (var kv in env)
            {
                if (kv.Value == null) psi.Environment.Remove(kv.Key); else psi.Environment[kv.Key] = kv.Value;
            }
        var gate = new object();
        bool closed = false;
        int open = 2;
        var drained = new ManualResetEventSlim(false);
        var log = new StreamWriter(logPath, true, new UTF8Encoding(false)) { AutoFlush = true };
        DataReceivedEventHandler h = (s, e) =>
        {
            lock (gate)
            {
                if (closed) return;
                if (e.Data == null) { if (--open == 0) drained.Set(); }
                else log.WriteLine(e.Data);
            }
        };
        var sw = Stopwatch.StartNew();
        var p = new Process { StartInfo = psi };
        p.OutputDataReceived += h;
        p.ErrorDataReceived += h;
        p.Start();
        p.StandardInput.Close();
        p.BeginOutputReadLine();
        p.BeginErrorReadLine();
        bool exited = p.WaitForExit(Math.Max(1, timeoutSec) * 1000);
        if (!exited)
        {
            try { p.Kill(true); } catch { }
            p.WaitForExit(30000);
        }
        drained.Wait(15000);
        var r = new Result { ExitCode = exited ? p.ExitCode : -1, TimedOut = !exited, Seconds = sw.Elapsed.TotalSeconds };
        lock (gate)
        {
            closed = true;
            if (!exited) log.WriteLine("[run_all_suites] TIMEOUT after " + timeoutSec + " s: process tree killed");
            log.Dispose();
        }
        p.Dispose();
        return r;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct MemStatus
    {
        public uint Length, Load;
        public ulong TotalPhys, AvailPhys, TotalPageFile, AvailPageFile, TotalVirtual, AvailVirtual, AvailExtendedVirtual;
    }
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GlobalMemoryStatusEx(ref MemStatus m);

    // Available physical memory (free + standby), the figure the self-test runner admits on.
    public static double AvailablePhysGiB()
    {
        var m = new MemStatus { Length = (uint)Marshal.SizeOf(typeof(MemStatus)) };
        if (!GlobalMemoryStatusEx(ref m)) return -1;
        return m.AvailPhys / 1073741824.0;
    }
}
'@
}

# ------------------------------------------------------------------ repositories and suites
# Ref: the committed ref each suite runs from. Export: Byzantine paths copied out of that commit.
$Repos = [ordered]@{
    apishared = @{ Dir = 'SHCDE-APIShared'; Ref = 'origin/develop'; Fetch = @('origin', 'develop') }
    handicap  = @{ Dir = 'CrusaderDEHandicap'; Ref = 'main' }
    tweaker   = @{ Dir = 'crusader-de-tweaker'; Ref = 'main' }
    byzantine = @{ Dir = 'shcde-byzantine-mod'; Ref = 'main'
                   Export = @('tools', 'runtime/selftest', 'runtime/stats', 'runtime/units/checks', 'runtime/troop-dds-20261012/loader', 'art/tools', 'PROJECT_WORK_ITEMS.json') }
    lf        = @{ Dir = 'shcde-landscape-framework'; Ref = 'main' }
    naval     = @{ Dir = 'shcde-naval-mod'; Ref = 'main' }
    themes    = @{ Dir = 'shcde-landscape-themes'; Ref = 'main' }
    se        = @{ Dir = 'shcde-script-extender'; Ref = 'HEAD' }   # source of the two SE enum files Naval's offline tests link
}
foreach ($pair in $Ref) {
    foreach ($item in ($pair -split ',')) {
        if (-not $item) { continue }
        $k, $v = $item -split '=', 2
        if (-not $Repos.Contains($k) -or -not $v) { throw "-Ref '$item': expected <repo>=<ref>, repo one of $($Repos.Keys -join ', ')" }
        $Repos[$k].Ref = $v
        $Repos[$k].Remove('Fetch')
    }
}

$CrusaderDll = 'Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll'

function S([string]$Id, [string]$Name, [string]$Repo, [string]$Layer, [object[]]$Steps, [hashtable]$More = @{}) {
    $s = [ordered]@{ Id = $Id; Name = $Name; Repo = $Repo; Layer = $Layer; Steps = $Steps }
    foreach ($k in $More.Keys) { $s[$k] = $More[$k] }
    [pscustomobject]$s
}
# Step: Exe is a token (dotnet, dotnet10, py, pwsh, msbuild) or a path; Args may hold {TREE} {GAME} {ART} {WORK} {LOGS}
# {CRUSADER}; Parse: vstest | unittest | auto | sum | abicheck | none. Setup steps (builds) count toward the verdict only.
function T([string]$Label, [string]$Exe, [string[]]$Arguments, [string]$Parse = 'auto', [int]$Timeout = 900, [switch]$Setup, [hashtable]$Env = @{}) {
    [pscustomobject]@{ Label = $Label; Exe = $Exe; Args = $Arguments; Parse = $Parse; Timeout = $Timeout; Setup = [bool]$Setup; Env = $Env }
}
$GD = '-p:GameDir={GAME}'
$ApisTest = { param($proj, $trx) T $proj 'dotnet10' @('test', "tests/$proj", '-c', 'Release', '-p:APISharedArtifactsRoot={ART}', $GD,
        '--logger', "trx;LogFileName=$trx.trx", '--results-directory', '{LOGS}\trx') 'vstest' 1800 }
$ApisRun = { param($proj, [switch]$Native) $a = @('run', '--project', "tests/$proj", '-c', 'Release', '-p:APISharedArtifactsRoot={ART}', $GD)
    if ($Native) { $a += @('--', '{CRUSADER}') }
    T $proj 'dotnet10' $a 'auto' 1800 }

$ByzPython = @('runtime/stats/tests/test_hoplite_damage_tables.py', 'runtime/stats/tests/test_playtest_artifact.py',
    'runtime/units/checks/test_fire_release_receipts.py', 'runtime/units/checks/test_fire_session_gate.py',
    'tools/git/test_rowcommit.py', 'tools/git/test_rowcommit_cleanup.py', 'tools/selftest/test_s3cargo_archive.py',
    'tools/selftest/tests/test_art_frame_occupancy.py', 'tools/test_review_storage_guard.py',
    'tools/test_gitlab_mirror_preflight.py', 'tools/selftest/test_rig_foreign_state.py')
$NavalChecks = @('runtime/tests/check_headless_fixture.py', 'runtime/tests/check_pcl_broker_route.py',
    'runtime/tests/check_ship_arrow_guard.py', 'runtime/tests/check_ship_spawn_owner.py')
$ThemesPython = @('tests/animals_r2/test_boar_native_audit.py', 'tests/boar_r6/test_log_gate.py', 'tests/greek_landscape/test_catalogue.py',
    'tests/landscape_failure/test_diagnostics.py', 'tests/landscape_failure/test_installer.py', 'tests/landscape_failure/test_review_gate.py',
    'tests/landscape_failure/test_tree_release.py')

$Suites = @(
    # ---- APIShared (origin/develop): .NET 10 SDK from %USERPROFILE%\.dotnet, child PATH only
    S 'apis-core' 'APIShared Core.Tests' apishared L1 @(& $ApisTest 'Core.Tests/Core.Tests.csproj' 'core')
    S 'apis-content' 'APIShared Content.Tests' apishared L1 @(& $ApisTest 'Content.Tests/Content.Tests.csproj' 'content')
    S 'apis-popularity' 'APIShared PopularityDisplay.Tests' apishared L1 @(& $ApisTest 'PopularityDisplay.Tests/PopularityDisplay.Tests.csproj' 'popularity')
    S 'apis-harnesses' 'APIShared harness tests (7: Health, ConstructionCosts, HumanConstruction, AiRecruitOrders, AiMilitary.Attack, MapRecordReadiness, LobbyStartPackets)' apishared L1 @(
        foreach ($p in 'Health.Tests', 'ConstructionCosts.Tests', 'HumanConstruction.Tests', 'AiRecruitOrders.Tests', 'AiMilitary.AttackTests', 'MapRecordReadiness.Tests', 'LobbyStartPackets.Tests') { & $ApisRun "$p/$p.csproj" })
    S 'apis-runtime' 'APIShared APISharedTests (runtime, net481)' apishared L2 @(& $ApisTest 'APISharedTests/APISharedTests.csproj' 'runtime')
    S 'apis-lobbypreset' 'APIShared LobbyModSettingsPresetTests (net481)' apishared L2 @(& $ApisTest 'LobbyModSettingsPresetTests/LobbyModSettingsPresetTests.csproj' 'lobbypreset')
    S 'apis-native-aimilitary' 'APIShared AiMilitary.NativeTests' apishared L2 @(& $ApisRun 'AiMilitary.NativeTests/AiMilitary.NativeTests.csproj' -Native)
    S 'apis-native-aimarketsell' 'APIShared AiMarketSell.NativeTests' apishared L2 @(& $ApisRun 'AiMarketSell.NativeTests/AiMarketSell.NativeTests.csproj' -Native)
    S 'apis-native-plagueheight' 'APIShared PlagueHeight.NativeTests' apishared L2 @(& $ApisRun 'PlagueHeight.NativeTests/PlagueHeight.NativeTests.csproj' -Native)
    S 'apis-native-workerbonus' 'APIShared WorkerProductionBonus.NativeTests' apishared L2 @(& $ApisRun 'WorkerProductionBonus.NativeTests/WorkerProductionBonus.NativeTests.csproj' -Native)
    # ---- Handicap
    S 'handicap-unit' 'Handicap xunit (tests/CrusaderDEHandicap.Tests)' handicap L1 @(
        T 'CrusaderDEHandicap.Tests' 'dotnet' @('test', 'tests/CrusaderDEHandicap.Tests', '-c', 'Release', '--logger', 'trx;LogFileName=handicap.trx', '--results-directory', '{LOGS}\trx') 'vstest')
    # ---- Tweaker: the unit-test project is new; SKIP while the tested commit lacks it
    S 'tweaker-unit' 'Tweaker unit tests (Tests/CrusaderDETweaker.UnitTests)' tweaker L1 @(
        T 'CrusaderDETweaker.UnitTests' 'dotnet' @('test', 'Tests/CrusaderDETweaker.UnitTests', '-c', 'Release', $GD, '--logger', 'trx;LogFileName=tweaker.trx', '--results-directory', '{LOGS}\trx') 'vstest') @{
        RequirePath = 'Tests/CrusaderDETweaker.UnitTests' }
    # ---- Byzantine (git archive export of main)
    S 'byz-guardtests' 'Byzantine self-test GuardTests (offline proofs)' byzantine L1 @(
        T 'GuardTests' 'dotnet' @('run', '--project', 'tools/selftest/GuardTests', '-c', 'Release') 'auto')
    S 'byz-python' 'Byzantine Python tool tests (headless subset)' byzantine L1 @(
        foreach ($f in $ByzPython) { T $f 'py' @('-3', $f) 'auto' 600 }
        T 'tools/selftest/test_summarize.py' 'py' @('-3', 'tools/selftest/test_summarize.py', '--work', '{WORK}') 'auto' 600)
    S 'byz-abicheck' 'Byzantine AbiCheck --native (every installed plugin vs SE, native sites)' byzantine L2 @(
        T 'build AbiCheck' 'dotnet' @('build', 'tools/abi/AbiCheck/AbiCheck.csproj', '-c', 'Release') 'none' 600 -Setup
        T 'AbiCheck --native' 'dotnet' @('tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll', '--game', '{GAME}', '--native') 'abicheck' 600)
    S 'byz-plugin-graph' 'Byzantine AbiTests plugin-graph (GUIDs, hard dependencies, cycles)' byzantine L2 @(
        T 'build AbiTests' 'dotnet' @('build', 'tools/abi/AbiTests/AbiTests.csproj', '-c', 'Release') 'none' 600 -Setup
        T 'AbiTests plugin-graph' 'dotnet' @('tools/abi/AbiTests/bin/Release/net9.0/AbiTests.dll', 'plugin-graph', '--game', '{GAME}') 'auto' 600)
    # ---- Landscape Framework (its CI: unittest discover + Core.Tests + repository checks)
    S 'lf-python' 'Landscape Framework Python tests' lf L1 @(T 'unittest discover' 'py' @('-3', '-m', 'unittest', 'discover', '-s', 'tests', '-v') 'unittest')
    S 'lf-core' 'Landscape Framework Core.Tests' lf L1 @(T 'Core.Tests' 'dotnet' @('run', '--project', 'tests/Core.Tests/Core.Tests.csproj', '-c', 'Release') 'sum')
    S 'lf-repo' 'Landscape Framework repository checks (check_repository.py --history)' lf L1 @(T 'check_repository' 'py' @('-3', 'tools/check_repository.py', '--history') 'auto')
    # tests/Placement.Adapter.Tests and tests/World.Load.Tests are not in LF's documented checks or CI and do not build at
    # main 78a2267 (2026-12-10: missing GameMap/ContentOpenDiagnostics members), so they are not run here.
    # ---- Naval (SE enum sources from a sibling shcde-script-extender tree)
    S 'naval-offline' 'Naval offline suite (runtime/tests/NavalOfflineTests)' naval L1 @(
        T 'NavalOfflineTests' 'dotnet' @('run', '--project', 'runtime/tests/NavalOfflineTests.csproj', '-c', 'Release') 'auto') @{ Needs = @('se') }
    S 'naval-source' 'Naval source checks (4 check_*.py)' naval L1 @(foreach ($f in $NavalChecks) { T $f 'py' @('-3', $f) 'auto' 300 }) @{ Needs = @('se') }
    S 'naval-fish-contract' 'Naval Fish Market UI contract (pinned Assembly-CSharp and HUD XAML)' naval L2 @(
        T 'check_fish_market_contract.py' 'py' @('-3', 'runtime/tests/check_fish_market_contract.py', '{GAME}') 'auto' 300)
    # ---- Landscape Themes
    S 'themes-python' 'Landscape Themes Python tests' themes L1 @(foreach ($f in $ThemesPython) { T $f 'py' @('-3', $f) 'auto' 600 })
    # ---- L3: the rig runner, one scenario at a time
    S 'byz-l3' "Byzantine $ByzantineScenario (run_headless.ps1)" byzantine L3 @() @{ Scenario = $ByzantineScenario; RunnerArgs = @() }
    S 'handicap-h1' 'Handicap H1 (run_headless.ps1, driver built from the tested commit)' handicap L3 @() @{ Scenario = 'H1'; RunnerArgs = @(); BuildH1Driver = $true }
    S 'tweaker-t1' 'Tweaker T1 (run_headless.ps1, the installed Tweaker self-test)' tweaker L3 @() @{ Scenario = 'T1'; RunnerArgs = @() }
    S 'lf-l1' 'Landscape Framework L1 editor self-test (run_headless.ps1)' lf L3 @() @{ Scenario = 'L1'; RunnerArgs = @() }
    S 'naval-n1' 'Naval N1 movement fixture (run_headless.ps1)' naval L3 @() @{ Scenario = 'N1'; RunnerArgs = @() }
    S 'naval-fishing' 'Naval headless fishing test (runtime/test-fishing-candidate.ps1)' naval L3 @() @{
        NotAutomated = 'test-fishing-candidate.ps1 builds the working tree and copies the DLL into the default (live) game folder, then starts the game without the runner (no private desktop, install lock or claim); it has no run_headless.ps1 scenario yet' }
)

if ($List) {
    $Suites | ForEach-Object { '{0,-26} {1}  {2,-10} {3}' -f $_.Id, $_.Layer, $_.Repo, $_.Name }
    exit 0
}

# ------------------------------------------------------------------ helpers
function Format-Cmd([string]$exe, [string[]]$a) {
    (@($exe) + @($a | ForEach-Object { if ($_ -match '[\s;&|<>^"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ } })) -join ' '
}
function Get-Sha256([string]$Path) { if (Test-Path -LiteralPath $Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() } else { $null } }
function Invoke-Git([string]$Repo, [string[]]$GitArgs) {
    $out = & git --no-optional-locks -C $Repo @GitArgs 2>&1
    if ($LASTEXITCODE -ne 0) { throw "git -C $Repo $($GitArgs -join ' ') failed: $($out -join ' ')" }
    $out
}
function Test-AuthorGame { [bool](Get-Process -Name $AuthorGame -ErrorAction SilentlyContinue) }

# Counts from a step's log. Returns @{ Passed; Failed; Skipped } (null members when the log has no counts).
function Get-Counts([string]$Text, [string]$Mode) {
    $c = @{ Passed = $null; Failed = $null; Skipped = $null }
    if ($Mode -eq 'none') { return $c }
    # VSTest console summary, one line per test assembly
    $vs = [regex]::Matches($Text, '(?m)(?:Passed|Failed)!\s+-\s+Failed:\s*(\d+),\s*Passed:\s*(\d+),\s*Skipped:\s*(\d+),\s*Total:\s*(\d+)')
    if ($vs.Count) {
        $c.Failed = ($vs | ForEach-Object { [int]$_.Groups[1].Value } | Measure-Object -Sum).Sum
        $c.Passed = ($vs | ForEach-Object { [int]$_.Groups[2].Value } | Measure-Object -Sum).Sum
        $c.Skipped = ($vs | ForEach-Object { [int]$_.Groups[3].Value } | Measure-Object -Sum).Sum
        return $c
    }
    # Microsoft.Testing.Platform summary
    $mtp = [regex]::Match($Text, '(?ms)Test run summary:.*?total:\s*(\d+).*?failed:\s*(\d+).*?succeeded:\s*(\d+).*?skipped:\s*(\d+)')
    if ($mtp.Success) { $c.Passed = [int]$mtp.Groups[3].Value; $c.Failed = [int]$mtp.Groups[2].Value; $c.Skipped = [int]$mtp.Groups[4].Value; return $c }
    if ($Mode -eq 'abicheck') {
        # one line per assembly: OK / OK-WITH-WARNINGS / BROKEN / ERROR (tools/abi/AbiCheck/Program.cs)
        $c.Passed = [regex]::Matches($Text, '(?m)^OK(?:-WITH-WARNINGS)?\s').Count
        $c.Failed = [regex]::Matches($Text, '(?m)^(?:BROKEN|ERROR)\s').Count
        $c.Skipped = 0
        return $c
    }
    # unittest: "Ran N tests" + OK / FAILED (failures=a, errors=b, skipped=c)
    $ran = [regex]::Matches($Text, '(?m)^Ran (\d+) tests? in ')
    if ($ran.Count) {
        $n = ($ran | ForEach-Object { [int]$_.Groups[1].Value } | Measure-Object -Sum).Sum
        $f = 0; $e = 0; $sk = 0
        foreach ($m in [regex]::Matches($Text, '(?m)^(?:OK|FAILED)\s*\(([^)]*)\)')) {
            foreach ($kv in [regex]::Matches($m.Groups[1].Value, '(\w[\w ]*)=(\d+)')) {
                switch ($kv.Groups[1].Value.Trim()) { 'failures' { $f += [int]$kv.Groups[2].Value } 'errors' { $e += [int]$kv.Groups[2].Value } 'skipped' { $sk += [int]$kv.Groups[2].Value } }
            }
        }
        $c.Failed = $f + $e; $c.Skipped = $sk; $c.Passed = [Math]::Max(0, $n - $f - $e - $sk)
        return $c
    }
    if ($Mode -eq 'unittest') { return $c }
    if ($Mode -eq 'sum') {
        # several sections, each with its own total: "... passed: N assertions" lines and {"passed":N,"failed":M} records
        $p = 0; $f = 0; $any = $false
        foreach ($m in [regex]::Matches($Text, '(?mi)\bpassed:?\s+(\d[\d,]*)\s+(?:assertions?|checks?)\b')) { $p += [int]($m.Groups[1].Value -replace ',', ''); $any = $true }
        foreach ($m in [regex]::Matches($Text, '"passed"\s*:\s*(\d+)\s*,\s*"failed"\s*:\s*(\d+)')) { $p += [int]$m.Groups[1].Value; $f += [int]$m.Groups[2].Value; $any = $true }
        if ($any) { $c.Passed = $p; $c.Failed = $f; $c.Skipped = 0 }
        return $c
    }
    # JSON-style {"tests": N, "failures": F, "errors": E}
    $js = [regex]::Match($Text, '"tests"\s*:\s*(\d+)\s*,\s*"failures"\s*:\s*(\d+)\s*,\s*"errors"\s*:\s*(\d+)')
    if ($js.Success) { $c.Failed = [int]$js.Groups[2].Value + [int]$js.Groups[3].Value; $c.Passed = [int]$js.Groups[1].Value - $c.Failed; $c.Skipped = 0; return $c }
    # "All: N PASS, M FAIL" / "N PASS, M FAIL" totals (last one wins: the grand total)
    $tot = [regex]::Matches($Text, '(?mi)(\d+)\s+(?:PASS|passed),\s*(\d+)\s+(?:FAIL|failed)(?:,\s*(\d+)\s+(?:SKIP|skipped))?')
    if ($tot.Count) {
        $m = $tot[$tot.Count - 1]
        $c.Passed = [int]$m.Groups[1].Value; $c.Failed = [int]$m.Groups[2].Value; $c.Skipped = if ($m.Groups[3].Success) { [int]$m.Groups[3].Value } else { 0 }
        return $c
    }
    # a PASS/passed/OK line naming "<N> [up to 8 words] assertions|checks" (the last such line: the harness total)
    $as = [regex]::Matches($Text, '(?mi)^(?=[^\r\n]*\b(?:PASS(?:ED)?|OK)\b)[^\r\n]*?\b(\d[\d,]*)\s+(?:[A-Za-z][\w/,-]*\s+){0,8}?(?:assertions?|checks?)\b')
    if ($as.Count) {
        $c.Passed = [int]($as[$as.Count - 1].Groups[1].Value -replace ',', ''); $c.Failed = 0; $c.Skipped = 0
        return $c
    }
    # line verdicts
    $p = [regex]::Matches($Text, '(?m)^\s*(?:\[\w+\]\s*)?PASS\b').Count
    $fl = [regex]::Matches($Text, '(?m)^\s*(?:\[\w+\]\s*)?FAIL\b').Count
    $s = [regex]::Matches($Text, '(?m)^\s*(?:\[\w+\]\s*)?SKIP\b').Count
    if ($p + $fl + $s) { $c.Passed = $p; $c.Failed = $fl; $c.Skipped = $s }
    return $c
}

function Add-Count($acc, $c) {
    foreach ($k in 'Passed', 'Failed', 'Skipped') {
        if ($null -ne $c[$k]) { $acc[$k] = [int]$(if ($null -eq $acc[$k]) { 0 } else { $acc[$k] }) + [int]$c[$k] }
    }
}

# ------------------------------------------------------------------ selection and preflight
$onlySet = @($Only -split ',' | Where-Object { $_ })
$selected = @($Suites | Where-Object {
        ($_.Layer -ne 'L3' -or $WithL3) -and
        (-not $onlySet.Count -or $onlySet -contains $_.Id -or $onlySet -contains $_.Layer -or $onlySet -contains $_.Repo)
    })
if (-not $selected.Count) { Write-Host 'No suite selected (see -List).'; exit 3 }

$refuse = @()
$gameFull = [IO.Path]::GetFullPath($GamePath)
if ($gameFull -match '\\steamapps\\common\\') { $refuse += "-GamePath $gameFull is a Steam install: this runs against the rig copy only (D:\SHCDE-rig\game)" }
if (-not (Test-Path -LiteralPath (Join-Path $gameFull $CrusaderDll))) { $refuse += "no $CrusaderDll under $gameFull" }
$dotnet10 = Join-Path $env:USERPROFILE '.dotnet\dotnet.exe'
if (($selected | Where-Object Repo -eq 'apishared' | Where-Object Layer -ne 'L3') -and -not (Test-Path -LiteralPath $dotnet10)) { $refuse += "APIShared needs the .NET 10 SDK at $dotnet10" }
$dotnet = (Get-Command dotnet -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
$py = (Get-Command py -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
if (-not $dotnet) { $refuse += 'dotnet not on PATH' }
if (-not $py) { $refuse += 'py launcher not on PATH' }
if ($WithL3 -and -not $WorkLogClaim) { $refuse += '-WithL3 needs -WorkLogClaim "<text of your WORK_LOG.md claim line>" (CONVENTIONS.md section 10)' }
foreach ($k in @($selected.Repo | Select-Object -Unique) + @($selected | Where-Object { $_.PSObject.Properties['Needs'] } | ForEach-Object Needs)) {
    if (-not (Test-Path -LiteralPath (Join-Path $ReposRoot $Repos[$k].Dir))) { $refuse += "repository $($Repos[$k].Dir) not found under $ReposRoot" }
}
if ($refuse.Count) { $refuse | ForEach-Object { Write-Host "REFUSED: $_" }; exit 3 }

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$outDir = Join-Path $ScorecardRoot $stamp
$logDir = Join-Path $outDir 'logs'
$treeRoot = Join-Path $WorktreeRoot "sc-$stamp"
New-Item -ItemType Directory -Force -Path $logDir, (Join-Path $logDir 'trx') | Out-Null

# Storage (global rule: FreeSpace preflight before build output over 1 GiB). Trees + builds: about 4 GiB peak.
$storage = Join-Path $ReposRoot '.storage-maintenance\Invoke-AIStorageMaintenance.ps1'
if (Test-Path -LiteralPath $storage) {
    foreach ($chk in @(@{ P = $treeRoot; G = 6 }, @{ P = $outDir; G = 1 })) {
        $o = & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $storage -Mode FreeSpace -ProtectPath $chk.P -RequiredGiB $chk.G 2>&1
        if ($LASTEXITCODE -ne 0) { Write-Host "REFUSED: storage FreeSpace check for $($chk.P) ($($chk.G) GiB): $($o -join ' ')"; exit 3 }
    }
}

$BaseEnv = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'; DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_NOLOGO = '1'; DOTNET_CLI_TELEMETRY_OPTOUT = '1'; MSBUILDDISABLENODEREUSE = '1'
    PYTHONDONTWRITEBYTECODE = '1'; PYTHONUTF8 = '1'; SHCDE_GAME_DIR = $gameFull
}
$dn10Root = Split-Path -Parent $dotnet10

Write-Host "Scorecard $outDir"
$t0 = Get-Date
$game = [ordered]@{
    Path = $gameFull
    CrusaderDE = Get-Sha256 (Join-Path $gameFull $CrusaderDll)
    AssemblyCSharp = Get-Sha256 (Join-Path $gameFull 'Stronghold Crusader Definitive Edition_Data\Managed\Assembly-CSharp.dll')
    ScriptExtender = $(try { [Diagnostics.FileVersionInfo]::GetVersionInfo((Join-Path $gameFull 'BepInEx\plugins\000shcdese\SHCDESE.dll')).FileVersion } catch { $null })
    Profile = $(try { (Get-Content -Raw (Join-Path (Split-Path -Parent $gameFull) 'state\active-profile.json') | ConvertFrom-Json).profile } catch { $null })
}

# ------------------------------------------------------------------ trees
$trees = @{}      # repo key -> @{ Path; Commit; Kind }
function Get-Tree([string]$Key) {
    if ($trees.ContainsKey($Key)) { return $trees[$Key] }
    $r = $Repos[$Key]; $src = Join-Path $ReposRoot $r.Dir
    if ($r.ContainsKey('Fetch') -and -not $NoFetch) { Invoke-Git $src (@('fetch', '-q') + $r.Fetch) | Out-Null }
    $sha = (Invoke-Git $src @('rev-parse', '--verify', "$($r.Ref)^{commit}") | Select-Object -Last 1).Trim()
    $dst = Join-Path $treeRoot $r.Dir
    if ($r.ContainsKey('Export')) {
        New-Item -ItemType Directory -Force -Path $dst | Out-Null
        $tar = Join-Path $treeRoot "$($r.Dir).tar"
        Invoke-Git $src (@('archive', '--format=tar', '-o', $tar, $sha, '--') + $r.Export) | Out-Null
        & (Join-Path $env:SystemRoot 'System32\tar.exe') -xf $tar -C $dst   # Windows bsdtar (Git's tar misreads C:)
        if ($LASTEXITCODE -ne 0) { throw "tar -xf $tar failed" }
        Remove-Item -LiteralPath $tar
        $kind = "git archive $($sha.Substring(0, 12)) -- $($r.Export -join ' ')"
    } else {
        Invoke-Git $src @('worktree', 'add', '--detach', $dst, $sha) | Out-Null
        $kind = 'git worktree (detached)'
    }
    $trees[$Key] = [pscustomobject]@{ Key = $Key; Source = $src; Path = $dst; Commit = $sha; Ref = $r.Ref; Kind = $kind; Worktree = -not $r.ContainsKey('Export') }
    $trees[$Key]
}

function Resolve-Exe([string]$Token) {
    switch ($Token) {
        'dotnet' { $dotnet } 'dotnet10' { $dotnet10 } 'py' { $py }
        'pwsh' { (Get-Process -Id $PID).Path }
        'msbuild' {
            $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
            if (-not (Test-Path -LiteralPath $vswhere)) { return $null }
            & $vswhere -latest -products * -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | Select-Object -First 1
        }
        default { $Token }
    }
}

function Expand-Arg([string]$a, $tree, [string]$work) {
    $a = $a.Replace('{TREE}', $tree.Path).Replace('{GAME}', $gameFull).Replace('{ART}', (Join-Path $treeRoot 'apis-artifacts'))
    $a.Replace('{WORK}', $work).Replace('{LOGS}', $logDir).Replace('{CRUSADER}', (Join-Path $gameFull $CrusaderDll))
}
function ConvertTo-Dict([hashtable]$h) {
    $d = [Collections.Generic.Dictionary[string, string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($k in $h.Keys) { $d[[string]$k] = $(if ($null -eq $h[$k]) { $null } else { [string]$h[$k] }) }
    , $d
}

$results = [System.Collections.Generic.List[object]]::new()
function Add-Result($suite, [string]$Result, $Counts, [double]$Seconds, [string]$Log, [string]$Commit, [string]$Commands, [string]$Note, [string]$Tree = '') {
    $results.Add([pscustomobject][ordered]@{
            Id = $suite.Id; Name = $suite.Name; Layer = $suite.Layer; Repo = $Repos[$suite.Repo].Dir; Commit = $Commit; Tree = $Tree
            Result = $Result; Passed = $Counts.Passed; Failed = $Counts.Failed; Skipped = $Counts.Skipped
            Seconds = [Math]::Round($Seconds, 1); Log = $Log; Commands = $Commands; Note = $Note
        })
    $cnt = if ($null -ne $Counts.Passed) { " $($Counts.Passed)/$($Counts.Failed)/$($Counts.Skipped)" } else { '' }
    Write-Host ("  {0,-26} {1,-10}{2} {3:N0}s{4}" -f $suite.Id, $Result, $cnt, $Seconds, $(if ($Note) { "  ($Note)" } else { '' }))
}

# ------------------------------------------------------------------ L1 / L2
function Invoke-Suite($suite) {
    $log = Join-Path $logDir "$($suite.Id).log"
    $counts = @{ Passed = $null; Failed = $null; Skipped = $null }
    try {
        foreach ($n in @($(if ($suite.PSObject.Properties['Needs']) { $suite.Needs }))) { Get-Tree $n | Out-Null }
        $tree = Get-Tree $suite.Repo
    } catch {
        Add-Result $suite 'FAIL' $counts 0 $log '' '' "tree: $($_.Exception.Message)"; return
    }
    if ($suite.PSObject.Properties['RequirePath'] -and -not (Test-Path -LiteralPath (Join-Path $tree.Path $suite.RequirePath))) {
        Add-Result $suite 'SKIP' $counts 0 '' $tree.Commit '' "$($suite.RequirePath) is not in $($tree.Ref) $($tree.Commit.Substring(0, 12))" $tree.Kind; return
    }
    $cenv = @{} + $BaseEnv
    if ($suite.Repo -eq 'apishared') {
        # APIShared targets net10; its nested Content build calls plain `dotnet`, so the SDK 10 host goes first on the CHILD path
        $cenv.DOTNET_ROOT = $dn10Root; $cenv.DOTNET_MULTILEVEL_LOOKUP = '0'; $cenv.PATH = "$dn10Root;$($env:PATH)"
        $cenv.APISHARED_TEST_SOURCE_ROOT = $tree.Path
    }
    $work = Join-Path $treeRoot "work-$($suite.Id)"
    $cmds = @(); $fail = @(); $secs = 0.0
    foreach ($st in $suite.Steps) {
        $exe = Resolve-Exe $st.Exe
        $a = @($st.Args | ForEach-Object { Expand-Arg $_ $tree $work })
        if ($a -contains $work) { New-Item -ItemType Directory -Force -Path $work | Out-Null }
        $cmd = Format-Cmd $st.Exe $a
        $cmds += $cmd
        $stepEnv = @{} + $cenv; foreach ($k in $st.Env.Keys) { $stepEnv[$k] = $st.Env[$k] }
        Add-Content -LiteralPath $log -Value "`n===== [$($st.Label)] $cmd`n===== cwd $($tree.Path)  $(Get-Date -Format o)"
        $start = (Get-Item -LiteralPath $log).Length
        $r = [ScRun]::Run($exe, [string[]]$a, $tree.Path, (ConvertTo-Dict $stepEnv), $st.Timeout, $log)
        $secs += $r.Seconds
        Add-Content -LiteralPath $log -Value "===== exit $($r.ExitCode)$(if ($r.TimedOut) { ' (timeout)' }) after $([Math]::Round($r.Seconds, 1)) s"
        $bytes = [IO.File]::ReadAllBytes($log)
        $text = [Text.Encoding]::UTF8.GetString($bytes, [int]$start, [int]($bytes.Length - $start))
        $c = Get-Counts $text $st.Parse
        if (-not $st.Setup) {
            # a script without any count line counts as one test, by its exit code
            if ($null -eq $c.Passed -and $st.Parse -ne 'none') { $c = @{ Passed = [int]($r.ExitCode -eq 0); Failed = [int]($r.ExitCode -ne 0); Skipped = 0 } }
            Add-Count $counts $c
        }
        if ($r.TimedOut) { $fail += "$($st.Label): timeout $($st.Timeout) s" }
        elseif ($r.ExitCode -ne 0) { $fail += "$($st.Label): exit $($r.ExitCode)" }
        elseif ($c.Failed) { $fail += "$($st.Label): $($c.Failed) failed" }
        if ($st.Setup -and $fail.Count) { break }
    }
    Add-Result $suite $(if ($fail.Count) { 'FAIL' } else { 'PASS' }) $counts $secs $log $tree.Commit ($cmds -join "`n") ($fail -join '; ') $tree.Kind
}

# ------------------------------------------------------------------ L3
function Get-RunnerFileState {
    $paths = @('tools/selftest/run_headless.ps1', 'tools/selftest/RunnerLib.ps1', 'tools/selftest/HiddenDesktopProcess.cs', 'tools/selftest/collect_memory.ps1',
        'tools/selftest/known_issues.json', 'tools/selftest/h1_handicap', 'tools/selftest/s2_speed_targets.json', 'tools/selftest/BindingCheck', 'runtime/selftest',
        'tools/selftest/rig_foreign_state.py')
    $dirty = @(& git --no-optional-locks -C $ByzRepo status --porcelain -- @paths 2>$null)
    [pscustomobject]@{ Head = (& git --no-optional-locks -C $ByzRepo rev-parse HEAD).Trim(); Dirty = $dirty }
}

<#
  Another session's temporary rig state, which the runner's lock checks cannot see once that session released its
  locks (2026-12-10: S1/T1/H1 ran on a Tweaker test build installed by receipt). rig_foreign_state.py reads the rig's
  install journal (an install after the rig's profile composition with no rollback of its receipt) and WORK_LOG.md
  (an open claim naming SHCDE-rig that is not -WorkLogClaim). Returns $null when clear, else the BLOCKED reason.
#>
function Get-RigForeignState {
    $tool = Join-Path $ByzRepo 'tools\selftest\rig_foreign_state.py'
    $out = & $py -3 -I $tool --game $gameFull --worklog (Join-Path $ByzRepo 'WORK_LOG.md') --own-claim $WorkLogClaim --claim-max-age-days $RigClaimMaxAgeDays 2>&1
    $code = $LASTEXITCODE
    $j = try { ($out | Where-Object { $_ -is [string] }) -join "`n" | ConvertFrom-Json } catch { $null }
    if (-not $j) { return [pscustomobject]@{ Block = "rig state check gave no verdict (exit $code): $(($out | Select-Object -Last 3) -join ' ')"; Stale = @() } }
    $stale = @($j.staleClaims | ForEach-Object { "stale open rig claim $($_.id) (WORK_LOG line $($_.line), $($_.date)): close or strike it" })
    $block = switch ($j.verdict) {
        'CLEAR' { $null }
        'FOREIGN' { 'the rig holds another session''s temporary state: ' + (@($j.reasons) -join ' | ') }
        default { 'rig state unknown: ' + (@($j.errors) -join ' | ') }
    }
    [pscustomobject]@{ Block = $block; Stale = $stale }
}

function Set-BqolSpriteMerge([string]$File, [byte]$Mode) {
    $b = [IO.File]::ReadAllBytes($File)
    $key = [byte[]](@(0xb4) + [Text.Encoding]::ASCII.GetBytes('SpriteSheetMergeMode') + @(0xc4, 0x01))
    $hits = 0
    for ($i = 0; $i -le $b.Length - $key.Length - 1; $i++) {
        $ok = $true
        for ($j = 0; $j -lt $key.Length; $j++) { if ($b[$i + $j] -ne $key[$j]) { $ok = $false; break } }
        if ($ok) { $b[$i + $key.Length] = $Mode; $hits++ }
    }
    if ($hits -eq 0) { throw "SpriteSheetMergeMode not found in $File" }
    [IO.File]::WriteAllBytes($File, $b)
    $hits
}

function Invoke-L3($suite) {
    $log = Join-Path $logDir "$($suite.Id).log"
    $counts = @{ Passed = $null; Failed = $null; Skipped = $null }
    if ($suite.PSObject.Properties['NotAutomated']) { Add-Result $suite 'SKIP' $counts 0 '' '' '' "not automated: $($suite.NotAutomated)"; return }
    $state = Get-RunnerFileState
    if ($state.Dirty.Count) { Add-Result $suite 'BLOCKED' $counts 0 '' $state.Head '' "runner files in the shared checkout are uncommitted: $($state.Dirty -join ', ')"; return }
    $rig = Get-RigForeignState
    $rigNote = @($rig.Stale)
    if ($rig.Block) {
        if (-not $AcceptForeignRigState) { Add-Result $suite 'BLOCKED' $counts 0 '' $state.Head '' (@($rig.Block) + $rigNote -join '; '); return }
        $rigNote += "ACCEPTED (-AcceptForeignRigState): $($rig.Block)"
    }
    $pwshExe = Resolve-Exe 'pwsh'
    $rargs = @('-NoProfile', '-File', $RunnerPath, '-Scenario', $suite.Scenario, '-GamePath', $gameFull, '-WorkLogClaim', $WorkLogClaim) + @($suite.RunnerArgs)
    $commit = "runner $($state.Head.Substring(0, 12))"
    $note = @()
    $secs = 0.0
    if ($suite.PSObject.Properties['BuildH1Driver']) {
        $tree = Get-Tree $suite.Repo
        $msb = Resolve-Exe 'msbuild'
        if (-not $msb) { Add-Result $suite 'BLOCKED' $counts 0 $log $tree.Commit '' 'MSBuild (Visual Studio) not found for the H1 driver build'; return }
        $proj = Join-Path $tree.Path 'tests\CrusaderDEHandicap.SelfTest\CrusaderDEHandicap.SelfTest.csproj'
        $ba = @($proj, '-restore', '/t:Build', '/p:Configuration=Release', "/p:GameDir=$gameFull", '/v:minimal', '/nologo', '/nodeReuse:false')
        Add-Content -LiteralPath $log -Value "===== [build H1 driver] $(Format-Cmd 'msbuild' $ba)"
        $r = [ScRun]::Run($msb, [string[]]$ba, $tree.Path, (ConvertTo-Dict $BaseEnv), 900, $log)
        $secs += $r.Seconds
        $drv = Join-Path $tree.Path 'tests\CrusaderDEHandicap.SelfTest\bin\Release\CrusaderDEHandicap.SelfTest.dll'
        if ($r.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $drv)) { Add-Result $suite 'FAIL' $counts $secs $log $tree.Commit '' "H1 driver build failed (exit $($r.ExitCode))"; return }
        $rargs += @('-HandicapDriver', $drv)
        $commit = "$($tree.Commit.Substring(0, 12)) (driver); $commit"
    }
    $cmd = Format-Cmd 'pwsh' $rargs
    # The runner's own dry run (writes nothing, takes no lock) decides first: a refusal that passes with time (RAM,
    # commit, a game or another runner running, the install lock) holds; any other refusal (for example the rig lacks
    # the plugin build the scenario needs) is BLOCKED at once. Then hold for the author's game and RAM. All L3 suites
    # share one hold budget, -L3HoldMinutes. The dry run repeats every 5 minutes while holding and right before a launch.
    # consequences of another live run (its lock, active-run record, installed harness, game process) clear when it ends
    $transient = '^(Available physical RAM|Available system commitment|Game not running|No other self-test runner|Install lock free|No unfinished earlier run|No self-test plugin installed already)'
    $lastDry = [datetime]::MinValue; $dryOk = $false; $dryWhy = @(); $held = $false; $dryLog = $log
    :attempt while ($true) {
        while ($true) {
            $why = @()
            if (Test-AuthorGame) { $why += "the author's game ($AuthorGame) is running" }
            $avail = [ScRun]::AvailablePhysGiB()
            if ($avail -lt $L3MinAvailableGB) { $why += ('available RAM {0:N2} GiB < {1} GiB' -f $avail, $L3MinAvailableGB) }
            $age = ((Get-Date) - $lastDry).TotalSeconds
            if ($age -ge 300 -or (-not $why.Count -and $age -ge 60)) {
                Add-Content -LiteralPath $dryLog -Value "===== [dry run] $cmd -DryRun  $(Get-Date -Format o)"
                $start = (Get-Item -LiteralPath $dryLog).Length
                $r = [ScRun]::Run($pwshExe, [string[]]($rargs + '-DryRun'), $ByzRepo, (ConvertTo-Dict $BaseEnv), 900, $dryLog)
                $secs += $r.Seconds; $lastDry = Get-Date
                $bytes = [IO.File]::ReadAllBytes($dryLog)
                $dry = [Text.Encoding]::UTF8.GetString($bytes, [int]$start, [int]($bytes.Length - $start))
                $dryLog = Join-Path $logDir "$($suite.Id)-dryrun-latest.log"   # later dry runs: one overwritten file
                Remove-Item -LiteralPath $dryLog -ErrorAction SilentlyContinue; New-Item -ItemType File -Path $dryLog | Out-Null
                $dryOk = $dry -match 'A real run would start'
                if (-not $dryOk) {
                    if ($dry -notmatch 'A real run would be REFUSED') { Add-Result $suite 'BLOCKED' $counts $secs $log $commit $cmd "runner dry run gave no verdict (exit $($r.ExitCode))"; return }
                    $dryWhy = @(Get-RefuseReasons $dry)
                    if (@($dryWhy | Where-Object { $_ -notmatch $transient }).Count) {
                        Add-Result $suite 'BLOCKED' $counts $secs $log $commit $cmd ("runner preflight refused: " + ($dryWhy -join ' | ')); return
                    }
                }
            }
            if (-not $dryOk) { $why += $dryWhy }
            if (-not $why.Count) { break }
            if ($script:L3HeldSeconds -ge $L3HoldMinutes * 60) {
                Add-Result $suite 'BLOCKED' $counts $secs $log $commit $cmd "L3 hold budget ($L3HoldMinutes min) spent: $($why -join ' | ')"; return
            }
            if (-not $held) { Write-Host "  $($suite.Id): holding (shared budget $L3HoldMinutes min): $($why -join ' | ')" }
            $held = $true
            Add-Content -LiteralPath $log -Value "$(Get-Date -Format o) holding: $($why -join ' | ')"
            Start-Sleep -Seconds 60
            $script:L3HeldSeconds += 60; $secs += 60
        }
        # the rig again right before the launch: a session may have installed while this one held
        $rig = Get-RigForeignState
        if ($rig.Block -and -not $AcceptForeignRigState) { Add-Result $suite 'BLOCKED' $counts $secs $log $commit $cmd "right before the launch: $($rig.Block)"; return }
        $admitted = 'admitted at {0:N2} GiB available' -f [ScRun]::AvailablePhysGiB()
        # Bugfixes and QoL sprite-sheet merge Off for the run (rig memory workaround), restored by hash afterwards
        $bqolFile = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'SHCDE\APIShared\BugfixesAndQoL_Serp\settings.msgpack'
        $bqolLoaded = [bool](Get-ChildItem -LiteralPath (Join-Path $gameFull 'BepInEx\plugins') -Directory -ErrorAction SilentlyContinue | Where-Object Name -match 'BugfixesAndQoL')
        $bqolHash = $null; $bqolCopy = $null; $bqolNote = $null
        if ($bqolLoaded -and (Test-Path -LiteralPath $bqolFile)) {
            $bqolHash = Get-Sha256 $bqolFile
            $bqolCopy = Join-Path $outDir "bqol-settings-before-$($suite.Id).msgpack"
            Copy-Item -LiteralPath $bqolFile -Destination $bqolCopy -Force
            $bqolNote = "BQoL SpriteSheetMergeMode Off at $(Set-BqolSpriteMerge $bqolFile 2) place(s) for the run"
        } elseif (-not $bqolLoaded) { $bqolNote = 'BQoL not in the rig profile: no sprite-merge workaround' }
        try {
            # the real run, detached (the runner finishes and restores even if this script dies)
            Add-Content -LiteralPath $log -Value "===== [run] $cmd -Detach  $(Get-Date -Format o)"
            $before = (Get-Item -LiteralPath $log).Length
            $r = [ScRun]::Run($pwshExe, [string[]]($rargs + '-Detach'), $ByzRepo, (ConvertTo-Dict $BaseEnv), 900, $log)
            $secs += $r.Seconds
            $bytes = [IO.File]::ReadAllBytes($log)
            $out = [Text.Encoding]::UTF8.GetString($bytes, [int]$before, [int]($bytes.Length - $before))
            $rm = [regex]::Match($out, 'DETACHED:[^\r\n]*Run folder ([A-Za-z]:\\[^\r\n]+)')
            if (-not $rm.Success) {
                $why = @(Get-RefuseReasons $out)
                if ($why.Count -and -not @($why | Where-Object { $_ -notmatch $transient }).Count -and $script:L3HeldSeconds -lt $L3HoldMinutes * 60) { $lastDry = [datetime]::MinValue; continue attempt }
                Add-Result $suite 'BLOCKED' $counts $secs $log $commit $cmd "runner did not start (exit $($r.ExitCode)): $($why -join ' | ')"; return
            }
            $runDir = $rm.Groups[1].Value.Trim()
            $overall = Join-Path $runDir 'overall.txt'
            $sw = [Diagnostics.Stopwatch]::StartNew()
            while (-not (Test-Path -LiteralPath $overall) -and $sw.Elapsed.TotalMinutes -lt 120) { Start-Sleep -Seconds 20 }
            $secs += $sw.Elapsed.TotalSeconds
            if (-not (Test-Path -LiteralPath $overall)) { Add-Result $suite 'INCOMPLETE' $counts $secs $runDir $commit $cmd "no overall.txt after 120 min; runner still running? see $runDir\runner.log"; return }
            Start-Sleep -Seconds 2
            $ov = @(Get-Content -LiteralPath $overall)
            $verdict = if ($ov.Count -and $ov[0] -match '^OVERALL\s+(\w+)') { $Matches[1] } else { 'UNKNOWN' }
            if ($verdict -eq 'REFUSED') {
                # the detached child's own preflight refused (RAM moves between the dry run and the launch)
                $why = @(Get-RefuseReasons ($ov -join "`n"))
                Add-Content -LiteralPath $log -Value "$(Get-Date -Format o) detached run $runDir REFUSED: $($why -join ' | ')"
                if ($why.Count -and -not @($why | Where-Object { $_ -notmatch $transient }).Count -and $script:L3HeldSeconds -lt $L3HoldMinutes * 60) {
                    Start-Sleep -Seconds 60; $script:L3HeldSeconds += 60; $secs += 60; $lastDry = [datetime]::MinValue
                    continue attempt
                }
                Add-Result $suite 'BLOCKED' $counts $secs $runDir $commit $cmd "runner refused: $($why -join ' | ')"; return
            }
            foreach ($f in 'overall.txt', 'result.txt', 'hc-result.txt', 'cdt-result.txt') { $src = Join-Path $runDir $f; if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $logDir "$($suite.Id)-$f") } }
            $counts.Passed = @($ov | Where-Object { $_ -match '^PASS\b' }).Count
            $counts.Failed = @($ov | Where-Object { $_ -match '^FAIL\b' }).Count
            $counts.Skipped = @($ov | Where-Object { $_ -match '^SKIP\b' }).Count
            $note = @($admitted, $bqolNote) + $rigNote + @($ov | Where-Object { $_ -match '^END ' } | Select-Object -Last 1) | Where-Object { $_ }
            $res = switch ($verdict) { 'PASS' { 'PASS' } 'FAIL' { 'FAIL' } 'INCOMPLETE' { 'INCOMPLETE' } default { 'FAIL' } }
            Add-Result $suite $res $counts $secs $runDir $commit $cmd ($note -join '; ')
            return
        } finally {
            if ($bqolHash) {
                Copy-Item -LiteralPath $bqolCopy -Destination $bqolFile -Force
                if ((Get-Sha256 $bqolFile) -ne $bqolHash) { Write-Warning "BQoL settings restore hash mismatch: $bqolFile (copy at $bqolCopy)" }
                else { Add-Content -LiteralPath $log -Value "BQoL settings restored to sha256 $bqolHash" }
            }
        }
    }
}

function Get-RefuseReasons([string]$Text) {
    foreach ($line in [regex]::Matches($Text, '(?m)^\s*REFUSE\s+(?:\[\w+\]\s*)?(.+)$')) {
        $t = $line.Groups[1].Value.Trim(); if ($t.Length -gt 240) { $t.Substring(0, 237) + '...' } else { $t }
    }
}

# ------------------------------------------------------------------ run
try {
    $script:L3HeldSeconds = 0
    foreach ($suite in $selected) {
        try { if ($suite.Layer -eq 'L3') { Invoke-L3 $suite } else { Invoke-Suite $suite } }
        catch { Add-Result $suite 'FAIL' @{ Passed = $null; Failed = $null; Skipped = $null } 0 '' '' '' "run_all_suites error: $($_.Exception.Message) (line $($_.InvocationInfo.ScriptLineNumber))" }
    }
} finally {
    if (-not $KeepWorktrees) {
        foreach ($t in $trees.Values) {
            try {
                if ($t.Worktree) { Invoke-Git $t.Source @('worktree', 'remove', '--force', $t.Path) | Out-Null }
                elseif (Test-Path -LiteralPath $t.Path) {
                    if (Get-ChildItem -LiteralPath $t.Path -Recurse -Force -Attributes ReparsePoint -ErrorAction SilentlyContinue) { Write-Warning "kept $($t.Path): it holds a reparse point" }
                    else { Remove-Item -LiteralPath $t.Path -Recurse -Force }
                }
            } catch { Write-Warning "tree cleanup $($t.Path): $($_.Exception.Message)" }
        }
        if ((Test-Path -LiteralPath $treeRoot) -and -not (Get-ChildItem -LiteralPath $treeRoot -Force -Attributes ReparsePoint -Recurse -ErrorAction SilentlyContinue)) {
            Remove-Item -LiteralPath $treeRoot -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

# ------------------------------------------------------------------ scorecard
$rank = @{ PASS = 0; SKIP = 0; INCOMPLETE = 2; BLOCKED = 2; FAIL = 1 }
$exit = 0
foreach ($r in $results) { if ($r.Result -eq 'FAIL') { $exit = 1 } elseif ($rank[$r.Result] -eq 2 -and $exit -eq 0) { $exit = 2 } }
$overallWord = switch ($exit) { 0 { 'PASS' } 1 { 'FAIL' } 2 { 'INCOMPLETE' } }
$tally = ($results | Group-Object Result | ForEach-Object { "$($_.Count) $($_.Name)" }) -join ', '
$sb = [Text.StringBuilder]::new()
[void]$sb.AppendLine("# SHCDE rig scorecard $(Get-Date $t0 -Format 'yyyy-MM-dd HH:mm')")
[void]$sb.AppendLine()
[void]$sb.AppendLine("**$overallWord** ($tally). Mode: $(if ($WithL3) { 'L1 + L2 + L3' } else { 'L1 + L2' }). Duration $([Math]::Round(((Get-Date) - $t0).TotalMinutes, 1)) min.")
[void]$sb.AppendLine()
[void]$sb.AppendLine("Game ``$($game.Path)``$(if ($game.Profile) { " (rig profile ``$($game.Profile)``)" }): CrusaderDE.dll sha256 ``$($game.CrusaderDE)``, Assembly-CSharp.dll sha256 ``$($game.AssemblyCSharp)``, Script Extender $($game.ScriptExtender).")
[void]$sb.AppendLine()
[void]$sb.AppendLine('Counts are passed / failed / skipped. L3 counts are the runner''s PASS/FAIL/SKIP lines in overall.txt; its log column is the run folder.')
[void]$sb.AppendLine()
[void]$sb.AppendLine('| Suite | Layer | Repo | Commit | Result | Passed | Failed | Skipped | Duration | Log | Note |')
[void]$sb.AppendLine('| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- | --- |')
foreach ($r in $results) {
    $commitCell = if ($r.Commit -match '^[0-9a-f]{40}$') { $r.Commit.Substring(0, 12) } else { $r.Commit }
    $logCell = if ($r.Log) { "``$($r.Log.Replace($outDir + '\', ''))``" } else { '' }
    $noteCell = ($r.Note -replace '\|', '/' -replace '[\r\n]+', ' ')
    [void]$sb.AppendLine("| $($r.Name) (``$($r.Id)``) | $($r.Layer) | $($r.Repo) | $commitCell | **$($r.Result)** | $($r.Passed) | $($r.Failed) | $($r.Skipped) | $([Math]::Round($r.Seconds))s | $logCell | $noteCell |")
}
[void]$sb.AppendLine()
[void]$sb.AppendLine('## Commands')
[void]$sb.AppendLine()
[void]$sb.AppendLine("Each L1/L2 suite ran in a fresh tree of its commit under ``$treeRoot`` (removed afterwards unless -KeepWorktrees); L3 ran through ``$RunnerPath`` from the shared checkout.")
foreach ($r in ($results | Where-Object Commands)) {
    [void]$sb.AppendLine()
    [void]$sb.AppendLine("- ``$($r.Id)`` ($($r.Tree)):")
    foreach ($c in ($r.Commands -split "`n")) { [void]$sb.AppendLine("  - ``$c``") }
}
$md = $sb.ToString()
[IO.File]::WriteAllText((Join-Path $outDir 'SCORECARD.md'), $md, [Text.UTF8Encoding]::new($false))
[ordered]@{
    Schema = 'shcde-scorecard/1'; Started = $t0.ToString('o'); Finished = (Get-Date).ToString('o'); Overall = $overallWord; ExitCode = $exit
    WithL3 = [bool]$WithL3; Game = $game; Trees = @($trees.Values | ForEach-Object { [ordered]@{ Repo = $Repos[$_.Key].Dir; Ref = $_.Ref; Commit = $_.Commit; Kind = $_.Kind } })
    Suites = $results
} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $outDir 'scorecard.json') -Encoding utf8NoBOM
Write-Host "$overallWord ($tally): $(Join-Path $outDir 'SCORECARD.md')"
exit $exit

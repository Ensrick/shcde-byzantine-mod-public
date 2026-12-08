<#
.SYNOPSIS
    Offline tests of tools/selftest/RunnerLib.ps1 on a fixture folder (never the game): signatures, before-copies,
    the attributed restore (only the run's own changes are put back; an edit outside the game's lifetime is left in
    place), crash-dump preservation against the Script Extender's start-up trim, the BepInEx load-order comparison,
    Unity exception scanning, the state-file round trip, AbiCheck parsing, memory cap, memory safety parameters,
    the OVERALL verdict and exit code (memory-floor environment abort), WORK_LOG claim, provenance, the commit state
    of the verdict inputs (on a fixture git repository in -WorkDir).
.EXAMPLE
    pwsh -NoProfile -File tools\selftest\test_runner_lib.ps1 -WorkDir <empty scratch folder>
    Exit 0 when every case passes. The fixture is left in -WorkDir (nothing is deleted).
#>
param([string]$WorkDir = (Join-Path ([IO.Path]::GetTempPath()) ('byz-selftest-libtest-' + [guid]::NewGuid().ToString('N').Substring(0, 8))))
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'RunnerLib.ps1')
$script:pass = 0; $script:fail = 0
function T([string]$name, [bool]$ok, [string]$detail = '') {
    if ($ok) { $script:pass++ } else { $script:fail++ }
    Write-Host ("{0} {1}{2}" -f $(if ($ok) { 'PASS' } else { 'FAIL' }), $name, $(if ($detail) { ": $detail" } else { '' }))
}

if ((Test-Path -LiteralPath $WorkDir) -and @(Get-ChildItem -LiteralPath $WorkDir -Force).Count) { throw "WorkDir must be new or empty: $WorkDir" }
$game = Join-Path $WorkDir 'game'
$run = Join-Path $WorkDir 'run'

# ---- actual result snapshots: no game, one owned producer thread, bounded at five seconds including cleanup
$resultDir = Join-Path $WorkDir 'result-reader'
[IO.Directory]::CreateDirectory($resultDir) | Out-Null
$resultFile = Join-Path $resultDir 'result.txt'
$r = Read-DriverResult $resultFile
T 'result: absent snapshot cannot finish or pass' (-not $r.Available -and -not $r.Complete -and (Get-OverallVerdict @('PASS runner') $r.Lines $r.Available '') -eq 'FAIL')
[IO.File]::WriteAllText($resultFile, "FAIL`nFAIL the run did not finish`n", [Text.UTF8Encoding]::new($false))
$r = Read-DriverResult $resultFile
T 'result: provisional snapshot is readable but unfinished' ($r.Available -and -not $r.Complete -and $r.LastLine -eq 'FAIL the run did not finish')
foreach ($verdict in @('PASS', 'FAIL', 'INCOMPLETE')) {
    [IO.File]::WriteAllText($resultFile, "$verdict`nEND $verdict (fixture)`n", [Text.UTF8Encoding]::new($false))
    $r = Read-DriverResult $resultFile
    T "result: END $verdict retains one complete snapshot" ($r.Available -and $r.Complete -and $r.Lines[0] -eq $verdict -and $r.LastLine -eq "END $verdict (fixture)")
}
$previous = $r
[IO.File]::WriteAllText($resultFile + '.tmp', "FAIL`nprovisional replacement`n", [Text.UTF8Encoding]::new($false))
[IO.File]::Replace($resultFile + '.tmp', $resultFile, [NullString]::Value)
$r = Read-DriverResult $resultFile
T 'result: a replacement cannot mix a saved END with new lines' ($previous.Complete -and $previous.Lines[0] -eq 'INCOMPLETE' -and -not $r.Complete -and $r.Lines[0] -eq 'FAIL')
$held = [IO.File]::Open($resultFile, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
try {
    $r = Read-DriverResult $resultFile
    T 'result: sharing conflict stops after three attempts without END or PASS' (-not $r.Available -and -not $r.Complete -and $r.Attempts -eq 3 -and $r.Unavailable -like '*Win32 32*' -and (Get-OverallVerdict @('PASS runner') $r.Lines $r.Available '') -eq 'FAIL')
} finally { $held.Dispose() }
$threw = $false
try { Read-DriverResult $resultDir | Out-Null } catch { $threw = $_.Exception.GetBaseException() -is [UnauthorizedAccessException] }
T 'result: access errors are not suppressed as a busy snapshot' $threw
$threw = $false
try { Read-DriverResult (Join-Path $resultDir 'missing-parent/result.txt') | Out-Null } catch { $threw = $_.Exception.GetBaseException() -is [IO.DirectoryNotFoundException] }
T 'result: other I/O errors are not suppressed' $threw
[IO.File]::WriteAllBytes($resultFile, [byte[]](0xc3, 0x28))
$threw = $false
try { Read-DriverResult $resultFile | Out-Null } catch { $threw = $_.Exception.GetBaseException() -is [Text.DecoderFallbackException] }
T 'result: invalid UTF-8 is not suppressed' $threw

# Compile the real Evidence.cs unchanged. Only BepInEx logging is a controlled recording boundary.
$bridge = Join-Path $resultDir 'ResultPublisher.cs'
@'
using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
namespace BepInEx.Logging {
    public sealed class ManualLogSource {
        public int Errors;
        public void LogInfo(object data) { }
        public void LogWarning(object data) { }
        public void LogError(object data) { Interlocked.Increment(ref Errors); }
    }
}
public sealed class ResultPublisher : IDisposable {
    private readonly ByzantineSelfTest.Evidence evidence;
    private readonly BepInEx.Logging.ManualLogSource log = new BepInEx.Logging.ManualLogSource();
    private readonly Thread thread;
    private volatile bool stop;
    public int Publications;
    public string Fault;
    public int Errors { get { return log.Errors; } }
    public ResultPublisher(string directory) {
        Directory.CreateDirectory(directory);
        evidence = new ByzantineSelfTest.Evidence(log, directory, "offline-result-race", "S0", "fixture", "no-game");
        evidence.SimTick = 0;
        evidence.Note(new string('x', 10000));
        evidence.WriteResult(true);
        thread = new Thread(() => {
            var timer = Stopwatch.StartNew();
            try {
                while (!stop && timer.ElapsedMilliseconds < 3000) {
                    evidence.WriteResult(true);
                    Interlocked.Increment(ref Publications);
                }
            } catch (Exception ex) { Fault = ex.ToString(); }
        });
        thread.IsBackground = true;
        thread.Start();
    }
    public void Dispose() {
        stop = true;
        if (!thread.Join(2000)) throw new TimeoutException("Owned result publisher did not stop");
    }
}
'@ | Set-Content -LiteralPath $bridge -Encoding utf8
$evidenceSource = Join-Path $PSScriptRoot '../../runtime/selftest/src/Evidence.cs'
Add-Type -Path @($evidenceSource, $bridge) -ErrorAction Stop
$raceDir = Join-Path $resultDir 'atomic-publication'
$publisher = [ResultPublisher]::new($raceDir)
$raceFile = Join-Path $raceDir 'result.txt'
$timer = [Diagnostics.Stopwatch]::StartNew(); $reads = 0; $falseEnds = 0
try {
    while ($timer.ElapsedMilliseconds -lt 2000) {
        $r = Read-DriverResult $raceFile
        $reads++
        if ($r.Complete) { $falseEnds++ }
    }
} finally { $publisher.Dispose() }
T 'result: real Evidence atomic publications coexist with the shared snapshot reader' ($reads -gt 0 -and $publisher.Publications -gt 0 -and -not $publisher.Fault -and $publisher.Errors -eq 0 -and $falseEnds -eq 0) ("{0} snapshots, {1} real publications, {2} producer errors, {3} false END" -f $reads, $publisher.Publications, $publisher.Errors, $falseEnds)

function W([string]$rel, [string]$text) { $p = Join-Path $game $rel; New-Item -ItemType Directory -Path (Split-Path -Parent $p) -Force | Out-Null; [IO.File]::WriteAllText($p, $text) }
function WB([string]$rel, [byte[]]$bytes) { $p = Join-Path $game $rel; New-Item -ItemType Directory -Path (Split-Path -Parent $p) -Force | Out-Null; [IO.File]::WriteAllBytes($p, $bytes) }
function Touch([string]$rel, [datetime]$utc) { (Get-Item -LiteralPath (Join-Path $game $rel)).LastWriteTimeUtc = $utc }

# ---- fixture
WB 'BepInEx/plugins/A/A.dll' ([byte[]](1..200))
W 'BepInEx/plugins/A/state.json' '{"a":1}'
W 'BepInEx/plugins/A/notes.txt' 'unchanged'
W 'BepInEx/plugins/C/allowed.log' 'before'
W 'BepInEx/config/A.cfg' "[General]`r`nEnabled = true`r`n"
W 'BepInEx/config/B.cfg' 'b'
W 'BepInEx/config/Author.toml' 'author v1'
W 'BepInEx/LogOutput.log' 'author session log'
W 'BepInEx/cache/x.dat' 'cache'
WB 'Data/big.bin' ([byte[]](1..50))
W 'root.ini' 'root'
$old = [datetime]::UtcNow.AddHours(-2)
foreach ($r in @('BepInEx/plugins/A/A.dll', 'BepInEx/plugins/A/state.json', 'BepInEx/plugins/A/notes.txt', 'BepInEx/plugins/C/allowed.log', 'BepInEx/config/A.cfg', 'BepInEx/config/B.cfg', 'BepInEx/config/Author.toml', 'BepInEx/LogOutput.log', 'BepInEx/cache/x.dat', 'Data/big.bin', 'root.ini')) { Touch $r $old }
$zones = @('BepInEx/plugins', 'BepInEx/config')
$exclude = @('BepInEx/plugins_archive/*', 'BepInEx/crashdumps/*')

$hb = Get-ZoneSignatures -Root $game -Sub $zones -Mode Hash
T 'hash zone lists plugins and config only' (($hb.Keys -join ',') -eq 'BepInEx/plugins/A/A.dll,BepInEx/plugins/A/notes.txt,BepInEx/plugins/A/state.json,BepInEx/plugins/C/allowed.log,BepInEx/config/A.cfg,BepInEx/config/Author.toml,BepInEx/config/B.cfg') ($hb.Keys -join ',')
T 'hash is SHA-256 of the bytes' ($hb['BepInEx/config/B.cfg'] -eq '3e23e8160039594a33894f6564e1b1348bbd7a0088d42c4acb73eeaed59c009d') $hb['BepInEx/config/B.cfg']
$text = @(Get-SmallTextFiles $game 'BepInEx/plugins' 4MB)
T 'small text files exclude the DLL' ((($text | Sort-Object) -join ',') -eq 'BepInEx/plugins/A/notes.txt,BepInEx/plugins/A/state.json,BepInEx/plugins/C/allowed.log') ($text -join ',')
$copies = @($hb.Keys | Where-Object { $_ -like 'BepInEx/config/*' }) + $text + @('BepInEx/LogOutput.log', 'BepInEx/cache/x.dat', 'root.ini', $null, '')
$n = Backup-Files $game $copies (Join-Path $run 'before/files')
T 'before-copies made (nulls skipped)' ($n -eq 9) "$n copies"
$atLaunch = Get-ZoneSignatures -Root $game -Sub @('') -Mode Listing -Exclude $exclude
T 'before-copies match the launch listing (nothing to re-copy)' ((Sync-BeforeCopies $game $copies (Join-Path $run 'before/files') $atLaunch) -eq 0)

# ---- directory pruning: compare the actual production native path with the pruned path.
# [s]kip/* is semantically the same fixture exclusion as skip/* but cannot be pruned as a literal prefix.
# This avoids a rewritten traversal/hash oracle. The forwarding provider wrapper records commands only; it
# is not kernel tracing. Its accessible fixture plus the no-recursive-ancestor check proves our route never
# requests descent into skip. Actual junction parity and a controlled cloud-like directory entry also qualify
# native fallback; the latter is a provider-boundary simulation, not a test of installed OneDrive/reparse tags.
& {
    $fixture = Join-Path $WorkDir 'zone-pruning'
    function Put-ZoneFixture([string]$Rel, [string]$Value) {
        $path = Join-Path $fixture $Rel
        [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($path)) | Out-Null
        [IO.File]::WriteAllText($path, $Value)
    }
    foreach ($rel in @('root.txt', 'visible/a.txt', 'visible/deep/b.txt', 'visible/deep/omit1.tmp', 'skip/a.txt', 'skip/nested/b.txt', 'skip-parent/kept.txt', 'junction-target/kept.txt')) { Put-ZoneFixture $rel $rel }
    $junction = Join-Path $fixture 'junction-alias'
    $literal = @('SKIP\*', 'skip/nested/*', 'visible/*/omit?.tmp')
    $native = @('[s]kip/*', '[s]kip/nested/*', 'visible/*/omit?.tmp')
    foreach ($phase in @('initial', 'added', 'removed', 'renamed')) {
        if ($phase -eq 'added') { Put-ZoneFixture 'visible/new.txt' 'new'; Put-ZoneFixture 'skip/nested/added.txt' 'excluded new' }
        if ($phase -eq 'removed') { Move-Item -LiteralPath (Join-Path $fixture 'visible/a.txt') -Destination (Join-Path $WorkDir 'zone-pruning-removed.txt') -ErrorAction Stop }
        if ($phase -eq 'renamed') { Move-Item -LiteralPath (Join-Path $fixture 'visible/new.txt') -Destination (Join-Path $fixture 'visible/renamed.txt') -ErrorAction Stop }
        foreach ($mode in @('Hash', 'Listing')) {
            $candidate = Get-ZoneSignatures -Root $fixture -Mode $mode -Exclude $literal
            $reference = Get-ZoneSignatures -Root $fixture -Mode $mode -Exclude $native
            T "zone pruning: $phase $mode preserves native keys, order and values" ((Format-Signatures $candidate) -eq (Format-Signatures $reference))
            T "zone pruning: $phase $mode removes only matching files" ($candidate.Contains('root.txt') -and $candidate.Contains('skip-parent/kept.txt') -and $candidate.Contains('junction-target/kept.txt') -and -not $candidate.Contains('skip/a.txt') -and -not $candidate.Contains('visible/deep/omit1.tmp'))
        }
    }
    foreach ($top in @($false, $true)) {
        $a = Get-ZoneSignatures -Root $fixture -Sub @('visible', 'skip', 'missing') -Mode Listing -Exclude $literal -TopOnly:$top
        $b = Get-ZoneSignatures -Root $fixture -Sub @('visible', 'skip', 'missing') -Mode Listing -Exclude $native -TopOnly:$top
        T "zone pruning: Sub roots, missing roots and TopOnly=$top preserve native behavior" ((Format-Signatures $a) -eq (Format-Signatures $b))
    }
    foreach ($mode in @('Hash', 'Listing')) {
        $a = Get-ZoneSignatures -Root $fixture -Sub @('root.txt') -Mode $mode -Exclude @('root.txt/*')
        $b = Get-ZoneSignatures -Root $fixture -Sub @('root.txt') -Mode $mode -Exclude @('[r]oot.txt/*')
        T "zone pruning: explicit file Sub remains visible when only its hypothetical descendants are excluded ($mode)" ($a.Contains('root.txt') -and (Format-Signatures $a) -eq (Format-Signatures $b))
    }
    $lockedPath = Join-Path $fixture 'visible/deep/b.txt'
    $held = [IO.File]::Open($lockedPath, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    try {
        $candidateFailed = $false; $referenceFailed = $false
        try { Get-ZoneSignatures -Root $fixture -Mode Hash -Exclude $literal | Out-Null } catch { $candidateFailed = $true }
        try { Get-ZoneSignatures -Root $fixture -Mode Hash -Exclude $native | Out-Null } catch { $referenceFailed = $true }
        T 'zone pruning: included-file hash errors remain errors on both paths' ($candidateFailed -and $referenceFailed)
    } finally { $held.Dispose() }
    $script:zonePruneCommands = [Collections.Generic.List[object]]::new()
    function Get-ChildItem {
        [CmdletBinding()]
        param([string]$LiteralPath, [switch]$File, [switch]$Recurse, [switch]$Force)
        $script:zonePruneCommands.Add([pscustomobject]@{ Directory = [IO.Path]::GetFullPath($LiteralPath).TrimEnd('\', '/'); Recursive = [bool]$Recurse })
        Microsoft.PowerShell.Management\Get-ChildItem @PSBoundParameters
    }
    function Count-ExcludedDescent($Commands, [string]$ExcludedDirectory) {
        return @($Commands | Where-Object { $_.Directory.Equals($ExcludedDirectory, [StringComparison]::OrdinalIgnoreCase) -or $_.Directory.StartsWith($ExcludedDirectory + '\', [StringComparison]::OrdinalIgnoreCase) -or ($_.Recursive -and $ExcludedDirectory.StartsWith($_.Directory + '\', [StringComparison]::OrdinalIgnoreCase)) }).Count
    }
    $candidate = Get-ZoneSignatures -Root $fixture -Mode Listing -Exclude $literal
    $candidateCommands = $script:zonePruneCommands.ToArray()
    $script:zonePruneCommands.Clear()
    $reference = Get-ZoneSignatures -Root $fixture -Mode Listing -Exclude $native
    $excluded = [IO.Path]::GetFullPath((Join-Path $fixture 'skip'))
    T 'zone pruning: literal directory exclusion avoids descents while preserving native observables' ((Format-Signatures $candidate) -eq (Format-Signatures $reference) -and (Count-ExcludedDescent $candidateCommands $excluded) -eq 0 -and (Count-ExcludedDescent $script:zonePruneCommands $excluded) -gt 0)

    # Simulate a provider whose directory is marked ReparsePoint but is not a symlink/name surrogate.
    # The real files remain readable through the native recursive backend. Put the synthetic directory LAST
    # and ordinary files FIRST to detect a fallback that emits a partial frontier before restarting recursion.
    Put-ZoneFixture 'cloud-like/included.txt' 'included cloud file'
    & {
        $cloudPath = [IO.Path]::GetFullPath((Join-Path $fixture 'cloud-like'))
        $script:cloudCommands = [Collections.Generic.List[object]]::new()
        $script:cloudHashCalls = [Collections.Generic.List[string]]::new()
        $nativeHashCommand = Get-Command Get-FileSha256
        function Get-FileSha256([string]$path) {
            $script:cloudHashCalls.Add($path)
            & $nativeHashCommand $path
        }
        function Get-ChildItem {
            [CmdletBinding()]
            param([string]$LiteralPath, [switch]$File, [switch]$Recurse, [switch]$Force)
            $full = [IO.Path]::GetFullPath($LiteralPath).TrimEnd('\', '/')
            $script:cloudCommands.Add([pscustomobject]@{ Directory = $full; Recursive = [bool]$Recurse })
            if (-not $Recurse -and $full.Equals([IO.Path]::GetFullPath($fixture), [StringComparison]::OrdinalIgnoreCase)) {
                $entries = @(Microsoft.PowerShell.Management\Get-ChildItem @PSBoundParameters)
                foreach ($entry in $entries) { if (-not $entry.PSIsContainer) { $entry } }
                foreach ($entry in $entries) { if ($entry.PSIsContainer -and -not $entry.FullName.Equals($cloudPath, [StringComparison]::OrdinalIgnoreCase)) { $entry } }
                [pscustomobject]@{ FullName = $cloudPath; PSIsContainer = $true; Attributes = [IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint; LinkType = $null }
                return
            }
            Microsoft.PowerShell.Management\Get-ChildItem @PSBoundParameters
        }
        foreach ($mode in @('Hash', 'Listing')) {
            $script:cloudCommands.Clear(); $script:cloudHashCalls.Clear()
            $candidate = Get-ZoneSignatures -Root $fixture -Mode $mode -Exclude $literal
            $calls = $script:cloudCommands.ToArray(); $hashCalls = $script:cloudHashCalls.ToArray()
            $reference = Get-ZoneSignatures -Root $fixture -Mode $mode -Exclude $native
            T "zone pruning: cloud-like provider directory retains included subtree ($mode)" ($candidate.Contains('cloud-like/included.txt') -and (Format-Signatures $candidate) -eq (Format-Signatures $reference))
            $noDuplicateHash = $mode -ne 'Hash' -or ($hashCalls.Count -eq $candidate.Count -and @($hashCalls | Sort-Object -Unique).Count -eq $candidate.Count)
            T "zone pruning: reparse fallback restarts native ancestor before any partial emission ($mode)" ($calls.Count -eq 2 -and -not $calls[0].Recursive -and $calls[1].Recursive -and $calls[0].Directory -eq $calls[1].Directory -and $noDuplicateHash)
        }
    }
    # Actual Windows junction behavior remains the native provider's decision, including explicit Sub roots.
    New-Item -ItemType Junction -Path $junction -Target (Join-Path $fixture 'junction-target') -ErrorAction Stop | Out-Null
    foreach ($mode in @('Hash', 'Listing')) {
        $a = Get-ZoneSignatures -Root $fixture -Mode $mode -Exclude $literal
        $b = Get-ZoneSignatures -Root $fixture -Mode $mode -Exclude $native
        T "zone pruning: actual junction frontier matches native recursive behavior ($mode)" ((Format-Signatures $a) -eq (Format-Signatures $b))
    }
    $a = Get-ZoneSignatures -Root $fixture -Sub @('junction-alias') -Mode Listing -Exclude $literal
    $b = Get-ZoneSignatures -Root $fixture -Sub @('junction-alias') -Mode Listing -Exclude $native
    T 'zone pruning: explicit junction Sub root retains native enumeration' ((Format-Signatures $a) -eq (Format-Signatures $b))
}

# ---- the "game" runs: changes inside its lifetime
$launch = [datetime]::UtcNow
Start-Sleep -Milliseconds 30
W 'BepInEx/plugins/A/state.json' '{"a":2}'                 # changed by the run, has a before-copy
WB 'BepInEx/plugins/A/A.dll' ([byte[]](2..201))             # changed by the run, no before-copy (binary)
W 'BepInEx/plugins/C/allowed.log' 'after'                   # changed by the run, allowlisted
W 'BepInEx/plugins/B/session-1.log' 'new diagnostics'       # created by the run
New-Item -ItemType Directory -Path (Join-Path $WorkDir 'moved-away') -Force | Out-Null
Move-Item -LiteralPath (Join-Path $game 'BepInEx/config/B.cfg') -Destination (Join-Path $WorkDir 'moved-away/B.cfg')   # removed by the run (moved, nothing is deleted)
W 'BepInEx/LogOutput.log' 'self-test run log'               # changed by the run
W 'BepInEx/cache/new.dat' 'new cache'                       # created by the run
W 'root.ini' 'root changed'                                 # changed by the run
$exitAt = [datetime]::UtcNow
$atExit = Get-ZoneSignatures -Root $game -Sub @('') -Mode Listing -Exclude $exclude
# ---- after the exit, before the restore: the author edits a config and drops a file (never reverted)
Start-Sleep -Milliseconds 30
W 'BepInEx/config/Author.toml' 'author v2'
W 'BepInEx/config/AuthorNew.toml' 'new by the author'
W 'BepInEx/cache/new.dat' 'run then author'                 # created by the run, changed again after the exit

$now = Get-ZoneSignatures -Root $game -Sub @('') -Mode Listing -Exclude $exclude
$plan = @(Get-RestorePlan -AtLaunch $atLaunch -AtExit $atExit -Now $now)
$byRel = @{}; foreach ($p in $plan) { $byRel[$p.Rel] = $p }
T 'plan: 10 differences' ($plan.Count -eq 10) (($plan | ForEach-Object { "$($_.Attribution) $($_.Kind) $($_.Rel)" }) -join '; ')
T 'plan: run changes attributed to the run' (@(@('BepInEx/plugins/A/state.json', 'BepInEx/plugins/A/A.dll', 'BepInEx/plugins/B/session-1.log', 'BepInEx/config/B.cfg', 'BepInEx/LogOutput.log', 'root.ini') | Where-Object { $byRel[$_].Attribution -ne 'run' }).Count -eq 0)
T 'plan: an edit after the exit is outside' ($byRel['BepInEx/config/Author.toml'].Attribution -eq 'outside' -and $byRel['BepInEx/config/AuthorNew.toml'].Attribution -eq 'outside') $byRel['BepInEx/config/Author.toml'].Reason
T 'plan: a file the run made and someone changed again is outside' ($byRel['BepInEx/cache/new.dat'].Attribution -eq 'outside') $byRel['BepInEx/cache/new.dat'].Reason

$acts = @(Invoke-RestorePlan -Root $game -Plan $plan -BackupDir (Join-Path $run 'before/files') -AfterDir (Join-Path $run 'game-after') -CreatedDir (Join-Path $run 'game-created') -Allowlist @('BepInEx/plugins/C/*'))
$a = @{}; foreach ($x in $acts) { $a[$x.Rel] = $x }
T 'changed text file put back' ($a['BepInEx/plugins/A/state.json'].Ok -and (Get-Content -LiteralPath (Join-Path $game 'BepInEx/plugins/A/state.json') -Raw) -eq '{"a":1}')
T 'run version of the changed file kept' ((Get-Content -LiteralPath (Join-Path $run 'game-after/BepInEx/plugins/A/state.json') -Raw) -eq '{"a":2}')
T 'changed binary without a before-copy is a failed action' (-not $a['BepInEx/plugins/A/A.dll'].Ok) $a['BepInEx/plugins/A/A.dll'].Action
T 'created file moved into the run folder' ($a['BepInEx/plugins/B/session-1.log'].Ok -and -not (Test-Path -LiteralPath (Join-Path $game 'BepInEx/plugins/B/session-1.log')) -and (Test-Path -LiteralPath (Join-Path $run 'game-created/BepInEx/plugins/B/session-1.log')))
T 'removed file put back' ($a['BepInEx/config/B.cfg'].Ok -and (Get-Content -LiteralPath (Join-Path $game 'BepInEx/config/B.cfg') -Raw) -eq 'b')
T 'allowlisted change left as it is' ($a['BepInEx/plugins/C/allowed.log'].Action -like 'allowlisted*' -and (Get-Content -LiteralPath (Join-Path $game 'BepInEx/plugins/C/allowed.log') -Raw) -eq 'after')
T 'author edit after the exit NOT reverted' ($a['BepInEx/config/Author.toml'].Outside -and (Get-Content -LiteralPath (Join-Path $game 'BepInEx/config/Author.toml') -Raw) -eq 'author v2')
T 'author file after the exit NOT moved' ($a['BepInEx/config/AuthorNew.toml'].Outside -and (Test-Path -LiteralPath (Join-Path $game 'BepInEx/config/AuthorNew.toml')))
T 'author log put back, run log kept' ((Get-Content -LiteralPath (Join-Path $game 'BepInEx/LogOutput.log') -Raw) -eq 'author session log' -and (Get-Content -LiteralPath (Join-Path $run 'game-after/BepInEx/LogOutput.log') -Raw) -eq 'self-test run log')
T 'put-back file keeps its before time stamp' ((Get-Item -LiteralPath (Join-Path $game 'root.ini')).LastWriteTimeUtc -eq $old)
$hf = Get-ZoneSignatures -Root $game -Sub $zones -Mode Hash
$rest = @(Compare-Signatures $hb $hf | Where-Object { -not (Test-Allowlisted $_.Rel @('BepInEx/plugins/C/*')) -and @('BepInEx/config/Author.toml', 'BepInEx/config/AuthorNew.toml') -notcontains $_.Rel })
T 'after restore only the un-restorable binary differs (outside changes excluded)' ($rest.Count -eq 1 -and $rest[0].Rel -eq 'BepInEx/plugins/A/A.dll') (($rest | ForEach-Object Rel) -join ',')
$again = Get-ZoneSignatures -Root $game -Sub @('') -Mode Listing -Exclude $exclude
T 'restore is idempotent (second plan has only outside and failed items)' (@(Get-RestorePlan -AtLaunch $atLaunch -AtExit $atExit -Now $again | Where-Object { $_.Attribution -eq 'run' -and @('BepInEx/plugins/A/A.dll', 'BepInEx/plugins/C/allowed.log') -notcontains $_.Rel }).Count -eq 0)

# ---- recovery: no exit listing, attribution by file time inside the game's lifetime
$g2 = Join-Path $WorkDir 'game2'
New-Item -ItemType Directory -Path $g2 | Out-Null
[IO.File]::WriteAllText((Join-Path $g2 'in.cfg'), 'x'); (Get-Item (Join-Path $g2 'in.cfg')).LastWriteTimeUtc = $old
[IO.File]::WriteAllText((Join-Path $g2 'late.cfg'), 'x'); (Get-Item (Join-Path $g2 'late.cfg')).LastWriteTimeUtc = $old
[IO.File]::WriteAllText((Join-Path $g2 'gone.cfg'), 'x'); (Get-Item (Join-Path $g2 'gone.cfg')).LastWriteTimeUtc = $old
$l1 = Get-ZoneSignatures -Root $g2 -Sub @('') -Mode Listing
$t0 = [datetime]::UtcNow.AddMinutes(-10); $t1 = [datetime]::UtcNow.AddMinutes(-5)
[IO.File]::WriteAllText((Join-Path $g2 'in.cfg'), 'run'); (Get-Item (Join-Path $g2 'in.cfg')).LastWriteTimeUtc = $t0.AddMinutes(2)
[IO.File]::WriteAllText((Join-Path $g2 'late.cfg'), 'author'); (Get-Item (Join-Path $g2 'late.cfg')).LastWriteTimeUtc = $t1.AddMinutes(3)
Move-Item -LiteralPath (Join-Path $g2 'gone.cfg') -Destination (Join-Path $WorkDir 'moved-away/gone.cfg')
$rp = @(Get-RestorePlan -AtLaunch $l1 -AtExit $null -Now (Get-ZoneSignatures -Root $g2 -Sub @('') -Mode Listing) -WindowStartUtc $t0 -WindowEndUtc $t1)
$rb = @{}; foreach ($p in $rp) { $rb[$p.Rel] = $p }
T 'recovery: a change written inside the lifetime is the run''s' ($rb['in.cfg'].Attribution -eq 'run') $rb['in.cfg'].Reason
T 'recovery: a change written after the runner died is outside' ($rb['late.cfg'].Attribution -eq 'outside') $rb['late.cfg'].Reason
T 'recovery: a removal at an unknown time is outside' ($rb['gone.cfg'].Attribution -eq 'outside') $rb['gone.cfg'].Reason

# ---- crash dumps: the Script Extender's start-up trim deletes the oldest; they come back
$crash = Join-Path $WorkDir 'crashdumps'
New-Item -ItemType Directory -Path $crash | Out-Null
foreach ($i in 1..4) { [IO.File]::WriteAllText((Join-Path $crash "SHCDESE-crash-old$i-pid100-tid1.dmp"), "dump $i") }
$kept = Save-CrashDumps $crash (Join-Path $run 'before/crashdumps')
T 'crash dumps kept (hard links on one volume)' ($kept.Count -eq 4 -and @($kept.Values | Where-Object { $_.How -eq 'hardlink' }).Count -eq 4) (@($kept.Values | ForEach-Object How) -join ',')
foreach ($i in 1..2) { Move-Item -LiteralPath (Join-Path $crash "SHCDESE-crash-old$i-pid100-tid1.dmp") -Destination (Join-Path $WorkDir "moved-away/trim$i.dmp") }   # the SE trim (moved here: nothing is deleted)
[IO.File]::WriteAllText((Join-Path $crash 'SHCDESE-crash-new-pid4242-tid9.dmp'), 'run dump')
[IO.File]::WriteAllText((Join-Path $crash 'SHCDESE-crash-new-pid777-tid9.dmp'), 'someone else')
Save-JsonAtomic (Join-Path $run 'crashdumps.json') $kept    # the runner reads the kept list back from the run folder
$keptRead = Read-JsonFile (Join-Path $run 'crashdumps.json')
$cr = Restore-CrashDumps $crash (Join-Path $run 'before/crashdumps') $keptRead 4242 (Join-Path $run 'crashdumps')
T 'crash dumps: trimmed files restored' ($cr.Restored.Count -eq 2 -and (Get-Content -LiteralPath (Join-Path $crash 'SHCDESE-crash-old1-pid100-tid1.dmp') -Raw) -eq 'dump 1') ($cr.Restored -join ',')
T 'crash dumps: the run''s own moved to the run folder' ($cr.Own.Count -eq 1 -and (Test-Path -LiteralPath (Join-Path $run 'crashdumps/SHCDESE-crash-new-pid4242-tid9.dmp')) -and -not (Test-Path -LiteralPath (Join-Path $crash 'SHCDESE-crash-new-pid4242-tid9.dmp')))
T 'crash dumps: a foreign new file left in place' ($cr.Other.Count -eq 1 -and (Test-Path -LiteralPath (Join-Path $crash 'SHCDESE-crash-new-pid777-tid9.dmp')))
T 'crash dumps: nothing failed' ($cr.Failed.Count -eq 0)

# ---- BepInEx load order
$authorLog = @('[Message:   BepInEx] Chainloader started', '[Info   :   BepInEx] Loading [UU-ImGUI API 1.6.7]', '[Info   :   BepInEx] Loading [SHCDE-SE 2.14.1.0]', '[Info   :   BepInEx] Loading [Byzantine ABI guard 1.0.0]',
    '[Info   :   BepInEx] Loading [Byzantine SDK 1.0.0.3]', '[Info   :   BepInEx] Loading [Byzantine units 0.1.71]', '[Info   :   BepInEx] Loading [Lorrdy Subject 1.0.2]')
$runSame = @($authorLog[0..4]) + @('[Info   :   BepInEx] Loading [Byzantine self-test (never shipped) 0.1.0]') + @($authorLog[5..6])
$runMoved = @($authorLog[0..3]) + @('[Info   :   BepInEx] Loading [Byzantine units 0.1.71]', '[Info   :   BepInEx] Loading [Byzantine SDK 1.0.0.3]', '[Info   :   BepInEx] Loading [Lorrdy Subject 1.0.2]')
T 'load order parsed (name without version)' (((Get-LoadOrder $authorLog) -join ',') -eq 'UU-ImGUI API,SHCDE-SE,Byzantine ABI guard,Byzantine SDK,Byzantine units,Lorrdy Subject')
$c1 = Compare-LoadOrder (Get-LoadOrder $authorLog) (Get-LoadOrder $runSame) @('Byzantine self-test (never shipped)')
T 'load order: the harness alone added is the same order' ($c1.Same -eq $true -and $c1.Common -eq 6) $c1.Detail
$c2 = Compare-LoadOrder (Get-LoadOrder $authorLog) (Get-LoadOrder $runMoved) @('Byzantine self-test (never shipped)')
T 'load order: a moved plugin is a difference' ($c2.Same -eq $false) $c2.Detail
$c3 = Compare-LoadOrder @() (Get-LoadOrder $runSame)
T 'load order: no author lines is not comparable' ($null -eq $c3.Same) $c3.Detail

# ---- Unity exceptions with a Byzantine frame
$ulog = @('Initialize engine version', 'NullReferenceException: Object reference not set to an instance of an object', '  at ByzantineUnits.EditorPanel.Update () [0x00012] in <abc>:0 ', '  at ByzantineUnits.UnitsDriver.Update () [0x0] in <abc>:0 ', '',
    'ArgumentException: stock failure', '  at UnityEngine.Something.Do () [0x0] in <x>:0 ', '', 'InvalidOperationException: bad', 'ByzantinePreview.PreviewPlugin.Tick () (at <y>:0)', 'UnityEngine.Debug:LogException(Exception)', '')
$ux = Find-UnityExceptions $ulog
T 'unity.log: two Byzantine exception blocks, the stock one ignored' ($ux.Count -eq 2 -and $ux[0].Line -eq 2 -and $ux[1].Line -eq 9) (($ux | ForEach-Object Line) -join ',')

# Current G0 capture (2026-11-12): one original event + four emitted quotations.
$brOriginal = @'
[Error  :Border Rider approved action bank] [BR_R138] startup refused; existing Border Rider kept: System.IO.InvalidDataException: Installed Preview changed; Border Rider bridge requires a new contract check.
  at ByzantineBorderRiderActions.PreviewBridge..ctor (System.String expectedHash) [0x0007d] in <0a476c005c884f049fb215150e4c7ae7>:0
  at ByzantineBorderRiderActions.Runtime.Begin (BepInEx.Logging.ManualLogSource logger, System.String directory) [0x0002f] in <0a476c005c884f049fb215150e4c7ae7>:0
'@
$brIssueDefinition = @'
[Info   :Byzantine self-test (never shipped)] [ByzSelfTest] known issues known-issues.json sha256 5d4ffb462202f9393c28658828fdf40401270638e8bc7cd62fbd45d9e3d6107b: 1 entries: FWP-D2-05 [Error:Border Rider approved action bank] contains '[BR_R138] startup refused; existing Border Rider kept: System.IO.InvalidDataException: Installed Preview changed; Border Rider bridge requires a new contract check.' (max 1)
'@
$brKnownBz = @'
[Warning:Byzantine self-test (never shipped)] BZSTAT schema=1 kind=fault plugin=byzantine.selftest ver=0.1.9+159501574fb7a81ff6cd33510ce802ffae179ee9 sha256=7eb7fc508e0c21f76ad23d49e096554402a132680172d10cbbd336ee9a7fcd57 tick=0 utc=2026-11-12T12:10:07.929Z topic=log-error known=FWP-D2-05 check="Byzantine/companion sources logged no Error/Fatal line" line="line 2138 [Error:Border Rider approved action bank] [BR_R138] startup refused; existing Border Rider kept: System.IO.InvalidDataException: Installed Preview changed; Border Rider bridge requires a new contract check.\n  at ByzantineBorderRiderActions.PreviewBridge..ctor (System.String expectedHash) [0x0007d] in <0a476c005c884f049fb215150e4c7ae7>:0 \n  at ByzantineBorderRiderActions.Runtime.Begin (BepInEx.Logging.ManualLogSource logger, System.String directory) [0x0002f] in <0a476c005c884f049fb215150e4c7ae7>:0 "
'@
$brKnownNote = @'
[Info   :Byzantine self-test (never shipped)] [ByzSelfTest] KNOWN FWP-D2-05 (Byzantine/companion sources logged no Error/Fatal line): line 2138 [Error:Border Rider approved action bank] [BR_R138] startup refused; existing Border Rider kept: System.IO.InvalidDataException: Installed Preview changed; Border Rider bridge requires a new contract check.
  at ByzantineBorderRiderActions.PreviewBridge..ctor (System.String expectedHash) [0x0007d] in <0a476c005c884f049fb215150e4c7ae7>:0
  at ByzantineBorderRiderActions.Runtime.Begin (BepInEx.Logging.ManualLogSource logger, System.String directory) [0x0002f] in <0a476c005c884f049fb215150e4c7ae7>:0
'@
$brSummary = @'
[Warning:Byzantine self-test (never shipped)] [ByzSelfTest] FAIL Byzantine/companion sources logged no Error/Fatal line: 1 line(s), verbatim: line 2249 [Error:Landscape animal palettes] ANIMALS_REFUSED unreviewed SE binary; native animal behavior retained; 1 KNOWN line(s), not counted: FWP-D2-05: line 2138 [Error:Border Rider approved action bank] [BR_R138] startup refused; existing Border Rider kept: System.IO.InvalidDataException: Installed Preview changed; Border Rider bridge requires a new contract check.
  at ByzantineBorderRiderActions.PreviewBridge..ctor (System.String expectedHash) [0x0007d] in <0a476c005c884f049fb215150e4c7ae7>:0
  at ByzantineBorderRiderActions.Runtime.Begin (BepInEx.Logging.ManualLogSource logger, System.String directory) [0x0002f] in <0a476c005c884f049fb215150e4c7ae7>:0
'@

$capturedUnity = (($brOriginal, $brIssueDefinition, $brKnownBz, $brKnownNote, $brSummary) -join "`n`n") -split '\r?\n'
$capturedExceptions = Find-UnityExceptions $capturedUnity
T 'unity.log captured G0: only the original BR event is counted' ($capturedExceptions.Count -eq 1 -and $capturedExceptions[0].Line -eq 1 -and $capturedExceptions[0].Text.StartsWith('[Error  :Border Rider approved action bank]') -and $capturedExceptions[0].Text.Contains('at ByzantineBorderRiderActions.PreviewBridge..ctor'))
T 'unity.log captured G0: all-source scan still retains the actual known exception' ((Find-UnityExceptions $capturedUnity '.').Count -eq 1)
$repeatedBr = (($brOriginal, $brOriginal) -join "`n`n") -split '\r?\n'
T 'unity.log: identical real events are not content-deduplicated' ((Find-UnityExceptions $repeatedBr).Count -eq 2)
$stageFault = @('[Warning:Byzantine self-test (never shipped)] [ByzSelfTest] FAIL Stage Census: exception: System.TypeLoadException: actual self-test failure', '  at ByzantineSelfTest.SelfTestRun.Tick ()', '')
T 'unity.log: actual self-test Stage failure remains an exception' ((Find-UnityExceptions $stageFault).Count -eq 1)
$topicFault = $brKnownBz.Replace('topic=log-error', 'topic=exception')
T 'unity.log: BZSTAT actual exception topic is not a log replay' ((Find-UnityExceptions @($topicFault, '')).Count -eq 1)
$misleadingTopic = $brKnownBz.Replace('topic=log-error', 'topic=exception').Replace('kept:', 'kept: topic=log-error known=decoy')
T 'unity.log: markers inside quoted data cannot change the top-level topic' ((Find-UnityExceptions @($misleadingTopic, '')).Count -eq 1)
$duplicateKnown = $brKnownBz.Replace(' known=FWP-D2-05 ', ' known=FWP-D2-05 known=duplicate ')
T 'unity.log: duplicate BZSTAT fields are not accepted as a replay' ((Find-UnityExceptions @($duplicateKnown, '')).Count -eq 1)
$brokenQuote = $brKnownBz.TrimEnd().TrimEnd('"')
T 'unity.log: unterminated quoted BZSTAT is not hidden' ((Find-UnityExceptions @($brokenQuote, '')).Count -eq 1)
$nonHarnessQuote = $brKnownNote.Replace(':Byzantine self-test (never shipped)]', ':Other Byzantine plugin]')
T 'unity.log: another source with identical KNOWN text stays visible' ((Find-UnityExceptions ($nonHarnessQuote -split '\r?\n')).Count -eq 1)
$errorHarnessQuote = $brKnownNote.Replace('[Info   :', '[Error  :')
T 'unity.log: a self-test Error is never discarded as an Info quotation' ((Find-UnityExceptions ($errorHarnessQuote -split '\r?\n')).Count -eq 1)
$unknownHarness = @('[Info   :Byzantine self-test (never shipped)] genuine System.InvalidOperationException: KNOWN is merely text', '  at ByzantineSelfTest.Fixture.Step ()', '')
T 'unity.log: unfamiliar self-test Info failure stays visible' ((Find-UnityExceptions $unknownHarness).Count -eq 1)
$quotedContinuation = $brKnownNote.TrimEnd([char[]]"`r`n") -split '\r?\n'
$afterEcho = $quotedContinuation + @('NullReferenceException: separate actual failure', '  at ByzantineUnits.Driver.Update ()', '')
$afterEchoResult = Find-UnityExceptions $afterEcho
T 'unity.log: a new bare exception immediately after a quotation survives' ($afterEchoResult.Count -eq 1 -and $afterEchoResult[0].Text.StartsWith('NullReferenceException: separate actual failure'))
$indentedAfterEcho = $quotedContinuation + @('  NullReferenceException: separate indented failure', '  at ByzantineUnits.Driver.Update ()', '')
$indentedAfterEchoResult = Find-UnityExceptions $indentedAfterEcho
T 'unity.log: an indented new exception after a quotation is not swallowed' ($indentedAfterEchoResult.Count -eq 1 -and $indentedAfterEchoResult[0].Line -eq $quotedContinuation.Count + 1 -and $indentedAfterEchoResult[0].Text.TrimStart().StartsWith('NullReferenceException: separate indented failure'))
$rethrowAfterEcho = $quotedContinuation + @('Rethrow as InvalidOperationException: separate actual failure', '  at ByzantineUnits.Driver.Update ()', '')
$rethrowAfterEchoResult = Find-UnityExceptions $rethrowAfterEcho
T 'unity.log: a new Rethrow-as exception after a quotation stays visible' ($rethrowAfterEchoResult.Count -eq 1 -and $rethrowAfterEchoResult[0].Line -eq $quotedContinuation.Count + 1 -and $rethrowAfterEchoResult[0].Text.StartsWith('Rethrow as InvalidOperationException: separate actual failure'))
foreach ($unknownEnvelope in @(
    @('unknown issue filename', $brIssueDefinition.Replace('known-issues.json', 'another-file.json')),
    @('unknown log-error check', $brKnownBz.Replace('check="Byzantine/companion sources logged no Error/Fatal line"', 'check="Stage Census"')),
    @('empty known row', $brKnownBz.Replace('known=FWP-D2-05', 'known=""')),
    @('missing embedded occurrence', $brKnownBz.Replace('line="line 2138 [Error:Border Rider approved action bank] ', 'line="')),
    @('literal tab not produced by Quote', $brKnownBz.Replace('startup refused', ('startup' + "`t" + 'refused')))
)) {
    T ("unity.log: malformed/unfamiliar quotation stays visible ({0})" -f $unknownEnvelope[0]) ((Find-UnityExceptions @($unknownEnvelope[1], '')).Count -eq 1)
}

# ---- state file round trip
$sig = [ordered]@{ 'Stronghold Crusader Definitive Edition_Data/a b.txt' = '12|638000000000000000'; 'BepInEx/x.cfg' = '1|2' }
Save-JsonAtomic (Join-Path $run 'sig.json') $sig
$back = Read-SignatureFile (Join-Path $run 'sig.json')
T 'signature file round trip (paths with spaces)' ($back.Count -eq 2 -and $back['Stronghold Crusader Definitive Edition_Data/a b.txt'] -eq '12|638000000000000000')
T 'signature time parsed' ((Get-SignatureTimeUtc '12|638000000000000000') -eq [datetime]::new(638000000000000000, [DateTimeKind]::Utc))

# ---- parsing and policies
$r = Read-AbiCheckResult @('AbiCheck: SE 2.14.1.0', 'OK  x.dll', 'PASS: 29 assemblies link against SE 2.14.1.0; 8 warnings.') 0
T 'AbiCheck PASS parsed' ($r.Ok -and $r.Line -like 'PASS: 29*')
$r = Read-AbiCheckResult @('BROKEN y.dll', 'FAIL: 1 of 29 assemblies do not link') 2
T 'AbiCheck FAIL parsed' (-not $r.Ok -and $r.Line -like 'FAIL:*')
$r = Read-AbiCheckResult @('PASS: odd') 2
T 'AbiCheck nonzero exit is not ok' (-not $r.Ok)
T 'commit cap = commit headroom - margin' ((Get-JobMemoryCap ([UInt64](20GB)) 4 0 32) -eq [UInt64](16GB))
T 'commit cap at most the maximum' ((Get-JobMemoryCap ([UInt64](60GB)) 4 0 32) -eq [UInt64](32GB))
T 'commit cap explicit' ((Get-JobMemoryCap ([UInt64](20GB)) 4 16 32) -eq [UInt64](16GB))
T 'commit cap never negative' ((Get-JobMemoryCap ([UInt64](3GB)) 4 0 32) -eq 0)
T 'R0: 12.4 GB of physical RAM no longer sizes the cap (30 GB headroom gives 26 GB)' ((Get-JobMemoryCap ([UInt64](30GB)) 4 0 32) -eq [UInt64](26GB))
$m0 = Get-ScenarioMemoryNeed 'S0'; $m1 = Get-ScenarioMemoryNeed 'S1'; $m2 = Get-ScenarioMemoryNeed 'S2'
T 'memory profiles keep commit caps and distinguish measured resident allowances' ($m0.JobGB -eq 12 -and $m0.WorkingSetGB -eq 4 -and $m0.ReserveGB -eq 7 -and $m1.JobGB -eq 12 -and $m1.WorkingSetGB -eq 5.5 -and $m2.JobGB -eq 16 -and $m2.WorkingSetGB -eq 5.5 -and $m2.ReserveGB -eq 4)
$m3 = Get-ScenarioMemoryNeed 'S3'
T 'S3 measured (run-20261204-034850): 12 GiB commit, 5.5 GiB resident, 4 GiB reserve (9.5 GiB available)' ($m3.JobGB -eq 12 -and $m3.WorkingSetGB -eq 5.5 -and $m3.ReserveGB -eq 4 -and $m3.Profile -eq 'S3' -and $m3.Basis -like 'S3 Full run-20261204-034850*')
$m3c = Get-ScenarioMemoryNeed 'S3' 0 0 $false $true
T 'S3 retained cargo stays on the unmeasured 16/6 floors with the 4 GiB reserve (10 GiB available)' ($m3c.JobGB -eq 16 -and $m3c.WorkingSetGB -eq 6 -and $m3c.ReserveGB -eq 4 -and $m3c.Profile -eq 'S3-cargo')
$m3clow = Get-ScenarioMemoryNeed 'S3' 1 1 $false $true
T 'S3 retained cargo: explicit overrides cannot lower 16/6' ($m3clow.JobGB -eq 16 -and $m3clow.WorkingSetGB -eq 6)
T 'the retained-cargo profile refuses another scenario' ($(try { [void](Get-ScenarioMemoryNeed 'S1' 0 0 $false $true); $false } catch { $true }))
T 'runner: the memory profile receives the cargo flag' (([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'run_headless.ps1'))).Contains("Get-ScenarioMemoryNeed `$Scenario `$MinJobMemoryGB `$MinWorkingSetGB ([bool]`$GraphicsStartup) ([bool]`$S3RetainedCargo)"))
$m3low = Get-ScenarioMemoryNeed 'S3' 1 1; $m3high = Get-ScenarioMemoryNeed 'S3' 20 8
T 'S3 explicit overrides cannot lower its measured 12/5.5 floors' ($m3low.JobGB -eq 12 -and $m3low.WorkingSetGB -eq 5.5 -and $m3high.JobGB -eq 20 -and $m3high.WorkingSetGB -eq 8)
$mx = Get-ScenarioMemoryNeed 'S2' 20 8
T 'explicit memory need wins' ($mx.JobGB -eq 20 -and $mx.WorkingSetGB -eq 8)
T 'commit cap with the 8 GB default margin (42 GB headroom gives the 32 GB maximum; 30 GB gives 22 GB)' ((Get-JobMemoryCap ([UInt64](42GB)) 8 0 32) -eq [UInt64](32GB) -and (Get-JobMemoryCap ([UInt64](30GB)) 8 0 32) -eq [UInt64](22GB))

# ---- memory safety parameters (review 2026-10-13: refused in the preflight)
T 'safety: the defaults are accepted (RAM floor 4, commit floor 8, margin 8, max 32, cap 0)' (@(Test-SafetyParameters 4 8 8 32 0).Count -eq 0)
T 'safety: 2 GB floors and margin and an explicit cap equal to the maximum are accepted' (@(Test-SafetyParameters 2 2 2 32 32).Count -eq 0)
$sp = @(Test-SafetyParameters 1.5 8 8 32 0)
T 'safety: a RAM kill floor under 2 GB is refused' ($sp.Count -eq 1 -and $sp[0] -like '-RamKillFloorGB 1.5 is under 2 GB*') ($sp -join '; ')
$sp = @(Test-SafetyParameters 4 1 8 32 0)
T 'safety: a commit kill floor under 2 GB is refused' ($sp.Count -eq 1 -and $sp[0] -like '-CommitKillFloorGB 1 *') ($sp -join '; ')
$sp = @(Test-SafetyParameters 4 8 0 32 0)
T 'safety: a commit margin under 2 GB is refused' ($sp.Count -eq 1 -and $sp[0] -like '-CommitMarginGB 0 *') ($sp -join '; ')
$sp = @(Test-SafetyParameters 4 8 8 0 0)
T 'safety: a maximum cap that is not positive is refused' ($sp.Count -eq 1 -and $sp[0] -like '-JobMemoryMaxGB 0 is not positive*') ($sp -join '; ')
$sp = @(Test-SafetyParameters 4 8 8 32 40)
T 'safety: an explicit cap above the maximum is refused' ($sp.Count -eq 1 -and $sp[0] -like '-JobMemoryCapGB 40 exceeds -JobMemoryMaxGB 32*') ($sp -join '; ')
$sp = @(Test-SafetyParameters 4 8 8 32 -1)
T 'safety: a negative explicit cap is refused' ($sp.Count -eq 1 -and $sp[0] -like '-JobMemoryCapGB -1 is negative*') ($sp -join '; ')
$sp = @(Test-SafetyParameters ([double]::NaN) 0 0 -5 0)
T 'safety: every problem is listed (NaN counts as a problem)' ($sp.Count -eq 4) ($sp -join '; ')

# ---- OVERALL verdict and exit code (review 2026-10-13: a memory-floor kill is an environment abort, INCOMPLETE)
$prov = @('FAIL', 'RUN byz-1 scenario S1 armed', 'PASS Main menu reached: 40 s', 'FAIL the run did not finish (the game stopped, hung, was stopped by the runner or crashed before the end)')
$okRunner = @('PASS [runner] No game window on the user''s desktop: 0 hit(s)', 'NOTE [runner] peak job memory 1 GB')
T 'verdict: memory floor + provisional driver result is INCOMPLETE (exit 4)' ((Get-OverallVerdict $okRunner $prov $true 'available RAM 3.9 GB under 4 GB') -eq 'INCOMPLETE' -and (Get-VerdictExitCode 'INCOMPLETE') -eq 4)
T 'verdict: memory floor without any result.txt is INCOMPLETE' ((Get-OverallVerdict $okRunner @('FAIL', 'FAIL the driver wrote no result file') $false 'commit headroom 7.5 GB under 8 GB, native watchdog at 2026-10-13T05:00:00.000Z') -eq 'INCOMPLETE')
T 'verdict: memory floor + a runner FAIL (restore) is FAIL' ((Get-OverallVerdict ($okRunner + 'FAIL [runner] Every restore action succeeded: 1 FAILED') $prov $true 'available RAM 3.9 GB under 4 GB') -eq 'FAIL')
T 'verdict: memory floor + a FAIL the driver measured before the abort is FAIL' ((Get-OverallVerdict $okRunner ($prov[0..2] + 'FAIL S1 Vanguard: max HP: 15000, expected 18000' + $prov[3]) $true 'available RAM 3.9 GB under 4 GB') -eq 'FAIL')
T 'verdict: memory floor after the driver''s END PASS is still at most INCOMPLETE' ((Get-OverallVerdict $okRunner @('PASS', 'PASS a: b', 'END PASS (1 PASS, 0 FAIL, 0 SKIP of which 0 required; 0 BZSTAT lines in bzstat.log)') $true 'available RAM 3.9 GB under 4 GB') -eq 'INCOMPLETE')
T 'verdict: without a memory floor the provisional result is FAIL (exit 1)' ((Get-OverallVerdict $okRunner $prov $true '') -eq 'FAIL' -and (Get-VerdictExitCode 'FAIL') -eq 1)
T 'verdict: without a memory floor a missing result.txt is FAIL' ((Get-OverallVerdict $okRunner @('FAIL', 'FAIL the driver wrote no result file') $false $null) -eq 'FAIL')
T 'verdict: driver PASS and runner PASS is PASS (exit 0)' ((Get-OverallVerdict $okRunner @('PASS', 'END PASS (1 PASS)') $true '') -eq 'PASS' -and (Get-VerdictExitCode 'PASS') -eq 0)
T 'verdict: driver INCOMPLETE is INCOMPLETE' ((Get-OverallVerdict $okRunner @('INCOMPLETE', 'END INCOMPLETE') $true '') -eq 'INCOMPLETE')
T 'verdict: driver PASS with a runner FAIL is FAIL' ((Get-OverallVerdict ($okRunner + 'FAIL [runner] The run ended normally: killed: timeout after 480 s') @('PASS', 'END PASS') $true '') -eq 'FAIL')

# ---- verdict inputs: commit state (review 2026-10-13: an uncommitted known_issues.json / s2_speed_targets.json is refused)
$gr = Join-Path $WorkDir 'inputs-repo'
New-Item -ItemType Directory -Path (Join-Path $gr 'tools/selftest') -Force | Out-Null
& git -C $gr init -q 2>$null
[IO.File]::WriteAllText((Join-Path $gr 'tools/selftest/known_issues.json'), '{"schema":"byz-known-issues/1","issues":[]}')
[IO.File]::WriteAllText((Join-Path $gr 'tools/selftest/s2_speed_targets.json'), '{"schema":"byz-s2-speed-targets/1"}')
& git -C $gr add -- tools/selftest/known_issues.json tools/selftest/s2_speed_targets.json 2>$null
& git -C $gr -c user.name=fixture -c user.email=fixture@invalid commit -q -m 'fixture inputs' 2>$null
T 'inputs: fixture repository committed' ($LASTEXITCODE -eq 0)
$ic = Test-InputCommitted $gr 'tools/selftest/known_issues.json'
T 'inputs: a committed clean file is accepted' ($ic.Ok -and $ic.State -eq 'committed') $ic.Detail
[IO.File]::WriteAllText((Join-Path $gr 'tools/selftest/known_issues.json'), '{"schema":"byz-known-issues/1","issues":[{"row":"X"}]}')
$ic = Test-InputCommitted $gr 'tools/selftest/known_issues.json'
T 'inputs: a modified file is refused (uncommitted)' (-not $ic.Ok -and $ic.State -eq 'uncommitted') $ic.Detail
& git -C $gr add -- tools/selftest/known_issues.json 2>$null
$ic = Test-InputCommitted $gr 'tools/selftest/known_issues.json'
T 'inputs: a staged but uncommitted change is refused' (-not $ic.Ok -and $ic.State -eq 'uncommitted') $ic.Detail
[IO.File]::WriteAllText((Join-Path $gr 'tools/selftest/new_input.json'), '{}')
$ic = Test-InputCommitted $gr 'tools/selftest/new_input.json'
T 'inputs: an untracked file is refused' (-not $ic.Ok -and $ic.State -eq 'untracked') $ic.Detail
[IO.File]::WriteAllText((Join-Path $gr '.gitignore'), "ignored.json`n")
[IO.File]::WriteAllText((Join-Path $gr 'tools/selftest/ignored.json'), '{}')
$ic = Test-InputCommitted $gr 'tools/selftest/ignored.json'
T 'inputs: an ignored (never committed) file is refused' (-not $ic.Ok -and $ic.State -eq 'untracked') $ic.Detail
$ic = Test-InputCommitted $gr 'tools/selftest/missing.json'
T 'inputs: a missing file is reported missing (fails closed in the runner)' (-not $ic.Ok -and $ic.State -eq 'missing') $ic.Detail
$ic = Test-InputCommitted $gr 'tools/selftest/s2_speed_targets.json'
T 'inputs: the other committed file stays accepted' ($ic.Ok) $ic.Detail
T 'inputs: the checks never left an index.lock' (-not (Test-Path -LiteralPath (Join-Path $gr '.git/index.lock')))
$wl = Join-Path $WorkDir 'WORK_LOG.md'
[IO.File]::WriteAllLines($wl, @('# Work log', '~~| 2026-10-12 | Claude | selftest S1 old | claim |~~', '| 2026-10-13 | Claude | selftest S1 run 2026-10-13 | claim |'))
T 'WORK_LOG claim found' (Test-WorkLogClaim $wl 'selftest S1 run 2026-10-13')
T 'struck-through WORK_LOG claim does not count' (-not (Test-WorkLogClaim $wl 'selftest S1 old'))
T 'missing WORK_LOG claim' (-not (Test-WorkLogClaim $wl 'nothing like this'))
T 'empty claim refused' (-not (Test-WorkLogClaim $wl ''))
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$dll = Join-Path $repo 'runtime\selftest\bin\Release\net481\ByzantineSelfTest.dll'
if (Test-Path -LiteralPath $dll) {
    $p = Test-BuildProvenance $repo $dll 'runtime/selftest'
    Write-Host "INFO provenance of the current build: $($p.Ok) - $($p.Detail)"
    $status = @(& git --no-optional-locks -C $repo status --porcelain -- runtime/selftest)
    T 'provenance refuses a build while runtime/selftest is uncommitted' ($status.Count -eq 0 -or -not $p.Ok) $p.Detail
}
$fake = Join-Path $WorkDir 'noversion.dll'
WB '../noversion.dll' ([byte[]](1..10))
$p = Test-BuildProvenance $repo $fake 'runtime/selftest'
T 'provenance refuses a DLL without a source commit' (-not $p.Ok) $p.Detail

# ---- scenario defaults and inputs (S2)
T 'timeout default S0 480 s' ((Get-ScenarioTimeout 'S0') -eq 480)
T 'timeout default S1 480 s' ((Get-ScenarioTimeout 'S1' 0) -eq 480)
T 'timeout default S2 900 s' ((Get-ScenarioTimeout 'S2' 0) -eq 900)
T 'timeout default S3 900 s' ((Get-ScenarioTimeout 'S3' 0) -eq 900)
T 'timeout default N1 900 s' ((Get-ScenarioTimeout 'N1' 0) -eq 900)
# ---- N1 (naval movement fixture handoff, 0.1.34)
$mN1 = Get-ScenarioMemoryNeed 'N1'
T 'N1 memory profile measured (2026-12-04, full voyages): 12 GiB commit, 5.5 GiB resident, 4 GiB reserve = 9.5 GiB available' ($mN1.JobGB -eq 12 -and $mN1.WorkingSetGB -eq 5.5 -and $mN1.ReserveGB -eq 4 -and $mN1.Profile -eq 'N1' -and $mN1.Basis -like 'N1 measured 2026-12-04*')
T 'N1 admits 9.5 GiB available physical RAM, refuses 9.4' ((Get-PhysicalMemoryAdmission ([UInt64](9.5GB)) $mN1).Ok -and -not (Get-PhysicalMemoryAdmission ([UInt64](9.4GB)) $mN1).Ok)
$refused = $false; try { Get-SelfTestLaunchFlags $true 'N1' | Out-Null } catch { $refused = $true }
T 'N1 graphics refused' $refused
T 'N1 scenario has no S5 arguments' ((Get-ScenarioArguments 'N1') -eq '')
$navalRun = 'C:\work\run-20261203-000000'
T 'N1 arms the naval fixture with a result file in the run folder' ((Get-NavalFixtureArguments 'N1' $navalRun) -ceq " -naval-movement-test -naval-test-result `"$navalRun\naval-result.txt`"")
T 'other scenarios never arm the naval fixture' ((Get-NavalFixtureArguments 'S1' $navalRun) -eq '' -and (Get-NavalFixtureArguments 'S5' $navalRun) -eq '')
$threw = $false; try { Get-NavalFixtureArguments 'N1' '' | Out-Null } catch { $threw = $true }
T 'N1 without a run folder refused' $threw
$navalGame = Join-Path $WorkDir 'naval-game'
T 'N1 preflight: missing ByzantineNaval named' ((Get-NavalFixtureProblem $navalGame) -like 'ByzantineNaval is not installed*')
$navalDll = Join-Path $navalGame 'BepInEx\plugins\ByzantineNaval\ByzantineNaval.dll'
New-Item -ItemType Directory -Path (Split-Path -Parent $navalDll) -Force | Out-Null
[IO.File]::WriteAllBytes($navalDll, [byte[]](@(0x4D, 0x5A) + [Text.Encoding]::Unicode.GetBytes('NATIVE_TEST SPEECH type=') + @(0, 0)))
T 'N1 preflight: a fixture without the 0.2.9.4 verdict line is the stale one (0.2.9.3, main 0.2.10)' ((Get-NavalFixtureProblem $navalGame) -like '*has no 0.2.9.4 movement fixture*')
[IO.File]::WriteAllBytes($navalDll, [byte[]](@(0x4D, 0x5A) + [Text.Encoding]::UTF8.GetBytes('SPEECH-SHIP-ORDER') + @(0, 0)))
T 'N1 preflight: the marker must be a UTF-16 user string, not stray UTF-8 bytes' ((Get-NavalFixtureProblem $navalGame) -like '*has no 0.2.9.4 movement fixture*')
[IO.File]::WriteAllBytes($navalDll, [byte[]](@(0x4D, 0x5A, 0x31) + [Text.Encoding]::Unicode.GetBytes('SPEECH-SHIP-ORDER type=') + @(0, 0)))
T 'N1 preflight: the 0.2.9.4 fixture accepted (odd offset too)' ($null -eq (Get-NavalFixtureProblem $navalGame))
T 'byte search: match at the very end, at the start, absent, needle longer than haystack' (
    (Test-ByteSequence ([byte[]](1, 2, 3, 4)) ([byte[]](3, 4))) -and (Test-ByteSequence ([byte[]](3, 4, 1)) ([byte[]](3, 4))) -and
    -not (Test-ByteSequence ([byte[]](3, 1, 4, 3)) ([byte[]](3, 4))) -and -not (Test-ByteSequence ([byte[]](3)) ([byte[]](3, 4))))
$refused = $false; try { Get-SelfTestLaunchFlags $true 'S3' | Out-Null } catch { $refused = $true }
T 'S3 graphics refused' $refused
T 'explicit timeout wins' ((Get-ScenarioTimeout 'S2' 1200) -eq 1200 -and (Get-ScenarioTimeout 'S0' 150) -eq 150)
$threw = $false; try { Get-ScenarioTimeout 'S2' 100 | Out-Null } catch { $threw = $true }
T 'explicit timeout under 150 s refused' $threw
$threw = $false; try { Get-ScenarioTimeout 'S1' 4000 | Out-Null } catch { $threw = $true }
T 'explicit timeout over 3690 s refused' $threw
$inRun = Join-Path $WorkDir 'inputs-run'
New-Item -ItemType Directory -Path $inRun | Out-Null
T 'S1 copies no scenario input' ($null -eq (Copy-ScenarioInputs 'S1' $PSScriptRoot $inRun) -and @(Get-ChildItem -LiteralPath $inRun).Count -eq 0)
$sha = Copy-ScenarioInputs 'S2' $PSScriptRoot $inRun
$copied = Join-Path $inRun 's2-speed-targets.json'
T 'S2 copies the target table into the run folder as s2-speed-targets.json' ((Test-Path -LiteralPath $copied) -and $sha -eq (Get-FileSha256 (Join-Path $PSScriptRoot 's2_speed_targets.json')) -and $sha -eq (Get-FileSha256 $copied)) "$sha"
$table = Get-Content -LiteralPath $copied -Raw | ConvertFrom-Json
$invalidConfirmations = @($table.targets | Where-Object {
    $_.confirmed -isnot [bool] -or ($_.confirmed -and ($_.author_words -isnot [string] -or [string]::IsNullOrWhiteSpace($_.author_words)))
})
T 'shipped S2 target table: schema and explicit confirmation metadata' ($table.schema -eq 'byz-s2-speed-targets/1' -and @($table.targets).Count -gt 0 -and $invalidConfirmations.Count -eq 0 -and $table.rules.target_tolerance_confirmed -is [bool]) "$(@($table.targets).Count) targets"
T 'S2 without a target table copies nothing' ($null -eq (Copy-ScenarioInputs 'S2' (Join-Path $WorkDir 'no-such-dir') $inRun))

# ---- known-issue list (every scenario)
$knRun = Join-Path $WorkDir 'known-run'
New-Item -ItemType Directory -Path $knRun | Out-Null
$ksha = Copy-KnownIssues $PSScriptRoot $knRun
$kcopied = Join-Path $knRun 'known-issues.json'
T 'known-issue list copied into the run folder as known-issues.json' ((Test-Path -LiteralPath $kcopied) -and $ksha -eq (Get-FileSha256 (Join-Path $PSScriptRoot 'known_issues.json')) -and $ksha -eq (Get-FileSha256 $kcopied)) "$ksha"
$klist = Get-Content -LiteralPath $kcopied -Raw | ConvertFrom-Json
T 'shipped known-issue list: schema byz-known-issues/1, every entry (possibly none) has row/source/level/contains' ($klist.schema -eq 'byz-known-issues/1' -and @($klist.issues | Where-Object { -not $_.row -or -not $_.source -or $_.level -notin @('Error', 'Fatal') -or -not $_.contains }).Count -eq 0) "$(@($klist.issues).Count) entries: $(@($klist.issues | ForEach-Object { $_.row }) -join ', ')"
T 'known-issue list missing: copies nothing' ($null -eq (Copy-KnownIssues (Join-Path $WorkDir 'no-such-dir') $knRun))

# Graphics-mode flags are the actual selector used by both the dry-run plan and the launch.
T 'G0 requires successful ordinary exit after END' (Test-SelfTestNormalExit $true $true 'the game exited by itself (exit code 0)' 0)
T 'G0 accepts actual native uint32 zero exit' (Test-SelfTestNormalExit $true $true 'the game exited by itself (exit code 0)' ([uint32]0))
T 'G0 rejects actual native uint32 crash exit' (-not (Test-SelfTestNormalExit $true $true 'the game exited by itself' ([uint32]3221225477)))
T 'G0 rejects crash after successful driver END' (-not (Test-SelfTestNormalExit $true $true 'the game exited by itself (exit code -1073741819)' -1073741819))
T 'G0 rejects forced kill after driver END' (-not (Test-SelfTestNormalExit $true $true 'ended by the runner 60 s after END' 0))
T 'G0 rejects missing raw exit evidence' (-not (Test-SelfTestNormalExit $true $true 'the game exited by itself' $null))
T 'G0 rejects missing driver END' (-not (Test-SelfTestNormalExit $true $false 'the game exited by itself (exit code 0)' 0))
T 'batch forced-END exit policy stays unchanged' (Test-SelfTestNormalExit $false $true 'ended by the runner 60 s after END' 125)
foreach ($s in @('S0','S1','S2')) { T "batch $s flags unchanged" ((Get-SelfTestLaunchFlags $false $s) -ceq '-batchmode -nosound -silent-crashes') }
T 'graphics flags force windowed before startup, omit batchmode and opt in explicitly' ((Get-SelfTestLaunchFlags $true 'S0') -ceq '-screen-fullscreen 0 -nosound -silent-crashes -byz-graphics-startup')
foreach ($s in @('S1','S2')) {
    $refused = $false; try { Get-SelfTestLaunchFlags $true $s | Out-Null } catch { $refused = $true }
    T "graphics refuses editor $s" $refused
}
$footer = '==============================================================='
T 'crash text completion requires standalone and final footer' ((Get-NativeCrashCompletion "Standalone report: one`n$footer" $null).CompleteText)
T 'crash partial report is not complete' (-not (Get-NativeCrashCompletion 'Standalone report: one' $null).CompleteText)
T 'crash delimiter alone is not complete' (-not (Get-NativeCrashCompletion $footer $null).CompleteText)
$dump = [byte[]]::new(52)
[BitConverter]::GetBytes([uint32]0x504d444d).CopyTo($dump,0)
[BitConverter]::GetBytes([uint32]1).CopyTo($dump,8)
[BitConverter]::GetBytes([uint32]32).CopyTo($dump,12)
[BitConverter]::GetBytes([uint32]7).CopyTo($dump,32)
[BitConverter]::GetBytes([uint32]8).CopyTo($dump,36)
[BitConverter]::GetBytes([uint32]44).CopyTo($dump,40)
T 'published dump requires minidump note plus nonzero valid SystemInfo entry' ((Get-NativeCrashCompletion 'Minidump: one' $dump 52).DumpState -ceq 'published-system-info-entry')
T 'dump without publication note stays unknown' ((Get-NativeCrashCompletion '' $dump 52).DumpState -ceq 'unknown')
[Array]::Clear($dump,32,12)
T 'zero directory is not published dump evidence' ((Get-NativeCrashCompletion 'Minidump: one' $dump 52).DumpState -ceq 'no-valid-system-info-entry')
T 'missing dump bytes stay explicitly unknown' ((Get-NativeCrashCompletion 'Minidump: one' $null 0).DumpState -ceq 'unknown')


# S4: measured editor-probe profile (2026-11-27; six 2026-10-21 S4 runs peaked at 4.63 GiB resident), unchanged timeout.
$s4 = Get-ScenarioMemoryNeed 'S4'
T 'S4 measured profile: 12 GiB job, 5.5 GiB resident, 4 GiB reserve' ($s4.JobGB -eq 12 -and $s4.WorkingSetGB -eq 5.5 -and $s4.ReserveGB -eq 4)
T 'S4 default480second timeout' ((Get-ScenarioTimeout 'S4' 0) -eq 480)

# ---- game-generated web view logs are before-copied (S5 run-20261127-130958: debug.log had no before-copy)
$vu = 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/VuplexWebViewChromium'
$listing = [ordered]@{
    "$vu/debug.log" = '40986|638685000000000000'; "$vu/renderer.log" = '12|1'; "$vu/sub/gpu.log" = '5|1'
    "$($vu.ToLowerInvariant())/DEBUG2.LOG" = '7|1'; "$vu/huge.log" = "$(64MB + 1)|1"; "$vu/libcef.dll" = '100|1'; "$vu/bad.log" = 'x|1'
    'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/Other/debug.log' = '9|1'; 'BepInEx/LogOutput.log' = '10|1'
}
$wv = @(Get-GameLogBeforeCopies $listing)
T 'web view logs: debug.log and every sibling *.log under the Vuplex folder are before-copied' ($wv -contains "$vu/debug.log" -and $wv -contains "$vu/renderer.log" -and $wv -contains "$vu/sub/gpu.log" -and $wv -contains "$($vu.ToLowerInvariant())/DEBUG2.LOG") ($wv -join ', ')
T 'web view logs: nothing else (no DLL, other folder, BepInEx file, over-64-MB or unreadable entry)' ($wv.Count -eq 4) ($wv -join ', ')
T 'web view logs: an empty or missing listing gives nothing' (@(Get-GameLogBeforeCopies ([ordered]@{})).Count -eq 0 -and @(Get-GameLogBeforeCopies $null).Count -eq 0)
T 'web view logs: a custom data folder name is honoured' (@(Get-GameLogBeforeCopies ([ordered]@{ 'X_Data/Plugins/x86_64/VuplexWebViewChromium/debug.log' = '1|1' }) 'X_Data').Count -eq 1)
$rtok = $null; $rerr = $null
$rast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot 'run_headless.ps1'), [ref]$rtok, [ref]$rerr)
$wvCalls = @($rast.FindAll({ param($n) $n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -eq 'Get-GameLogBeforeCopies' }, $true))
$wvAssign = if ($wvCalls.Count) { $wvCalls[0] } else { $null }
while ($wvAssign -and $wvAssign -isnot [Management.Automation.Language.AssignmentStatementAst]) { $wvAssign = $wvAssign.Parent }
T 'the maintained runner adds the web view logs to its before-copies' ($rerr.Count -eq 0 -and $wvCalls.Count -eq 1 -and $null -ne $wvAssign -and $wvAssign.Left.Extent.Text -eq '$copies' -and "$($wvAssign.Operator)" -eq 'PlusEquals') "$(if ($wvAssign) { $wvAssign.Extent.Text })" 

# ---- cold-run options (lead, 2026-12-03): -S1ColdReadDelayMs and the page cache label
T 'read delay: off is allowed everywhere; batch S1 1-2000 ms is allowed' ($null -eq (Get-ReadDelayRequestProblem 0 'S5' $true $true) -and $null -eq (Get-ReadDelayRequestProblem 1 'S1' $false $false) -and $null -eq (Get-ReadDelayRequestProblem 2000 'S1' $false $false))
T 'read delay: refused outside batch S1, under G0 or -Recover, and outside 1-2000' ((Get-ReadDelayRequestProblem 250 'S5' $false $false) -like '*only batch scenario S1*' -and (Get-ReadDelayRequestProblem 250 'S0' $false $false) -and (Get-ReadDelayRequestProblem 250 'S1' $true $false) -and (Get-ReadDelayRequestProblem 250 'S1' $false $true) -and (Get-ReadDelayRequestProblem 2001 'S1' $false $false) -like '*1-2000*' -and (Get-ReadDelayRequestProblem -5 'S1' $false $false))
T 'read delay: the child value is the delay, or null (removes an inherited value)' ((Get-ReadDelayEnvValue 250) -ceq '250' -and $null -eq (Get-ReadDelayEnvValue 0))
$rdOn = @('[Info   :ByzantineUnits] BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00.0000000Z event=read-delay delay_ms=250 gate=on',
          '[Info   :ByzantinePreview] BZSTAT schema=1 kind=counter plugin=ByzantinePreview utc=2026-12-03T22:00:01.0000000Z event=read-delay delay_ms=250 gate=on reads=0')
$a = Get-ReadDelayAcknowledgement $rdOn 250
T 'read delay: both plugins acknowledge the requested delay (NOTE)' ($a.Status -eq 'NOTE' -and ($a.Acknowledged -join ',') -eq 'ByzantinePreview,ByzantineUnits' -and $a.Detail -like '*acknowledged by ByzantinePreview, ByzantineUnits' ) $a.Detail
$a = Get-ReadDelayAcknowledgement @('unrelated line', 'BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=frame-phase stage=gc frame=1 elapsed_ms=0') 250
T 'read delay: no acknowledgement row is a NOTE saying the run had no added delay, never FAIL' ($a.Status -eq 'NOTE' -and $a.Acknowledged.Count -eq 0 -and $a.Detail -like '*NOT acknowledged by any plugin*no added read delay') $a.Detail
$a = Get-ReadDelayAcknowledgement @($rdOn[0], 'BZSTAT schema=1 kind=counter plugin=ByzantinePreview utc=2026-12-03T22:00:01Z event=read-delay delay_ms=100 gate=on', 'BZSTAT schema=1 kind=counter plugin=ByzantineCataphractTest utc=2026-12-03T22:00:01Z event=read-delay delay_ms=250 gate=off') 250
T 'read delay: a different delay or a closed gate is listed, not counted as acknowledged' (($a.Acknowledged -join ',') -eq 'ByzantineUnits' -and $a.Detail -like '*other read-delay rows: ByzantineCataphractTest delay_ms=250 gate=off; ByzantinePreview delay_ms=100 gate=on') $a.Detail
$a = Get-ReadDelayAcknowledgement $rdOn 0
T 'read delay: an active delay in a run that requested none FAILs' ($a.Status -eq 'FAIL' -and $a.Detail -like '*without -S1ColdReadDelayMs: ByzantinePreview delay_ms=250, ByzantineUnits delay_ms=250') $a.Detail
T 'read delay: no request and no active row reports nothing' ($null -eq (Get-ReadDelayAcknowledgement @('BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=2026-12-03T22:00:00Z event=read-delay delay_ms=0 gate=off') 0) -and $null -eq (Get-ReadDelayAcknowledgement @() 0))
T 'last access updates: NtfsDisableLastAccessUpdate bit 0 (registry DWORDs read back as Int32)' ((Get-LastAccessUpdates ([int]-2147483646)) -eq 'enabled' -and (Get-LastAccessUpdates ([int]-2147483645)) -eq 'disabled' -and (Get-LastAccessUpdates 0) -eq 'enabled' -and (Get-LastAccessUpdates 1) -eq 'disabled' -and (Get-LastAccessUpdates $null) -eq 'unknown')
$pcNow = [datetime]::new(2026, 12, 3, 22, 0, 0, [DateTimeKind]::Utc); $pcBoot = $pcNow.AddDays(-13)
$l = Get-PageCacheLabel $pcNow $pcBoot $pcBoot.AddMinutes(-5) 'enabled' 10
T 'page cache label: no page read since boot is cold' ($l.Label -eq 'cold' -and $l.Detail -like 'no Byzantine page file read since boot*uptime 312.0 h*') $l.Detail
$l = Get-PageCacheLabel $pcNow $pcBoot $pcNow.AddMinutes(-300) 'enabled' 10
T 'page cache label: a 300-min-old stored access is idle for at least 240 min (hourly NTFS granularity)' ($l.Label -eq 'idle' -and $l.Detail -like 'no Byzantine page file read for at least 240 min (newest page last access 300 min ago*') $l.Detail
$l = Get-PageCacheLabel $pcNow $pcBoot $pcNow.AddMinutes(-10) 'enabled' 10
T 'page cache label: a read within the hour is warm' ($l.Label -eq 'warm' -and $l.Detail -like 'a Byzantine page file was read 10 min ago*') $l.Detail
T 'page cache label: disabled updates or no page files are unknown' ((Get-PageCacheLabel $pcNow $pcBoot $pcNow 'disabled' 10).Label -eq 'unknown' -and (Get-PageCacheLabel $pcNow $pcBoot $null 'enabled' 0).Label -eq 'unknown' -and (Get-PageCacheLabel $pcNow $pcBoot $pcNow 'unknown' 10).Label -eq 'unknown')
$pcGame = Join-Path $WorkDir 'pagecache-game'
$pcFiles = [ordered]@{ 'ByzantineUnits/units/a.dds' = -400; 'ByzantineUnits/units/b.dds' = -90; 'ByzantinePreview/units/c.dds' = -200; 'ByzantineUnits/units/info.json' = -1
    'ByzantineSelfTest/z.dds' = -1; 'LandscapeThemes/t.dds' = -1 }
foreach ($k in $pcFiles.Keys) {
    $f = Join-Path (Join-Path $pcGame 'BepInEx\plugins') $k
    [IO.Directory]::CreateDirectory((Split-Path -Parent $f)) | Out-Null
    [IO.File]::WriteAllBytes($f, [byte[]](1, 2, 3))
    [IO.File]::SetLastAccessTimeUtc($f, $pcNow.AddMinutes($pcFiles[$k]))
}
$pc = Get-PageCacheState $pcGame $pcNow $pcBoot ([int]-2147483646)
$unitsRow = @($pc.Folders | Where-Object { $_.Folder -eq 'ByzantineUnits' })[0]
T 'page cache state: Byzantine* .dds pages only (not the self-test, other plugins or non-page files)' ($pc.Pages -eq 3 -and @($pc.Folders).Count -eq 2 -and $unitsRow.Pages -eq 2 -and $unitsRow.Bytes -eq 6 -and $unitsRow.NewestAgeMinutes -eq 90) (($pc.Folders | ForEach-Object { "$($_.Folder) $($_.Pages)" }) -join ', ')
T 'page cache state: the newest page access across folders labels the run, with the raw setting and uptime' ($pc.Label -eq 'idle' -and $pc.NewestAccessUtc -eq $pcNow.AddMinutes(-90).ToString('o') -and $pc.NtfsDisableLastAccessUpdate -eq '0x80000002' -and $pc.LastAccessUpdates -eq 'enabled' -and $pc.UptimeHours -eq 312 -and $pc.Detail -like 'no Byzantine page file read for at least 30 min*') $pc.Detail
T 'page cache state: metadata only (no page file opened: last access unchanged)' ([IO.File]::GetLastAccessTimeUtc((Join-Path $pcGame 'BepInEx\plugins\ByzantineUnits\units\a.dds')) -eq $pcNow.AddMinutes(-400))
$runnerText = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'run_headless.ps1'))
$iLabel = $runnerText.IndexOf('$pageCache = Get-PageCacheState $GamePath'); $iHash = $runnerText.IndexOf('$h0 = Get-ZoneSignatures -Root $GamePath')
T 'the maintained runner takes the page cache label (S1, S5) before its before-state hash reads the plugin files' ($iLabel -gt 0 -and $iHash -gt $iLabel -and $runnerText.Contains("if (`$Scenario -in @('S1', 'S5')) {") -and $runnerText.Contains("Save-JsonAtomic (Join-Path `$run 'page-cache-state.json') `$pageCache"))
T 'the maintained runner sets BYZ_SELFTEST_READ_DELAY_MS for the child only, from -S1ColdReadDelayMs, and refuses it elsewhere' ($runnerText.Contains("`$envOverrides['BYZ_SELFTEST_READ_DELAY_MS'] = Get-ReadDelayEnvValue `$S1ColdReadDelayMs") -and $runnerText.Contains('$readDelayProblem = Get-ReadDelayRequestProblem $S1ColdReadDelayMs $Scenario') -and $runnerText.Contains("`$params['S1ColdReadDelayMs'] = `$S1ColdReadDelayMs") -and -not $runnerText.Contains('SetEnvironmentVariable(''BYZ_SELFTEST_READ_DELAY_MS'''))
T 'the maintained runner reports the loader''s acknowledgement and FAILs an unrequested delay' ($runnerText.Contains("Get-ReadDelayAcknowledgement @(Select-String -LiteralPath `$runLogOut -SimpleMatch 'event=read-delay'") -and $runnerText.Contains("Add-RunnerLine 'FAIL' 'No page read delay without -S1ColdReadDelayMs'"))

# ---- S5 skirmish AI/unit stress: profile, timeout, guard arguments, plan input and its preflight
$s5 = Get-ScenarioMemoryNeed 'S5'
T 'S5 entry profile is the measured G0 profile plus margin: 12 GiB commitment, 5.5 GiB resident, 4 GiB reserve' ($s5.JobGB -eq 12 -and $s5.WorkingSetGB -eq 5.5 -and $s5.ReserveGB -eq 4 -and $s5.Basis -like 'measured G0 entry profile*') $s5.Basis
$s5low = Get-ScenarioMemoryNeed 'S5' 4 2; $s5high = Get-ScenarioMemoryNeed 'S5' 24 10
T 'S5 explicit overrides cannot lower its floors, larger ones win' ($s5low.JobGB -eq 12 -and $s5low.WorkingSetGB -eq 5.5 -and $s5high.JobGB -eq 24 -and $s5high.WorkingSetGB -eq 10)
$s5adm = Get-PhysicalMemoryAdmission ([UInt64](10GB)) $s5
T 'S5 admits 10 GiB available physical RAM (9.5 required), refuses 9 GiB' ($s5adm.Ok -and $s5adm.RequiredGB -eq 9.5 -and -not (Get-PhysicalMemoryAdmission ([UInt64](9GB)) $s5).Ok)
T 'S5 default timeout 2400 s, explicit wins' ((Get-ScenarioTimeout 'S5' 0) -eq 2400 -and (Get-ScenarioTimeout 'S5' 3690) -eq 3690)
$refused = $false; try { Get-SelfTestLaunchFlags $true 'S5' | Out-Null } catch { $refused = $true }
T 'S5 graphics refused' $refused
T 'S5 batch flags unchanged' ((Get-SelfTestLaunchFlags $false 'S5') -ceq '-batchmode -nosound -silent-crashes')
T 'S5 guard arguments carry the opponent count' ((Get-ScenarioArguments 'S5' 4) -ceq '-byz-s5-opponents 4' -and (Get-ScenarioArguments 'S5' 7) -ceq '-byz-s5-opponents 7' -and (Get-ScenarioArguments 'S5' 1) -ceq '-byz-s5-opponents 1')
T 'S5 guard arguments carry -S5MaxUnits when set' ((Get-ScenarioArguments 'S5' 2 2000) -ceq '-byz-s5-opponents 2 -byz-s5-max-units 2000' -and (Get-ScenarioArguments 'S5' 2 0) -ceq '-byz-s5-opponents 2')
T 'S5 Extreme Troops default and explicit false preserve the three-argument command' ((Get-ScenarioArguments 'S5' 2 2000 $false) -ceq (Get-ScenarioArguments 'S5' 2 2000) -and (Get-ScenarioArguments 'S5' 2 0 $false) -ceq '-byz-s5-opponents 2')
T 'S5 Extreme Troops opt-in appends exactly one guard flag' ((Get-ScenarioArguments 'S5' 2 2000 $true) -ceq '-byz-s5-opponents 2 -byz-s5-max-units 2000 -byz-s5-extreme-troops' -and (Get-ScenarioArguments 'S5' 7 0 $true) -ceq '-byz-s5-opponents 7 -byz-s5-extreme-troops')
foreach ($other in @('S0', 'S1', 'S2', 'S3', 'S4')) {
    $threw = $false; try { Get-ScenarioArguments $other 0 0 $true | Out-Null } catch { $threw = $true }
    T "S5 Extreme Troops with $other refused" $threw
}
# The same JSON helpers carry the runner's detached parameters. Exercise both
# Boolean values and the actual argument producer; this does not launch a runner.
foreach ($extreme in @($false, $true)) {
    $detachedFile = Join-Path $WorkDir ("s5-detached-extreme-$extreme.json")
    Save-JsonAtomic $detachedFile ([ordered]@{ Params = [ordered]@{ Scenario = 'S5'; S5Opponents = 2; S5MaxUnits = 2000; S5ExtremeTroops = [bool]$extreme } })
    $detached = (Read-JsonFile $detachedFile)['Params']
    $expectedArgs = '-byz-s5-opponents 2 -byz-s5-max-units 2000' + $(if ($extreme) { ' -byz-s5-extreme-troops' } else { '' })
    T "S5 detached JSON preserves Extreme Troops $extreme and its actual command" ($detached['S5ExtremeTroops'] -is [bool] -and $detached['S5ExtremeTroops'] -eq $extreme -and (Get-ScenarioArguments $detached['Scenario'] $detached['S5Opponents'] $detached['S5MaxUnits'] $detached['S5ExtremeTroops']) -ceq $expectedArgs)
}
foreach ($bad in @(-1, 20001)) {
    $threw = $false; try { Get-ScenarioArguments 'S5' 2 $bad | Out-Null } catch { $threw = $true }
    T "S5 -S5MaxUnits $bad refused" $threw
}
$threw = $false; try { Get-ScenarioArguments 'S2' 0 2000 | Out-Null } catch { $threw = $true }
T '-S5MaxUnits with another scenario refused' $threw
foreach ($bad in @(0, 8, -1)) {
    $threw = $false; try { Get-ScenarioArguments 'S5' $bad | Out-Null } catch { $threw = $true }
    T "S5 without a valid opponent count ($bad) refused" $threw
}
$threw = $false; try { Get-ScenarioArguments 'S1' 2 | Out-Null } catch { $threw = $true }
T '-S5Opponents with another scenario refused' $threw
T 'other scenarios add no guard arguments' ((Get-ScenarioArguments 'S2') -ceq '' -and (Get-ScenarioArguments 'S0' 0) -ceq '')
$s5Run = Join-Path $WorkDir 's5-run'
New-Item -ItemType Directory -Path $s5Run | Out-Null
$s5sha = Copy-ScenarioInputs 'S5' $PSScriptRoot $s5Run
$s5copied = Join-Path $s5Run 's5-stress-plan.json'
T 'S5 copies the plan into the run folder as s5-stress-plan.json' ((Test-Path -LiteralPath $s5copied) -and $s5sha -eq (Get-FileSha256 (Join-Path $PSScriptRoot 's5_stress_plan.json')) -and $s5sha -eq (Get-FileSha256 $s5copied)) "$s5sha"
T 'S5 copies nothing else' (@(Get-ChildItem -LiteralPath $s5Run).Count -eq 1)
T 'S5 without a plan copies nothing' ($null -eq (Copy-ScenarioInputs 'S5' (Join-Path $WorkDir 'no-such-dir') $s5Run))
$shippedPlan = Join-Path $PSScriptRoot 's5_stress_plan.json'
T 'shipped S5 plan passes the preflight for 7 opponents at the default kill floors' (@(Test-S5Plan $shippedPlan 7 4 8).Count -eq 0) ((Test-S5Plan $shippedPlan 7 4 8) -join '; ')
T 'S5 plan preflight refuses soft floors within 1 GiB of raised kill floors' (@(Test-S5Plan $shippedPlan 2 5.5 8).Count -eq 1 -and @(Test-S5Plan $shippedPlan 2 4 9.5).Count -eq 1)
$badPlan = Join-Path $WorkDir 'bad-s5-plan.json'
[IO.File]::WriteAllText($badPlan, ((Get-Content -LiteralPath $shippedPlan -Raw) -replace '\[0, 1, 2, 3, 4, 5, 6\]', '[0, 1]'))
T 'S5 plan preflight refuses too few distinct lords' (@(Test-S5Plan $badPlan 4 4 8) -join ' ' -like '*distinct ai_lord_types for 4 opponents*')
[IO.File]::WriteAllText($badPlan, ((Get-Content -LiteralPath $shippedPlan -Raw) -replace 'byz-s5-stress-plan/1', 'byz-s5-stress-plan/9'))
T 'S5 plan preflight refuses another schema' (@(Test-S5Plan $badPlan 2 4 8) -join ' ' -like '*schema*')
T 'S5 plan preflight refuses a missing plan' (@(Test-S5Plan (Join-Path $WorkDir 'none.json') 2 4 8) -join ' ' -like '*missing*')
T 'S5 plan preflight accepts -S5MaxUnits 500 and 2000' (@(Test-S5Plan $shippedPlan 4 4 8 500).Count -eq 0 -and @(Test-S5Plan $shippedPlan 4 4 8 2000).Count -eq 0)
T 'S5 plan preflight refuses -S5MaxUnits below the first step' (@(Test-S5Plan $shippedPlan 4 4 8 499) -join ' ' -like '*below the first plan step 500*')

function Test-S5PlanAdmissionCopy([string]$ShippedPlan, [string]$Fixture) {
    $sourceDir = Join-Path $Fixture 'plan-source'
    $runDir = Join-Path $Fixture 'plan-run'
    New-Item -ItemType Directory -Path $sourceDir, $runDir -Force | Out-Null
    $source = Join-Path $sourceDir 's5_stress_plan.json'
    $plan = Get-Content -LiteralPath $ShippedPlan -Raw
    [IO.File]::WriteAllText($source, $plan, [Text.UTF8Encoding]::new($true))
    $goodSha = Get-FileSha256 $source
    $admitted = $null
    $admittedPlan = $null
    $problems = @(Test-S5Plan $source 7 4 8 10000 ([ref]$admitted) ([ref]$admittedPlan))
    T 'S5 plan admission returns the exact hash of the validated bytes including a BOM' ($problems.Count -eq 0 -and $admitted -ceq $goodSha)
    $copySha = Copy-ScenarioInputs 'S5' $sourceDir $runDir -ExpectedSha256 $goodSha
    T 'S5 stages a copy of the admitted plan unchanged' ($copySha -ceq $goodSha)
    $relativeSha = $null
    Push-Location -LiteralPath $sourceDir
    try { $relativeProblems = @(Test-S5Plan 's5_stress_plan.json' 7 4 8 10000 ([ref]$relativeSha)) }
    finally { Pop-Location }
    T 'S5 validates a relative plan path from the current PowerShell location' ($relativeProblems.Count -eq 0 -and $relativeSha -ceq $goodSha)
    T 'S5 role checks can read the admitted stock steps and reload schedule' ($null -ne $admittedPlan -and 2000 -in $admittedPlan['steps'] -and 2000 -in $admittedPlan['save_load_after_steps'])
    $updated = $plan | ConvertFrom-Json -AsHashtable
    $updated['soft_floor_available_physical_gib'] = 4
    [IO.File]::WriteAllText($source, ($updated | ConvertTo-Json -Depth 5))
    $refusal = ''
    try { Copy-ScenarioInputs 'S5' $sourceDir $runDir -ExpectedSha256 $goodSha | Out-Null }
    catch { $refusal = $_.Exception.Message }
    T 'S5 refuses a changed copy after preflight' ($refusal -match 'differs from the admitted bytes')
    $stale = $goodSha
    $stalePlan = @{ steps = @(500, 2000, 10000) }
    $invalid = @(Test-S5Plan $source 7 4 8 10000 ([ref]$stale) ([ref]$stalePlan))
    T 'S5 failing soft-floor checks clear a prior admitted digest and parsed plan' ($invalid.Count -eq 1 -and $null -eq $stale -and $null -eq $stalePlan)
}
Test-S5PlanAdmissionCopy $shippedPlan (Join-Path $WorkDir 's5-plan-admission-copy')

# ---- machine-wide runner lock (RIG_COINSTALL_2026-11-27 finding 4: two runners with different -GamePath and
# -EvidenceRoot launched at once and killed each other). A temporary lock path; the real one is never touched here.
$rl = Join-Path $WorkDir 'runner-lock\runner.lock'
T 'runner lock: the real path is one fixed file per machine (ProgramData), not derived from -GamePath or -EvidenceRoot' ((Get-RunnerLockPath) -eq (Join-Path ([Environment]::GetFolderPath([Environment+SpecialFolder]::CommonApplicationData)) 'ByzantineSelfTest\runner.lock'))
$probe0 = Test-RunnerLock $rl
T 'runner lock: a dry-run probe of a missing lock is free and creates nothing' ($probe0.Free -and -not (Test-Path -LiteralPath (Split-Path -Parent $rl))) $probe0.Detail
$childScript = Join-Path $WorkDir 'runner-lock-child.ps1'
Set-Content -LiteralPath $childScript -Encoding utf8 -Value @'
param([string]$Lib, [string]$Lock, [string]$Run, [string]$Ready, [string]$Game, [string]$Evidence)
. $Lib
$l = Enter-RunnerLock $Lock ([ordered]@{ role = 'run'; scenario = 'S1'; gamePath = $Game; evidenceRoot = $Evidence; run = $(if ($Run) { $Run } else { $null }) })
Set-Content -LiteralPath $Ready -Value $(if ($l.Ok) { 'held' } else { 'refused: ' + $l.Detail })
Start-Sleep -Seconds 60
'@
$lockChildren = New-Object System.Collections.Generic.List[System.Diagnostics.Process]
function Start-LockChild([string]$runDirArg, [string]$ready, [string]$gameArg, [string]$evidenceArg) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = (Get-Process -Id $PID).Path
    foreach ($a in @('-NoProfile', '-NonInteractive', '-File', $childScript, '-Lib', (Join-Path $PSScriptRoot 'RunnerLib.ps1'), '-Lock', $rl, '-Run', $runDirArg, '-Ready', $ready, '-Game', $gameArg, '-Evidence', $evidenceArg)) { $psi.ArgumentList.Add($a) }
    $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $p = [System.Diagnostics.Process]::Start($psi)
    $lockChildren.Add($p)
    for ($i = 0; $i -lt 200 -and -not (Test-Path -LiteralPath $ready); $i++) { Start-Sleep -Milliseconds 100 }
    return [pscustomobject]@{ Process = $p; Said = $(if (Test-Path -LiteralPath $ready) { (Get-Content -LiteralPath $ready -Raw).Trim() } else { 'no answer within 20 s' }) }
}
function Stop-LockChild($c) { try { $c.Process.Kill(); [void]$c.Process.WaitForExit(10000) } catch { } }
try {
    $a = Enter-RunnerLock $rl ([ordered]@{ role = 'run'; scenario = 'S5'; gamePath = 'C:\live\game'; evidenceRoot = 'C:\repo\_work\selftest'; run = $null })
    $recA = Read-JsonFile "$rl.json"
    T 'runner lock: the first runner takes it and records itself' ($a.Ok -and [int]$recA['pid'] -eq $PID -and $recA['gamePath'] -eq 'C:\live\game' -and -not $recA['released']) $a.Detail
    $jsonHeld = Get-Content -LiteralPath "$rl.json" -Raw
    $b = Start-LockChild '' (Join-Path $WorkDir 'lock-child-b.txt') 'D:\SHCDE-rig\game' 'D:\SHCDE-rig\runs\selftest'
    T 'runner lock: a second runner in another process with another -GamePath and -EvidenceRoot is refused, naming the holder' ($b.Said -like 'refused: another self-test runner holds*' -and $b.Said -like '*C:\live\game*') $b.Said
    Stop-LockChild $b
    T 'runner lock: the refused runner touched nothing (holder record unchanged)' ((Get-Content -LiteralPath "$rl.json" -Raw) -ceq $jsonHeld)
    $same = Enter-RunnerLock $rl ([ordered]@{ role = 'run'; scenario = 'S1'; gamePath = 'D:\other'; evidenceRoot = 'D:\ev'; run = $null })
    T 'runner lock: a second take in the same process is refused too' (-not $same.Ok -and (Get-Content -LiteralPath "$rl.json" -Raw) -ceq $jsonHeld) $same.Detail
    $probeHeld = Test-RunnerLock $rl
    T 'runner lock: a dry-run probe while held reports the holder' (-not $probeHeld.Free -and $probeHeld.Detail -like '*C:\live\game*') $probeHeld.Detail
    Update-RunnerLock $a 'run' 'C:\repo\_work\selftest\run-1'
    T 'runner lock: the run folder is recorded once it exists' ((Read-JsonFile "$rl.json")['run'] -eq 'C:\repo\_work\selftest\run-1')
    Exit-RunnerLock $a
    T 'runner lock: released after the run (record marked released, handle closed)' ((Read-JsonFile "$rl.json")['released'] -and $null -eq $a.Stream)
    Exit-RunnerLock $a
    $c = Start-LockChild '' (Join-Path $WorkDir 'lock-child-c.txt') 'D:\SHCDE-rig\game' 'D:\SHCDE-rig\runs\selftest'
    T 'runner lock: free again for the next runner (another process)' ($c.Said -eq 'held') $c.Said
    Stop-LockChild $c   # killed while holding it, before any run folder existed (a preflight crash)
    $afterPre = Enter-RunnerLock $rl ([ordered]@{ role = 'run'; scenario = 'S0'; gamePath = 'C:\live\game'; evidenceRoot = 'C:\ev'; run = $null })
    T 'runner lock: a killed holder leaves no held lock, and one without a run state does not block' ($afterPre.Ok) $afterPre.Detail
    Exit-RunnerLock $afterPre

    # A runner killed mid-run: the OS closes its handle, its run must be recovered first.
    $deadRun = Join-Path $WorkDir 'lock-dead-run'
    New-Item -ItemType Directory -Path $deadRun -Force | Out-Null
    Save-JsonAtomic (Join-Path $deadRun 'run-state.json') ([ordered]@{ Schema = 'byz-selftest-runner/1'; RunId = 'byz-dead'; Phase = 'launched' })   # the runner context's own key
    $d = Start-LockChild $deadRun (Join-Path $WorkDir 'lock-child-d.txt') 'D:\SHCDE-rig\game' 'D:\SHCDE-rig\runs\selftest'
    $dPid = $d.Process.Id
    Stop-LockChild $d
    $jsonDead = Get-Content -LiteralPath "$rl.json" -Raw
    $stale = Enter-RunnerLock $rl ([ordered]@{ role = 'run'; scenario = 'S5'; gamePath = 'C:\live\game'; evidenceRoot = 'C:\ev'; run = $null })
    T 'runner lock: after a crash the handle is free but the unfinished run blocks, with the -Recover command' (-not $stale.Ok -and $stale.Detail -like "*phase 'launched'*" -and $stale.Detail -like "*-Recover*$deadRun*" -and $stale.Detail -like "*PID $dPid*") $stale.Detail
    T 'runner lock: that refusal touched nothing' ((Get-Content -LiteralPath "$rl.json" -Raw) -ceq $jsonDead)
    $probeStale = Test-RunnerLock $rl
    T 'runner lock: a dry-run probe names the unfinished run too' (-not $probeStale.Free -and $probeStale.Detail -like "*-Recover*$deadRun*") $probeStale.Detail
    $otherRun = Join-Path $WorkDir 'lock-other-run'
    $wrongRecover = Enter-RunnerLock $rl ([ordered]@{ role = 'recover'; scenario = 'S1'; gamePath = 'C:\live\game'; evidenceRoot = 'C:\ev'; run = $otherRun }) $otherRun
    T 'runner lock: the -Recover of another run is refused' (-not $wrongRecover.Ok) $wrongRecover.Detail
    $recover = Enter-RunnerLock $rl ([ordered]@{ role = 'recover'; scenario = 'S1'; gamePath = 'D:\SHCDE-rig\game'; evidenceRoot = 'D:\SHCDE-rig\runs\selftest'; run = $deadRun }) $deadRun
    T 'runner lock: the -Recover of exactly that run takes it' ($recover.Ok) $recover.Detail
    Save-JsonAtomic (Join-Path $deadRun 'run-state.json') ([ordered]@{ Schema = 'byz-selftest-runner/1'; RunId = 'byz-dead'; Phase = 'done' })   # what -Recover writes
    Exit-RunnerLock $recover
    $next = Enter-RunnerLock $rl ([ordered]@{ role = 'run'; scenario = 'S5'; gamePath = 'C:\live\game'; evidenceRoot = 'C:\ev'; run = $null })
    T 'runner lock: after the recovery the next runner starts' ($next.Ok) $next.Detail
    Exit-RunnerLock $next
    # A crashed -Recover (its record names the run) is retried by the same -Recover; a run that is done never blocks.
    $doneRun = Join-Path $WorkDir 'lock-done-run'
    New-Item -ItemType Directory -Path $doneRun -Force | Out-Null
    Save-JsonAtomic (Join-Path $doneRun 'run-state.json') ([ordered]@{ Schema = 'byz-selftest-runner/1'; RunId = 'byz-done'; Phase = 'done' })
    $e = Start-LockChild $doneRun (Join-Path $WorkDir 'lock-child-e.txt') 'C:\live\game' 'C:\ev'
    Stop-LockChild $e
    $afterDone = Enter-RunnerLock $rl ([ordered]@{ role = 'run'; scenario = 'S1'; gamePath = 'C:\live\game'; evidenceRoot = 'C:\ev'; run = $null })
    T 'runner lock: a killed holder whose run is done does not block' ($afterDone.Ok) $afterDone.Detail
    Exit-RunnerLock $afterDone
    $badRun = Join-Path $WorkDir 'lock-bad-run'
    New-Item -ItemType Directory -Path $badRun -Force | Out-Null
    Set-Content -LiteralPath (Join-Path $badRun 'run-state.json') -Value '{ "phase": ' -Encoding utf8
    $f = Start-LockChild $badRun (Join-Path $WorkDir 'lock-child-f.txt') 'C:\live\game' 'C:\ev'
    Stop-LockChild $f
    $afterBad = Enter-RunnerLock $rl ([ordered]@{ role = 'run'; scenario = 'S1'; gamePath = 'C:\live\game'; evidenceRoot = 'C:\ev'; run = $null })
    T 'runner lock: an unreadable run state of a killed holder blocks (never assumed finished)' (-not $afterBad.Ok -and $afterBad.Detail -like '*unreadable*') $afterBad.Detail
}
finally { foreach ($p in $lockChildren) { try { if (-not $p.HasExited) { $p.Kill(); [void]$p.WaitForExit(10000) } } catch { } } }
$tmpRoot = [IO.Path]::GetTempPath()
T 'runner lock fixture override: a lock and game both under the temp folder are accepted' ($null -eq (Test-RunnerLockOverride (Join-Path $tmpRoot 'x\runner.lock') (Join-Path $tmpRoot 'x\game')))
T 'runner lock fixture override: refused for a real game folder' ((Test-RunnerLockOverride (Join-Path $tmpRoot 'x\runner.lock') 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition') -like '*not a fixture*')
T 'runner lock fixture override: refused for a lock outside the temp folder (the rig game included)' ((Test-RunnerLockOverride 'D:\SHCDE-rig\runner.lock' (Join-Path $tmpRoot 'x\game')) -like '*not under the temp folder*' -and (Test-RunnerLockOverride (Join-Path $tmpRoot 'x\runner.lock') 'D:\SHCDE-rig\game') -like '*not a fixture*')

# ---- the foreign Stronghold check right before the launch
T 'pre-launch recheck: no Stronghold process, no problem' ($null -eq (Get-PreLaunchForeignProblem @()))
T 'pre-launch recheck: a Stronghold process stops the launch, naming it' ((Get-PreLaunchForeignProblem @([pscustomobject]@{ Id = 4242 })) -like '*PID 4242*not launched*')
$rCmds = @($rast.FindAll({ param($n) $n -is [Management.Automation.Language.CommandAst] }, $true))
$named = { param($name) @($rCmds | Where-Object { $_.GetCommandName() -eq $name }) }
$enters = & $named 'Enter-RunnerLock'
$runEnter = @($enters | Where-Object { $_.Extent.Text -like "*role = 'run'*" })
$preCalls = & $named 'Pre'
T 'runner: a real run takes the runner lock before any preflight check' ($runEnter.Count -eq 1 -and $preCalls.Count -gt 5 -and @($preCalls | Where-Object { $_.Extent.StartOffset -lt $runEnter[0].Extent.StartOffset }).Count -eq 0) "$($runEnter.Count) take(s), $($preCalls.Count) checks"
T 'runner: -Recover takes the runner lock for its own run folder' (@($enters | Where-Object { $_.Extent.Text -like "*role = 'recover'*" -and $_.Extent.Text.TrimEnd().EndsWith('$runDir') }).Count -eq 1)
$lockAssign = @($rast.FindAll({ param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -eq '$runnerLockPath' }, $true))
$paramNames = @($rast.ParamBlock.Parameters | ForEach-Object { $_.Name.VariablePath.UserPath })
$fixtureAssign = @($lockAssign | Select-Object -Skip 1)
$guarded = @($fixtureAssign | Where-Object { $ifAst = $_.Parent; while ($ifAst -and $ifAst -isnot [Management.Automation.Language.IfStatementAst]) { $ifAst = $ifAst.Parent }; $ifAst -and $ifAst.Extent.Text -match 'Test-RunnerLockOverride' -and $ifAst.Extent.Text -match 'throw' })
T 'runner: the lock path is Get-RunnerLockPath, no parameter overrides it, the fixture override is guarded' ($lockAssign.Count -eq 2 -and $lockAssign[0].Right.Extent.Text -eq 'Get-RunnerLockPath' -and $guarded.Count -eq 1 -and -not ($paramNames | Where-Object { $_ -match 'RunnerLock|LockPath' })) ($paramNames -join ',')
$recheck = & $named 'Get-PreLaunchForeignProblem'
$start = @($rast.FindAll({ param($n) $n -is [Management.Automation.Language.InvokeMemberExpressionAst] -and $n.Expression.Extent.Text -eq '[HiddenDesktopProcess]' -and $n.Member.Extent.Text -eq 'Start' }, $true))
$launchListing = @($rCmds | Where-Object { $_.GetCommandName() -eq 'Save-JsonAtomic' -and $_.Extent.Text -like "*user-launch.json*" })
$between = if ($recheck.Count -eq 1 -and $start.Count -eq 1) { @($rCmds | Where-Object { $_.Extent.StartOffset -gt $recheck[0].Extent.EndOffset -and $_.Extent.StartOffset -lt $start[0].Extent.StartOffset } | ForEach-Object { $_.GetCommandName() }) } else { @('n/a') }
T 'runner: the foreign check runs again after the launch listings and right before the launch (fresh memory assertion / timestamps / state only)' ($recheck.Count -eq 1 -and $start.Count -eq 1 -and $launchListing.Count -eq 1 -and $launchListing[0].Extent.StartOffset -lt $recheck[0].Extent.StartOffset -and @($between | Where-Object { $_ -notin @('ForEach-Object', 'Assert-PreLaunchMemoryAdmission', 'Get-Date', 'Save-State') }).Count -eq 0) ($between -join ',')
# AST is only a source wiring guard. Synthetic memory and persistence behavior are exercised by test_memory_admission.ps1.
$freshMemory = & $named 'Assert-PreLaunchMemoryAdmission'
T 'runner: fresh physical/commit readings guard Start after the final foreign check' ($freshMemory.Count -eq 1 -and $recheck.Count -eq 1 -and $start.Count -eq 1 -and $freshMemory[0].Extent.StartOffset -gt $recheck[0].Extent.EndOffset -and $freshMemory[0].Extent.EndOffset -lt $start[0].Extent.StartOffset -and $freshMemory[0].Extent.Text -match '\[HiddenDesktopProcess\]::AvailablePhysicalBytes\(\)' -and $freshMemory[0].Extent.Text -match '\[HiddenDesktopProcess\]::AvailableCommitBytes\(\)' -and $freshMemory[0].Extent.Text -match '\[datetime\]::UtcNow')
$exits = & $named 'Exit-RunnerLock'
$afterwards = & $named 'Invoke-Afterwards'
T 'runner: the runner lock is released only after the restore and the verdict (run and -Recover)' ($exits.Count -ge 3 -and $afterwards.Count -ge 2 -and @($exits | Where-Object { $_.Extent.StartOffset -gt ($afterwards | ForEach-Object { $_.Extent.StartOffset } | Measure-Object -Maximum).Maximum }).Count -ge 1) "$($exits.Count) release(s)"

# ---- S3 retained cargo (0.1.35): timeout, fixture references, preflight, archive verdict, runner wiring
T 'timeout default S3 with -S3RetainedCargo 2100 s (control batch + retained batch)' ((Get-ScenarioTimeout 'S3' 0 $true) -eq 2100)
T 'timeout default S3 without cargo stays 900 s' ((Get-ScenarioTimeout 'S3' 0 $false) -eq 900)
T 'explicit timeout still wins with cargo' ((Get-ScenarioTimeout 'S3' 1200 $true) -eq 1200)
T 'the cargo flag does not change other scenarios' ((Get-ScenarioTimeout 'S1' 0 $true) -eq 480)
$cargoDir = Join-Path $WorkDir 's3cargo'
$cargoGame = Join-Path $cargoDir 'game'
New-Item -ItemType Directory -Path (Join-Path $cargoGame 'BepInEx\plugins\APIShared_Serp') -Force | Out-Null
$apiDll = Join-Path $cargoGame 'BepInEx\plugins\APIShared_Serp\APIShared.dll'
[IO.File]::WriteAllBytes($apiDll, [Text.Encoding]::ASCII.GetBytes('fake apishared rc'))
$apiSha = Get-FileSha256 $apiDll
$harnessSha = 'ab' * 32
function New-FakeFixture([string]$path, [string]$api, [string]$harness, [int]$copies = 1) {
    $blob = New-Object System.Collections.Generic.List[byte]
    $blob.AddRange([byte[]](0x4D, 0x5A, 0x90, 0x00))
    for ($i = 0; $i -lt $copies; $i++) {
        foreach ($kv in @(@('ApiSharedReferenceSha256', $api), @('HarnessReferenceSha256', $harness))) {
            if (-not $kv[1]) { continue }
            $blob.AddRange([byte[]](0x01, 0x00, 0x18)); $blob.AddRange([Text.Encoding]::ASCII.GetBytes($kv[0]))
            $blob.Add(0x40); $blob.AddRange([Text.Encoding]::ASCII.GetBytes($kv[1])); $blob.AddRange([byte[]](0x00, 0x00))
        }
    }
    [IO.File]::WriteAllBytes($path, $blob.ToArray())
}
$fx = Join-Path $cargoDir 'fixture.dll'
New-FakeFixture $fx $apiSha $harnessSha
$refs = Get-S3CargoFixtureReferences $fx
T 'fixture references: both embedded hashes are read' (-not $refs.Problem -and $refs.ApiShared -ceq $apiSha -and $refs.Harness -ceq $harnessSha) "$($refs.Problem)"
T 'fixture references: a missing DLL is a problem' ((Get-S3CargoFixtureReferences (Join-Path $cargoDir 'none.dll')).Problem -like '*not built*')
$fx2 = Join-Path $cargoDir 'fixture-dup.dll'; New-FakeFixture $fx2 $apiSha $harnessSha 2
T 'fixture references: a duplicated attribute is refused' ((Get-S3CargoFixtureReferences $fx2).Problem -like '*exactly one*')
$fx3 = Join-Path $cargoDir 'fixture-noapi.dll'; New-FakeFixture $fx3 $null $harnessSha
T 'fixture references: a missing APIShared reference is refused' ((Get-S3CargoFixtureReferences $fx3).Problem -like '*exactly one*')
T 'cargo preflight: matching APIShared and harness, no ArmorerUI: no problem' (@(Get-S3CargoPreflightProblems $cargoGame $fx $harnessSha).Count -eq 0)
$probs = @(Get-S3CargoPreflightProblems $cargoGame $fx ('cd' * 32))
T 'cargo preflight: another harness build is named' ($probs.Count -eq 1 -and $probs[0] -like '*built against harness*')
[IO.File]::WriteAllBytes($apiDll, [Text.Encoding]::ASCII.GetBytes('official apishared'))
$probs = @(Get-S3CargoPreflightProblems $cargoGame $fx $harnessSha)
T 'cargo preflight: another installed APIShared is refused with both hashes' ($probs.Count -eq 1 -and $probs[0] -like "*$apiSha*" -and $probs[0] -like '*not the one the fixture was built against*')
Remove-Item -LiteralPath $apiDll
T 'cargo preflight: APIShared missing is refused' (@(Get-S3CargoPreflightProblems $cargoGame $fx $harnessSha | Where-Object { $_ -like '*APIShared is not installed*' }).Count -eq 1)
[IO.File]::WriteAllBytes($apiDll, [Text.Encoding]::ASCII.GetBytes('fake apishared rc'))
New-Item -ItemType Directory -Path (Join-Path $cargoGame 'BepInEx\plugins\ByzantineArmorerUI') -Force | Out-Null
[IO.File]::WriteAllBytes((Join-Path $cargoGame 'BepInEx\plugins\ByzantineArmorerUI\ByzantineArmorerUI.dll'), [byte[]](1, 2, 3))
$probs = @(Get-S3CargoPreflightProblems $cargoGame $fx $harnessSha)
T 'cargo preflight: an installed ByzantineArmorerUI is refused' ($probs.Count -eq 1 -and $probs[0] -like '*ByzantineArmorerUI is installed*')
Remove-Item -LiteralPath (Join-Path $cargoGame 'BepInEx\plugins\ByzantineArmorerUI') -Recurse
New-Item -ItemType Directory -Path (Join-Path $cargoGame 'BepInEx\plugins_archive\ByzantineArmorerUI') -Force | Out-Null
[IO.File]::WriteAllBytes((Join-Path $cargoGame 'BepInEx\plugins_archive\ByzantineArmorerUI\ByzantineArmorerUI.dll'), [byte[]](1, 2, 3))
T 'cargo preflight: an archived (parked) ByzantineArmorerUI is not installed' (@(Get-S3CargoPreflightProblems $cargoGame $fx $harnessSha).Count -eq 0)
New-Item -ItemType Directory -Path (Join-Path $cargoGame 'BepInEx\plugins\ByzantineGoodsIntegration') -Force | Out-Null
[IO.File]::WriteAllBytes((Join-Path $cargoGame 'BepInEx\plugins\ByzantineGoodsIntegration\ByzantineGoodsIntegration.dll'), [byte[]](1, 2, 3))
$probs = @(Get-S3CargoPreflightProblems $cargoGame $fx $harnessSha)
T 'cargo preflight (0.1.39): an installed ByzantineGoodsIntegration is refused (it depends on ArmorerUI)' ($probs.Count -eq 1 -and $probs[0] -like '*ByzantineGoodsIntegration is installed*depends on ByzantineArmorerUI*park it too*')
Remove-Item -LiteralPath (Join-Path $cargoGame 'BepInEx\plugins\ByzantineGoodsIntegration') -Recurse
New-Item -ItemType Directory -Path (Join-Path $cargoGame 'BepInEx\plugins\LandscapeAnimals') -Force | Out-Null
[IO.File]::WriteAllBytes((Join-Path $cargoGame 'BepInEx\plugins\LandscapeAnimals\LandscapeAnimals.dll'), [byte[]](1, 2, 3))
$probs = @(Get-S3CargoPreflightProblems $cargoGame $fx $harnessSha)
T 'cargo preflight (0.1.47): an installed LandscapeAnimals is refused (wild animals can kill the fixture worker)' ($probs.Count -eq 1 -and $probs[0] -like '*LandscapeAnimals is installed*park it in the #170 profile*')
Remove-Item -LiteralPath (Join-Path $cargoGame 'BepInEx\plugins\LandscapeAnimals') -Recurse
T 'runner (0.1.49): -S3CargoDemolishFaded requires -S3RetainedCargo, sets its own exact-run token, rides into detach and skips the archive read' (
    $runnerText.Contains("throw '-S3CargoDemolishFaded requires -S3RetainedCargo.'") -and
    $runnerText.Contains("`$envOverrides['BYZ_SELFTEST_S3_CARGO_FADED_RUN'] = `$(if (`$S3CargoDemolishFaded) { `$runId } else { `$null })") -and
    $runnerText.Contains("`$params['S3CargoDemolishFaded'] = [bool]`$S3CargoDemolishFaded") -and
    $runnerText.Contains("S3 cargo archive rows: not read in the faded-carrier variant"))
T 'runner (0.1.58): -S3CargoNoReload requires -S3RetainedCargo, excludes the faded variant, sets its exact-run token and rides into detach' (
    $runnerText.Contains("throw '-S3CargoNoReload requires -S3RetainedCargo.'") -and $runnerText.Contains("throw '-S3CargoNoReload and -S3CargoDemolishFaded are mutually exclusive.'") -and
    $runnerText.Contains("`$envOverrides['BYZ_SELFTEST_S3_CARGO_NORELOAD_RUN'] = `$(if (`$S3CargoNoReload) { `$runId } else { `$null })") -and
    $runnerText.Contains("`$params['S3CargoNoReload'] = [bool]`$S3CargoNoReload"))
T 'runner (0.1.61): -S3CargoVanilla requires -S3CargoNoReload and sets its exact-run token' (
    $runnerText.Contains("throw '-S3CargoVanilla requires -S3CargoNoReload.'") -and
    $runnerText.Contains("`$envOverrides['BYZ_SELFTEST_S3_CARGO_VANILLA_RUN'] = `$(if (`$S3CargoVanilla) { `$runId } else { `$null })") -and
    $runnerText.Contains("`$params['S3CargoVanilla'] = [bool]`$S3CargoVanilla"))
$pfLog = Join-Path $cargoDir 'prodfault-LogOutput.log'
Set-Content -LiteralPath $pfLog -Encoding utf8 -Value @('[Info   : APIShared] fine', '[Error  : APIShared] Weapon production adapter failed: InvalidOperationException x')
T 'cargo (0.1.47): an APIShared production fault line is found; a quiet log has none' (@(Get-ApiSharedProductionFaults $pfLog).Count -eq 1 -and
    @(Get-ApiSharedProductionFaults (Join-Path $cargoDir 'none.log')).Count -eq 0 -and $runnerText.Contains("'S3 cargo: APIShared weapon/worker production logged no fault'"))
T 'cargo preflight: unknown harness hash is a problem' (@(Get-S3CargoPreflightProblems $cargoGame $fx $null | Where-Object { $_ -like '*harness DLL hash is unknown*' }).Count -eq 1)
# Archive verdict: the reader's exit code and JSON status must agree; a fake reader stands in for s3cargo_archive.py.
$fakeReader = Join-Path $cargoDir 'fake_reader.py'
Set-Content -LiteralPath $fakeReader -Encoding utf8 -Value @'
import json, os, sys
mode = open(os.path.join(sys.argv[2], "mode.txt"), encoding="utf-8").read().strip()
code, body = {"pass": (0, {"status": "PASS", "checkpoint": {"recordVersion": 3, "minimumReader": 3, "catalogue": "AA"}, "final": {"recordVersion": 2, "minimumReader": 2, "workerRows": 0, "catalogue": None}, "worker": {"slot": 41, "gid": 9041, "home_slot": 12, "home_gid": 3012}, "custody": {"issuing_player": 1}}),
              "fail": (1, {"status": "FAIL", "reason": "final save still has a row for slot 41"}),
              "skip": (2, {"status": "SKIP", "reason": "no s3-cargo.json"}),
              "liar": (0, {"status": "FAIL", "reason": "x"})}[mode]
print(json.dumps(body)); sys.exit(code)
'@
$fakeRun = Join-Path $cargoDir 'run'; New-Item -ItemType Directory -Path $fakeRun -Force | Out-Null
foreach ($case in @(@('pass', 'PASS', '*worker 41/9041 of home 12/3012*'), @('fail', 'FAIL', '*still has a row*'), @('skip', 'SKIP', '*no s3-cargo.json*'), @('liar', 'FAIL', '*unexpected output*'))) {
    Set-Content -LiteralPath (Join-Path $fakeRun 'mode.txt') -Value $case[0] -Encoding ascii
    $v = Get-S3CargoArchiveVerdict $fakeRun $fakeReader
    T "cargo archive verdict: reader '$($case[0])' -> $($case[1])" ($v.Status -eq $case[1] -and $v.Detail -like $case[2]) "$($v.Status): $($v.Detail)"
}
$v = Get-S3CargoArchiveVerdict $fakeRun (Join-Path $cargoDir 'missing.py')
T 'cargo archive verdict: a missing reader is FAIL' ($v.Status -eq 'FAIL' -and $v.Detail -like '*reader missing*')
# Wiring: flags, environment tokens, install and post-run check exist in the maintained runner.
$cargoText = $runnerText
T 'runner: -S3Stage KeepProbe is the default and -S3RetainedCargo implies Full' ($cargoText -match "\[ValidateSet\('KeepProbe', 'Full', 'MakeMap', 'MakeSkirmishMap'\)\]\[string\]\`$S3Stage = 'KeepProbe'" -and $cargoText -match "if \(\`$S3RetainedCargo\) \{ \`$S3Stage = 'Full' \}")
T 'runner: both S3 child tokens are set only for their flags and removed otherwise' ($cargoText -match "BYZ_SELFTEST_S3_FULL_RUN'\] = \`$\(if \(\`$Scenario -eq 'S3' -and \`$S3Stage -eq 'Full'\) \{ \`$runId \} else \{ \`$null \}\)" -and $cargoText -match "BYZ_SELFTEST_S3_CARGO_RUN'\] = \`$\(if \(\`$S3RetainedCargo\) \{ \`$runId \} else \{ \`$null \}\)")
T 'runner: the cargo preflight, the fixture install check and the post-run archive check are wired' ((& $named 'Get-S3CargoPreflightProblems').Count -eq 1 -and (& $named 'Get-S3CargoArchiveVerdict').Count -eq 1 -and $cargoText -like '*Installed S3 cargo fixture differs from the preflight-qualified DLL*')
T 'runner: the detached run preserves the S3 stage and the cargo flag' ($cargoText.Contains("`$params['S3Stage'] = `$S3Stage") -and $cargoText.Contains("`$params['S3RetainedCargo'] = [bool]`$S3RetainedCargo"))

# ---- modal dialog fail-fast and the SE compatibility check (lead 2026-12-04, N1 run A run-20261204-015313)
$seen = @{}
$t0 = [datetime]'2026-12-04T01:54:30'
$dlg = '0x1a2b|pid 35936|Script Extender'
T 'modal watch: a new dialog is not yet blocking' ($null -eq (Update-ModalDialogWatch $seen @($dlg) $t0 20) -and $seen.Count -eq 1)
T 'modal watch: 19.9 s is not yet blocking' ($null -eq (Update-ModalDialogWatch $seen @($dlg) $t0.AddSeconds(19.9) 20))
T 'modal watch: 20 s visible blocks and names the dialog' ((Update-ModalDialogWatch $seen @($dlg) $t0.AddSeconds(20) 20) -eq $dlg)
$seen = @{}
[void](Update-ModalDialogWatch $seen @($dlg) $t0 20)
[void](Update-ModalDialogWatch $seen @() $t0.AddSeconds(10) 20)
T 'modal watch: a dialog that closes is forgotten (a later one starts its own 20 s)' ($seen.Count -eq 0 -and $null -eq (Update-ModalDialogWatch $seen @($dlg) $t0.AddSeconds(25) 20))
$seen = @{}
[void](Update-ModalDialogWatch $seen @($dlg) $t0 20)
$second = '0x3c4d|pid 35936|Other'
[void](Update-ModalDialogWatch $seen @($dlg, $second) $t0.AddSeconds(5) 20)
T 'modal watch: two dialogs are timed separately' ((Update-ModalDialogWatch $seen @($dlg, $second) $t0.AddSeconds(21) 20) -eq $dlg -and $null -eq (Update-ModalDialogWatch @{ $second = $t0.AddSeconds(5) } @($second) $t0.AddSeconds(21) 20))
T 'modal watch: no dialogs, nothing blocks' ($null -eq (Update-ModalDialogWatch @{} @() $t0 20))
$seLog = Join-Path $WorkDir 'se-compat-LogOutput.log'
Set-Content -LiteralPath $seLog -Encoding utf8 -Value @(
    '[Info   :  SHCDE-SE] [T1-01:54:22.900] [GameAssetModManager] [PrepareAllAndCheckCompatibility] Checking 43 mod(s)',
    '[Warning:  SHCDE-SE] [T1-01:54:22.930] [GameAssetModManager] [PrepareAllAndCheckCompatibility] Mod [Bugfixes and QoL] has an unmet dependency: installed mod [APIShared] (APIShared_Serp) is version [0.85.0], but [0.86.0] or newer is required',
    '[Info   :  SHCDE-SE] [T1-01:54:22.931] [GameAssetModManager] [PrepareAllAndCheckCompatibility] Mod compatibility check completed (43 active mod(s), 1 issue(s)).')
$unmet = @(Get-SeUnmetDependencies $seLog)
T 'SE compatibility: the unmet dependency of N1 run A is read without the log prefix' ($unmet.Count -eq 1 -and $unmet[0] -eq 'Mod [Bugfixes and QoL] has an unmet dependency: installed mod [APIShared] (APIShared_Serp) is version [0.85.0], but [0.86.0] or newer is required') "$unmet"
T 'SE compatibility: a missing log has no finding' (@(Get-SeUnmetDependencies (Join-Path $WorkDir 'none.log')).Count -eq 0)
Set-Content -LiteralPath $seLog -Encoding utf8 -Value '[Info   :  SHCDE-SE] [GameAssetModManager] [PrepareAllAndCheckCompatibility] Mod compatibility check completed (43 active mod(s), 0 issue(s)).'
T 'SE compatibility: a clean check has no finding' (@(Get-SeUnmetDependencies $seLog).Count -eq 0)
T 'runner: the watch loop fails fast on a modal dialog (20 s, its text into modal-dialog.json) and the SE check becomes a FAIL line' (
    (& $named 'Update-ModalDialogWatch').Count -eq 1 -and $runnerText.Contains("blocked by a modal dialog: '") -and
    $runnerText.Contains("modal-dialog.json") -and (& $named 'Get-SeUnmetDependencies').Count -eq 1 -and
    $runnerText.Contains("'Script Extender mod compatibility check: no unmet dependency'"))

# ---- 0.1.36: -S3Stage MakeMap (headless fixture-map generator)
T 'runner: -S3Stage accepts MakeMap, which sets only its own child token and excludes the cargo flag' (
    $runnerText -match "\[ValidateSet\('KeepProbe', 'Full', 'MakeMap', 'MakeSkirmishMap'\)\]" -and
    $runnerText.Contains("`$envOverrides['BYZ_SELFTEST_S3_MAKE_SKIRMISH_MAP_RUN'] = `$(if (`$Scenario -eq 'S3' -and `$S3Stage -eq 'MakeSkirmishMap') { `$runId } else { `$null })") -and
    $runnerText.Contains("`$envOverrides['BYZ_SELFTEST_S3_MAKE_MAP_RUN'] = `$(if (`$Scenario -eq 'S3' -and `$S3Stage -eq 'MakeMap') { `$runId } else { `$null })") -and
    $runnerText.Contains('throw "-S3Stage $S3Stage excludes -S3RetainedCargo."') -and
    $runnerText.Contains("`$envOverrides['BYZ_SELFTEST_S3_FULL_RUN'] = `$(if (`$Scenario -eq 'S3' -and `$S3Stage -eq 'Full') { `$runId } else { `$null })"))

# ---- 0.1.36: the user Maps folder is listed before the launch and compared after (lead)
$ud = Join-Path $WorkDir 'userdata'
New-Item -ItemType Directory -Path (Join-Path $ud 'Maps\sub') -Force | Out-Null
T 'user subfolder listing: a missing folder lists empty' ((Get-UserSubfolderListing $ud 'Saves') -eq '')
Set-Content -LiteralPath (Join-Path $ud 'Maps\a.map') -Value 'x' -Encoding ascii
Set-Content -LiteralPath (Join-Path $ud 'Maps\sub\b.map') -Value 'yy' -Encoding ascii
$m1 = Get-UserSubfolderListing $ud 'Maps'
T 'user subfolder listing: recursive, relative, sorted, with size and time' ((($m1 -split "`n").Count -eq 2) -and $m1.StartsWith('\Maps\a.map|') -and $m1.Contains('\Maps\sub\b.map|'))
Set-Content -LiteralPath (Join-Path $ud 'Maps\S3 Free Build Fixture.map') -Value 'new' -Encoding ascii
T 'user subfolder listing: a new map file changes the listing' ((Get-UserSubfolderListing $ud 'Maps') -ne $m1)
T 'runner: maps.txt before the launch, the Maps comparison after, the Saves check unchanged' (
    $runnerText.Contains("Set-Content -LiteralPath (Join-Path `$beforeDir 'maps.txt') -Value (Get-MapsListing `$userData)") -and
    $runnerText.Contains("'The game''s user Maps folder is untouched'") -and $runnerText.Contains("'The game''s Saves folder is untouched'") -and
    $runnerText.Contains("function Get-SavesListing([string]`$dir) { Get-UserSubfolderListing `$dir 'Saves' }"))

# ---- 0.1.38: the committed S3 fixture map equals the harness pin and its manifest
$fxMap = Join-Path $PSScriptRoot 's3_fixture\S3 Free Build Fixture.map'
$fxSha = if (Test-Path -LiteralPath $fxMap) { Get-FileSha256 $fxMap } else { $null }
$contract = [IO.File]::ReadAllText((Join-Path $PSScriptRoot '..\..\runtime\selftest\src\S3EconomicContract.cs'))
$fxManifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 's3_fixture\fixture.json') -Raw | ConvertFrom-Json
T 'S3 fixture map: the committed file, the harness pin and fixture.json agree' ($fxSha -and $contract.Contains("FixtureMapSha256 = `"$fxSha`"") -and $fxManifest.sha256 -ceq $fxSha -and $fxManifest.bytes -eq (Get-Item -LiteralPath $fxMap).Length -and $fxManifest.generated_by.run -eq 'run-20261204-030806') "$fxSha"
T 'runner: S3 Full copies the committed fixture map into <run>\s3-map\ as a run input' (
    $runnerText.Contains("if (`$Scenario -eq 'S3' -and `$S3Stage -eq 'Full') {") -and $runnerText.Contains("Add-RunInput 'tools/selftest/s3_fixture/S3 Free Build Fixture.map'") -and
    $runnerText.Contains("Rel = 'tools/selftest/s3_fixture/S3 Free Build Fixture.map'"))

T 'runner (0.1.43): the cargo run no longer copies the generated skirmish fixture; it preflights the stock cargo map' (
    -not $runnerText.Contains("Add-RunInput 'tools/selftest/s3_fixture/S3 Skirmish Fixture.map'") -and -not $runnerText.Contains("Rel = 'tools/selftest/s3_fixture/S3 Skirmish Fixture.map'") -and
    $runnerText.Contains("Get-S3CargoMapProblem `$GamePath (Get-S3CargoMapPin (Join-Path `$repo 'runtime/selftest/src/S3EconomicContract.cs'))"))
# ---- 0.1.43: S5 -NavalReachabilityCensus
T 'Naval census argument: only with the switch' ((Get-NavalCensusArgument $true) -eq ' -naval-reachability-census' -and (Get-NavalCensusArgument $false) -eq '')
$ncLog = Join-Path $WorkDir 'census-LogOutput.log'
T 'Naval census: no log or no summary is not a PASS and says so' (-not (Get-NavalCensusVerdict (Join-Path $WorkDir 'none.log')).Pass -and (Get-NavalCensusVerdict (Join-Path $WorkDir 'none.log')).Detail -like 'no REACHABILITY-CENSUS summary*')
Set-Content -LiteralPath $ncLog -Encoding utf8 -Value @(
    '[Info   :Byzantine naval and Fishing Wharf] [NAVAL] REACHABILITY-CENSUS-ROUTE bound=true',
    '[Info   :Byzantine naval and Fishing Wharf] [NAVAL] REACHABILITY-CENSUS-CONTROL direct_calls=3 seen=3 changed=0 results_ok=true',
    '[Info   :Byzantine naval and Fishing Wharf] [NAVAL] REACHABILITY-CENSUS reason=periodic witness=10 witness_changed=0 outside=0 outside_changed=0 outside_top= outside_changed_top= db650_answered=0 db650_passed_in_input=0 db650_passed_outside=0 control_seen=3/3 control_changed=0',
    '[Info   :Byzantine naval and Fishing Wharf] [NAVAL] REACHABILITY-CENSUS reason=quit witness=40 witness_changed=0 outside=1234 outside_changed=0 outside_top=0x1A2B:900,0x3C4D:334 outside_changed_top= db650_answered=12 db650_passed_in_input=12 db650_passed_outside=0 control_seen=3/3 control_changed=0')
$nc = Get-NavalCensusVerdict $ncLog
T 'Naval census: the LAST summary decides (outside 1234, changed 0, control 3/3 is PASS) and is copied' ($nc.Pass -and $nc.Detail -like 'last of 2 summary line(s): REACHABILITY-CENSUS reason=quit*outside=1234*' -and $nc.Detail -like '*control: REACHABILITY-CENSUS-CONTROL direct_calls=3*' -and $nc.Detail -like '*route: REACHABILITY-CENSUS-ROUTE bound=true')
Set-Content -LiteralPath $ncLog -Encoding utf8 -Value @('[Info   :Byzantine naval and Fishing Wharf] [NAVAL] REACHABILITY-CENSUS reason=quit witness=4 witness_changed=0 outside=50 outside_changed=2 control_seen=3/3 control_changed=0')
T 'Naval census: a changed outside call is not a PASS' (-not (Get-NavalCensusVerdict $ncLog).Pass)
Set-Content -LiteralPath $ncLog -Encoding utf8 -Value @('[Info   :Byzantine naval and Fishing Wharf] [NAVAL] REACHABILITY-CENSUS reason=quit witness=4 witness_changed=0 outside=50 outside_changed=0 control_seen=2/3 control_changed=0')
T 'Naval census: an incomplete positive control is not a PASS' (-not (Get-NavalCensusVerdict $ncLog).Pass)
Set-Content -LiteralPath $ncLog -Encoding utf8 -Value @('[Info   :Byzantine naval and Fishing Wharf] [NAVAL] REACHABILITY-CENSUS reason=quit witness=4 witness_changed=0 outside=0 outside_changed=0 control_seen=3/3 control_changed=0')
T 'Naval census: no outside caller is not a PASS' (-not (Get-NavalCensusVerdict $ncLog).Pass)
T 'runner: -NavalReachabilityCensus is S5-only, appended to the game arguments, carried into detach and checked after the run' (
    $runnerText.Contains("throw '-NavalReachabilityCensus permits only batch scenario S5 without -GraphicsStartup or -Recover.'") -and
    $runnerText.Contains('$scenarioArgsText += Get-NavalCensusArgument ([bool]$NavalReachabilityCensus)') -and
    $runnerText.Contains("`$params['NavalReachabilityCensus'] = [bool]`$NavalReachabilityCensus") -and
    $runnerText.Contains('$census = Get-NavalCensusVerdict (Join-Path $runDir ''LogOutput.log'')'))
$pin = Get-S3CargoMapPin (Join-Path $PSScriptRoot '..\..\runtime\selftest\src\S3EconomicContract.cs')
T 'S3 cargo map pin (0.1.43): The Killing Plains sha256 read from the harness contract' ($pin -ceq '4690e34c5dcafd5aaa181545c7bdedeb9167f14a2d3fcfacff2bee1717a39c37')
$kpGame = Join-Path $WorkDir 'kpgame'
$kpMaps = Join-Path $kpGame 'Stronghold Crusader Definitive Edition_Data\StreamingAssets\Maps'
New-Item -ItemType Directory -Path $kpMaps -Force | Out-Null
T 'S3 cargo map: missing stock map named' ((Get-S3CargoMapProblem $kpGame $pin) -like '*stock map is missing*')
[IO.File]::WriteAllBytes((Join-Path $kpMaps 'The Killing Plains.map'), [byte[]](1, 2, 3))
T 'S3 cargo map: another file than the pin refused' ((Get-S3CargoMapProblem $kpGame $pin) -like '*not the pinned*')
$kpSha = Get-FileSha256 (Join-Path $kpMaps 'The Killing Plains.map')
T 'S3 cargo map: the pinned file passes; no pin refuses' ($null -eq (Get-S3CargoMapProblem $kpGame $kpSha) -and (Get-S3CargoMapProblem $kpGame $null) -like '*no CargoSkirmishMapSha256 pin*')
foreach ($g in @('C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition', 'D:\SHCDE-rig\game')) {
    if (Test-Path -LiteralPath $g) { T "S3 cargo map: the installed The Killing Plains at $g matches the pin" ($null -eq (Get-S3CargoMapProblem $g $pin)) }
}

# ---- 0.1.41: the committed skirmish fixture equals the harness pin and its manifest
$skMap = Join-Path $PSScriptRoot 's3_fixture\S3 Skirmish Fixture.map'
$skSha = if (Test-Path -LiteralPath $skMap) { Get-FileSha256 $skMap } else { $null }
$skManifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 's3_fixture\skirmish-fixture.json') -Raw | ConvertFrom-Json
T 'S3 skirmish fixture: the committed file, the harness pin and skirmish-fixture.json agree' ($skSha -and $contract.Contains("FixtureSkirmishMapSha256 = `"$skSha`"") -and $skManifest.sha256 -ceq $skSha -and $skManifest.bytes -eq (Get-Item -LiteralPath $skMap).Length -and $skManifest.generated_by.run -eq 'run-20261204-061013' -and $skManifest.header.maxPlayers -eq 2) "$skSha"

# ---- 0.1.42: scenario L1 (Landscape Framework's editor self-test through the runner)
T 'L1 arguments: --landscape-verify-editor <run>\lf-out, only for L1' ((Get-LandscapeFixtureArguments 'L1' 'C:\r\run-1') -eq ' --landscape-verify-editor "C:\r\run-1\lf-out"' -and (Get-LandscapeFixtureArguments 'N1' 'C:\r\run-1') -eq '')
T 'L1 timeout default 1200 s (LF caps its own run at 900 s)' ((Get-ScenarioTimeout 'L1' 0) -eq 1200)
$mL1 = Get-ScenarioMemoryNeed 'L1'
T 'L1 memory: N1''s measured profile until L1 is measured (12 / 5.5 / 4 GiB)' ($mL1.JobGB -eq 12 -and $mL1.WorkingSetGB -eq 5.5 -and $mL1.ReserveGB -eq 4 -and $mL1.Basis -like 'L1 unmeasured*')
$lfGame = Join-Path $WorkDir 'lfgame'
New-Item -ItemType Directory -Path (Join-Path $lfGame 'BepInEx\plugins\LandscapeFramework') -Force | Out-Null
$lfDll = Join-Path $lfGame 'BepInEx\plugins\LandscapeFramework\LandscapeFramework.Game.dll'
T 'L1 preflight: Landscape Framework missing is named' ((Get-LandscapeFixtureProblem $lfGame) -like '*not installed*')
[IO.File]::WriteAllBytes($lfDll, ([byte[]](1, 2) + [Text.Encoding]::Unicode.GetBytes('LF_TEST stage=scheduled output=') + [byte[]](3)))
T 'L1 preflight: a 0.3.9-style DLL (bare LF_TEST, no refusal line) is refused' ((Get-LandscapeFixtureProblem $lfGame) -like '*no 0.3.10 editor self-test exit switch*')
[IO.File]::WriteAllBytes($lfDll, ([byte[]](1, 2) + [Text.Encoding]::Unicode.GetBytes('LF_TEST stage=refused reason=') + [byte[]](3)))
T 'L1 preflight: the 0.3.10 refusal line passes' ($null -eq (Get-LandscapeFixtureProblem $lfGame))
$lfLog = Join-Path $WorkDir 'lf-LogOutput.log'
Set-Content -LiteralPath $lfLog -Encoding utf8 -Value @(
    '[Info   :Landscape Framework] LF_TEST stage=scheduled output=C:\r\run-1\lf-out exit=runner',
    '[Info   :Landscape Framework] Landscape accepted-cell observation ready through APIShared TerrainCellEditBroker; no private patch.',
    '[Info   :Landscape Framework] LF_TEST stage=finished success=True passes=35 failures=0')
$f = Get-LandscapeLogFindings $lfLog
T 'L1 log: scheduled with exit=runner, broker ready, no refusal, no modified site' ($f.Scheduled -like '*exit=runner*' -and $f.BrokerReady -and $f.Refused.Count -eq 0 -and $f.SiteModified.Count -eq 0)
Set-Content -LiteralPath $lfLog -Encoding utf8 -Value @('[Error  :Landscape Framework] LF_TEST stage=refused reason=output folder is not empty', '[Warning:Landscape Framework] Accepted-cell site is already modified at 0x7082E')
$f = Get-LandscapeLogFindings $lfLog
T 'L1 log: a refusal and an already-modified site are read' ($f.Refused.Count -eq 1 -and $f.Refused[0] -eq 'output folder is not empty' -and $f.SiteModified.Count -eq 1 -and -not $f.BrokerReady -and $null -eq $f.Scheduled)
T 'runner: L1 in the ValidateSet, armed in the launch line, preflight and post-run log checks wired, -L1AcceptedCells L1-only' (
    $runnerText -match "\[ValidateSet\('S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'N1', 'L1'[,)]" -and
    $runnerText.Contains("`$(Get-LandscapeFixtureArguments `$Scenario `$run)`$(Get-CompanionFixtureArguments") -and
    (& $named 'Get-LandscapeFixtureProblem').Count -eq 1 -and (& $named 'Get-LandscapeLogFindings').Count -eq 1 -and
    $runnerText.Contains("throw '-L1AcceptedCells permits only -Scenario L1.'"))

# ---- 0.1.51: scenarios M1/M2 (APIShared #204 mapper start)
T 'M1/M2: in the ValidateSet, batch only, -MapperFixture M1/M2 only' (
    $runnerText -match "\[ValidateSet\('S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'N1', 'L1', 'M1', 'M2'[,)]" -and
    $runnerText.Contains("throw '-Scenario M1/M2 are batch only.'") -and $runnerText.Contains("throw '-MapperFixture permits only -Scenario M1 or M2.'"))
$m1Mem = Get-ScenarioMemoryNeed 'M1'; $m2Mem = Get-ScenarioMemoryNeed 'M2'
T 'M1 memory: the skirmish floors (16 / 6 / 4); M2: the editor profile (12 / 5.5 / 4); M1 timeout 900 s' (
    $m1Mem.JobGB -eq 16 -and $m1Mem.WorkingSetGB -eq 6 -and $m1Mem.ReserveGB -eq 4 -and $m2Mem.JobGB -eq 12 -and $m2Mem.WorkingSetGB -eq 5.5 -and $m2Mem.ReserveGB -eq 4 -and
    (Get-ScenarioTimeout 'M1' 0) -eq 900 -and (Get-ScenarioTimeout 'M2' 0) -eq 480)
$mfDir = Join-Path $WorkDir 'mapperfx'
New-Item -ItemType Directory -Path $mfDir -Force | Out-Null
$mfApi = 'a' * 64; $mfSdk = 'b' * 64; $mfHar = 'c' * 64
$mfDll = Join-Path $mfDir 'ByzantineSelfTest.MapperStart.dll'
[IO.File]::WriteAllBytes($mfDll, [Text.Encoding]::GetEncoding(28591).GetBytes("xxApiSharedReferenceSha256@$mfApi yySdkReferenceSha256@$mfSdk zzHarnessReferenceSha256@$mfHar"))
$mfRefs = Get-MapperFixtureReferences $mfDll
T 'M1/M2 fixture references: the three embedded hashes are read' ($mfRefs.ApiShared -ceq $mfApi -and $mfRefs.Sdk -ceq $mfSdk -and $mfRefs.Harness -ceq $mfHar -and -not $mfRefs.Problem)
T 'M1/M2 fixture references: an unbuilt fixture is named' ((Get-MapperFixtureReferences (Join-Path $mfDir 'none.dll')).Problem -like '*not built*')
$mfGame = Join-Path $mfDir 'game'
New-Item -ItemType Directory -Path (Join-Path $mfGame 'BepInEx\plugins\APIShared_Serp'), (Join-Path $mfGame 'BepInEx\plugins\ByzantineSdk') -Force | Out-Null
[IO.File]::WriteAllBytes((Join-Path $mfGame 'BepInEx\plugins\APIShared_Serp\APIShared.dll'), [byte[]](1))
[IO.File]::WriteAllBytes((Join-Path $mfGame 'BepInEx\plugins\ByzantineSdk\ByzantineSdk.dll'), [byte[]](2))
$mfProbs = @(Get-MapperFixtureProblems $mfGame $mfDll $mfHar)
T 'M1/M2 fixture preflight: an installed APIShared and SDK other than the references are both named' ($mfProbs.Count -eq 2 -and $mfProbs[0] -like '*APIShared*#204 RC*' -and $mfProbs[1] -like '*ByzantineSdk*1.0.0.4*')
$apiSha = Get-FileSha256 (Join-Path $mfGame 'BepInEx\plugins\APIShared_Serp\APIShared.dll'); $sdkSha = Get-FileSha256 (Join-Path $mfGame 'BepInEx\plugins\ByzantineSdk\ByzantineSdk.dll')
[IO.File]::WriteAllBytes($mfDll, [Text.Encoding]::GetEncoding(28591).GetBytes("ApiSharedReferenceSha256@$apiSha SdkReferenceSha256@$sdkSha HarnessReferenceSha256@$mfHar"))
T 'M1/M2 fixture preflight: matching references pass; another harness is named' (@(Get-MapperFixtureProblems $mfGame $mfDll $mfHar).Count -eq 0 -and
    @(Get-MapperFixtureProblems $mfGame $mfDll ('d' * 64)) -join ' ' -like '*rebuild the fixture after the harness*')
$msLog = Join-Path $mfDir 'mapper-LogOutput.log'
Set-Content -LiteralPath $msLog -Encoding utf8 -Value @(
    "[Info   :Byzantine SDK] Mapper start: observing APIShared's shared StartMapperItem hook (no SDK detour).",
    '[Info   :Rig hook chain probe (rig only)] RIG_HOOK_CREATE t=9257 kind=Hook seq=327 method=EngineInterface.StartMapperItem(Int32) owner=APIShared via=APIShared target=x',
    '[Info   :Rig hook chain probe (rig only)] RIG_HOOK_CREATE t=12045 kind=Hook seq=453 method=EngineInterface.StartMapperItem(Int32) owner=ByzantinePreview via=ByzantinePreview target=y')
$ms = Get-MapperStartupFindings $msLog
T 'M1/M2 startup: observing line, probe seen, owners APIShared and ByzantinePreview, no SDK hook' ($ms.Observing -and -not $ms.Detour -and $ms.ProbeSeen -and $ms.SdkHooks.Count -eq 0 -and ($ms.Owners -join ',') -eq 'APIShared,ByzantinePreview')
Add-Content -LiteralPath $msLog -Encoding utf8 -Value '[Info   :Rig hook chain probe (rig only)] RIG_HOOK_CREATE t=11529 kind=Hook seq=439 method=EngineInterface.StartMapperItem(Int32) owner=ByzantineSdk via=SHCDESE target=ByzantineSdk.ManagedHooks.StartMapperHook'
T 'M1/M2 startup: an SDK StartMapperItem hook is found' ((Get-MapperStartupFindings $msLog).SdkHooks.Count -eq 1)
T 'runner: M1/M2 preflight, install and post-run startup checks are wired' (
    $runnerText.Contains("Pre 'M1/M2: #204 fixture built against this harness, the installed APIShared and the installed ByzantineSdk'") -and
    $runnerText.Contains("Copy-Item -LiteralPath `$mapperDll -Destination `$testPlugin") -and
    $runnerText.Contains("'M1/M2 SDK observes APIShared''s shared StartMapperItem hook (startup proof)'") -and
    $runnerText.Contains("Test-BuildProvenance `$repo `$mapperDll 'runtime/selftest-mapperstart'"))
# 0.1.74: the M1 baseline control (lead's A/B for #204): M1 only, no fixture, the harness flag, the SDK's own hook checked
T 'runner: -M1Baseline is M1-only, skips the fixture, passes -byz-m1-baseline and checks the SDK''s own hook' (
    $runnerText.Contains("throw '-M1Baseline permits only -Scenario M1, without -MapperFixture.'") -and
    $runnerText.Contains("if (`$M1Baseline) { `$scenarioArgsText += ' -byz-m1-baseline' }") -and
    $runnerText.Contains("if (`$Scenario -in @('M1', 'M2') -and -not `$M1Baseline) {") -and
    $runnerText.Contains("'M1 baseline: ByzantineSdk owns its own StartMapperItem hook (rig hook-chain probe)'") -and
    $runnerText.Contains("M1Baseline = [bool]`$M1Baseline"))

# ---- 0.1.66: scenarios H1 (Crusader DE Handicap's self-test driver) and T1 (Crusader DE Tweaker's self-test)
T 'H1/T1 arguments: the result file in the run folder, T1 stage flags, nothing for other scenarios' (
    (Get-CompanionFixtureArguments 'H1' 'C:\r\run-1') -eq ' -hc-selftest "C:\r\run-1\hc-result.txt"' -and
    (Get-CompanionFixtureArguments 'T1' 'C:\r\run-1') -eq ' -cdt-selftest "C:\r\run-1\cdt-result.txt"' -and
    (Get-CompanionFixtureArguments 'T1' 'C:\r\run-1' 'economy') -eq ' -cdt-selftest "C:\r\run-1\cdt-result.txt" -cdt-selftest-only economy' -and
    (Get-CompanionFixtureArguments 'T1' 'C:\r\run-1' '' $true) -eq ' -cdt-selftest "C:\r\run-1\cdt-result.txt" -cdt-selftest-quick' -and
    (Get-CompanionFixtureArguments 'L1' 'C:\r\run-1') -eq '')
T 'H1/T1 timeouts: H1 1200 s; T1 speed/economy/quick 1200 s, engines/engage 2400 s (engines about 25 min), pools/skirmish/full 3690 s' ((Get-ScenarioTimeout 'H1' 0) -eq 1200 -and (Get-ScenarioTimeout 'T1' 0 $false 'economy') -eq 1200 -and (Get-ScenarioTimeout 'T1' 0 $false 'speed') -eq 1200 -and (Get-ScenarioTimeout 'T1' 0 $false 'quick') -eq 1200 -and (Get-ScenarioTimeout 'T1' 0 $false 'engines') -eq 2400 -and (Get-ScenarioTimeout 'T1' 0 $false 'engage') -eq 2400 -and (Get-ScenarioTimeout 'T1' 0 $false 'pools') -eq 3690 -and (Get-ScenarioTimeout 'T1' 0 $false 'skirmish') -eq 3690 -and (Get-ScenarioTimeout 'T1' 0) -eq 3690 -and (Get-ScenarioTimeout 'T1' 900 $false 'engines') -eq 900 -and $runnerText.Contains("Get-ScenarioTimeout `$Scenario `$TimeoutSeconds ([bool]`$S3RetainedCargo) `$(if (`$TweakerQuick) { 'quick' } else { `$TweakerOnly })"))
$mH1 = Get-ScenarioMemoryNeed 'H1'; $mT1 = Get-ScenarioMemoryNeed 'T1'
T 'H1/T1 memory: S1''s measured profile until measured (12 / 5.5 / 4 GiB, 9.5 GiB available)' ($mH1.JobGB -eq 12 -and $mH1.WorkingSetGB -eq 5.5 -and $mH1.ReserveGB -eq 4 -and $mH1.Basis -like 'H1 measured 2026-12-04*run-20261204-124355*' -and $mT1.JobGB -eq 12 -and $mT1.WorkingSetGB -eq 5.5 -and $mT1.Basis -like 'T1 measured 2026-12-04*run-20261204-120854*')

$hcGame = Join-Path $WorkDir 'hcgame'
$hcDriver = Join-Path $WorkDir 'hcdriver\CrusaderDEHandicap.SelfTest.dll'
New-Item -ItemType Directory -Path (Join-Path $hcGame 'BepInEx\plugins'), (Split-Path -Parent $hcDriver) -Force | Out-Null
$p = @(Get-HandicapProblems $hcGame $hcDriver)
T 'H1 preflight: no Handicap, no config folder, no driver are named' ($p.Count -eq 3 -and $p[0] -like '*Handicap is not installed*' -and $p[1] -like '*config\CrusaderDEHandicap is missing*' -and $p[2] -like '*driver is missing*')
New-Item -ItemType Directory -Path (Join-Path $hcGame 'BepInEx\plugins\CrusaderDEHandicap'), (Join-Path $hcGame 'BepInEx\config\CrusaderDEHandicap') -Force | Out-Null
[IO.File]::WriteAllBytes((Join-Path $hcGame 'BepInEx\plugins\CrusaderDEHandicap\CrusaderDEHandicap.dll'), [byte[]](1, 2, 3))
Set-Content -LiteralPath (Join-Path $hcGame 'BepInEx\plugins\CrusaderDEHandicap\info.json') -Value '{ "GUID": "CrusaderDEHandicap", "Version": "1.3.9" }' -Encoding utf8
[IO.File]::WriteAllBytes($hcDriver, [byte[]](@(0, 1) + [Text.Encoding]::Unicode.GetBytes('-hc-selftest') + @(2, 3)))
$p = @(Get-HandicapProblems $hcGame $hcDriver)
T 'H1 preflight: Handicap 1.3.9, its config folder and the driver pass' ($p.Count -eq 0) ($p -join '; ')
T 'H1 preflight: the installed version is read from info.json' ((Get-InstalledPluginVersion $hcGame 'CrusaderDEHandicap') -eq '1.3.9')
Set-Content -LiteralPath (Join-Path $hcGame 'BepInEx\plugins\CrusaderDEHandicap\info.json') -Value '{ "GUID": "CrusaderDEHandicap", "Version": "1.3.5" }' -Encoding utf8
T 'H1 preflight: a Handicap older than 1.3.6 is refused' (@(Get-HandicapProblems $hcGame $hcDriver) -join ';' -like '*1.3.5; its self-test driver supports 1.3.6 and later*')
Set-Content -LiteralPath (Join-Path $hcGame 'BepInEx\plugins\CrusaderDEHandicap\info.json') -Value '{ "GUID": "CrusaderDEHandicap", "Version": "1.3.10" }' -Encoding utf8
New-Item -ItemType Directory -Path (Join-Path $hcGame 'BepInEx\plugins\CrusaderDETweaker'), (Join-Path $hcGame 'BepInEx\plugins\CrusaderDEHandicap.SelfTest') -Force | Out-Null
$p = @(Get-HandicapProblems $hcGame $hcDriver)
T 'H1 preflight: an installed Tweaker and a second driver folder are refused' ($p.Count -eq 2 -and $p[0] -like '*Tweaker is installed*' -and $p[1] -like '*driver folder is already installed*') ($p -join '; ')
Remove-Item -LiteralPath (Join-Path $hcGame 'BepInEx\plugins\CrusaderDETweaker'), (Join-Path $hcGame 'BepInEx\plugins\CrusaderDEHandicap.SelfTest')
[IO.File]::WriteAllBytes($hcDriver, [byte[]](1, 2, 3))
T 'H1 preflight: a DLL without -hc-selftest is not the driver' (@(Get-HandicapProblems $hcGame $hcDriver) -join ';' -like '*not the Handicap self-test driver*')

$hcCfg = Get-HandicapTestConfigs (Join-Path $PSScriptRoot 'h1_handicap')
$hcKeys = @($hcCfg.Keys)
T 'H1 configs: three files under BepInEx/config/CrusaderDEHandicap, CRLF, the #9 syntax error kept' ($hcKeys.Count -eq 3 -and $hcKeys[0] -eq 'BepInEx/config/CrusaderDEHandicap/CrusaderDEHandicap_Upkeep.toml' -and
    $hcCfg[$hcKeys[0]].Contains("UpkeepPerMonth     = 5x`r`n") -and -not ($hcCfg[$hcKeys[0]] -match "[^`r]`n") -and -not $hcCfg[$hcKeys[2]].Contains('[APIShared]'))
$hcCfgOn = Get-HandicapTestConfigs (Join-Path $PSScriptRoot 'h1_handicap') $true
T 'H1 configs: -HandicapApiSharedLifecycle appends the switch as the Handicap runner does' ($hcCfgOn[$hcKeys[2]].EndsWith("`r`n`r`n[APIShared]`r`n`r`nUseApiSharedLifecycle = true`r`n") -and $hcCfgOn[$hcKeys[0]] -eq $hcCfg[$hcKeys[0]])
# Drift guard, when the Handicap checkout is present: the pinned files equal its runner's here-strings at the pinned commit.
$commonGit = @(& git -C $PSScriptRoot rev-parse --git-common-dir 2>$null)   # the main checkout's .git, also from a worktree
$hcRepo = if ($commonGit.Count) { $cg = if ([IO.Path]::IsPathRooted($commonGit[0])) { $commonGit[0] } else { Join-Path $PSScriptRoot $commonGit[0] }; Join-Path (Split-Path -Parent (Split-Path -Parent ([IO.Path]::GetFullPath($cg)))) 'CrusaderDEHandicap' } else { '' }
if ($hcRepo -and (Test-Path -LiteralPath (Join-Path $hcRepo '.git'))) {
    $hcScript = (@(& git -C $hcRepo show '0024732:scripts/test_headless.ps1' 2>$null) -join "`n")
    $same = $true
    foreach ($pair in @(@('upkeepToml', 0), @('productionToml', 1), @('settingsCfg', 2))) {
        $m = [regex]::Match($hcScript, "(?ms)^\`$$($pair[0]) = @'\n(.*?)\n'@$")
        if (-not $m.Success -or $m.Groups[1].Value.Replace("`n", "`r`n") -cne $hcCfg[$hcKeys[$pair[1]]]) { $same = $false }
    }
    T 'H1 configs: identical to CrusaderDEHandicap 0024732 scripts/test_headless.ps1' $same
}

$cdtGame = Join-Path $WorkDir 'cdtgame'
New-Item -ItemType Directory -Path (Join-Path $cdtGame 'BepInEx\plugins'), (Join-Path $cdtGame 'BepInEx\config\CrusaderDETweaker') -Force | Out-Null
$p = @(Get-TweakerProblems $cdtGame)
T 'T1 preflight: a missing Tweaker is named (the runner does not deploy it)' ($p.Count -eq 1 -and $p[0] -like '*Tweaker is not installed*does not deploy it*')
New-Item -ItemType Directory -Path (Join-Path $cdtGame 'BepInEx\plugins\CrusaderDETweaker') -Force | Out-Null
[IO.File]::WriteAllBytes((Join-Path $cdtGame 'BepInEx\plugins\CrusaderDETweaker\CrusaderDETweaker.dll'), [byte[]](@(0) + [Text.Encoding]::Unicode.GetBytes('-cdt-selftest') + @(0) + [Text.Encoding]::Unicode.GetBytes('-cdt-selftest-only') + @(0)))
$p = @(Get-TweakerProblems $cdtGame)
T 'T1 preflight: missing config files are named' ($p.Count -eq 1 -and $p[0] -like '*CrusaderDETweaker_Units.toml is missing*') ($p -join '; ')
$cdtUnits = "[CHIMP_TYPE_ARCHER]`r`nSpeed = -1`r`nAttackRange = -1`r`n`r`n[CHIMP_TYPE_XBOWMAN]`r`nEngageRange = -1`r`n`r`n[CHIMP_TYPE_MACEMAN]`r`nMaxCount = -1`r`n`r`n[CHIMP_TYPE_CATAPULT]`r`nSpeed = -1`r`n`r`n[CHIMP_TYPE_SIEGE_TOWER]`r`nSpeed = -1`r`n`r`n[CHIMP_TYPE_WOODCUTTER]`r`nGoodYieldMultiplier = 1.0`r`n`r`n[CHIMP_TYPE_HUNTER]`r`n`r`n[CHIMP_TYPE_QUARRY_GRUNT]`r`n`r`n[CHIMP_TYPE_MILLER]`r`n`r`n[CHIMP_TYPE_PIKEMAN]`r`nBuildingDamage = -1`r`nWallDamage = -1`r`n"
$cdtGlobals = "[`"Gameplay Options`"]`r`nImprovedSpearman = false`r`n`r`n[`"Army Size`"]`r`nUnitLimit = -1`r`n"
$cdtMult = "[Multipliers]`r`nBedouinHealMultiplier = 1`r`n"
$cdtStruct = "[STRUCT_HOVEL]`r`nGoldCost = -1`r`n"
$cdtDir = Join-Path $cdtGame 'BepInEx\config\CrusaderDETweaker'
foreach ($f in @(@('CrusaderDETweaker_Units.toml', $cdtUnits), @('CrusaderDETweaker_GameplaySettings.toml', $cdtGlobals), @('CrusaderDETweaker_GlobalMultipliers.cfg', $cdtMult), @('CrusaderDETweaker_Structures.toml', $cdtStruct))) {
    [IO.File]::WriteAllText((Join-Path $cdtDir $f[0]), $f[1], [Text.UTF8Encoding]::new($false))
}
$p = @(Get-TweakerProblems $cdtGame 'economy')
T 'T1 preflight: the Tweaker with -cdt-selftest(-only) and its four files passes' ($p.Count -eq 0) ($p -join '; ')
T 'T1 preflight: -TweakerQuick needs the -cdt-selftest-quick flag' (@(Get-TweakerProblems $cdtGame '' $true) -join ';' -like '*no -cdt-selftest-quick flag*')
Set-Content -LiteralPath (Join-Path $cdtGame 'BepInEx\plugins\CrusaderDETweaker\info.json') -Value '{ "GUID": "CrusaderDETweaker", "Version": "2.11.13" }' -Encoding utf8
T 'T1 preflight: -TweakerOnly skirmish needs Tweaker 2.11.14 (an older build runs its full self-test for an unknown stage)' ((@(Get-TweakerProblems $cdtGame 'skirmish') -join ';') -like '*is 2.11.13; -TweakerOnly skirmish needs 2.11.14 or later*' -and (@(Get-TweakerProblems $cdtGame 'economy') -join ';') -notlike '*needs 2.11*')
Set-Content -LiteralPath (Join-Path $cdtGame 'BepInEx\plugins\CrusaderDETweaker\info.json') -Value '{ "GUID": "CrusaderDETweaker", "Version": "2.11.14" }' -Encoding utf8
T 'T1 preflight: skirmish passes on 2.11.14, speed needs 2.11.3' ((@(Get-TweakerProblems $cdtGame 'skirmish') -join ';') -notlike '*needs 2.11*' -and $runnerText.Contains("[ValidateSet('', 'economy', 'pools', 'engines', 'engage', 'speed', 'skirmish', 'recruit', 'unitpatches')][string]`$TweakerOnly = ''"))
T 'T1 preflight (Tweaker 2.12.0): -TweakerOnly unitpatches needs 2.12.0; T1 unitpatches gets 2400 s' ((@(Get-TweakerProblems $cdtGame 'unitpatches') -join ';') -like '*is 2.11.14; -TweakerOnly unitpatches needs 2.12.0 or later*' -and (Get-ScenarioTimeout 'T1' 0 $false 'unitpatches') -eq 2400)
$cdt = Get-TweakerTestConfigs $cdtGame
$u = $cdt['BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_Units.toml']; $g = $cdt['BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_GameplaySettings.toml']
$m = $cdt['BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_GlobalMultipliers.cfg']; $s = $cdt['BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_Structures.toml']
T 'T1 edits: unit speeds, Archer ranges, Crossbowman engage, Maceman cap and yields (existing keys replaced, missing keys added)' (
    $u -match '(?ms)^\[CHIMP_TYPE_ARCHER\]\r\n(?:(?!^\[).)*^Speed = 8\r$' -and $u -match '(?ms)^\[CHIMP_TYPE_ARCHER\]\r\n(?:(?!^\[).)*^AttackRange = 80\r$' -and
    $u -match '(?ms)^\[CHIMP_TYPE_ARCHER\]\r\n(?:(?!^\[).)*^EngageRange = 80\r$' -and $u -match '(?ms)^\[CHIMP_TYPE_XBOWMAN\]\r\nEngageRange = 80\r$' -and
    $u -match '(?ms)^\[CHIMP_TYPE_MACEMAN\]\r\nMaxCount = 1\r$' -and $u -match '(?ms)^\[CHIMP_TYPE_SIEGE_TOWER\]\r\nSpeed = 1\r$' -and
    $u -match '(?ms)^\[CHIMP_TYPE_WOODCUTTER\]\r\nGoodYieldMultiplier = 2.0\r$' -and $u -match '(?ms)^\[CHIMP_TYPE_MILLER\]\r\nGoodYieldMultiplier = 3.0\r$')
T 'T1 edits: team colours, apothecary, starting troops, army size, building limit, gameplay options; multipliers and Stockpile cost' (
    $g.Contains("[`"Team Colors`"]`r`nBlue = `"#FF00FF`"`r`nRed = [0, 255, 0]`r`n") -and $g.Contains('UnitLimit = 4000') -and $g.Contains("[`"Building Limit`"]`r`nBuildingLimit = 32000") -and
    $g.Contains("[`"Skirmish Starting Troops`".Normal]`r`nKnight = 2`r`nSpearman = 0`r`nArcher = 3") -and $g.Contains('ImprovedSpearman = true') -and $g.Contains('AdvancedSkirmishOptionsEnabled = false') -and
    $g.Contains('NeedsWorker = false') -and $m.Contains('BedouinHealMultiplier = 0') -and $s.Contains("[STRUCT_GOODS_YARD]`r`nWoodCost = 5`r`nGoldCost = 20"))
T 'T1 edits (0.1.67): Engineer Speed 8 only for -TweakerOnly speed, which needs its section' ($u -notmatch 'CHIMP_TYPE_ENGINEER' -and (@(Get-TweakerProblems $cdtGame 'speed') -join ';') -like '*Section `[CHIMP_TYPE_ENGINEER`] not found*')
[IO.File]::WriteAllText((Join-Path $cdtDir 'CrusaderDETweaker_Units.toml'), $cdtUnits + "`r`n[CHIMP_TYPE_ENGINEER]`r`nSpeed = -1`r`n", [Text.UTF8Encoding]::new($false))
$uSpeed = (Get-TweakerTestConfigs $cdtGame 'speed')['BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_Units.toml']
$uPlain = (Get-TweakerTestConfigs $cdtGame 'economy')['BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_Units.toml']
T 'T1 edits (0.1.67): -TweakerOnly speed writes [CHIMP_TYPE_ENGINEER] Speed = 8, other stages leave it' ($uSpeed -match '(?ms)^\[CHIMP_TYPE_ENGINEER\]\r\nSpeed = 8\r$' -and $uPlain -match '(?ms)^\[CHIMP_TYPE_ENGINEER\]\r\nSpeed = -1\r$' -and
    $runnerText.Contains("[ValidateSet('', 'economy', 'pools', 'engines', 'engage', 'speed', 'skirmish', 'recruit', 'unitpatches')][string]`$TweakerOnly = ''") -and $runnerText.Contains('Get-TweakerTestConfigs $GamePath $TweakerOnly'))
$uPatches = (Get-TweakerTestConfigs $cdtGame 'unitpatches')['BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_Units.toml']
T 'T1 edits (Tweaker 2.12.0): Pikeman structure damage 100 / 40 / 60 in the full run and -TweakerOnly unitpatches only (existing keys replaced, missing keys added)' (
    $u -match '(?ms)^\[CHIMP_TYPE_PIKEMAN\]\r\n(?:(?!^\[).)*^BuildingDamage = 100\r$' -and $u -match '(?ms)^\[CHIMP_TYPE_PIKEMAN\]\r\n(?:(?!^\[).)*^FortificationDamage = 40\r$' -and
    $u -match '(?ms)^\[CHIMP_TYPE_PIKEMAN\]\r\n(?:(?!^\[).)*^WallDamage = 60\r$' -and $uPatches -match '(?ms)^\[CHIMP_TYPE_PIKEMAN\]\r\n(?:(?!^\[).)*^WallDamage = 60\r$' -and
    $uPlain -match '(?ms)^\[CHIMP_TYPE_PIKEMAN\]\r\nBuildingDamage = -1\r\nWallDamage = -1\r$')
[IO.File]::WriteAllText((Join-Path $cdtDir 'CrusaderDETweaker_Units.toml'), $cdtUnits.Replace("[CHIMP_TYPE_XBOWMAN]`r`nEngageRange = -1`r`n`r`n", ''), [Text.UTF8Encoding]::new($false))
T 'T1 preflight: a Units file without a needed section is named' (@(Get-TweakerProblems $cdtGame) -join ';' -like '*Section `[CHIMP_TYPE_XBOWMAN`] not found*')
[IO.File]::WriteAllText((Join-Path $cdtDir 'CrusaderDETweaker_Units.toml'), $cdtUnits, [Text.UTF8Encoding]::new($false))

# Write plan, write and restore on the fixture game (the author's file back with its time; a created file moved away)
$cwFiles = Join-Path $WorkDir 'cw-before\files'
$cwRun = Join-Path $WorkDir 'cw-run'
$existingRel = 'BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_GlobalMultipliers.cfg'
(Get-Item -LiteralPath (Join-Path $cdtGame $existingRel)).LastWriteTimeUtc = [datetime]::new(2026, 1, 2, 3, 4, 5, [DateTimeKind]::Utc)
$authorSha = Get-FileSha256 (Join-Path $cdtGame $existingRel)
$cwTexts = [ordered]@{ $existingRel = "[Multipliers]`r`nBedouinHealMultiplier = 0`r`n"; 'BepInEx/config/CrusaderDETweaker/new.toml' = "x = 1`r`n" }
$threw = $false; try { $null = Get-CompanionWritePlan $cdtGame $cwTexts $cwFiles } catch { $threw = $_.Exception.Message -like '*no before-copy of*' }
T 'companion writes: an existing file without a before-copy is refused before anything is written' $threw
$null = Backup-Files $cdtGame @($existingRel) $cwFiles
$cwPlan = @(Get-CompanionWritePlan $cdtGame $cwTexts $cwFiles)
Write-CompanionConfigs $cdtGame $cwTexts (Join-Path $cwRun 'companion-written')
T 'companion writes: plan records existence and the SHA-256 of the written bytes' ($cwPlan.Count -eq 2 -and $cwPlan[0].Existed -and -not $cwPlan[1].Existed -and
    $cwPlan[0].ShaWritten -eq (Get-FileSha256 (Join-Path $cdtGame $existingRel)) -and (Test-Path -LiteralPath (Join-Path $cwRun 'companion-written\BepInEx\config\CrusaderDETweaker\new.toml')))
[IO.File]::WriteAllText((Join-Path $cdtGame 'BepInEx/config/CrusaderDETweaker/new.toml'), "x = 2`r`n")   # the companion rewrote it
$cwRec = @(Restore-CompanionWrites $cdtGame ($cwPlan | ForEach-Object { [pscustomobject]$_ }) $cwFiles $cwRun)
T 'companion restore: the author''s file back byte for byte with its time stamp' ($cwRec[0].Ok -and $cwRec[0].Action -eq 'put back from the before-copy' -and (Get-FileSha256 (Join-Path $cdtGame $existingRel)) -eq $authorSha -and
    (Get-Item -LiteralPath (Join-Path $cdtGame $existingRel)).LastWriteTimeUtc -eq [datetime]::new(2026, 1, 2, 3, 4, 5, [DateTimeKind]::Utc) -and $cwRec[0].ShaAtExit -eq $cwPlan[0].ShaWritten)
T 'companion restore: a runner-created file is moved into game-created, its end state kept in companion-after' ($cwRec[1].Ok -and $cwRec[1].Action -like 'created by the runner: moved to*' -and
    -not (Test-Path -LiteralPath (Join-Path $cdtGame 'BepInEx/config/CrusaderDETweaker/new.toml')) -and (Test-Path -LiteralPath (Join-Path $cwRun 'game-created\BepInEx\config\CrusaderDETweaker\new.toml')) -and
    $cwRec[1].ShaAtExit -ne $cwPlan[1].ShaWritten -and (Test-Path -LiteralPath (Join-Path $cwRun 'companion-after\BepInEx\config\CrusaderDETweaker\new.toml')))
$cwRec2 = @(Restore-CompanionWrites $cdtGame @([pscustomobject]@{ Rel = $existingRel; Existed = $true; ShaWritten = 'x' }) (Join-Path $WorkDir 'cw-none') $cwRun)
T 'companion restore: a missing before-copy is a failed action, never a delete' (-not $cwRec2[0].Ok -and $cwRec2[0].Action -eq 'no before-copy: left as it is' -and (Test-Path -LiteralPath (Join-Path $cdtGame $existingRel)))

T 'runner: H1/T1 in the ValidateSet, switches scoped, preflight, install, config writes, launch arguments, restore and #9 wired' (
    $runnerText.Contains("[ValidateSet('S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'N1', 'L1', 'M1', 'M2', 'H1', 'T1')][string]`$Scenario = 'S0'") -and
    $runnerText.Contains("throw '-HandicapDriver and -HandicapApiSharedLifecycle permit only -Scenario H1.'") -and
    $runnerText.Contains("throw '-TweakerOnly, -TweakerQuick and -TweakerGameActionHook permit only -Scenario T1.'") -and
    $runnerText.Contains("Pre 'H1: Crusader DE Handicap 1.3.6+ installed, its self-test driver present, the Crusader DE Tweaker absent'") -and
    $runnerText.Contains("Pre 'H1: the Handicap driver links against the installed SE and game (AbiCheck --plugin)'") -and
    $runnerText.Contains("Pre 'T1: Crusader DE Tweaker installed with its -cdt-selftest and its four config files'") -and
    $runnerText.Contains("Copy-Item -LiteralPath `$handicapDriverDll -Destination `$testPlugin") -and
    $runnerText.Contains('$(Get-CompanionFixtureArguments $Scenario $run $TweakerOnly ([bool]$TweakerQuick)) -byz-deadline') -and
    $runnerText.Contains("`$ctx.CompanionWrites = @(Get-CompanionWritePlan `$GamePath `$companionTexts `$filesDir)") -and
    $runnerText.IndexOf('Write-CompanionConfigs $GamePath') -lt $runnerText.IndexOf('$game = [HiddenDesktopProcess]::Start(') -and
    $runnerText.IndexOf('Save-JsonAtomic (Join-Path $beforeDir ''listing-launch.json'') $l1') -lt $runnerText.IndexOf('Write-CompanionConfigs $GamePath') -and
    $runnerText.Contains("Invoke-Step 'companion test configs: put back the author''s files'") -and
    $runnerText.Contains("'H1 #9 the Upkeep file with a syntax error is not rewritten'") -and
    $runnerText.Contains("if (-not `$ctx.Launched) { Add-RunnerLine 'NOTE' 'H1 #9 not measured: the game never launched") -and
    $runnerText.Contains('Add-RunInput "tools/selftest/h1_handicap/$n"'))

# ---- 0.1.69: APIShared's data folder (Documents\SHCDE): run-created files moved, changed ones put back, the author's own
#      writes outside the game's lifetime never touched
T 'shared data: Documents\SHCDE under the documents folder; none without one' ((Get-SharedDataDir 'C:\Users\x\Documents') -eq 'C:\Users\x\Documents\SHCDE' -and $null -eq (Get-SharedDataDir ''))
$sd = Join-Path $WorkDir 'shared\SHCDE'
New-Item -ItemType Directory -Path (Join-Path $sd 'APIShared\BugfixesAndQoL_Serp'), (Join-Path $sd 'APIShared\Inst\old') -Force | Out-Null
$sOld = [datetime]::new(2026, 12, 1, 8, 0, 0, [DateTimeKind]::Utc)
foreach ($f in @('APIShared\BugfixesAndQoL_Serp\settings.msgpack', 'APIShared\Inst\old\RestartPreparation.json.migration.json', 'APIShared\author.txt')) {
    [IO.File]::WriteAllText((Join-Path $sd $f), "before $f"); (Get-Item -LiteralPath (Join-Path $sd $f)).LastWriteTimeUtc = $sOld
}
T 'shared data: listing is recursive; every small file gets a before-copy' ((Get-SharedListing $sd).Count -eq 3 -and @(Get-SmallListedFiles (Get-SharedListing $sd)).Count -eq 3 -and @(Get-SmallListedFiles ([ordered]@{ 'a' = '100|1'; 'b' = '999|1' }) 500).Count -eq 1 -and (Get-SharedListing (Join-Path $WorkDir 'nope')).Count -eq 0)
$sBackup = Join-Path $WorkDir 'shared-before'
$null = Backup-Files $sd @(Get-SmallListedFiles (Get-SharedListing $sd)) $sBackup
$sLaunch = Get-SharedListing $sd
$sStart = [datetime]::UtcNow.AddSeconds(-5)
New-Item -ItemType Directory -Path (Join-Path $sd 'APIShared\Inst\new1') -Force | Out-Null
[IO.File]::WriteAllText((Join-Path $sd 'APIShared\Inst\new1\RestartPreparation.json.migration.json'), 'run')
[IO.File]::WriteAllText((Join-Path $sd 'APIShared\BugfixesAndQoL_Serp\settings.msgpack'), 'rewritten by the run')
$sExit = Get-SharedListing $sd
$sEnd = [datetime]::UtcNow.AddSeconds(5)
[IO.File]::WriteAllText((Join-Path $sd 'APIShared\author.txt'), 'the author wrote this after the exit')   # outside the game's lifetime
(Get-Item -LiteralPath (Join-Path $sd 'APIShared\author.txt')).LastWriteTimeUtc = $sEnd.AddMinutes(10)
$sPlan = @(Get-RestorePlan -AtLaunch $sLaunch -AtExit $sExit -Now (Get-SharedListing $sd) -WindowStartUtc $sStart -WindowEndUtc $sEnd)
$sActs = @(Invoke-RestorePlan -Root $sd -Plan $sPlan -BackupDir $sBackup -AfterDir (Join-Path $WorkDir 'shared-run\apishared-after') -CreatedDir (Join-Path $WorkDir 'shared-run\apishared-created'))
T 'shared data: the run''s Inst file is moved to apishared-created, its empty folder stays' ((Test-Path -LiteralPath (Join-Path $WorkDir 'shared-run\apishared-created\APIShared\Inst\new1\RestartPreparation.json.migration.json')) -and
    -not (Test-Path -LiteralPath (Join-Path $sd 'APIShared\Inst\new1\RestartPreparation.json.migration.json')) -and (Test-Path -LiteralPath (Join-Path $sd 'APIShared\Inst\new1') -PathType Container))
T 'shared data: a settings file the run rewrote is put back byte for byte, the run''s version kept' ([IO.File]::ReadAllText((Join-Path $sd 'APIShared\BugfixesAndQoL_Serp\settings.msgpack')) -eq 'before APIShared\BugfixesAndQoL_Serp\settings.msgpack' -and
    [IO.File]::ReadAllText((Join-Path $WorkDir 'shared-run\apishared-after\APIShared\BugfixesAndQoL_Serp\settings.msgpack')) -eq 'rewritten by the run')
T 'shared data: the author''s write after the exit is outside the run and left in place' ([IO.File]::ReadAllText((Join-Path $sd 'APIShared\author.txt')) -eq 'the author wrote this after the exit' -and @($sActs | Where-Object { $_.Outside -and $_.Rel -eq 'APIShared/author.txt' }).Count -eq 1 -and @($sActs | Where-Object { -not $_.Ok }).Count -eq 0)
T 'runner: the APIShared data folder is listed at launch and exit, restored and checked (0.1.69)' (
    $runnerText.Contains("Save-JsonAtomic (Join-Path `$beforeDir 'shared-launch.json') `$s1") -and
    $runnerText.Contains('shared = $(if ($ctx.SharedDataDir) { Get-SharedListing $ctx.SharedDataDir } else { $null })') -and
    $runnerText.Contains("Invoke-Step 'APIShared data folder (Documents\SHCDE): put back what the run changed'") -and
    $runnerText.Contains("-CreatedDir (Join-Path `$runDir 'apishared-created')") -and
    $runnerText.Contains("'APIShared data folder (Documents\SHCDE) equals its launch state'") -and
    $runnerText.IndexOf("Save-JsonAtomic (Join-Path `$beforeDir 'shared-launch.json')") -lt $runnerText.IndexOf('$game = [HiddenDesktopProcess]::Start('))

# ---- T1 recruit (two launches, GameActionHook Auto then Own; tools/selftest/run_t1_recruit.ps1)
$rcTexts = [ordered]@{ Units = $cdtUnits + "`r`n[CHIMP_TYPE_KNIGHT]`r`nMaxCount = -1`r`n"; Globals = $cdtGlobals; Multipliers = $cdtMult; Structures = $cdtStruct }
$rcAuto = Get-TweakerTestEdits $rcTexts 'recruit' 'Auto'
$rcOwn = Get-TweakerTestEdits ([ordered]@{ Units = $rcTexts.Units; Globals = $cdtGlobals; Multipliers = "[Multipliers]`r`nBedouinHealMultiplier = 1`r`n`r`n[Compatibility]`r`nGameActionHook = Auto`r`n"; Structures = $cdtStruct }) 'recruit' 'Own'
$rcPlain = Get-TweakerTestEdits $rcTexts 'economy'
T 'T1 recruit edits: Knight MaxCount 5, [Compatibility] GameActionHook added when missing, replaced when present; other stages leave both' (
    $rcAuto.Units -match '(?ms)^\[CHIMP_TYPE_KNIGHT\]\r\nMaxCount = 5\r$' -and $rcAuto.Multipliers.Contains("[Compatibility]`r`nGameActionHook = Auto") -and
    $rcOwn.Multipliers.Contains("[Compatibility]`r`nGameActionHook = Own") -and ([regex]::Matches($rcOwn.Multipliers, 'GameActionHook')).Count -eq 1 -and
    $rcPlain.Units -match '(?ms)^\[CHIMP_TYPE_KNIGHT\]\r\nMaxCount = -1\r$' -and -not $rcPlain.Multipliers.Contains('[Compatibility]'))
$threw = $false; try { $null = Get-TweakerTestEdits $rcTexts 'recruit' '' } catch { $threw = $_.Exception.Message -like '*needs GameActionHook Auto or Own*' }
T 'T1 recruit edits: no hook is refused (one launch of the pair needs its mode)' $threw
T 'T1 recruit: the detached run folder is read from the runner output' ((Get-DetachedRunFolder @('Preflight', 'DETACHED: launcher PID 42 (conhost --headless: no window; the runner records its own PID in run-state.json). Run folder C:\w\run-20261204-130000')) -eq 'C:\w\run-20261204-130000' -and $null -eq (Get-DetachedRunFolder @('REFUSE x')))
T 'T1 recruit: OUTCOME lines are read from a result file' (@(Get-RecruitOutcomes "PASS`nSTART t`nOUTCOME knight refused; ctrl trimmed 2`r`nPASS x: y`nEND PASS (0 failure(s))`n").Count -eq 1 -and @(Get-RecruitOutcomes "PASS`nOUTCOME a`n")[0] -eq 'OUTCOME a')
$rA = [pscustomobject]@{ Hook = 'Auto'; Run = 'r1'; Overall = 'OVERALL PASS'; Outcomes = @('OUTCOME a; b'); Detail = '' }
$rO = [pscustomobject]@{ Hook = 'Own'; Run = 'r2'; Overall = 'OVERALL PASS'; Outcomes = @('OUTCOME a; b'); Detail = '' }
$rOd = [pscustomobject]@{ Hook = 'Own'; Run = 'r2'; Overall = 'OVERALL PASS'; Outcomes = @('OUTCOME a; c'); Detail = '' }
$rOf = [pscustomobject]@{ Hook = 'Own'; Run = 'r2'; Overall = 'OVERALL FAIL'; Outcomes = @('OUTCOME a; b'); Detail = 'FAIL x' }
$rOe = [pscustomobject]@{ Hook = 'Own'; Run = 'r2'; Overall = 'OVERALL INCOMPLETE'; Outcomes = @(); Detail = 'NOTE [runner] environment abort: memory floor' }
$rAr = [pscustomobject]@{ Hook = 'Auto'; Run = $null; Overall = 'REFUSED'; Outcomes = @(); Detail = 'REFUSE ram' }
T 'T1 recruit verdict: both PASS with identical OUTCOME lines is PASS' ((Get-RecruitVerdict $rA $rO).Status -eq 'PASS')
T 'T1 recruit verdict: different OUTCOME lines or a FAIL run is FAIL' ((Get-RecruitVerdict $rA $rOd).Status -eq 'FAIL' -and (Get-RecruitVerdict $rA $rOd).Detail -like '*differ*' -and (Get-RecruitVerdict $rA $rOf).Status -eq 'FAIL')
T 'T1 recruit verdict: a refused, missing or environment-aborted launch is REFUSED (retry), never FAIL' ((Get-RecruitVerdict $rAr $null).Status -eq 'REFUSED' -and (Get-RecruitVerdict $rA $null).Status -eq 'REFUSED' -and (Get-RecruitVerdict $rA $rOe).Status -eq 'REFUSED')
T 'T1 recruit: no OUTCOME line at all is FAIL even with two PASS runs' ((Get-RecruitVerdict ([pscustomobject]@{ Hook = 'Auto'; Overall = 'OVERALL PASS'; Outcomes = @(); Detail = '' }) ([pscustomobject]@{ Hook = 'Own'; Overall = 'OVERALL PASS'; Outcomes = @(); Detail = '' })).Status -eq 'FAIL')
Set-Content -LiteralPath (Join-Path $cdtGame 'BepInEx\plugins\CrusaderDETweaker\info.json') -Value '{ "GUID": "CrusaderDETweaker", "Version": "2.11.12" }' -Encoding utf8
T 'T1 recruit preflight: needs Tweaker 2.11.13 (2.11.12 has the stage but not its APIShared detection fix)' ((@(Get-TweakerProblems $cdtGame 'recruit' $false 'Auto') -join ';') -like '*is 2.11.12; -TweakerOnly recruit needs 2.11.13 or later*')
Set-Content -LiteralPath (Join-Path $cdtGame 'BepInEx\plugins\CrusaderDETweaker\info.json') -Value '{ "GUID": "CrusaderDETweaker", "Version": "2.11.14" }' -Encoding utf8
$recruitScript = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'run_t1_recruit.ps1'))
$e = $null; [void][Management.Automation.Language.Parser]::ParseInput($recruitScript, [ref]$null, [ref]$e)
T 'T1 recruit: run_headless requires the hook for recruit and points to run_t1_recruit.ps1, which runs Auto then Own detached and keeps every launch an ordinary T1 run' (
    @($e).Count -eq 0 -and $recruitScript.Contains("foreach (`$hook in @('Auto', 'Own'))") -and $recruitScript.Contains("'-TweakerOnly', 'recruit', '-TweakerGameActionHook', `$hook") -and
    $recruitScript.Contains("`$a += '-Detach'") -and -not ($recruitScript -match 'HiddenDesktopProcess|Start-Process') -and
    $runnerText.Contains("throw '-TweakerOnly recruit is a two-launch run") -and $runnerText.Contains("[ValidateSet('', 'Auto', 'Own')][string]`$TweakerGameActionHook = ''") -and
    $runnerText.Contains('Get-TweakerTestConfigs $GamePath $TweakerOnly $TweakerGameActionHook'))

Write-Host "test_runner_lib: $($script:pass) PASS, $($script:fail) FAIL (fixture left in $WorkDir)"
exit $(if ($script:fail) { 1 } else { 0 })

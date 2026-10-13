<#
.SYNOPSIS
    Offline tests of tools/selftest/RunnerLib.ps1 on a fixture folder (never the game): signatures, before-copies,
    the attributed restore (only the run's own changes are put back; an edit outside the game's lifetime is left in
    place), crash-dump preservation against the Script Extender's start-up trim, the BepInEx load-order comparison,
    Unity exception scanning, the state-file round trip, AbiCheck parsing, memory cap, WORK_LOG claim, provenance.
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
T 'memory cap = available - floor' ((Get-JobMemoryCap ([UInt64](20GB)) 7 0) -eq [UInt64](13GB))
T 'memory cap explicit' ((Get-JobMemoryCap ([UInt64](20GB)) 7 16) -eq [UInt64](16GB))
T 'memory cap never negative' ((Get-JobMemoryCap ([UInt64](5GB)) 7 0) -eq 0)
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
    $status = @(& git -C $repo status --porcelain -- runtime/selftest)
    T 'provenance refuses a build while runtime/selftest is uncommitted' ($status.Count -eq 0 -or -not $p.Ok) $p.Detail
}
$fake = Join-Path $WorkDir 'noversion.dll'
WB '../noversion.dll' ([byte[]](1..10))
$p = Test-BuildProvenance $repo $fake 'runtime/selftest'
T 'provenance refuses a DLL without a source commit' (-not $p.Ok) $p.Detail

Write-Host "test_runner_lib: $($script:pass) PASS, $($script:fail) FAIL (fixture left in $WorkDir)"
exit $(if ($script:fail) { 1 } else { 0 })

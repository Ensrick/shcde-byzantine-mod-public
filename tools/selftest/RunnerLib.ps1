# tools/selftest/RunnerLib.ps1
#
# PURPOSE: The pure, file-level helpers of tools/selftest/run_headless.ps1, dot-sourced by it and by
#          tools/selftest/test_runner_lib.ps1 (offline tests on a fixture folder, never the game):
#          file signatures (SHA-256 or length+time), before-copies, the ATTRIBUTED restore of the game folder
#          (only what the run itself changed is put back), crash-dump preservation, the BepInEx load-order
#          comparison, Unity exception scanning, allowlists, AbiCheck output parsing, the job memory cap, the
#          safety-parameter limits, the WORK_LOG claim, build provenance, the commit state of the verdict inputs,
#          the OVERALL verdict and its exit code, and the run-state file.
#
# RULES: nothing here deletes anything. A file the run created is MOVED into the run folder; a file the run
#        changed is copied into the run folder and then put back from its before-copy; a file someone else
#        changed (outside the game's lifetime) is never touched, only reported.

function ConvertTo-RelPath([string]$root, [string]$full) {
    $r = [IO.Path]::GetFullPath($root).TrimEnd('\', '/')
    $f = [IO.Path]::GetFullPath($full)
    if (-not $f.StartsWith($r + '\', [StringComparison]::OrdinalIgnoreCase)) { throw "path '$full' is not under '$root'" }
    return $f.Substring($r.Length + 1).Replace('\', '/')
}

function Get-FileSha256([string]$path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $s = [IO.File]::Open($path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete)
        try { return ([BitConverter]::ToString($sha.ComputeHash($s))).Replace('-', '').ToLowerInvariant() } finally { $s.Dispose() }
    }
    finally { $sha.Dispose() }
}

# Evidence.WriteResult atomically replaces result.txt. Read one shared snapshot, never a mix of versions.
# Missing/busy snapshots are unfinished; other I/O and decoding errors remain errors.
function Read-DriverResult([string]$Path) {
    $unavailable = 'missing'
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        $stream = $null; $reader = $null
        try {
            $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete)
            $reader = [IO.StreamReader]::new($stream, [Text.UTF8Encoding]::new($false, $true), $true)
            $lines = [Collections.Generic.List[string]]::new()
            while ($null -ne ($line = $reader.ReadLine())) { $lines.Add($line) }
            return [pscustomobject]@{
                Available = $true; Lines = $lines.ToArray()
                Complete = @($lines | Where-Object { $_ -match '^END (PASS|FAIL|INCOMPLETE) ' }).Count -gt 0
                LastLine = $(if ($lines.Count) { $lines[$lines.Count - 1] } else { '' })
                Attempts = $attempt; Unavailable = $null
            }
        }
        catch [IO.FileNotFoundException] { $unavailable = 'missing'; break }
        catch [IO.IOException] {
            $code = $_.Exception.GetBaseException().HResult -band 0xffff
            if ($code -notin @(32, 33)) { throw }
            $unavailable = "sharing conflict (Win32 $code)"
            if ($attempt -eq 3) { break }
        }
        finally {
            if ($reader) { $reader.Dispose() } elseif ($stream) { $stream.Dispose() }
        }
        Start-Sleep -Milliseconds 5
    }
    return [pscustomobject]@{ Available = $false; Lines = [string[]]@(); Complete = $false; LastLine = ''; Attempts = $attempt; Unavailable = $unavailable }
}

<#
  Signatures of every file under $root\$sub (recursive), keyed by the path relative to $root ('/' separators).
  -Mode Hash: SHA-256 ; -Mode Listing: "<length>|<LastWriteTimeUtc ticks>".
  -Exclude: relative-path wildcards (-like, case-insensitive) skipped entirely.
#>
# Only simple literal relative directory prefixes prove that every descendant is excluded. Other wildcard,
# escaped, Unicode or path-alias forms retain the native enumeration plus per-file matching below. The narrow
# ASCII spelling avoids imposing different culture/path normalization rules on the existing wildcard matcher.
function Get-PrunableExcludedDirectories([string]$Root, [string[]]$Exclude) {
    foreach ($pattern in $Exclude) {
        if (-not $pattern) { continue }
        $normalized = $pattern.Replace('\', '/')
        if (-not $normalized.EndsWith('/*', [StringComparison]::Ordinal)) { continue }
        $prefix = $normalized.Substring(0, $normalized.Length - 2)
        if ($prefix -notmatch '^[A-Za-z0-9_. -]+(/[A-Za-z0-9_. -]+)*$') { continue }
        $aliases = @($prefix.Split('/') | Where-Object { $_ -in @('.', '..') -or $_.EndsWith('.') -or $_.EndsWith(' ') })
        if ($aliases.Count) { continue }
        [IO.Path]::GetFullPath([IO.Path]::Combine([IO.Path]::GetFullPath($Root), $prefix.Replace('/', [IO.Path]::DirectorySeparatorChar))).TrimEnd('\', '/')
    }
}

# Split only ancestors of a proven cut. Every unaffected subtree still uses the same native -File -Recurse
# provider operation; do not replace its traversal with a full custom walker. A frontier containing any directory
# reparse entry falls back to native recursion for that whole ancestor BEFORE emitting files: PowerShell's tag
# handling includes cloud/non-name-surrogate cases that must not be approximated by a blanket reparse skip.
# All emitted files still pass through the original sort/exclusion/hash path.
function Get-ZoneFileCandidates([string]$Directory, [string[]]$PrunedDirectories) {
    $cutsBelow = $false
    if ($PrunedDirectories.Count) {
        $full = [IO.Path]::GetFullPath($Directory).TrimEnd('\', '/')
        foreach ($cut in $PrunedDirectories) {
            if ($full.Equals($cut, [StringComparison]::OrdinalIgnoreCase) -or $full.StartsWith($cut + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { return }
            if ($cut.StartsWith($full + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { $cutsBelow = $true }
        }
    }
    if (-not $cutsBelow) {
        Get-ChildItem -LiteralPath $Directory -File -Recurse -Force -ErrorAction SilentlyContinue
        return
    }
    $entries = @(Get-ChildItem -LiteralPath $Directory -Force -ErrorAction SilentlyContinue)
    foreach ($entry in $entries) {
        if ($entry.PSIsContainer -and ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            Get-ChildItem -LiteralPath $Directory -File -Recurse -Force -ErrorAction SilentlyContinue
            return
        }
    }
    foreach ($entry in $entries) {
        if (-not $entry.PSIsContainer) { $entry; continue }
        Get-ZoneFileCandidates $entry.FullName $PrunedDirectories
    }
}

function Get-ZoneSignatures {
    param([string]$Root, [string[]]$Sub = @(''), [ValidateSet('Hash', 'Listing')][string]$Mode = 'Hash', [string[]]$Exclude = @(), [switch]$TopOnly)
    $map = [ordered]@{}
    $prunedDirectories = $null
    foreach ($s in $Sub) {
        $dir = if ($s) { Join-Path $Root $s } else { $Root }
        if (-not (Test-Path -LiteralPath $dir)) { continue }
        if (-not $TopOnly -and $null -eq $prunedDirectories) { $prunedDirectories = @(Get-PrunableExcludedDirectories $Root $Exclude) }
        $files = if ($TopOnly) { @(Get-ChildItem -LiteralPath $dir -File -Force -ErrorAction SilentlyContinue) } elseif (Test-Path -LiteralPath $dir -PathType Leaf) { @(Get-ChildItem -LiteralPath $dir -File -Recurse -Force -ErrorAction SilentlyContinue) } else { @(Get-ZoneFileCandidates $dir $prunedDirectories) }
        foreach ($f in ($files | Sort-Object FullName)) {
            $rel = ConvertTo-RelPath $Root $f.FullName
            if (Test-Allowlisted $rel $Exclude) { continue }
            $map[$rel] = if ($Mode -eq 'Hash') { Get-FileSha256 $f.FullName } else { '{0}|{1}' -f $f.Length, $f.LastWriteTimeUtc.Ticks }
        }
    }
    return $map
}

function Test-Allowlisted([string]$rel, [string[]]$patterns) {
    if (-not $patterns) { return $false }
    foreach ($p in $patterns) { if ($p -and ($rel -like $p.Replace('\', '/'))) { return $true } }
    return $false
}

function Format-Signatures($map) { ($map.Keys | ForEach-Object { "$($map[$_])  $_" }) -join "`n" }

<# Differences between two signature maps, one [pscustomobject]@{ Rel; Kind = created|changed|removed } per
   difference, written to the pipeline one by one (callers wrap the call in @()). #>
function Compare-Signatures($before, $after) {
    $out = New-Object System.Collections.Generic.List[object]
    foreach ($k in $before.Keys) {
        if (-not $after.Contains($k)) { $out.Add([pscustomobject]@{ Rel = $k; Kind = 'removed' }) }
        elseif ($after[$k] -ne $before[$k]) { $out.Add([pscustomobject]@{ Rel = $k; Kind = 'changed' }) }
    }
    foreach ($k in $after.Keys) { if (-not $before.Contains($k)) { $out.Add([pscustomobject]@{ Rel = $k; Kind = 'created' }) } }
    return $out.ToArray()
}

<# The LastWriteTimeUtc of a listing signature "<length>|<ticks>", or $null. #>
function Get-SignatureTimeUtc([string]$sig) {
    if (-not $sig) { return $null }
    $parts = $sig.Split('|')
    if ($parts.Count -ne 2) { return $null }
    $t = [long]0
    if (-not [long]::TryParse($parts[1], [ref]$t)) { return $null }
    return [datetime]::new($t, [DateTimeKind]::Utc)
}

<# Copies the listed files (relative to $Root) into $BackupDir with the same relative layout. Returns the count. #>
function Backup-Files([string]$Root, [string[]]$Rels, [string]$BackupDir) {
    $n = 0
    foreach ($rel in @($Rels)) {
        if (-not $rel) { continue }
        $src = Join-Path $Root $rel
        if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { continue }
        $dst = Join-Path $BackupDir $rel
        New-Item -ItemType Directory -Path (Split-Path -Parent $dst) -Force | Out-Null
        Copy-Item -LiteralPath $src -Destination $dst -Force
        $n++
    }
    return $n
}

<# Relative paths under $Root\$Sub (recursive) whose extension is text-like and size at most $MaxBytes. #>
function Get-SmallTextFiles([string]$Root, [string]$Sub, [long]$MaxBytes = 4MB) {
    $ext = @('.log', '.txt', '.json', '.jsonl', '.cfg', '.toml', '.ini', '.xml', '.csv', '.yaml', '.yml', '.md', '.tsv')
    $dir = Join-Path $Root $Sub
    if (-not (Test-Path -LiteralPath $dir)) { return @() }
    return @(Get-ChildItem -LiteralPath $dir -File -Recurse -Force -ErrorAction SilentlyContinue |
            Where-Object { $_.Length -le $MaxBytes -and ($ext -contains $_.Extension.ToLowerInvariant()) } |
            ForEach-Object { ConvertTo-RelPath $Root $_.FullName })
}

<#
  Which differences the RUN made (review 2026-10-12: an author's config edit during the window must never be
  reverted). Inputs are listing signatures ("<length>|<ticks>"):
    $AtLaunch  the whole zone right before the game started (before-copies were refreshed against it);
    $AtExit    the whole zone right after the game exited, or $null when unknown (recovery after the runner died);
    $Now       the whole zone now, at restore time.
  For every path that differs between $AtLaunch and $Now, one record { Rel; Kind = created|changed|removed;
  Attribution = run|outside; Reason }:
    with $AtExit: run      = it changed during the game's lifetime ($AtLaunch != $AtExit) and not since ($AtExit == $Now);
                  outside  = it changed only after the game exited, or again after it.
    without:      run      = its LastWriteTimeUtc now lies inside [$WindowStartUtc, $WindowEndUtc] (the game's lifetime);
                  outside  = written outside that window, or removed at an unknown time.
#>
function Get-RestorePlan {
    param($AtLaunch, $AtExit, $Now, [Nullable[datetime]]$WindowStartUtc = $null, [Nullable[datetime]]$WindowEndUtc = $null)
    $out = New-Object System.Collections.Generic.List[object]
    foreach ($d in @(Compare-Signatures $AtLaunch $Now)) {
        $rel = $d.Rel
        $l1 = if ($AtLaunch.Contains($rel)) { $AtLaunch[$rel] } else { $null }
        $nw = if ($Now.Contains($rel)) { $Now[$rel] } else { $null }
        $attr = 'outside'; $reason = ''
        if ($null -ne $AtExit) {
            $l2 = if ($AtExit.Contains($rel)) { $AtExit[$rel] } else { $null }
            if ($l1 -eq $l2) { $reason = 'changed after the game exited' }
            elseif ($l2 -ne $nw) { $reason = 'changed by the game and again after it exited' }
            else { $attr = 'run'; $reason = 'changed during the game''s lifetime' }
        }
        elseif ($d.Kind -eq 'removed') { $reason = 'removed at an unknown time (no exit snapshot)' }
        else {
            $t = Get-SignatureTimeUtc $nw
            if ($null -ne $t -and $null -ne $WindowStartUtc -and $null -ne $WindowEndUtc -and $t -ge ([datetime]$WindowStartUtc).AddSeconds(-2) -and $t -le ([datetime]$WindowEndUtc).AddSeconds(2)) {
                $attr = 'run'; $reason = "written $($t.ToString('o')) inside the game's lifetime"
            }
            else { $reason = "written $(if ($t) { $t.ToString('o') } else { 'at an unknown time' }), outside the game's lifetime $(if ($WindowStartUtc) { ([datetime]$WindowStartUtc).ToString('o') }) .. $(if ($WindowEndUtc) { ([datetime]$WindowEndUtc).ToString('o') })" }
        }
        $out.Add([pscustomobject]@{ Rel = $rel; Kind = $d.Kind; Attribution = $attr; Reason = $reason })
    }
    return $out.ToArray()
}

<#
  Carries out a restore plan:
    run, created  -> moved into $CreatedDir\<rel>                         (never deleted)
    run, changed  -> run version copied into $AfterDir\<rel>, then the before-copy put back (FAIL if none)
    run, removed  -> the before-copy put back                             (FAIL if none)
    outside       -> left in place, reported (Outside = $true)
    allowlisted   -> left in place, reported
  One action record per plan entry: { Rel; Kind; Attribution; Action; Ok; Outside }.
#>
function Invoke-RestorePlan {
    param([string]$Root, $Plan, [string]$BackupDir, [string]$AfterDir, [string]$CreatedDir, [string[]]$Allowlist = @())
    $actions = New-Object System.Collections.Generic.List[object]
    foreach ($d in @($Plan)) {
        $rel = $d.Rel
        $live = Join-Path $Root $rel
        $rec = [pscustomobject]@{ Rel = $rel; Kind = $d.Kind; Attribution = $d.Attribution; Action = ''; Ok = $true; Outside = $false }
        if (Test-Allowlisted $rel $Allowlist) { $rec.Action = 'allowlisted: left as it is'; $actions.Add($rec); continue }
        if ($d.Attribution -ne 'run') { $rec.Action = "changed outside the run ($($d.Reason)): left in place"; $rec.Outside = $true; $actions.Add($rec); continue }
        try {
            if ($d.Kind -eq 'created') {
                $dst = Join-Path $CreatedDir $rel
                New-Item -ItemType Directory -Path (Split-Path -Parent $dst) -Force | Out-Null
                Move-Item -LiteralPath $live -Destination $dst -Force
                $rec.Action = "moved to $dst"
                $actions.Add($rec); continue
            }
            $copy = Join-Path $BackupDir $rel
            if (-not (Test-Path -LiteralPath $copy -PathType Leaf)) {
                $rec.Action = 'no before-copy: left as it is'; $rec.Ok = $false
                $actions.Add($rec); continue
            }
            if ($d.Kind -eq 'changed') {
                $dst = Join-Path $AfterDir $rel
                New-Item -ItemType Directory -Path (Split-Path -Parent $dst) -Force | Out-Null
                Copy-Item -LiteralPath $live -Destination $dst -Force
            }
            New-Item -ItemType Directory -Path (Split-Path -Parent $live) -Force | Out-Null
            Copy-Item -LiteralPath $copy -Destination $live -Force
            # Keep the before time stamp, so a listing (length|time) signature matches again.
            (Get-Item -LiteralPath $live).LastWriteTimeUtc = (Get-Item -LiteralPath $copy).LastWriteTimeUtc
            $rec.Action = 'put back from the before-copy'
        }
        catch { $rec.Action = "FAILED: $($_.Exception.Message)"; $rec.Ok = $false }
        $actions.Add($rec)
    }
    return $actions.ToArray()
}

<#
  Game-generated logs outside BepInEx that a run rewrites, before-copied and put back like BepInEx\LogOutput.log
  (lead, 2026-11-27: the S5 skirmish's embedded web view rewrote
  "<data>/Plugins/x86_64/VuplexWebViewChromium/debug.log", 40 KB, run-20261127-130958, which had no before-copy, so
  its restore action and "Other game files equal to the before-state" FAILed). From a listing ("<length>|<ticks>"
  values, keys relative with '/'): every *.log under that Vuplex folder, recursively, of at most $MaxBytes (a larger
  one keeps its honest "no before-copy" FAIL). Not an allowlist: the change is still detected; the run's version is
  kept in game-after/ and the author's is put back.
#>
function Get-GameLogBeforeCopies($Listing, [string]$DataDir = 'Stronghold Crusader Definitive Edition_Data', [long]$MaxBytes = 64MB) {
    $prefix = "$DataDir/Plugins/x86_64/VuplexWebViewChromium/"
    $out = New-Object System.Collections.Generic.List[string]
    if ($null -eq $Listing) { return $out.ToArray() }
    foreach ($k in @($Listing.Keys)) {
        $rel = "$k".Replace('\', '/')
        if (-not $rel.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) -or -not $rel.EndsWith('.log', [StringComparison]::OrdinalIgnoreCase)) { continue }
        $len = [long]-1
        if (-not [long]::TryParse("$($Listing[$k])".Split('|')[0], [ref]$len) -or $len -lt 0 -or $len -gt $MaxBytes) { continue }
        $out.Add($rel)
    }
    return $out.ToArray()
}

<# Re-copies every before-copy whose source changed since it was copied (length|time of the copy differs). #>
function Sync-BeforeCopies([string]$Root, [string[]]$Rels, [string]$BackupDir, $AtLaunch) {
    $n = 0
    foreach ($rel in @($Rels)) {
        if (-not $rel -or -not $AtLaunch.Contains($rel)) { continue }
        $copy = Join-Path $BackupDir $rel
        $sig = if (Test-Path -LiteralPath $copy -PathType Leaf) { $i = Get-Item -LiteralPath $copy; '{0}|{1}' -f $i.Length, $i.LastWriteTimeUtc.Ticks } else { '' }
        if ($sig -ne $AtLaunch[$rel]) { $n += Backup-Files $Root @($rel) $BackupDir }
    }
    return $n
}

<# A hard link (same volume: no extra disk) to $Target at $Path, else a copy. Returns 'hardlink' or 'copy'. #>
function New-HardLinkOrCopy([string]$Path, [string]$Target) {
    New-Item -ItemType Directory -Path (Split-Path -Parent $Path) -Force | Out-Null
    try { New-Item -ItemType HardLink -Path $Path -Target $Target -ErrorAction Stop | Out-Null; return 'hardlink' }
    catch { Copy-Item -LiteralPath $Target -Destination $Path -Force; return 'copy' }
}

<#
  The Script Extender deletes the oldest files of BepInEx\crashdumps at every start-up down to
  MaxNativeCrashDumpFiles (SHCDESE 2.14.1 NativeCrashHandler.TrimCrashDumps; "Deleted 4 old native crash-handler
  file(s)" in the author's 20:43 log). Before the launch every file is hard-linked (or copied) into $KeepDir.
  Afterwards: the run's own new files (*-pid<run pid>-*) are moved into $RunDumpDir, other new files are left,
  and every file that existed before and is gone now is put back from $KeepDir.
  Returns { Own; Other; Restored; Failed } (name lists).
#>
function Save-CrashDumps([string]$CrashDir, [string]$KeepDir) {
    $kept = [ordered]@{}
    foreach ($f in @(Get-ChildItem -LiteralPath $CrashDir -File -Force -ErrorAction SilentlyContinue | Sort-Object Name)) {
        $kept[$f.Name] = @{ Sig = ('{0}|{1}' -f $f.Length, $f.LastWriteTimeUtc.Ticks); How = (New-HardLinkOrCopy (Join-Path $KeepDir $f.Name) $f.FullName) }
    }
    return $kept
}

function Restore-CrashDumps([string]$CrashDir, [string]$KeepDir, $Kept, [int]$RunPid, [string]$RunDumpDir) {
    $r = [pscustomobject]@{ Own = @(); Other = @(); Restored = @(); Failed = @() }
    $now = @(Get-ChildItem -LiteralPath $CrashDir -File -Force -ErrorAction SilentlyContinue)
    foreach ($f in $now) {
        if ($Kept.Contains($f.Name)) { continue }
        if ($RunPid -gt 0 -and $f.Name -like "*-pid$RunPid-*") {
            New-Item -ItemType Directory -Path $RunDumpDir -Force | Out-Null
            Move-Item -LiteralPath $f.FullName -Destination $RunDumpDir
            $r.Own += $f.Name
        }
        else { $r.Other += $f.Name }
    }
    $names = @($now | ForEach-Object Name)
    foreach ($name in $Kept.Keys) {
        if ($names -contains $name) { continue }
        try { New-HardLinkOrCopy (Join-Path $CrashDir $name) (Join-Path $KeepDir $name) | Out-Null; $r.Restored += $name }
        catch { $r.Failed += "$name ($($_.Exception.Message))" }
    }
    return $r
}

<# Plugin names in BepInEx's "Loading [<name> <version>]" order (LogOutput.log lines). #>
function Get-LoadOrder([string[]]$Lines) {
    $names = New-Object System.Collections.Generic.List[string]
    foreach ($l in @($Lines)) {
        if ($l -match '^\[Info\s*:\s*BepInEx\]\s+Loading \[(?<n>.+?) (?<v>[0-9][^ \]]*)\]\s*$') { $names.Add($Matches['n']) }
    }
    return , $names.ToArray()
}

<#
  Compares the relative order of the plugins both logs loaded (the run's extra harness excluded).
  { Same; Common; Detail }: Same is $null when either log has no "Loading [" line.
#>
function Compare-LoadOrder([string[]]$Author, [string[]]$Run, [string[]]$Ignore = @()) {
    $a = @($Author | Where-Object { $Ignore -notcontains $_ })
    $b = @($Run | Where-Object { $Ignore -notcontains $_ })
    if ($a.Count -eq 0 -or $b.Count -eq 0) { return [pscustomobject]@{ Same = $null; Common = 0; Detail = "no 'Loading [' line in the $(if ($a.Count -eq 0) { 'author''s' } else { 'run''s' }) log" } }
    $ca = @($a | Where-Object { $b -contains $_ })
    $cb = @($b | Where-Object { $a -contains $_ })
    $onlyA = @($a | Where-Object { $b -notcontains $_ })
    $onlyB = @($b | Where-Object { $a -notcontains $_ })
    $same = ($ca -join "`n") -eq ($cb -join "`n")
    $detail = if ($same) { "$($ca.Count) common plugins in the same order" } else {
        $i = 0; while ($i -lt $ca.Count -and $ca[$i] -eq $cb[$i]) { $i++ }
        "order differs from position $($i + 1): author $($ca[$i..([Math]::Min($i + 4, $ca.Count - 1))] -join ' > ') | run $($cb[$i..([Math]::Min($i + 4, $cb.Count - 1))] -join ' > ')"
    }
    if ($onlyA.Count) { $detail += "; only in the author's log: $($onlyA -join ', ')" }
    if ($onlyB.Count) { $detail += "; only in the run's log: $($onlyB -join ', ')" }
    return [pscustomobject]@{ Same = $same; Common = $ca.Count; Detail = $detail }
}

# Only the self-test's exact log-replay envelopes are quotations, not new
# exception events. Keep unknown/malformed shapes and actual self-test faults.
# The BZSTAT branch validates its complete fixed field sequence and Quote escapes;
# a topic/known marker inside a quoted value cannot masquerade as a top-level field.
function Test-UnityDiagnosticReplay([string]$Line) {
    if ($Line -cnotmatch '^\[(?<level>Info|Warning)\s*:\s*Byzantine self-test \(never shipped\)\]\s+(?<body>.*)$') { return $false }
    $level = $Matches['level']; $body = $Matches['body']
    $character = '(?:\\[\\nrt"]|[^"\\\r\n\t])'
    $quoted = '"' + $character + '*"'
    $token = '(?:' + $quoted + '|[^\s="\\]+)'
    $nonemptyToken = '(?:"' + $character + '+"|[^\s="\\]+)'
    $checks = '(?:Byzantine/companion sources logged no Error/Fatal line(?: after the main menu)?|No Unity or Script Extender error naming a Byzantine plugin)'
    if ($level -ceq 'Info') {
        return ($body -cmatch '^\[ByzSelfTest\] known issues known-issues\.json sha256 [0-9a-fA-F]{64}: [0-9]+ entries: .+$') -or
            ($body -cmatch ('^\[ByzSelfTest\] KNOWN \S+ \(' + $checks + '\): line [0-9]+ \[(?:Error|Fatal):[^\]\r\n]+\] .+$'))
    }
    $knownLog = '^BZSTAT schema=1 kind=fault plugin=byzantine\.selftest ver=' + $token +
        ' sha256=[0-9a-fA-F]{64} tick=-?[0-9]+ utc=\S+ topic=log-error known=' + $nonemptyToken +
        ' check="' + $checks + '" line="(?:line [0-9]+|LogOutput\.log line [0-9]+) \[(?:Error|Fatal):[^"\\\]\r\n\t]+\] ' + $character + '*"$'
    $summary = '^\[ByzSelfTest\] FAIL ' + $checks + ': [0-9]+ line\(s\), verbatim: ' +
        '(?:line [0-9]+|LogOutput\.log line [0-9]+) \[(?:Error|Fatal):[^\]\r\n]+\] .+$'
    return ($body -cmatch $knownLog) -or ($body -cmatch $summary)
}

<#
  Exception blocks of a Unity player log (-logFile) with a stack frame or message naming a Byzantine/companion
  assembly, excluding exact self-test quotation envelopes: a line naming an exception type, followed by its
  stack lines, up to a blank line. Repeated actual events remain separate. One record per
  block: { Line; Text } (Text capped at 1500 characters).
#>
function Find-UnityExceptions([string[]]$Lines, [string]$Pattern = 'Byzantin|StrongholdStaticPreview|HospitallerTest|Landscape') {
    $out = New-Object System.Collections.Generic.List[object]
    $i = 0
    $n = @($Lines).Count
    $exceptionStart = '(^|\s)([A-Za-z_][\w.]*Exception)(:|\s|$)'
    while ($i -lt $n) {
        $l = $Lines[$i]
        if ($l -match $exceptionStart) {
            $start = $i
            $replay = Test-UnityDiagnosticReplay $l
            $sb = New-Object System.Text.StringBuilder
            [void]$sb.AppendLine($l)
            $i++
            while ($i -lt $n -and $Lines[$i].Trim().Length -gt 0 -and ($Lines[$i] -match '^\s' -or $Lines[$i] -match '^[\w.<>`+\[\],]+[:.][\w<>`.]+\s*\(' -or $Lines[$i] -match '^\s*at ' -or $Lines[$i] -match '^Rethrow as ')) {
                # Never let an excluded quotation swallow a later exception
                # head, even if Unity indents that new event. An unfamiliar
                # quoted inner head is conservatively retained as evidence.
                if ($replay -and $Lines[$i] -match $exceptionStart) { break }
                [void]$sb.AppendLine($Lines[$i]); $i++
            }
            $text = $sb.ToString()
            if (-not $replay -and $text -match $Pattern) { $out.Add([pscustomobject]@{ Line = $start + 1; Text = $(if ($text.Length -gt 1500) { $text.Substring(0, 1500) + ' ...' } else { $text }) }) }
            continue
        }
        $i++
    }
    return , $out.ToArray()
}

<# Parses AbiCheck output: @{ Ok = PASS line seen and exit 0; Line = the PASS/FAIL summary line } #>
function Read-AbiCheckResult([string[]]$Output, [int]$ExitCode) {
    $line = @($Output | Where-Object { $_ -match '^(PASS|FAIL)[: ]' }) | Select-Object -Last 1
    if (-not $line) { $line = "no PASS/FAIL line (exit $ExitCode)" }
    return [pscustomobject]@{ Ok = ($ExitCode -eq 0 -and "$line" -like 'PASS*'); Line = "$line"; Exit = $ExitCode }
}

<#
  The job memory cap in bytes. JOB_OBJECT_LIMIT_JOB_MEMORY limits COMMITTED memory, so the cap comes from the system's
  commit headroom (GlobalMemoryStatusEx ullAvailPageFile) minus -MarginGB, at most -MaxGB; an explicit -CapGB wins.
  0 when that leaves nothing. Physical RAM and the commit headroom left during the run are protected by the kill
  floors (-RamKillFloorGB, -CommitKillFloorGB: the runner's poll and the native watchdog), not by this cap. R0 (run-20261013-011246): a cap sized from available PHYSICAL RAM (12.4 - 7 = 5.4 GB that day,
  6.5 GB in the run) killed the game while it created the editor map (unity.log:12441 'Could not allocate memory').
#>
function Get-JobMemoryCap([UInt64]$AvailableCommitBytes, [double]$MarginGB, [double]$CapGB, [double]$MaxGB = 32) {
    if ($CapGB -gt 0) { return [UInt64]([Math]::Floor($CapGB * 1GB)) }
    $cap = [double]$AvailableCommitBytes - $MarginGB * 1GB
    if ($MaxGB -gt 0) { $cap = [Math]::Min($cap, $MaxGB * 1GB) }
    if ($cap -le 0) { return [UInt64]0 }
    return [UInt64][Math]::Floor($cap)
}

<#
  Separate commitment and resident-capacity budgets, in GiB. The 2026-10-22 installed I1 runs measured game peak
  working sets G0=3.907, S1=4.555, S2=4.562 GiB. Budgets round up to 4.5 / 5.5 / 5.5 (at least 0.59 / 0.94 / 0.93
  GiB allowance), plus a 4 GiB physical reserve matching the unchanged runtime kill floor. These are conservative
  admission estimates, not guarantees for a new candidate. The commitment budgets remain 12 / 12 / 16 GiB.
  Unmeasured S0 without graphics retains its prior 7 GiB reserve and 4 GiB physical budget. S3 (lead, 2026-12-04) keeps
  its 16 / 6 GiB floors with S2's measured 4 GiB reserve (10 GiB available) until a run records its peaks; S4 is measured
  (2026-11-27: 5.5 GiB budget + 4 GiB reserve from six 2026-10-21 S4 runs, resident peak 4.63 GiB).
  S5 (skirmish AI/unit stress; lead, 2026-11-27): entry admission is the measured G0 profile plus a margin, 12 GiB
  commitment, 5.5 GiB resident, 4 GiB reserve (9.5 GiB available physical RAM; G0 peaks 3.95 GB game working set and
  8.33 GB job commit). S5 itself is unmeasured; its larger steps are admitted only by the driver's per-step memory
  projection (S5Projection), its soft floors and the unchanged runtime kill floors.
  Explicit positive JobGB/WorkingSetGB overrides win; zero selects the profile. S3 still cannot go below 16 / 6, S5 not
  below 12 / 5.5.
#>
function Get-ScenarioMemoryNeed([string]$Scenario, [double]$JobGB = 0, [double]$WorkingSetGB = 0, [bool]$GraphicsStartup = $false, [bool]$S3RetainedCargo = $false) {
    foreach ($value in @($JobGB, $WorkingSetGB)) {
        if ([double]::IsNaN($value) -or [double]::IsInfinity($value) -or $value -lt 0) {
            throw 'Scenario commitment and physical budgets must be finite and nonnegative (0 selects the profile).'
        }
    }
    if ($Scenario -notin @('S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'N1', 'L1', 'M1', 'M2', 'H1', 'T1')) { throw "Unknown memory scenario '$Scenario'." }
    if ($GraphicsStartup -and $Scenario -ne 'S0') { throw 'Graphics startup memory profile requires scenario S0.' }
    if ($S3RetainedCargo -and $Scenario -ne 'S3') { throw 'The retained-cargo memory profile requires scenario S3.' }
    $job = 12; $ws = 4; $reserve = 7; $measured = $false
    if ($Scenario -in @('S2', 'S3')) { $job = 16; $ws = 6 }
    if ($Scenario -eq 'S5') { $job = 12; $ws = 5.5; $reserve = 4; $measured = $true }
    if ($Scenario -in @('S1', 'S2')) { $ws = 5.5; $reserve = 4; $measured = $true }
    # S4 (2026-11-27, lead): six actual S4 runs of 2026-10-21 (_work/startup-resume-20261020-1/resume-20261021-2017-1/
    # s4-*-native-*/run-*/run-state.json) peaked at 4.48-4.63 GiB resident (job-wide 4.34-4.53) and 9.57-9.63 GiB job
    # commit under a 12 GiB cap; current-cohort S1 runs on 2026-11-27 peak at 4.57-4.75 GiB / 9.93-10.55 GiB. The former
    # 7 GiB reserve was the H0 blanket author reserve (8a2d2b6dc, -RamFloorGB 7), kept for then-unmeasured S4 by 8ee1ab6f8.
    if ($Scenario -eq 'S4') { $ws = 5.5; $reserve = 4; $measured = $true }
    # S3 (2026-12-04, lead): the ordinary Free Build map is loaded like S2's (16 GiB commit); its 6 GiB resident floor is
    # kept and the reserve is S2's measured 4 GiB, so it needs 10 GiB available instead of 13. The PC idles at 9-12 GiB
    # free with the author's apps open, so the legacy 7 GiB reserve almost never admitted it. The runtime kill floors are
    # unchanged: an underestimate ends as an environment abort (INCOMPLETE), not RAM exhaustion. Calibrate from gate 0.
    if ($Scenario -eq 'S3') { $reserve = 4 }
    # S3 calibrated (2026-12-04, lead): S3 Full run-20261204-034850 (the fixture map, four placements, employment)
    # peaked at 4.80 GiB game working set (job-wide 4.57) and 9.81 GiB job commit; KeepProbe run-20261204-024743 and
    # MakeMap run-20261204-030806 peaked at 3.82 / 3.89 GiB and 6.42 / 7.19 GiB. Resident 5.5 GiB = 1.15 x the Full peak
    # (S1's 5.5 is 1.16 x its 4.75), commit 12 GiB = 1.22 x. The retained-cargo stages (a control and a retained batch,
    # a save, a reload, a second save; S5's save/load cycles raise commit) stay on the unmeasured 16 / 6 floors.
    if ($Scenario -eq 'S3' -and -not $S3RetainedCargo) { $job = 12; $ws = 5.5; $measured = $true }
    # N1 (2026-12-03, naval-broker): ByzantineNaval's movement fixture on its own editor map (seven units). Measured
    # (2026-12-04): nine N1 runs peaked at 4.43-4.82 GiB game working set and 9.37-10.06 GiB job commit, including the
    # first complete voyages run-20261204-051517 (OVERALL PASS 12/0, 4.58 / 9.52, 11748 ticks) and run-20261204-050938
    # (full voyage, 4.57 / 9.63); 5.5 = 1.14 x the highest working set, 12 = 1.19 x the highest commit. The runtime kill
    # floors are unchanged.
    if ($Scenario -eq 'N1') { $ws = 5.5; $reserve = 4; $measured = $true }
    # L1 (2026-12-04): Landscape Framework's editor self-test on its own 160 editor map. Unmeasured: N1's measured profile
    # (also one small editor map, painted instead of sailed) until an L1 run records its peaks. Kill floors unchanged.
    if ($Scenario -eq 'L1') { $ws = 5.5; $reserve = 4 }
    # M1/M2 (0.1.51, APIShared #204): M1 runs the S3 cargo world's skirmish on The Killing Plains (world 400, two lords),
    # unmeasured: the retained-cargo floors (16 GiB commit, 6 GiB resident, 4 GiB reserve). M2 is the harness editor map
    # plus one mapper start: S1's measured editor profile. Kill floors unchanged.
    if ($Scenario -eq 'M1') { $job = 16; $ws = 6; $reserve = 4 }
    if ($Scenario -eq 'M2') { $ws = 5.5; $reserve = 4 }
    # H1/T1 (0.1.66): the companion drives its own skirmish (Handicap: one custom skirmish, a save, a load and a second
    # mission; Tweaker: an editor map, a real skirmish and, in its full run or -TweakerOnly pools, thousands of units).
    # Unmeasured. 2026-12-04 (lead): rig2's first T1 (run-20261204-113152) was refused at 9.98 of the 10.00 GiB the M1
    # floors (16 / 6 / 4) need, so, as for N1 and S3, they run on S1's measured profile (12 GiB commit, 5.5 GiB resident,
    # 4 GiB reserve: 9.5 GiB available) until their first completed runs record peaks. Kill floors unchanged.
    # T1 measured (0.1.69): the full run run-20261204-120854 (Tweaker 2.11.13, rig, 908 s, pools and engines included)
    # peaked at 4.52 GiB game working set and 9.55 GiB job commit: S1's profile holds (5.5 = 1.22 x, 12 = 1.26 x).
    if ($Scenario -in @('H1', 'T1')) { $job = 12; $ws = 5.5; $reserve = 4 }
    # H1 measured (0.1.69): live run-20261204-124355 (Handicap 1.3.9, 79 s) peaked at 3.85 GiB resident and 6.83 GiB commit.
    if ($Scenario -in @('H1', 'T1')) { $measured = $true }
    if ($GraphicsStartup) { $ws = 4.5; $reserve = 4; $measured = $true }
    if ($JobGB -gt 0) { $job = $JobGB }
    if ($WorkingSetGB -gt 0) { $ws = $WorkingSetGB }
    if ($Scenario -eq 'S3' -and $S3RetainedCargo) { $job = [Math]::Max(16, $job); $ws = [Math]::Max(6, $ws) }
    elseif ($Scenario -eq 'S3') { $job = [Math]::Max(12, $job); $ws = [Math]::Max(5.5, $ws) }
    if ($Scenario -eq 'S5') { $job = [Math]::Max(12, $job); $ws = [Math]::Max(5.5, $ws) }
    return [pscustomobject]@{
        JobGB = [double]$job; WorkingSetGB = [double]$ws; ReserveGB = [double]$reserve
        Profile = $(if ($GraphicsStartup) { 'G0' } elseif ($S3RetainedCargo) { 'S3-cargo' } else { $Scenario })
        Basis = $(if ($Scenario -eq 'S5') { 'measured G0 entry profile (2026-10-22 I1 3.907 GiB resident, 8.33 GB job commit) plus margin; larger S5 steps admitted by the in-run projection' } elseif ($Scenario -eq 'S3' -and $S3RetainedCargo) { 'S3 retained cargo: unmeasured 16 / 6 GiB floors with the 4 GiB reserve (two batches, save, reload, save)' } elseif ($Scenario -eq 'S3') { 'S3 Full run-20261204-034850: resident peak 4.80 GiB, job commit 9.81 GiB; budget 5.5 = 1.15 x, commit 12 = 1.22 x; reserve = the 4 GiB kill floor' } elseif ($Scenario -eq 'L1') { 'L1 unmeasured: N1''s measured profile (one small editor map) until an L1 run records its peaks' } elseif ($Scenario -eq 'T1') { 'T1 measured 2026-12-04: the full run run-20261204-120854 (908 s) peaked at 4.52 GiB resident and 9.55 GiB commit; S1''s profile 12 / 5.5 GiB (1.26 x, 1.22 x), 4 GiB reserve' } elseif ($Scenario -eq 'H1') { 'H1 measured 2026-12-04: live run-20261204-124355 (Handicap 1.3.9, 79 s) peaked at 3.85 GiB resident and 6.83 GiB commit; S1''s profile 12 / 5.5 GiB (1.76 x, 1.43 x), 4 GiB reserve' } elseif ($Scenario -eq 'N1') { 'N1 measured 2026-12-04: nine runs incl. the full voyages run-20261204-051517 and -050938 peaked at 4.82 GiB resident and 10.06 GiB commit; budget 5.5 = 1.14 x, commit 12 = 1.19 x; reserve = the 4 GiB kill floor' } elseif ($Scenario -eq 'S4' -and -not $GraphicsStartup) { 'six 2026-10-21 S4 runs: resident peak 4.63 GiB, job commit 9.63 GiB; budget 5.5 = 1.19 x that peak (1.16 x the current-cohort S1 peak 4.75 GiB); reserve = the 4 GiB kill floor' } elseif ($measured) { '2026-10-22 I1 resident peak plus rounded allowance' } else { 'unmeasured legacy policy retained' })
    }
}

<# Physical admission only: available RAM already includes reusable standby pages. Commitment is checked separately.
   Reserve override 0 selects the scenario profile. A positive override cannot reduce its reserve or the runtime
   kill floor; larger author reserves remain available. Raising the runtime kill floor also raises the auto reserve. #>
function Get-PhysicalMemoryAdmission([UInt64]$AvailablePhysicalBytes, $MemoryNeed, [double]$RamFloorGB = 0, [double]$RamKillFloorGB = 4) {
    foreach ($value in @($RamFloorGB, $RamKillFloorGB)) {
        if ([double]::IsNaN($value) -or [double]::IsInfinity($value) -or $value -lt 0) {
            throw 'Physical reserve and kill floor must be finite and nonnegative (reserve 0 selects the profile).'
        }
    }
    $minimum = [Math]::Max($MemoryNeed.ReserveGB, $RamKillFloorGB)
    if ($RamFloorGB -gt 0 -and $RamFloorGB -lt $minimum) {
        throw "-RamFloorGB $RamFloorGB GiB is below the $minimum GiB minimum reserve for $($MemoryNeed.Profile); use 0 for its automatic reserve."
    }
    $reserve = $(if ($RamFloorGB -gt 0) { $RamFloorGB } else { $minimum })
    $required = $reserve + $MemoryNeed.WorkingSetGB
    $available = $AvailablePhysicalBytes / 1GB
    return [pscustomobject]@{
        Ok = $AvailablePhysicalBytes -ge [Math]::Ceiling($required * 1GB)
        AvailableGB = $available; RequiredGB = $required; ReserveGB = $reserve
        WorkingSetGB = $MemoryNeed.WorkingSetGB; ShortfallGB = [Math]::Max([double]0, $required - $available)
        Profile = $MemoryNeed.Profile; Basis = $MemoryNeed.Basis
    }
}

<# One bounded observation of this runner, not the game, its Job or host-wide ownership. The default
   boundary is Process.GetCurrentProcess; an injected reader is solely for offline boundary tests.
   Refresh and the two counters are sequential within the recorded UTC window, not an atomic snapshot.
   Failures retain any counters actually read and their diagnostic; they never become launch admission,
   a memory floor or a historical attribution. Dispose only the process wrapper this call acquired. #>
function Get-RunnerProcessMemorySnapshot([scriptblock]$ReadCurrentProcess = { [Diagnostics.Process]::GetCurrentProcess() }) {
    $sample = [ordered]@{
        Schema = 'byz-runner-process-memory/1'
        SampleStartedAtUtc = [datetime]::UtcNow.ToString('o'); SampleCompletedAtUtc = $null
        ProcessId = $null; PrivateBytes = $null; WorkingSetBytes = $null
        TelemetryOk = $false; Error = $null; CleanupError = $null
    }
    # PowerShell's dotted property adapter can suppress even a CLR getter failure
    # and return null. Invoke the public descriptor getter so the original error
    # reaches this diagnostic boundary; never turn an unreadable counter into zero.
    function Read-RunnerProcessProperty($Process, [string]$Name) {
        $property = $Process.PSObject.Properties[$Name]
        if ($null -eq $property) { throw [MissingMemberException]::new("Runner process property '$Name' is absent.") }
        $value = $property.get_Value()
        if ($null -eq $value) { throw [InvalidOperationException]::new("Runner process property '$Name' returned null.") }
        return $value
    }
    $process = $null; $stage = 'current-process'
    try {
        $process = & $ReadCurrentProcess
        if ($null -eq $process) { throw [InvalidOperationException]::new('Current runner process reader returned no process.') }
        $sample.ProcessId = [int](Read-RunnerProcessProperty $process 'Id')
        $stage = 'refresh'; [void]$process.Refresh()
        $stage = 'counters'
        $sample.PrivateBytes = [long](Read-RunnerProcessProperty $process 'PrivateMemorySize64')
        $sample.WorkingSetBytes = [long](Read-RunnerProcessProperty $process 'WorkingSet64')
        if ($sample.ProcessId -le 0 -or $sample.PrivateBytes -le 0 -or $sample.WorkingSetBytes -le 0) {
            throw [InvalidOperationException]::new('Current runner process memory counters are unavailable or nonpositive.')
        }
    }
    catch {
        $baseError = $_.Exception.GetBaseException()
        $sample.Error = [ordered]@{ Phase = $stage; Type = $_.Exception.GetType().FullName; Message = $_.Exception.Message
            BaseType = $baseError.GetType().FullName; BaseMessage = $baseError.Message }
    }
    finally {
        if ($null -ne $process) {
            try { [void]$process.Dispose() }
            catch {
                $baseError = $_.Exception.GetBaseException()
                $sample.CleanupError = [ordered]@{ Phase = 'dispose'; Type = $_.Exception.GetType().FullName; Message = $_.Exception.Message
                    BaseType = $baseError.GetType().FullName; BaseMessage = $baseError.Message }
            }
        }
        $sample.SampleCompletedAtUtc = [datetime]::UtcNow.ToString('o')
    }
    $sample.TelemetryOk = $null -eq $sample.Error -and $null -eq $sample.CleanupError
    return [pscustomobject]$sample
}

<# Fresh pre-launch decision only: the existing physical policy, and the job cap selected at preflight unless the
   fresh commit headroom no longer holds it plus the margin. Then (lead, 2026-12-03, run-20261203-164702: cap 23.71 GiB
   sized from the preflight headroom, headroom 0.12 GiB lower at the recheck, launch refused with 13.9 GiB RAM free) the
   cap shrinks to fresh headroom minus margin while that is at least the scenario minimum; only when even the minimum
   plus margin does not fit is the launch refused. Both caps are recorded (SelectedJobCapBytes, EffectiveJobCapBytes).
   The caller reads OS counters immediately before this decision and persists the raw sample before launching.
   These two counters are sequential observations, not an atomic OS/process attribution snapshot. This helper
   does not reserve memory or replace the native watchdog, which remains required from the first instruction. #>
function Get-PreLaunchMemoryAdmission([UInt64]$AvailablePhysicalBytes, [UInt64]$AvailableCommitBytes,
    $MemoryNeed, [UInt64]$SelectedJobCapBytes, [double]$CommitMarginGB,
    [double]$RamFloorGB, [double]$RamKillFloorGB, [double]$CommitKillFloorGB, [datetime]$MeasuredAtUtc) {
    foreach ($value in @($CommitMarginGB, $CommitKillFloorGB)) {
        if ([double]::IsNaN($value) -or [double]::IsInfinity($value) -or $value -lt 0) {
            throw 'Commit margin and kill floor must be finite and nonnegative.'
        }
    }
    $physical = Get-PhysicalMemoryAdmission $AvailablePhysicalBytes $MemoryNeed $RamFloorGB $RamKillFloorGB
    $margin = [UInt64][Math]::Ceiling($CommitMarginGB * 1GB)
    $minimumCap = [UInt64][Math]::Ceiling($MemoryNeed.JobGB * 1GB)
    # The largest cap the fresh headroom holds with the margin left over (0 when the margin alone does not fit).
    $fitCap = if ($AvailableCommitBytes -gt $margin) { [UInt64]($AvailableCommitBytes - $margin) } else { [UInt64]0 }
    $selectedFits = $SelectedJobCapBytes -ge $minimumCap -and $SelectedJobCapBytes -le $fitCap
    $effectiveCap = if ($selectedFits) { $SelectedJobCapBytes } elseif ($SelectedJobCapBytes -ge $minimumCap -and $fitCap -ge $minimumCap) { $fitCap } else { [UInt64]0 }
    $commitFits = $effectiveCap -gt 0
    $shrunk = $commitFits -and $effectiveCap -lt $SelectedJobCapBytes
    # Native getters return zero on an unreadable OS snapshot. A zero observation is not evidence of scarcity.
    $telemetryOk = $AvailablePhysicalBytes -gt 0 -and $AvailableCommitBytes -gt 0
    $problems = @()
    if (-not $telemetryOk) { $problems += 'fresh memory telemetry is unavailable or zero; actual headroom is unknown' }
    if (-not $physical.Ok) { $problems += ('available physical RAM {0:N2} GiB requires {1:N2} GiB' -f $physical.AvailableGB, $physical.RequiredGB) }
    if (-not $commitFits) {
        $problems += $(if ($SelectedJobCapBytes -lt $minimumCap) { 'selected job cap {0:N2} GiB is below the scenario minimum {1:N2} GiB' -f ($SelectedJobCapBytes / 1GB), $MemoryNeed.JobGB }
            else { 'even the scenario minimum job cap {0:N2} GiB plus margin {1:N2} GiB does not fit fresh commit headroom {2:N2} GiB (selected cap {3:N2} GiB)' -f $MemoryNeed.JobGB, $CommitMarginGB, ($AvailableCommitBytes / 1GB), ($SelectedJobCapBytes / 1GB) })
    }
    $capText = if ($shrunk) { 'job cap shrunk at the fresh recheck from {0:N2} to {1:N2} GiB (fresh commit headroom {2:N2} GiB minus margin {3:N2}; scenario minimum {4:N2})' -f ($SelectedJobCapBytes / 1GB), ($effectiveCap / 1GB), ($AvailableCommitBytes / 1GB), $CommitMarginGB, $MemoryNeed.JobGB } else { $null }
    return [pscustomobject]@{
        Schema = 'byz-prelaunch-memory-admission/1'; MeasuredAtUtc = $MeasuredAtUtc.ToUniversalTime().ToString('o')
        Ok = $telemetryOk -and $physical.Ok -and $commitFits; TelemetryOk = $telemetryOk
        Problems = @($problems); Profile = $physical.Profile
        AvailablePhysicalBytes = $AvailablePhysicalBytes; AvailableCommitBytes = $AvailableCommitBytes
        RequiredPhysicalBytes = [UInt64][Math]::Ceiling($physical.RequiredGB * 1GB)
        ResidentBudgetBytes = [UInt64][Math]::Ceiling($physical.WorkingSetGB * 1GB)
        PhysicalReserveBytes = [UInt64][Math]::Ceiling($physical.ReserveGB * 1GB)
        SelectedJobCapBytes = $SelectedJobCapBytes; MinimumJobCapBytes = $minimumCap; CommitMarginBytes = $margin
        RequiredCommitHeadroomBytes = [decimal]$SelectedJobCapBytes + [decimal]$margin
        EffectiveJobCapBytes = $effectiveCap; JobCapShrunk = $shrunk; JobCapAdjustment = $capText
        MinimumCommitHeadroomBytes = [decimal]$minimumCap + [decimal]$margin
        PhysicalKillFloorBytes = [UInt64][Math]::Ceiling($RamKillFloorGB * 1GB)
        CommitKillFloorBytes = [UInt64][Math]::Ceiling($CommitKillFloorGB * 1GB)
    }
}

<# True when WORK_LOG.md has a line that contains $Claim and is not struck through (~~). #>
function Test-WorkLogClaim([string]$WorkLog, [string]$Claim) {
    if (-not $Claim -or -not (Test-Path -LiteralPath $WorkLog)) { return $false }
    foreach ($l in [IO.File]::ReadAllLines($WorkLog)) {
        if ($l.Contains($Claim) -and -not $l.TrimStart().StartsWith('~~') -and -not $l.Contains('~~' + $Claim)) { return $true }
    }
    return $false
}

<#
  Build provenance (AGENTS.md rule 3: never install bytes built from an uncommitted working tree).
  The SDK writes the source commit into AssemblyInformationalVersion ("0.1.0+<sha>"). The build is from
  committed source when: that commit exists, it contains $SourceDir, $SourceDir is identical between that
  commit and HEAD, and git status shows no change under $SourceDir. Every git call passes --no-optional-locks: git
  status would otherwise take the shared checkout's optional index.lock (review 2026-10-13).
#>
function Test-BuildProvenance([string]$Repo, [string]$Dll, [string]$SourceDir) {
    $info = [Diagnostics.FileVersionInfo]::GetVersionInfo($Dll).ProductVersion
    $sha = if ($info -match '\+([0-9a-f]{7,40})$') { $Matches[1] } else { $null }
    if (-not $sha) { return [pscustomobject]@{ Ok = $false; Detail = "the DLL's informational version '$info' names no source commit" } }
    & git --no-optional-locks -C $Repo cat-file -e "$sha^{commit}" 2>$null
    if ($LASTEXITCODE -ne 0) { return [pscustomobject]@{ Ok = $false; Detail = "build commit $sha is not in the repository" } }
    $inCommit = @(& git --no-optional-locks -C $Repo ls-tree -r --name-only $sha -- $SourceDir 2>$null)
    if ($inCommit.Count -eq 0) { return [pscustomobject]@{ Ok = $false; Detail = "build commit $sha does not contain $SourceDir (built before the harness was committed)" } }
    & git --no-optional-locks -C $Repo diff --quiet $sha HEAD -- $SourceDir 2>$null
    if ($LASTEXITCODE -ne 0) { return [pscustomobject]@{ Ok = $false; Detail = "$SourceDir differs between the build commit $sha and HEAD: rebuild" } }
    $dirty = @(& git --no-optional-locks -C $Repo status --porcelain -- $SourceDir 2>$null)
    if ($dirty.Count -gt 0) { return [pscustomobject]@{ Ok = $false; Detail = "$SourceDir has uncommitted changes: $($dirty -join '; ')" } }
    return [pscustomobject]@{ Ok = $true; Detail = "built from commit $sha; $SourceDir unchanged since and clean" }
}

<#
  Commit state of a verdict input the runner copies into the run folder (tools/selftest/known_issues.json for every
  scenario, tools/selftest/s2_speed_targets.json for S2): the harness's verdict depends on it, so a real run uses a
  committed version only (review 2026-10-13: the preflight was PASS whenever the file existed, committed or not).
  { Ok; State = committed|uncommitted|untracked|missing|unknown; Detail }. git --no-optional-locks: the shared
  checkout's index.lock is never taken.
#>
function Test-InputCommitted([string]$Repo, [string]$RelPath) {
    if (-not (Test-Path -LiteralPath (Join-Path $Repo $RelPath) -PathType Leaf)) { return [pscustomobject]@{ Ok = $false; State = 'missing'; Detail = "$RelPath missing" } }
    $tracked = @(& git --no-optional-locks -C $Repo ls-files -- $RelPath 2>$null)
    if ($LASTEXITCODE -ne 0) { return [pscustomobject]@{ Ok = $false; State = 'unknown'; Detail = "git ls-files failed for $RelPath (exit $LASTEXITCODE)" } }
    if ($tracked.Count -eq 0) { return [pscustomobject]@{ Ok = $false; State = 'untracked'; Detail = "$RelPath is untracked (never committed)" } }
    $dirty = @(& git --no-optional-locks -C $Repo status --porcelain -- $RelPath 2>$null)
    if ($LASTEXITCODE -ne 0) { return [pscustomobject]@{ Ok = $false; State = 'unknown'; Detail = "git status failed for $RelPath (exit $LASTEXITCODE)" } }
    if ($dirty.Count -gt 0) { return [pscustomobject]@{ Ok = $false; State = 'uncommitted'; Detail = "$RelPath has uncommitted changes: $($dirty -join '; ')" } }
    $last = @(& git --no-optional-locks -C $Repo log -1 --format=%h -- $RelPath 2>$null)
    return [pscustomobject]@{ Ok = $true; State = 'committed'; Detail = "committed, clean$(if ($last.Count) { " (last changed in $($last[0]))" })" }
}

<#
  The memory safety parameters a run refuses to start with (review 2026-10-13): the physical and commit kill floors and
  the commit margin under 2 GB (they leave the author's programs nothing), a maximum cap that is not positive, a
  negative explicit cap, or an explicit cap above the maximum. Writes one problem per line (none: acceptable; callers
  wrap the call in @()).
#>
function Test-SafetyParameters([double]$RamKillFloorGB, [double]$CommitKillFloorGB, [double]$CommitMarginGB, [double]$JobMemoryMaxGB, [double]$JobMemoryCapGB) {
    $p = New-Object System.Collections.Generic.List[string]
    if (-not ($RamKillFloorGB -ge 2)) { $p.Add("-RamKillFloorGB $RamKillFloorGB is under 2 GB") }
    if (-not ($CommitKillFloorGB -ge 2)) { $p.Add("-CommitKillFloorGB $CommitKillFloorGB is under 2 GB") }
    if (-not ($CommitMarginGB -ge 2)) { $p.Add("-CommitMarginGB $CommitMarginGB is under 2 GB") }
    if (-not ($JobMemoryMaxGB -gt 0)) { $p.Add("-JobMemoryMaxGB $JobMemoryMaxGB is not positive") }
    if (-not ($JobMemoryCapGB -ge 0)) { $p.Add("-JobMemoryCapGB $JobMemoryCapGB is negative (0: sized from the commit headroom)") }
    elseif ($JobMemoryCapGB -gt 0 -and -not ($JobMemoryCapGB -le $JobMemoryMaxGB)) { $p.Add("-JobMemoryCapGB $JobMemoryCapGB exceeds -JobMemoryMaxGB $JobMemoryMaxGB") }
    return $p.ToArray()
}

<#
  The OVERALL head of overall.txt: PASS, FAIL or INCOMPLETE.
    $Runner      the runner's lines ("PASS|FAIL|NOTE [runner] ..."); any FAIL makes the run FAIL;
    $Driver      result.txt's lines (first line PASS, FAIL or INCOMPLETE; FAIL while the run is unfinished);
    $HaveResult  result.txt exists;
    $MemoryFloor set when a memory kill floor ended the run (the runner's poll or the native watchdog): an environment
                 abort (the author's own programs needed the memory), so the run is at most INCOMPLETE. The driver's
                 provisional FAIL head and its "FAIL the run did not finish" line do not count; a FAIL the runner or
                 the driver measured before the abort still does (review 2026-10-13).
#>
function Get-OverallVerdict([string[]]$Runner, [string[]]$Driver, [bool]$HaveResult, [string]$MemoryFloor) {
    $runnerFail = @($Runner | Where-Object { "$_".StartsWith('FAIL') }).Count -gt 0
    $first = if (@($Driver).Count) { "$(@($Driver)[0])" } else { '' }
    if ($MemoryFloor) {
        $measured = $HaveResult -and @($Driver | Select-Object -Skip 1 | Where-Object { "$_".StartsWith('FAIL ') -and -not "$_".StartsWith('FAIL the run did not finish') }).Count -gt 0
        return $(if ($runnerFail -or $measured) { 'FAIL' } else { 'INCOMPLETE' })
    }
    if ($runnerFail -or -not $HaveResult -or $first -eq 'FAIL' -or ($first -ne 'PASS' -and $first -ne 'INCOMPLETE')) { return 'FAIL' }
    return $(if ($first -eq 'INCOMPLETE') { 'INCOMPLETE' } else { 'PASS' })
}

<# The runner's exit code for an OVERALL head: 0 PASS, 1 FAIL, 4 INCOMPLETE (3 is a refusal, never a verdict). #>
function Get-VerdictExitCode([string]$Head) {
    switch ($Head) { 'PASS' { return 0 } 'INCOMPLETE' { return 4 } default { return 1 } }
}

<#
  The runner's timeout for a scenario: an explicit -TimeoutSeconds (150-3690) wins; otherwise S0 and S1 480 s, S2/S3 900 s,
  S5 2400 s (boot, skirmish start, baseline, four plan steps of at most min_step_seconds each and two save/load cycles;
  the driver starts no step with less than min_step_seconds + 45 s left)
  (S2: the boot and the editor map, the probe, about 27 placements and eight move legs of up to 120 s each; the driver
  stops starting legs when less than 165 s remain, runtime/selftest/src/ScenarioS2.cs).
#>
function Get-ScenarioTimeout([string]$Scenario, [int]$Explicit = 0, [bool]$S3RetainedCargo = $false, [string]$TweakerStage = '') {
    if ($Explicit -ne 0) {
        if ($Explicit -lt 150 -or $Explicit -gt 3690) { throw "-TimeoutSeconds $Explicit is outside 150-3690" }
        return $Explicit
    }
    # 0.1.35: S3's setup and employment (about 170 s with the map) plus the bounded cargo stages (at most 1220 s,
    # ScenarioS3Cargo.RequiredSeconds, including the control batch), plus the 90 s driver margin.
    if ($Scenario -eq 'S3' -and $S3RetainedCargo) { return 2100 }
    # L1: Landscape Framework caps its own editor self-test at 900 s; plus boot, census and the restore margin.
    # M1: census, skirmish start (up to 120 s), arming and up to six camera starts; M2: the editor map and one start.
    # H1 (0.1.66): the Handicap run took 71 s on the live game (CrusaderDEHandicap logs/selftest-20261128-093316) but
    # its bill stages may wait up to 1200 s; T1 with -TweakerOnly/-TweakerQuick runs minutes, a full T1 run gets the
    # maximum (the Tweaker's own runner allowed 5400 s; a longer run has to be split into -TweakerOnly stages).
    # 2026-12-04 (tweaker; rig run-20261204-114621): the engines stage alone takes about 25 minutes (five engines x three
    # phases plus the Crossbowman rungs; crusader-de-tweaker scripts/README.md), so engines, engage and pools get 2400 s.
    # A full run includes engines and more; it gets the runner's maximum (3690 s, driver deadline 3600 s) and may not fit:
    # the stages run one by one cover the same checks.
    if ($Scenario -eq 'T1') {
        # 2026-12-04 (lead, from tweaker's in-test limits): pools may take up to 3000 s alone (8500 units), and the skirmish
        # stage (Tweaker 2.11.14+: limits 900, Knight 600, Apothecary 600, Bedouin heal 300, lobby caps 180, crossbow guard
        # 180, ranges up to 1500) both get the maximum 3690 s (driver deadline 3600 s).
        # unitpatches (Tweaker 2.12.0): walks, hits and stones; its in-test limits add up to 2070 s (600 + 900 + 450 + 120).
        switch ($TweakerStage) { 'engines' { return 2400 } 'engage' { return 2400 } 'unitpatches' { return 2400 } 'pools' { return 3690 } 'skirmish' { return 3690 } '' { return 3690 } default { return 1200 } }
    }
    switch ($Scenario) { 'S2' { return 900 } 'S3' { return 900 } 'N1' { return 900 } 'L1' { return 1200 } 'H1' { return 1200 } 'M1' { return 900 } 'S5' { return 2400 } default { return 480 } }
}

<#
  Copies the scenario's input data into the run folder (the game reads it from there; nothing goes into the game folder):
  S2 reads <run>\s2-speed-targets.json, copied from tools\selftest\s2_speed_targets.json; S5 reads <run>\s5-stress-plan.json,
  copied from tools\selftest\s5_stress_plan.json. Returns the copied file's SHA-256, or $null when the scenario has no
  input or the source is missing. An expected hash binds the copied input to earlier admission.
#>
function Copy-ScenarioInputs([string]$Scenario, [string]$SelftestDir, [string]$RunDir, [string]$ExpectedSha256 = '') {
    $names = @{ S2 = @('s2_speed_targets.json', 's2-speed-targets.json'); S5 = @('s5_stress_plan.json', 's5-stress-plan.json') }
    if (-not $names.ContainsKey($Scenario)) { return $null }
    $src = Join-Path $SelftestDir $names[$Scenario][0]
    if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { return $null }
    $dst = Join-Path $RunDir $names[$Scenario][1]
    Copy-Item -LiteralPath $src -Destination $dst -Force
    $sha = Get-FileSha256 $dst
    if ($ExpectedSha256 -and $sha -cne $ExpectedSha256) { throw "The copied $Scenario input differs from the admitted bytes ($sha instead of $ExpectedSha256)." }
    return $sha
}

<#
  Copies the committed known-issue list into the run folder for every scenario: tools\selftest\known_issues.json ->
  <run>\known-issues.json (runtime/selftest/src/KnownIssues.cs reads it there; a line it lists is reported KNOWN <row>
  and does not fail the run). Returns the copied file's SHA-256, or $null when the source is missing.
#>
function Copy-KnownIssues([string]$SelftestDir, [string]$RunDir) {
    $src = Join-Path $SelftestDir 'known_issues.json'
    if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { return $null }
    $dst = Join-Path $RunDir 'known-issues.json'
    Copy-Item -LiteralPath $src -Destination $dst -Force
    return (Get-FileSha256 $dst)
}

<# Writes $Object as JSON to $Path through a temporary file and a rename (never a half-written state file). #>
function Save-JsonAtomic([string]$Path, $Object) {
    $tmp = "$Path.tmp"
    [IO.File]::WriteAllText($tmp, ($Object | ConvertTo-Json -Depth 6), (New-Object Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $tmp -Destination $Path -Force
}

<# Reads a JSON file into ordered hashtables (pwsh 7), or $null when it is missing. #>
function Read-JsonFile([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    return (Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -AsHashtable)
}

<#
  Machine-wide runner lock (lead, 2026-11-27; shcde-framework-plan/evidence/RIG_COINSTALL_2026-11-27.md finding 4: at
  14:16 a rig runner (-GamePath D:\SHCDE-rig\game, its own -EvidenceRoot) and a live runner launched together and
  killed each other, because the install lock is per game folder and ACTIVE_RUN.json per evidence root). One fixed
  path per machine, independent of both: a real run, or a -Recover, holds an exclusive handle (FileShare.None) on it
  from the start of its preflight until after its restore and verdict; a dry run or a -Detach parent only probes it.
  The OS closes the handle when the process ends, so a killed runner never leaves the lock held. Its holder record
  (<lock>.json) still names its run, and that run must be finished first (run-state.json phase 'done', which
  -Recover writes) before another runner starts; only the -Recover of exactly that run may take the lock.
#>
function Get-RunnerLockPath { Join-Path ([Environment]::GetFolderPath([Environment+SpecialFolder]::CommonApplicationData)) 'ByzantineSelfTest\runner.lock' }

function Format-RunnerHolder($Holder) {
    if ($null -eq $Holder) { return ' (no holder record)' }
    return " (runner PID $($Holder['pid']), $($Holder['role']) $($Holder['scenario']), game $($Holder['gamePath']), evidence root $($Holder['evidenceRoot']), run $(if ($Holder['run']) { $Holder['run'] } else { 'not created yet' }), since $($Holder['acquiredAt']))"
}

<# Why the previous holder's run keeps the lock from a new runner, or $null: a released record, a holder that never
   created its run's state file (refused or stopped in preflight: nothing touched), a finished run (phase 'done') or
   the run being recovered (-Recover of that exact folder) do not. #>
function Get-RunnerLockBlocker($Previous, [string]$RecoverRun = '') {
    if ($null -eq $Previous -or $Previous['released']) { return $null }
    $prevRun = [string]$Previous['run']
    if (-not $prevRun) { return $null }
    if ($RecoverRun -and [IO.Path]::GetFullPath($prevRun).TrimEnd('\') -ieq [IO.Path]::GetFullPath($RecoverRun).TrimEnd('\')) { return $null }
    $state = $null
    try { $state = Read-JsonFile (Join-Path $prevRun 'run-state.json') }
    catch { return "the previous runner's run-state.json in $prevRun is unreadable ($($_.Exception.Message)); check that run before starting another" }
    if ($null -eq $state) { return $null }
    $phase = if ($state.Contains('Phase')) { [string]$state['Phase'] } else { [string]$state['phase'] }   # run-state.json is the runner context: 'Phase'
    if ($phase -eq 'done') { return $null }
    return "the previous runner ended without finishing its run$(Format-RunnerHolder $Previous) at phase '$phase': finish it first with run_headless.ps1 -Recover `"$prevRun`""
}

<# The fixture override of the lock path (test_recover.ps1 runs -Recover on a fixture game in the temp folder and must
   neither wait for nor disturb a live runner). Accepted only when both the lock path and -GamePath are under the
   temp folder; a real game always uses the machine-wide lock. $null when accepted, else why not. #>
function Test-RunnerLockOverride([string]$LockPath, [string]$GamePath) {
    $tmp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\') + '\'
    $l = [IO.Path]::GetFullPath($LockPath)
    $g = [IO.Path]::GetFullPath($GamePath).TrimEnd('\') + '\'
    if (-not $l.StartsWith($tmp, [StringComparison]::OrdinalIgnoreCase)) { return "the lock path $l is not under the temp folder $tmp" }
    if (-not $g.StartsWith($tmp, [StringComparison]::OrdinalIgnoreCase)) { return "-GamePath $GamePath is not a fixture under the temp folder $tmp (a real game always uses the machine-wide runner lock)" }
    return $null
}

<# Takes the machine-wide runner lock: { Ok, Stream, Path, Detail, Previous }. On refusal nothing is written. #>
function Enter-RunnerLock([string]$Path, [System.Collections.IDictionary]$Holder, [string]$RecoverRun = '') {
    $stream = $null
    try {
        $dir = Split-Path -Parent $Path
        if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
        $stream = [IO.File]::Open($Path, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    }
    catch {
        $e = $_.Exception; while ($e.InnerException) { $e = $e.InnerException }
        $h = $null; try { $h = Read-JsonFile "$Path.json" } catch { }
        $why = if (($e.HResult -band 0xFFFF) -eq 32) { "another self-test runner holds the machine-wide runner lock $Path$(Format-RunnerHolder $h)" } else { "the machine-wide runner lock $Path could not be opened ($($e.Message.Trim()))" }
        return [pscustomobject]@{ Ok = $false; Stream = $null; Path = $Path; Detail = $why; Previous = $h }
    }
    $prev = $null
    try { $prev = Read-JsonFile "$Path.json" } catch { }
    $blocker = Get-RunnerLockBlocker $prev $RecoverRun
    if ($blocker) { $stream.Dispose(); return [pscustomobject]@{ Ok = $false; Stream = $null; Path = $Path; Detail = $blocker; Previous = $prev } }
    $rec = [ordered]@{}
    foreach ($k in $Holder.Keys) { $rec[$k] = $Holder[$k] }
    $rec['pid'] = $PID
    $rec['acquiredAt'] = (Get-Date).ToString('o')
    $rec['released'] = $false
    Save-JsonAtomic "$Path.json" $rec
    return [pscustomobject]@{ Ok = $true; Stream = $stream; Path = $Path; Detail = "held by this runner (PID $PID) until after its restore: $Path"; Previous = $prev }
}

<# Records a value (the run folder once it exists) in the holder record of a lock this process holds. #>
function Update-RunnerLock($Lock, [string]$Key, $Value) {
    if ($null -eq $Lock -or -not $Lock.Ok -or $null -eq $Lock.Stream) { return }
    try { $rec = Read-JsonFile "$($Lock.Path).json"; if ($rec -and [int]$rec['pid'] -eq $PID) { $rec[$Key] = $Value; Save-JsonAtomic "$($Lock.Path).json" $rec } } catch { }
}

<# Marks the holder record released and closes the handle (idempotent). #>
function Exit-RunnerLock($Lock) {
    if ($null -eq $Lock -or -not $Lock.Ok -or $null -eq $Lock.Stream) { return }
    try {
        $rec = Read-JsonFile "$($Lock.Path).json"
        if ($rec -and [int]$rec['pid'] -eq $PID) { $rec['released'] = $true; $rec['releasedAt'] = (Get-Date).ToString('o'); Save-JsonAtomic "$($Lock.Path).json" $rec }
    } catch { }
    try { $Lock.Stream.Dispose() } catch { }
    $Lock.Stream = $null
}

<# Dry runs and -Detach parents: is the runner lock free (and not blocked by an unfinished run)? Writes nothing (a
   missing lock file is not created). { Free, Detail } #>
function Test-RunnerLock([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return [pscustomobject]@{ Free = $true; Detail = "free ($Path not created yet)" } }
    try { $s = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::None); $s.Dispose() }
    catch {
        $h = $null; try { $h = Read-JsonFile "$Path.json" } catch { }
        return [pscustomobject]@{ Free = $false; Detail = "another self-test runner holds the machine-wide runner lock $Path$(Format-RunnerHolder $h)" }
    }
    $prev = $null; try { $prev = Read-JsonFile "$Path.json" } catch { }
    $blocker = Get-RunnerLockBlocker $prev
    if ($blocker) { return [pscustomobject]@{ Free = $false; Detail = $blocker } }
    return [pscustomobject]@{ Free = $true; Detail = "free ($Path)$(if ($prev) { '; last holder' + (Format-RunnerHolder $prev) })" }
}

<# The check right before the launch (RIG_COINSTALL finding 4: the last one was about 70 s earlier, before the
   before-state): any Stronghold process now stops the run before the game starts. $null when there is none. #>
function Get-PreLaunchForeignProblem($Processes) {
    $p = @($Processes | Where-Object { $null -ne $_ })
    if ($p.Count -eq 0) { return $null }
    return "a Stronghold process (PID $((@($p | ForEach-Object { $_.Id })) -join ', ')) is running right before the launch: the game was not launched"
}

<# A signature map saved as JSON, read back as an ordered dictionary. #>
function Read-SignatureFile([string]$Path) {
    $h = Read-JsonFile $Path
    if ($null -eq $h) { return $null }
    $m = [ordered]@{}
    foreach ($k in ($h.Keys | Sort-Object)) { $m[$k] = [string]$h[$k] }
    return $m
}
<#
  The scenario-specific guard arguments after -byz-scenario: S5 requires its opponent count (1-7, the computer lords of
  the skirmish; GamePlayerManagerAPI.MAX_PLAYERS is 8) and takes an optional -S5MaxUnits (1-20000: only the plan steps
  at or below it run; 0 = every step). Explicit -S5ExtremeTroops selects the stock Extreme Troops option;
  its default is off. Other scenarios refuse all three S5 options. Mirrors SelfTestGuard.cs.
#>
<#
  Cold-run options (lead, 2026-12-03; proposal runtime/units/recipes/0.1.77.8-cold/README.md section 4).
  (2) -S1ColdReadDelayMs N (1-2000, batch S1 only) sets BYZ_SELFTEST_READ_DELAY_MS=N in the game child only; the
      Byzantine page loader sleeps N ms before every page-file read under the self-test gate and writes one
      `event=read-delay delay_ms=N gate=on|off|invalid` row per plugin. The runner reports that acknowledgement as a
      NOTE (never FAIL); a gate=on row in a run that requested no delay FAILs (a delay must never apply silently).
  (3) S1 and S5 runs record system uptime and the Byzantine page files' (BepInEx/plugins/Byzantine*/**/*.dds) newest
      NTFS last-access time BEFORE the runner's own before-state hash, which then reads every file under
      BepInEx/plugins. NTFS writes a newer last access only when it is more than an hour later than the stored one,
      so a stored age A means no page read for at least A - 60 min.
#>
function Get-ReadDelayRequestProblem([int]$DelayMs, [string]$Scenario, [bool]$GraphicsStartup, [bool]$Recover) {
    if ($DelayMs -eq 0) { return $null }
    if ($DelayMs -lt 1 -or $DelayMs -gt 2000) { return "-S1ColdReadDelayMs must be 0 (off) or 1-2000 (got $DelayMs)." }
    if ($Recover -or $Scenario -ne 'S1' -or $GraphicsStartup) { return '-S1ColdReadDelayMs permits only batch scenario S1 without -GraphicsStartup or -Recover.' }
    return $null
}

# The child environment value: the delay in ms, or $null (removes an inherited value from the copied block).
function Get-ReadDelayEnvValue([int]$DelayMs) { if ($DelayMs -gt 0) { return [string]$DelayMs } else { return $null } }

function Get-ReadDelayAcknowledgement([string[]]$Lines, [int]$RequestedMs) {
    $rows = @()
    foreach ($l in @($Lines)) {
        if ($null -eq $l -or $l.IndexOf('event=read-delay', [StringComparison]::Ordinal) -lt 0) { continue }
        $m = [regex]::Match($l, 'BZSTAT schema=1 kind=\S+ plugin=(\S+) utc=\S+ event=read-delay(.*)$')
        if (-not $m.Success) { continue }
        $rest = $m.Groups[2].Value
        $d = [regex]::Match($rest, '(?:^|\s)delay_ms=(-?\d+)(?:\s|$)'); $g = [regex]::Match($rest, '(?:^|\s)gate=(\S+)')
        $rows += [pscustomobject]@{ Plugin = $m.Groups[1].Value; DelayMs = $(if ($d.Success) { [int]$d.Groups[1].Value } else { -1 }); Gate = $(if ($g.Success) { $g.Groups[1].Value } else { '-' }) }
    }
    $on = @($rows | Where-Object { $_.Gate -eq 'on' })
    $acked = @($on | Where-Object { $_.DelayMs -eq $RequestedMs } | ForEach-Object { $_.Plugin } | Sort-Object -Unique)
    $other = @($rows | Where-Object { -not ($_.Gate -eq 'on' -and $_.DelayMs -eq $RequestedMs) } | ForEach-Object { "$($_.Plugin) delay_ms=$($_.DelayMs) gate=$($_.Gate)" } | Sort-Object -Unique)
    if ($RequestedMs -le 0) {
        if ($on.Count) { return [pscustomobject]@{ Status = 'FAIL'; Acknowledged = @(); Detail = "a page read delay was active without -S1ColdReadDelayMs: $((@($on | ForEach-Object { "$($_.Plugin) delay_ms=$($_.DelayMs)" }) | Sort-Object -Unique) -join ', ')" } }
        return $null
    }
    $detail = "S1 cold read delay $RequestedMs ms requested (child BYZ_SELFTEST_READ_DELAY_MS); " +
        $(if ($acked.Count) { "acknowledged by $($acked -join ', ')" } else { 'NOT acknowledged by any plugin (no event=read-delay gate=on row in LogOutput.log: the installed loader predates the hook or its gate was off), so this run had no added read delay' }) +
        $(if ($other.Count) { "; other read-delay rows: $($other -join '; ')" } else { '' })
    return [pscustomobject]@{ Status = 'NOTE'; Acknowledged = $acked; Detail = $detail }
}

# NtfsDisableLastAccessUpdate: bit 0 set = updates disabled (1, 3; 0x80000000 = system managed). $null: unreadable.
function Get-LastAccessUpdates($RegistryValue) {
    if ($null -eq $RegistryValue) { return 'unknown' }
    if (([long]$RegistryValue -band 1) -eq 0) { return 'enabled' } else { return 'disabled' }
}

function Get-PageCacheLabel([datetime]$NowUtc, [datetime]$BootUtc, $NewestAccessUtc, [string]$Updates, [int]$Files) {
    $up = ($NowUtc - $BootUtc).TotalHours
    $upText = '{0:N1} h' -f $up
    if ($Files -eq 0) { return [pscustomobject]@{ Label = 'unknown'; Detail = "no Byzantine page file found; system uptime $upText" } }
    if ($Updates -ne 'enabled') { return [pscustomobject]@{ Label = 'unknown'; Detail = "NTFS last-access updates $Updates, page ages not meaningful; system uptime $upText" } }
    $newest = [datetime]$NewestAccessUtc
    $age = ($NowUtc - $newest).TotalMinutes
    if ($newest -lt $BootUtc) { return [pscustomobject]@{ Label = 'cold'; Detail = ("no Byzantine page file read since boot {0:o} (system uptime {1}; newest page last access {2:o})" -f $BootUtc, $upText, $newest) } }
    if ($age -gt 60) { return [pscustomobject]@{ Label = 'idle'; Detail = ("no Byzantine page file read for at least {0:N0} min (newest page last access {1:N0} min ago; NTFS updates last access at most hourly); system uptime {2}" -f ($age - 60), $age, $upText) } }
    return [pscustomobject]@{ Label = 'warm'; Detail = ("a Byzantine page file was read {0:N0} min ago; system uptime {1}" -f [Math]::Max(0, $age), $upText) }
}

# Metadata only (no file is opened). Taken before the before-state hash reads every plugin file.
function Get-PageCacheState([string]$GamePath, [datetime]$NowUtc, [datetime]$BootUtc, $RegistryValue) {
    $plugins = Join-Path $GamePath 'BepInEx\plugins'
    $folders = @()
    $newestAll = $null; $files = 0
    foreach ($d in @(Get-ChildItem -LiteralPath $plugins -Directory -Filter 'Byzantine*' -ErrorAction SilentlyContinue | Sort-Object Name)) {
        if ($d.Name -eq 'ByzantineSelfTest') { continue }
        $pages = @(Get-ChildItem -LiteralPath $d.FullName -Recurse -File -Filter '*.dds' -Force -ErrorAction SilentlyContinue)
        if ($pages.Count -eq 0) { continue }
        $newest = ($pages | Measure-Object -Property LastAccessTimeUtc -Maximum).Maximum
        $bytes = [long](($pages | Measure-Object -Property Length -Sum).Sum)
        $folders += [ordered]@{ Folder = $d.Name; Pages = $pages.Count; Bytes = $bytes; NewestAccessUtc = ([datetime]$newest).ToString('o'); NewestAgeMinutes = [Math]::Round(($NowUtc - [datetime]$newest).TotalMinutes, 1) }
        $files += $pages.Count
        if ($null -eq $newestAll -or $newest -gt $newestAll) { $newestAll = $newest }
    }
    $updates = Get-LastAccessUpdates $RegistryValue
    $label = Get-PageCacheLabel $NowUtc $BootUtc $newestAll $updates $files
    return [ordered]@{
        Schema = 'byz-selftest-page-cache-state/1'; MeasuredAtUtc = $NowUtc.ToString('o'); BootUtc = $BootUtc.ToString('o')
        UptimeHours = [Math]::Round(($NowUtc - $BootUtc).TotalHours, 2); NtfsDisableLastAccessUpdate = $(if ($null -eq $RegistryValue) { $null } else { '0x{0:X8}' -f ([long]$RegistryValue -band [long]4294967295) })
        LastAccessUpdates = $updates; Pages = $files; NewestAccessUtc = $(if ($newestAll) { ([datetime]$newestAll).ToString('o') } else { $null })
        Folders = $folders; Label = $label.Label; Detail = $label.Detail
        Scope = 'taken before the runner''s before-state hash, which then reads every file under BepInEx/plugins (the page files included) a few seconds before the launch'
    }
}

# N1 only: the arguments that arm ByzantineNaval's movement fixture (0.2.9.4+). Its result and trace go into the run
# folder, where the harness driver (ScenarioN1Naval) reads them; the fixture's disposable save goes there too.
# 0.1.43 (naval-broker, approved by the lead): S5 -NavalReachabilityCensus. ByzantineNaval 0.2.9.11+ registers a test-only
# 0xE2610 census when the game command line carries -naval-reachability-census; production is unchanged without it.
function Get-NavalCensusArgument([bool]$On) { if ($On) { return ' -naval-reachability-census' } else { return '' } }

# The census lines (format final per naval-broker, 0.2.9.11): REACHABILITY-CENSUS-ROUTE, REACHABILITY-CENSUS-CONTROL and the
# periodic/quit summary "REACHABILITY-CENSUS reason=... witness=.. outside=.. outside_changed=.. control_seen=<n>/3 ...".
# PASS: the LAST summary has outside > 0, outside_changed 0 and control_seen 3/3. Otherwise not a FAIL: the caller reports a NOTE.
function Get-NavalCensusVerdict([string]$LogPath) {
    $route = $null; $control = $null; $last = $null; $count = 0
    if ($LogPath -and (Test-Path -LiteralPath $LogPath -PathType Leaf)) {
        foreach ($line in [IO.File]::ReadLines($LogPath)) {
            $i = $line.IndexOf('REACHABILITY-CENSUS', [StringComparison]::Ordinal)
            if ($i -lt 0) { continue }
            $text = $line.Substring($i).Trim()
            if ($text.StartsWith('REACHABILITY-CENSUS-ROUTE', [StringComparison]::Ordinal)) { $route = $text }
            elseif ($text.StartsWith('REACHABILITY-CENSUS-CONTROL', [StringComparison]::Ordinal)) { $control = $text }
            elseif ($text.StartsWith('REACHABILITY-CENSUS ', [StringComparison]::Ordinal)) { $last = $text; $count++ }
        }
    }
    if (-not $last) {
        return [pscustomobject]@{ Pass = $false; Detail = "no REACHABILITY-CENSUS summary line in LogOutput.log (Naval 0.2.9.11+ installed? route: $(if ($route) { $route } else { 'none' }))" }
    }
    $kv = @{}
    foreach ($m in [regex]::Matches($last, '(\w+)=(\S+)')) { $kv[$m.Groups[1].Value] = $m.Groups[2].Value }
    $outside = 0L; $changed = -1L
    $okOutside = $kv.ContainsKey('outside') -and [long]::TryParse($kv['outside'], [ref]$outside)
    $okChanged = $kv.ContainsKey('outside_changed') -and [long]::TryParse($kv['outside_changed'], [ref]$changed)
    $pass = $okOutside -and $okChanged -and $outside -gt 0 -and $changed -eq 0 -and $kv['control_seen'] -eq '3/3'
    return [pscustomobject]@{ Pass = $pass; Detail = "last of $count summary line(s): $last; control: $(if ($control) { $control } else { 'none' }); route: $(if ($route) { $route } else { 'none' })" }
}

# L1 (2026-12-04): Landscape Framework's own editor self-test, armed with an absolute, not yet existing output folder in
# the run folder (LF creates it and refuses a non-empty one). LF 0.3.10+ leaves the exit to the harness under -byz-selftest.
function Get-LandscapeFixtureArguments([string]$Scenario, [string]$RunDir) {
    if ($Scenario -ne 'L1') { return '' }
    if ([string]::IsNullOrWhiteSpace($RunDir)) { throw 'L1 needs the run folder.' }
    return " --landscape-verify-editor `"$(Join-Path $RunDir 'lf-out')`""
}

# L1 preflight by capability: LF 0.3.10 added "LF_TEST stage=refused reason=" (UTF-16 user string) with the no-quit
# switch; 0.3.9 has the bare "LF_TEST" marker but quits by itself, which would race the harness (framework-stack).
function Get-LandscapeFixtureProblem([string]$GamePath, [string]$Marker = 'LF_TEST stage=refused reason=') {
    $dll = Join-Path $GamePath 'BepInEx\plugins\LandscapeFramework\LandscapeFramework.Game.dll'
    if (-not (Test-Path -LiteralPath $dll -PathType Leaf)) { return "Landscape Framework is not installed ($dll missing)" }
    try { $bytes = [IO.File]::ReadAllBytes($dll) } catch { return "LandscapeFramework.Game.dll is unreadable: $($_.Exception.Message)" }
    if (Test-ByteSequence $bytes ([Text.Encoding]::Unicode.GetBytes($Marker))) { return $null }
    # The lead's second accepted marker: a file version of 0.3.10.0 or later.
    $fv = $null
    try { $fv = [Diagnostics.FileVersionInfo]::GetVersionInfo($dll).FileVersion } catch { }
    $parsed = $null
    if ($fv -and [version]::TryParse(($fv -split '[ +]')[0], [ref]$parsed) -and $parsed -ge [version]'0.3.10.0') { return $null }
    return "the installed LandscapeFramework.Game.dll has no 0.3.10 editor self-test exit switch (no '$Marker' line; 0.3.9 and earlier quit the game themselves and race the harness)"
}

# After an L1 run: the LF self-test lines in the run's LogOutput.log. A refusal is a FAIL reason; with -L1AcceptedCells
# (the #203 profile) the APIShared accepted-cell broker line is required and an already-modified site is a FAIL.
function Get-LandscapeLogFindings([string]$LogPath) {
    $r = [ordered]@{ Scheduled = $null; Refused = @(); BrokerReady = $false; SiteModified = @() }
    if (-not $LogPath -or -not (Test-Path -LiteralPath $LogPath -PathType Leaf)) { return [pscustomobject]$r }
    foreach ($line in [IO.File]::ReadLines($LogPath)) {
        if ($line -match 'LF_TEST stage=scheduled (.*)$') { $r.Scheduled = $Matches[1].Trim() }
        elseif ($line -match 'LF_TEST stage=refused reason=(.*)$') { $r.Refused += $Matches[1].Trim() }
        if ($line.Contains('Landscape accepted-cell observation ready through APIShared TerrainCellEditBroker; no private patch.')) { $r.BrokerReady = $true }
        if ($line.Contains('Accepted-cell site is already modified') -and $r.SiteModified.Count -lt 5) { $r.SiteModified += $line.Trim() }
    }
    return [pscustomobject]$r
}

function Get-NavalFixtureArguments([string]$Scenario, [string]$RunDir) {
    if ($Scenario -ne 'N1') { return '' }
    if ([string]::IsNullOrWhiteSpace($RunDir)) { throw 'N1 needs the run folder.' }
    return " -naval-movement-test -naval-test-result `"$(Join-Path $RunDir 'naval-result.txt')`""
}

# N1 preflight: the installed ByzantineNaval must carry the 0.2.9.4 fixture. Checked by capability, not by version: an
# older fixture (0.2.9.3 and earlier, and naval main's 0.2.10 line) has the stale Preview speech hook. The 0.2.9.4
# fixture's verdict line text is a UTF-16 user string in the assembly; its absence names the stale fixture.
function Get-NavalFixtureProblem([string]$GamePath, [string]$Marker = 'SPEECH-SHIP-ORDER') {
    $dll = Join-Path $GamePath 'BepInEx\plugins\ByzantineNaval\ByzantineNaval.dll'
    if (-not (Test-Path -LiteralPath $dll -PathType Leaf)) { return "ByzantineNaval is not installed ($dll missing)" }
    try { $bytes = [IO.File]::ReadAllBytes($dll) } catch { return "ByzantineNaval.dll is unreadable: $($_.Exception.Message)" }
    $needle = [Text.Encoding]::Unicode.GetBytes($Marker)
    if (Test-ByteSequence $bytes $needle) { return $null }
    return "the installed ByzantineNaval.dll has no 0.2.9.4 movement fixture (no '$Marker' verdict line; 0.2.9.4 or a later build containing it is required)"
}

# Plain byte search (Windows PowerShell 5.1 and pwsh 7): candidate positions of the first byte, then the rest compared.
function Test-ByteSequence([byte[]]$Bytes, [byte[]]$Needle) {
    if (-not $Needle.Length -or $Bytes.Length -lt $Needle.Length) { return $false }
    $last = $Bytes.Length - $Needle.Length
    $i = [Array]::IndexOf($Bytes, $Needle[0], 0)
    while ($i -ge 0 -and $i -le $last) {
        $j = 1
        while ($j -lt $Needle.Length -and $Bytes[$i + $j] -eq $Needle[$j]) { $j++ }
        if ($j -eq $Needle.Length) { return $true }
        if ($i -ge $last) { break }
        $i = [Array]::IndexOf($Bytes, $Needle[0], $i + 1)
    }
    return $false
}

<#
  One user-data subfolder (Saves, Maps), recursive: "<relative path>|<length>|<last write ticks>" per file, sorted, joined
  by newlines; empty when the folder is missing. The runner compares the listing before the launch with the one after.
#>
function Get-UserSubfolderListing([string]$Dir, [string]$Sub) {
    (Get-ChildItem -LiteralPath (Join-Path $Dir $Sub) -File -Recurse -Force -ErrorAction SilentlyContinue | Sort-Object FullName |
        ForEach-Object { "$($_.FullName.Substring($Dir.Length))|$($_.Length)|$($_.LastWriteTimeUtc.Ticks)" }) -join "`n"
}

<#
  Fail-fast for a modal dialog nobody can see (lead, 2026-12-04, N1 run A run-20261204-015313: SE 2.15's mod
  compatibility check showed a '#32770' "Script Extender" dialog on the private desktop and the game waited for the
  900 s timeout). $Seen maps a dialog key (HiddenDesktopProcess.VisibleDialogsOfRun: "0x<hwnd>|pid <pid>|<title>") to
  its first sighting; keys no longer visible are dropped. Returns the first key visible for at least $Seconds, or $null.
#>
function Update-ModalDialogWatch([hashtable]$Seen, [string[]]$Dialogs, [datetime]$Now, [double]$Seconds = 20) {
    $current = @{}
    foreach ($d in @($Dialogs)) { if ($d) { $current[$d] = $true } }
    foreach ($k in @($Seen.Keys)) { if (-not $current.ContainsKey($k)) { $Seen.Remove($k) } }
    foreach ($k in @($current.Keys | Sort-Object)) { if (-not $Seen.ContainsKey($k)) { $Seen[$k] = $Now } }
    foreach ($k in @($Seen.Keys | Sort-Object)) { if (($Now - $Seen[$k]).TotalSeconds -ge $Seconds) { return $k } }
    return $null
}

<#
  The Script Extender's own mod compatibility check ([GameAssetModManager] [PrepareAllAndCheckCompatibility]) in a
  BepInEx log: every "... has an unmet dependency: ..." message, at most $Max, without the log prefix. An unmet
  dependency is a FAIL reason of the run (lead, 2026-12-04): the SE also raises a modal dialog for it.
#>
function Get-SeUnmetDependencies([string]$LogPath, [int]$Max = 8) {
    if (-not $LogPath -or -not (Test-Path -LiteralPath $LogPath -PathType Leaf)) { return @() }
    $found = @()
    foreach ($line in [IO.File]::ReadLines($LogPath)) {
        if ($line -match '\[PrepareAllAndCheckCompatibility\]\s*(.*unmet dependency.*)$') {
            $found += $Matches[1].Trim()
            if ($found.Count -ge $Max) { break }
        }
    }
    return $found
}

<#
  S3 retained cargo (harness 0.1.35, -S3RetainedCargo): runner-side checks of the #170 fixture assembly
  (runtime/selftest-s3cargo, ByzantineSelfTest.S3Cargo.dll). Its csproj embeds the SHA-256 of the exact APIShared.dll
  and harness DLL it compiled against as AssemblyMetadata ApiSharedReferenceSha256 / HarnessReferenceSha256. In the
  custom attribute blob each value is a SerString right after its name: one length byte 0x40, then 64 lowercase hex.
#>
function Get-S3CargoFixtureReferences([string]$Dll) {
    if (-not (Test-Path -LiteralPath $Dll -PathType Leaf)) { return [pscustomobject]@{ ApiShared = $null; Harness = $null; Problem = "the S3 cargo fixture DLL is not built: $Dll" } }
    $text = [Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes($Dll))   # ISO-8859-1: one char per byte
    $found = @{}
    foreach ($key in @('ApiSharedReferenceSha256', 'HarnessReferenceSha256')) {
        $m = [regex]::Matches($text, [regex]::Escape($key) + '\x40([0-9a-f]{64})')
        $found[$key] = if ($m.Count -eq 1) { $m[0].Groups[1].Value } else { $null }
    }
    $problem = if (-not $found['ApiSharedReferenceSha256'] -or -not $found['HarnessReferenceSha256']) {
        "the S3 cargo fixture DLL does not carry exactly one ApiSharedReferenceSha256 and HarnessReferenceSha256 (build it with runtime/selftest-s3cargo/ByzantineSelfTest.S3Cargo.csproj)"
    } else { $null }
    return [pscustomobject]@{ ApiShared = $found['ApiSharedReferenceSha256']; Harness = $found['HarnessReferenceSha256']; Problem = $problem }
}

# Installed ByzantineArmorerUI anywhere under BepInEx\plugins (plugins_archive is a sibling, not scanned).
function Find-InstalledArmorerUi([string]$GamePath) { Find-InstalledPluginFile $GamePath 'ByzantineArmorerUI.dll' }

<#
  0.1.51 (APIShared #204, scenarios M1/M2): the mapper-start fixture (runtime/selftest-mapperstart) embeds the SHA-256 of
  the APIShared.dll, ByzantineSdk.dll and harness DLL it compiled against; each must equal what the game will load.
#>
function Get-MapperFixtureReferences([string]$Dll) {
    $keys = @('ApiSharedReferenceSha256', 'SdkReferenceSha256', 'HarnessReferenceSha256')
    if (-not (Test-Path -LiteralPath $Dll -PathType Leaf)) { return [pscustomobject]@{ ApiShared = $null; Sdk = $null; Harness = $null; Problem = "the #204 mapper fixture DLL is not built: $Dll" } }
    $text = [Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes($Dll))
    $found = @{}
    foreach ($key in $keys) {
        $m = [regex]::Matches($text, [regex]::Escape($key) + '\x40([0-9a-f]{64})')
        $found[$key] = if ($m.Count -eq 1) { $m[0].Groups[1].Value } else { $null }
    }
    $problem = if (@($keys | Where-Object { -not $found[$_] }).Count) { 'the #204 mapper fixture DLL does not carry exactly one ApiSharedReferenceSha256, SdkReferenceSha256 and HarnessReferenceSha256 (build runtime/selftest-mapperstart/ByzantineSelfTest.MapperStart.csproj)' } else { $null }
    return [pscustomobject]@{ ApiShared = $found['ApiSharedReferenceSha256']; Sdk = $found['SdkReferenceSha256']; Harness = $found['HarnessReferenceSha256']; Problem = $problem }
}

function Get-MapperFixtureProblems([string]$GamePath, [string]$FixtureDll, [string]$HarnessSha) {
    $refs = Get-MapperFixtureReferences $FixtureDll
    if ($refs.Problem) { return @($refs.Problem) }
    $problems = @()
    foreach ($pair in @(@('APIShared', 'BepInEx\plugins\APIShared_Serp\APIShared.dll', $refs.ApiShared, 'the #204 RC'),
                        @('ByzantineSdk', 'BepInEx\plugins\ByzantineSdk\ByzantineSdk.dll', $refs.Sdk, 'the SDK 1.0.0.4 candidate'))) {
        $path = Join-Path $GamePath $pair[1]
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { $problems += "$($pair[0]) is not installed ($path missing)"; continue }
        $sha = Get-FileSha256 $path
        if ($sha -cne $pair[2]) { $problems += "the game's $($pair[0]) (sha256 $sha) is not the one the fixture was built against ($($pair[2])): install $($pair[3]) on the rig profile or rebuild the fixture" }
    }
    if (-not $HarnessSha) { $problems += 'the harness DLL hash is unknown (harness not built)' }
    elseif ($refs.Harness -cne $HarnessSha) { $problems += "the fixture was built against harness sha256 $($refs.Harness), not this harness ($HarnessSha): rebuild the fixture after the harness" }
    return $problems
}

# After an M1/M2 run: the SDK's startup line and the rig hook-chain probe's StartMapperItem owners (APIShared #204 step 1).
function Get-MapperStartupFindings([string]$LogPath) {
    $r = [ordered]@{ Observing = $false; Detour = $false; ProbeSeen = $false; SdkHooks = @(); Owners = @() }
    if (-not $LogPath -or -not (Test-Path -LiteralPath $LogPath -PathType Leaf)) { return [pscustomobject]$r }
    foreach ($line in [IO.File]::ReadLines($LogPath)) {
        if ($line.Contains("Mapper start: observing APIShared's shared StartMapperItem hook (no SDK detour)")) { $r.Observing = $true }
        if ($line.Contains('Mapper start: SDK StartMapperItem detour')) { $r.Detour = $true }
        if ($line.Contains('RIG_HOOK_CREATE')) {
            $r.ProbeSeen = $true
            if ($line.Contains('method=EngineInterface.StartMapperItem(Int32)') -and $line -match 'owner=(\S+)') {
                if ($r.Owners -notcontains $Matches[1]) { $r.Owners += $Matches[1] }
                if ($Matches[1] -eq 'ByzantineSdk') { $r.SdkHooks += $line.Trim() }
            }
        }
    }
    return [pscustomobject]$r
}
# 0.1.39: ByzantineGoodsIntegration (plugin ByzantineMediumGoods) hard-depends on ByzantineArmorerUI, so parking only
# ArmorerUI makes BepInEx refuse it (rig run-20261204-050606: two runner FAILs); the #170 profile parks both.
function Find-InstalledGoodsIntegration([string]$GamePath) { Find-InstalledPluginFile $GamePath 'ByzantineGoodsIntegration.dll' }
# 0.1.47 (lead): LandscapeAnimals spawns wild animals; rig run-20261204-074455 lost the fixture worker as a bear spawned,
# so the #170 profile parks it too.
function Find-InstalledLandscapeAnimals([string]$GamePath) { Find-InstalledPluginFile $GamePath 'LandscapeAnimals.dll' }

# 0.1.47 (framework-stack): an APIShared weapon/worker production fault ("Weapon production adapter failed", the
# WorkerProductionWorldSafety fault) in a #170 cargo run. Returns up to 5 matching LogOutput lines.
function Get-ApiSharedProductionFaults([string]$LogPath) {
    if (-not $LogPath -or -not (Test-Path -LiteralPath $LogPath -PathType Leaf)) { return @() }
    $hits = @()
    foreach ($line in [IO.File]::ReadLines($LogPath)) {
        if ($line.Contains('Weapon production adapter failed') -or $line.Contains('WorkerProductionWorldSafety')) {
            $hits += $line.Trim()
            if ($hits.Count -ge 5) { break }
        }
    }
    return $hits
}
function Find-InstalledPluginFile([string]$GamePath, [string]$FileName) {
    $root = Join-Path $GamePath 'BepInEx\plugins'
    if (-not (Test-Path -LiteralPath $root -PathType Container)) { return @() }
    return @(Get-ChildItem -LiteralPath $root -Recurse -File -Filter $FileName -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
}

<#
  Every reason the #170 cargo run cannot start on this game folder: the fixture must exist and name the installed
  APIShared.dll and this harness exactly, and ByzantineArmorerUI (an Armourer producer overlapping #170's native
  owners) must be absent. The live install fails the last two by design: the run belongs on the rig profile.
#>
# 0.1.43: the cargo skirmish world is a stock map read from the game install; its pin lives in the harness contract
# (S3EconomicContract.CargoSkirmishMapSha256), which the harness checks again before the skirmish start.
function Get-S3CargoMapPin([string]$ContractPath) {
    if (-not (Test-Path -LiteralPath $ContractPath -PathType Leaf)) { return $null }
    $m = [regex]::Match([IO.File]::ReadAllText($ContractPath), 'CargoSkirmishMapSha256 = "([0-9a-f]{64})"')
    if ($m.Success) { return $m.Groups[1].Value } else { return $null }
}

function Get-S3CargoMapProblem([string]$GamePath, [string]$Sha256, [string]$Name = 'The Killing Plains.map') {
    if (-not $Sha256) { return 'no CargoSkirmishMapSha256 pin in runtime/selftest/src/S3EconomicContract.cs' }
    $map = Join-Path $GamePath "Stronghold Crusader Definitive Edition_Data\StreamingAssets\Maps\$Name"
    if (-not (Test-Path -LiteralPath $map -PathType Leaf)) { return "the stock map is missing: $map" }
    $sha = Get-FileSha256 $map
    if ($sha -cne $Sha256) { return "$map has sha256 $sha, not the pinned $Sha256 (game update? re-pin only after S5 proves its lords spawn)" }
    return $null
}

function Get-S3CargoPreflightProblems([string]$GamePath, [string]$FixtureDll, [string]$HarnessSha) {
    $refs = Get-S3CargoFixtureReferences $FixtureDll
    if ($refs.Problem) { return @($refs.Problem) }
    $problems = @()
    $api = Join-Path $GamePath 'BepInEx\plugins\APIShared_Serp\APIShared.dll'
    if (-not (Test-Path -LiteralPath $api -PathType Leaf)) { $problems += "APIShared is not installed ($api missing)" }
    else {
        $apiSha = Get-FileSha256 $api
        if ($apiSha -cne $refs.ApiShared) { $problems += "the game's APIShared.dll (sha256 $apiSha) is not the one the fixture was built against ($($refs.ApiShared)): install the #170 package on this rig, or rebuild the fixture with -p:ApiSharedDll=<that exact file>" }
    }
    if (-not $HarnessSha) { $problems += 'the harness DLL hash is unknown (harness not built)' }
    elseif ($refs.Harness -cne $HarnessSha) { $problems += "the fixture was built against harness sha256 $($refs.Harness), not this harness ($HarnessSha): rebuild the fixture after the harness" }
    $ui = @(Find-InstalledArmorerUi $GamePath)
    if ($ui.Count) { $problems += "ByzantineArmorerUI is installed ($($ui -join ', ')): its Armourer producer overlaps the #170 native owners; park it in this rig profile" }
    $animals = @(Find-InstalledLandscapeAnimals $GamePath)
    if ($animals.Count) { $problems += "LandscapeAnimals is installed ($($animals -join ', ')): it spawns wild animals that can kill the fixture worker (a bear spawned when rig run-20261204-074455 lost it); park it in the #170 profile" }
    $goods = @(Find-InstalledGoodsIntegration $GamePath)
    if ($goods.Count) { $problems += "ByzantineGoodsIntegration is installed ($($goods -join ', ')): it depends on ByzantineArmorerUI, so BepInEx refuses it once ArmorerUI is parked; park it too in this rig profile" }
    return $problems
}

<#
  After the game exits: tools/selftest/s3cargo_archive.py run <run> checks the two run-folder saves' Workshop rows
  (checkpoint names the carrier with home-removed custody; the final save does not). Exit 0 PASS, 1 FAIL, 2 cannot check.
  { Status = PASS|FAIL|SKIP; Detail }. A missing Python or reader is FAIL: the check is required for the flag.
#>
function Get-S3CargoArchiveVerdict([string]$Run, [string]$Reader, [string]$Python = 'py') {
    if (-not (Test-Path -LiteralPath $Reader -PathType Leaf)) { return [pscustomobject]@{ Status = 'FAIL'; Detail = "archive reader missing: $Reader" } }
    try { $out = @(& $Python -3 -I $Reader run $Run 2>&1 | ForEach-Object { "$_" }); $code = $LASTEXITCODE }
    catch { return [pscustomobject]@{ Status = 'FAIL'; Detail = "the archive reader could not run: $($_.Exception.Message)" } }
    $text = $out -join "`n"
    $json = $null
    try { $json = $text | ConvertFrom-Json -ErrorAction Stop } catch { }
    $status = switch ($code) { 0 { 'PASS' } 1 { 'FAIL' } 2 { 'SKIP' } default { 'FAIL' } }
    if ($null -eq $json -or $json.status -cne $status) { return [pscustomobject]@{ Status = 'FAIL'; Detail = "the archive reader exited $code with unexpected output: $text" } }
    $detail = if ($status -eq 'PASS') {
        "checkpoint record $($json.checkpoint.recordVersion)/$($json.checkpoint.minimumReader) names worker $($json.worker.slot)/$($json.worker.gid) of home $($json.worker.home_slot)/$($json.worker.home_gid) in phase Cargo with custody player $($json.custody.issuing_player), home removed; the final save (record $($json.final.recordVersion)/$($json.final.minimumReader), $($json.final.workerRows) worker rows) has no row for that slot; catalogues $($json.checkpoint.catalogue) / $($json.final.catalogue)"
    } else { $json.reason }
    return [pscustomobject]@{ Status = $status; Detail = $detail }
}

function Get-ScenarioArguments([string]$Scenario, [int]$S5Opponents = 0, [int]$S5MaxUnits = 0, [bool]$S5ExtremeTroops = $false) {
    if ($Scenario -eq 'S5') {
        if ($S5Opponents -lt 1 -or $S5Opponents -gt 7) { throw "-Scenario S5 requires -S5Opponents 1-7 (got $S5Opponents)." }
        if ($S5MaxUnits -lt 0 -or $S5MaxUnits -gt 20000) { throw "-S5MaxUnits must be 0 (every step) or 1-20000 (got $S5MaxUnits)." }
        return "-byz-s5-opponents $S5Opponents" + $(if ($S5MaxUnits -gt 0) { " -byz-s5-max-units $S5MaxUnits" } else { '' }) + $(if ($S5ExtremeTroops) { ' -byz-s5-extreme-troops' } else { '' })
    }
    if ($S5Opponents -ne 0) { throw "-S5Opponents is permitted only with -Scenario S5." }
    if ($S5MaxUnits -ne 0) { throw "-S5MaxUnits is permitted only with -Scenario S5." }
    if ($S5ExtremeTroops) { throw "-S5ExtremeTroops is permitted only with -Scenario S5." }
    return ''
}

<#
  Preflight of the S5 plan the runner will copy (tools/selftest/s5_stress_plan.json): its schema, steps, enough distinct
  computer lords for -S5Opponents, and soft memory floors at least 1 GiB above the runner's kill floors (so the driver
  ends a step itself before the native watchdog kills the job). Returns one problem per line (none: acceptable). The
  driver re-validates the copied plan in full (S5StressContract.cs S5Plan.Parse) and refuses it when invalid.
  Optional digest and parsed plan outputs are set only on success. Both describe the bytes checked against the soft floors.
#>
function Test-S5Plan([string]$Path, [int]$Opponents, [double]$RamKillFloorGB, [double]$CommitKillFloorGB, [int]$MaxUnits = 0, [ref]$AdmittedSha256, [ref]$AdmittedPlan) {
    if ($null -ne $AdmittedSha256) { $AdmittedSha256.Value = $null }
    if ($null -ne $AdmittedPlan) { $AdmittedPlan.Value = $null }
    $p = New-Object System.Collections.Generic.List[string]
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { $p.Add("$Path missing"); return $p.ToArray() }
    try {
        [byte[]]$bytes = Get-Content -LiteralPath $Path -AsByteStream -Raw -ErrorAction Stop
        $reader = [IO.StreamReader]::new([IO.MemoryStream]::new($bytes, $false))
        try { $plan = $reader.ReadToEnd() | ConvertFrom-Json -AsHashtable -ErrorAction Stop }
        finally { $reader.Dispose() }
    }
    catch { $p.Add("not JSON: $($_.Exception.Message)"); return $p.ToArray() }
    if ($plan['schema'] -ne 'byz-s5-stress-plan/1') { $p.Add("schema '$($plan['schema'])' is not byz-s5-stress-plan/1"); return $p.ToArray() }
    $steps = @($plan['steps'])
    if ($steps.Count -lt 1) { $p.Add('no steps') }
    elseif ($MaxUnits -gt 0 -and @($steps | Where-Object { [int]$_ -le $MaxUnits }).Count -eq 0) { $p.Add("-S5MaxUnits $MaxUnits is below the first plan step $($steps[0]): no step would run") }
    $lords = @($plan['ai_lord_types'] | Select-Object -Unique)
    if ($lords.Count -lt $Opponents) { $p.Add("$($lords.Count) distinct ai_lord_types for $Opponents opponents") }
    $ram = [double]$plan['soft_floor_available_physical_gib']; $commit = [double]$plan['soft_floor_commit_headroom_gib']
    if (-not ($ram -ge $RamKillFloorGB + 1)) { $p.Add("soft_floor_available_physical_gib $ram is not at least 1 GiB above -RamKillFloorGB $RamKillFloorGB") }
    if (-not ($commit -ge $CommitKillFloorGB + 1)) { $p.Add("soft_floor_commit_headroom_gib $commit is not at least 1 GiB above -CommitKillFloorGB $CommitKillFloorGB") }
    if ($p.Count -eq 0) {
        if ($null -ne $AdmittedSha256) {
            $sha = [Security.Cryptography.SHA256]::Create()
            try { $AdmittedSha256.Value = ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-', '').ToLowerInvariant() }
            finally { $sha.Dispose() }
        }
        if ($null -ne $AdmittedPlan) { $AdmittedPlan.Value = $plan }
    }
    return $p.ToArray()
}

function Get-SelfTestLaunchFlags([bool]$GraphicsStartup, [string]$Scenario) {
    if ($GraphicsStartup) {
        if ($Scenario -ne 'S0') { throw 'Graphics startup is boot-only S0; editor scenarios are forbidden.' }
        return '-screen-fullscreen 0 -nosound -silent-crashes -byz-graphics-startup'
    }
    return '-batchmode -nosound -silent-crashes'
}

function Test-SelfTestNormalExit([bool]$GraphicsStartup, [bool]$DriverDone, [string]$EndReason, $ExitCode) {
    if ($GraphicsStartup) {
        return $DriverDone -and $EndReason -like 'the game exited by itself*' -and
            ($ExitCode -is [int] -or $ExitCode -is [uint32] -or $ExitCode -is [long]) -and $ExitCode -eq 0
    }
    return $DriverDone -and ($EndReason -like 'the game exited by itself*' -or $EndReason -like 'ended by the runner*')
}

# Pure structural evidence, not a claim that a report was fatal or that every dump stream is complete.
# DumpPrefix is bounded header/directory bytes; DumpLength is the actual file length, never inferred.
function Get-NativeCrashCompletion([string]$Text, [byte[]]$DumpPrefix, [long]$DumpLength = 0) {
    $lines = @($Text -split '\r?\n')
    $nonempty = @($lines | Where-Object { $_.Length -gt 0 })
    $standalone = @($lines | Where-Object { $_.StartsWith('Standalone report: ', [StringComparison]::Ordinal) }).Count -gt 0
    $minidump = @($lines | Where-Object { $_.StartsWith('Minidump: ', [StringComparison]::Ordinal) }).Count -gt 0
    $complete = $standalone -and $nonempty.Count -gt 0 -and $nonempty[-1] -ceq '==============================================================='
    $dumpState = 'unknown'
    if ($minidump -and $null -ne $DumpPrefix -and $DumpPrefix.Length -ge 32 -and [BitConverter]::ToUInt32($DumpPrefix, 0) -eq 0x504d444d) {
        $count = [BitConverter]::ToUInt32($DumpPrefix, 8)
        $directory = [BitConverter]::ToUInt32($DumpPrefix, 12)
        $end = [long]$directory + [long]$count * 12
        if ($count -gt 0 -and $count -le 4096 -and $directory -ge 32 -and $end -le $DumpPrefix.Length -and $end -le $DumpLength) {
            $dumpState = 'no-valid-system-info-entry'
            for ($i = 0; $i -lt $count; $i++) {
                $at = [int]($directory + $i * 12)
                $kind = [BitConverter]::ToUInt32($DumpPrefix, $at)
                $size = [BitConverter]::ToUInt32($DumpPrefix, $at + 4)
                $rva = [BitConverter]::ToUInt32($DumpPrefix, $at + 8)
                if ($kind -eq 7 -and $size -gt 0 -and $rva -ge 32 -and [long]$rva + $size -le $DumpLength) { $dumpState = 'published-system-info-entry'; break }
            }
        }
    }
    return [pscustomobject]@{ CompleteText = [bool]$complete; MinidumpNote = $minidump; DumpState = $dumpState }
}

# ---- H1 / T1 (0.1.66): companion self-tests through the runner (ISSUES SELFTEST-OWNLAUNCH-01 items 3 and 4) --------
# H1 runs Crusader DE Handicap's test-only driver (CrusaderDEHandicap tests/CrusaderDEHandicap.SelfTest) against the
# installed Handicap; T1 runs the installed Crusader DE Tweaker's built-in self-test. Both drivers are used unchanged:
# the runner writes their test configs right before the launch (the values of their own scripts/test_headless.ps1:
# CrusaderDEHandicap 0024732, crusader-de-tweaker v2.11.3) and puts the author's files back afterwards; the harness
# holds their Application.Quit until it has mapped their END line.

function Get-CompanionFixtureArguments([string]$Scenario, [string]$RunDir, [string]$TweakerOnly = '', [bool]$TweakerQuick = $false) {
    if ($Scenario -notin @('H1', 'T1')) { return '' }
    if ([string]::IsNullOrWhiteSpace($RunDir)) { throw "$Scenario needs the run folder." }
    if ($Scenario -eq 'H1') { return " -hc-selftest `"$(Join-Path $RunDir 'hc-result.txt')`"" }
    $a = " -cdt-selftest `"$(Join-Path $RunDir 'cdt-result.txt')`""
    if ($TweakerOnly) { $a += " -cdt-selftest-only $TweakerOnly" }
    if ($TweakerQuick) { $a += ' -cdt-selftest-quick' }
    return $a
}

function Get-InstalledPluginVersion([string]$GamePath, [string]$Folder) {
    $info = Join-Path $GamePath "BepInEx\plugins\$Folder\info.json"
    if (-not (Test-Path -LiteralPath $info -PathType Leaf)) { return $null }
    try { return [string](Get-Content -LiteralPath $info -Raw | ConvertFrom-Json).Version } catch { return $null }
}

<#
  H1 preflight: one problem per line (none: acceptable). The Handicap must be installed (1.3.6 or later: the driver
  reaches its internals by reflection from 1.3.6 on), with its config folder; the Crusader DE Tweaker must not be (the
  Handicap's own runner refuses it: its exact price and bill checks); no second driver folder; the driver DLL must be
  the Handicap self-test driver (its "-hc-selftest" flag as a UTF-16 user string).
#>
function Get-HandicapProblems([string]$GamePath, [string]$DriverDll) {
    $p = New-Object System.Collections.Generic.List[string]
    $plugins = Join-Path $GamePath 'BepInEx\plugins'
    $dll = Join-Path $plugins 'CrusaderDEHandicap\CrusaderDEHandicap.dll'
    if (-not (Test-Path -LiteralPath $dll -PathType Leaf)) { $p.Add("Crusader DE Handicap is not installed ($dll missing); the runner does not deploy it") }
    else {
        $v = Get-InstalledPluginVersion $GamePath 'CrusaderDEHandicap'
        $parsed = $null
        if (-not $v -or -not [version]::TryParse($v, [ref]$parsed)) { $p.Add("the installed Handicap's info.json has no readable Version ('$v')") }
        elseif ($parsed -lt [version]'1.3.6') { $p.Add("the installed Handicap is $v; its self-test driver supports 1.3.6 and later") }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $GamePath 'BepInEx\config\CrusaderDEHandicap') -PathType Container)) { $p.Add('BepInEx\config\CrusaderDEHandicap is missing (the Handicap creates it at its first start)') }
    if (Test-Path -LiteralPath (Join-Path $plugins 'CrusaderDETweaker')) { $p.Add('the Crusader DE Tweaker is installed (BepInEx\plugins\CrusaderDETweaker); the Handicap self-test refuses it (its exact price and bill checks; CrusaderDEHandicap scripts/test_headless.ps1)') }
    if (Test-Path -LiteralPath (Join-Path $plugins 'CrusaderDEHandicap.SelfTest')) { $p.Add('a Handicap self-test driver folder is already installed (BepInEx\plugins\CrusaderDEHandicap.SelfTest); move it away first') }
    if (-not $DriverDll -or -not (Test-Path -LiteralPath $DriverDll -PathType Leaf)) { $p.Add("the Handicap self-test driver is missing: $DriverDll (build it in CrusaderDEHandicap: msbuild tests\CrusaderDEHandicap.SelfTest\CrusaderDEHandicap.SelfTest.csproj -restore /p:Configuration=Release)") }
    else {
        try { $bytes = [IO.File]::ReadAllBytes($DriverDll) } catch { $bytes = $null; $p.Add("the Handicap self-test driver is unreadable: $($_.Exception.Message)") }
        if ($bytes -and -not (Test-ByteSequence $bytes ([Text.Encoding]::Unicode.GetBytes('-hc-selftest')))) { $p.Add("$DriverDll is not the Handicap self-test driver (no -hc-selftest flag)") }
    }
    return $p.ToArray()
}

# The Handicap's three test files (tools/selftest/h1_handicap, verbatim from CrusaderDEHandicap 0024732
# scripts/test_headless.ps1), keyed by their path under the game folder; CRLF, as that script writes them.
# -ApiSharedLifecycle appends the [APIShared] switch to the settings file exactly as that script does.
function Get-HandicapTestConfigs([string]$Dir, [bool]$ApiSharedLifecycle = $false) {
    $out = [ordered]@{}
    foreach ($name in @('CrusaderDEHandicap_Upkeep.toml', 'CrusaderDEHandicap_ProductionCosts.toml', 'CrusaderDEHandicap_Settings.cfg')) {
        $src = Join-Path $Dir $name
        if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { throw "H1 test config missing: $src" }
        $text = [IO.File]::ReadAllText($src).Replace("`r`n", "`n").TrimEnd("`n")
        if ($name -eq 'CrusaderDEHandicap_Settings.cfg' -and $ApiSharedLifecycle) { $text += "`n`n[APIShared]`n`nUseApiSharedLifecycle = true`n" }
        $out["BepInEx/config/CrusaderDEHandicap/$name"] = $text.Replace("`n", "`r`n")
    }
    return $out
}

<#
  T1 preflight: one problem per line. The Tweaker must be installed with its built-in self-test (the "-cdt-selftest"
  flag as a UTF-16 user string; for -Only / -Quick their flags too) and the four config files its test values go into
  (the Tweaker writes them at its first start); every section the edits need must exist (Get-TweakerTestConfigs).
#>
function Get-TweakerProblems([string]$GamePath, [string]$Only = '', [bool]$Quick = $false, [string]$GameActionHook = '') {
    # (0.1.67: -Only speed also needs a [CHIMP_TYPE_ENGINEER] section; the edits are tried with the selected stage.)
    $p = New-Object System.Collections.Generic.List[string]
    $dll = Join-Path $GamePath 'BepInEx\plugins\CrusaderDETweaker\CrusaderDETweaker.dll'
    if (-not (Test-Path -LiteralPath $dll -PathType Leaf)) { $p.Add("the Crusader DE Tweaker is not installed ($dll missing); the runner does not deploy it (installing it needs the author's go)"); return $p.ToArray() }
    try { $bytes = [IO.File]::ReadAllBytes($dll) } catch { $p.Add("CrusaderDETweaker.dll is unreadable: $($_.Exception.Message)"); return $p.ToArray() }
    $flags = @('-cdt-selftest') + $(if ($Only) { @('-cdt-selftest-only') } else { @() }) + $(if ($Quick) { @('-cdt-selftest-quick') } else { @() })
    foreach ($f in $flags) { if (-not (Test-ByteSequence $bytes ([Text.Encoding]::Unicode.GetBytes($f)))) { $p.Add("the installed CrusaderDETweaker.dll has no $f flag") } }
    # The Tweaker runs its FULL self-test for an -Only value it does not know (Tests/HeadlessSelfTest.cs compares _only with
    # each stage name), so a stage newer than the installed build is refused by version: speed 2.11.3, skirmish 2.11.14.
    # recruit: 2.11.12 has the stage, 2.11.13 fixes its APIShared detection (tweaker). unitpatches: 2.12.0 (PR 7, pr7-fix).
    $minimum = @{ 'speed' = '2.11.3'; 'skirmish' = '2.11.14'; 'recruit' = '2.11.13'; 'unitpatches' = '2.12.0' }
    if ($Only -and $minimum.ContainsKey($Only)) {
        $v = Get-InstalledPluginVersion $GamePath 'CrusaderDETweaker'
        $parsed = $null
        if (-not $v -or -not [version]::TryParse($v, [ref]$parsed)) { $p.Add("the installed Tweaker's info.json has no readable Version ('$v'); -TweakerOnly $Only needs $($minimum[$Only]) or later") }
        elseif ($parsed -lt [version]$minimum[$Only]) { $p.Add("the installed Tweaker is $v; -TweakerOnly $Only needs $($minimum[$Only]) or later (an older build would run its full self-test instead)") }
    }
    try { $null = Get-TweakerTestConfigs $GamePath $Only $GameActionHook } catch { $p.Add($_.Exception.Message) }
    return $p.ToArray()
}

# The Tweaker script's TOML edits (crusader-de-tweaker c5886d1 scripts/test_headless.ps1, Set-TomlKey / Add-TomlSection).
function Set-CdtTomlKey([string]$text, [string]$header, [string]$key, [string]$value) {
    $h = [regex]::Escape($header)
    $section = [regex]::Match($text, "(?ms)^$h[ \t]*\r?\n(?<body>.*?)(?=^\[|\z)")
    if (-not $section.Success) { throw "Section $header not found" }
    $body = $section.Groups['body']
    $line = [regex]::Match($body.Value, "(?m)^$([regex]::Escape($key))[ \t]*=.*?(?=\r?$)")
    if ($line.Success) {
        $start = $body.Index + $line.Index
        return $text.Substring(0, $start) + "$key = $value" + $text.Substring($start + $line.Length)
    }
    return $text.Substring(0, $body.Index) + "$key = $value`r`n" + $text.Substring($body.Index)
}

function Add-CdtTomlSection([string]$text, [string]$header) {
    if ($text -match ('(?m)^' + [regex]::Escape($header) + '[ \t]*\r?$')) { return $text }
    return $text.TrimEnd() + "`r`n`r`n$header`r`n"
}

<#
  The Tweaker's test values applied to its four config texts, in that script's order (keep in sync with crusader-de-tweaker
  Tests/HeadlessSelfTest*.cs; c5886d1, plus v2.11.3's -Only speed: Engineer Speed 8 in that stage only, 98fc9fe).
  $Texts: Units, Globals, Multipliers, Structures. Returns the same keys, edited.
#>
function Get-TweakerTestEdits($Texts, [string]$Only = '', [string]$GameActionHook = '') {
    $unitSpeeds = [ordered]@{ 'CHIMP_TYPE_CATAPULT' = 8; 'CHIMP_TYPE_SIEGE_TOWER' = 1; 'CHIMP_TYPE_ARCHER' = 8 }
    if ($Only -eq 'speed') { $unitSpeeds['CHIMP_TYPE_ENGINEER'] = 8 }   # HeadlessSelfTest.EngineerSpeed (the engines stage crews its engines with Engineers)
    $teamColors = [ordered]@{ 'Red' = '[0, 255, 0]'; 'Blue' = '"#FF00FF"' }
    $xbowRanges = [ordered]@{ 'AttackRange' = 80; 'EngageRange' = 80 }
    $apothecaryHealing = [ordered]@{ 'HealPercent' = '10'; 'HealHitPoints' = '-1'; 'RadiusTiles' = '8'; 'IntervalTicks' = '50'; 'OutOfCombatTicks' = '200'; 'NeedsWorker' = 'false' }
    $bedouinHealMultiplier = '0'
    $macemanMaxCount = '1'
    $stockpileCost = [ordered]@{ 'GoldCost' = 20; 'WoodCost' = 5 }
    $goodYield = [ordered]@{ 'CHIMP_TYPE_WOODCUTTER' = '2.0'; 'CHIMP_TYPE_HUNTER' = '1.25'; 'CHIMP_TYPE_QUARRY_GRUNT' = '3.0'; 'CHIMP_TYPE_MILLER' = '3.0' }
    $startTroops = [ordered]@{ 'Archer' = 3; 'Spearman' = 0; 'Knight' = 2 }
    $unitLimit = 4000
    $buildingLimit = 32000
    $gameplayOptions = [ordered]@{ 'ImprovedSpearman' = 'true'; 'AdvancedOptionsEnabled' = 'false'; 'AdvancedSkirmishOptionsEnabled' = 'false' }

    $units = [string]$Texts['Units']
    foreach ($k in $unitSpeeds.Keys) { $units = Set-CdtTomlKey $units "[$k]" 'Speed' ([string]$unitSpeeds[$k]) }
    foreach ($k in $xbowRanges.Keys) { $units = Set-CdtTomlKey $units '[CHIMP_TYPE_ARCHER]' $k ([string]$xbowRanges[$k]) }
    $units = Set-CdtTomlKey $units '[CHIMP_TYPE_XBOWMAN]' 'EngageRange' '80'
    $units = Set-CdtTomlKey $units '[CHIMP_TYPE_MACEMAN]' 'MaxCount' $macemanMaxCount
    foreach ($k in $goodYield.Keys) { $units = Set-CdtTomlKey $units "[$k]" 'GoodYieldMultiplier' $goodYield[$k] }
    # recruit (crusader-de-tweaker 98e22e1, HeadlessSelfTest.Recruit RecruitKnightCap): the Knight cap the gate is tested at.
    if ($Only -eq 'recruit') { $units = Set-CdtTomlKey $units '[CHIMP_TYPE_KNIGHT]' 'MaxCount' '5' }
    # unitpatches (Tweaker 2.12.0, Tests/HeadlessSelfTest.UnitPatches.cs PikeBuildingDamage / PikeFortificationDamage /
    # PikeWallDamage; game 20 / 4 / 6): the Pikeman's structure damage the stage measures, in the full run too.
    if ($Only -in @('', 'unitpatches')) {
        $pikeStructureDamage = [ordered]@{ 'BuildingDamage' = 100; 'FortificationDamage' = 40; 'WallDamage' = 60 }
        foreach ($k in $pikeStructureDamage.Keys) { $units = Set-CdtTomlKey $units '[CHIMP_TYPE_PIKEMAN]' $k ([string]$pikeStructureDamage[$k]) }
    }
    $globals = [string]$Texts['Globals']
    if ($globals -notmatch '(?m)^\["Team Colors"\]') { $globals = $globals.TrimEnd() + "`r`n`r`n[`"Team Colors`"]`r`n" }
    foreach ($k in $teamColors.Keys) { $globals = Set-CdtTomlKey $globals '["Team Colors"]' $k $teamColors[$k] }
    if ($globals -notmatch '(?m)^\["Apothecary Healing"\]') { $globals = $globals.TrimEnd() + "`r`n`r`n[`"Apothecary Healing`"]`r`n" }
    foreach ($k in $apothecaryHealing.Keys) { $globals = Set-CdtTomlKey $globals '["Apothecary Healing"]' $k $apothecaryHealing[$k] }
    $multipliers = Set-CdtTomlKey ([string]$Texts['Multipliers']) '[Multipliers]' 'BedouinHealMultiplier' $bedouinHealMultiplier
    # recruit: the launch's [Compatibility] GameActionHook (Auto, then Own in the second launch; the section is added when
    # missing), which HeadlessSelfTest.Recruit reads back from the bound CFG.
    if ($Only -eq 'recruit') {
        if ($GameActionHook -notin @('Auto', 'Own')) { throw "-TweakerOnly recruit needs GameActionHook Auto or Own (tools/selftest/run_t1_recruit.ps1 runs both)" }
        $multipliers = Set-CdtTomlKey (Add-CdtTomlSection $multipliers '[Compatibility]') '[Compatibility]' 'GameActionHook' $GameActionHook
    }
    $globals = Add-CdtTomlSection $globals '["Skirmish Starting Troops".Normal]'
    foreach ($k in $startTroops.Keys) { $globals = Set-CdtTomlKey $globals '["Skirmish Starting Troops".Normal]' $k ([string]$startTroops[$k]) }
    if ($globals -notmatch '(?m)^\["Army Size"\]') { $globals = $globals.TrimEnd() + "`r`n`r`n[`"Army Size`"]`r`n" }
    $globals = Set-CdtTomlKey $globals '["Army Size"]' 'UnitLimit' ([string]$unitLimit)
    $globals = Add-CdtTomlSection $globals '["Building Limit"]'
    $globals = Set-CdtTomlKey $globals '["Building Limit"]' 'BuildingLimit' ([string]$buildingLimit)
    foreach ($k in $gameplayOptions.Keys) { $globals = Set-CdtTomlKey $globals '["Gameplay Options"]' $k $gameplayOptions[$k] }
    $structures = Add-CdtTomlSection ([string]$Texts['Structures']) '[STRUCT_GOODS_YARD]'
    foreach ($k in $stockpileCost.Keys) { $structures = Set-CdtTomlKey $structures '[STRUCT_GOODS_YARD]' $k ([string]$stockpileCost[$k]) }
    return [ordered]@{ Units = $units; Globals = $globals; Multipliers = $multipliers; Structures = $structures }
}

# The Tweaker's four config files as they are now, with the test values applied, keyed by their path under the game folder.
function Get-TweakerTestConfigs([string]$GamePath, [string]$Only = '', [string]$GameActionHook = '') {
    $files = [ordered]@{ Units = 'CrusaderDETweaker_Units.toml'; Globals = 'CrusaderDETweaker_GameplaySettings.toml'; Multipliers = 'CrusaderDETweaker_GlobalMultipliers.cfg'; Structures = 'CrusaderDETweaker_Structures.toml' }
    $texts = [ordered]@{}
    foreach ($k in $files.Keys) {
        $path = Join-Path $GamePath "BepInEx\config\CrusaderDETweaker\$($files[$k])"
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "BepInEx\config\CrusaderDETweaker\$($files[$k]) is missing (the Tweaker writes it at its first start)" }
        $texts[$k] = [IO.File]::ReadAllText($path)
    }
    $edited = Get-TweakerTestEdits $texts $Only $GameActionHook
    $out = [ordered]@{}
    foreach ($k in $files.Keys) { $out["BepInEx/config/CrusaderDETweaker/$($files[$k])"] = $edited[$k] }
    return $out
}

<#
  The companion configs the runner is about to write: one record per file { Rel; Existed; ShaWritten } (UTF-8 without a
  BOM, as both companion scripts write). Throws, before anything is written, when an existing file has no before-copy
  under $FilesDir (the restore could not put the author's version back).
#>
function Get-CompanionWritePlan([string]$GamePath, $Texts, [string]$FilesDir) {
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    $plan = New-Object System.Collections.Generic.List[object]
    foreach ($rel in @($Texts.Keys)) {
        $existed = Test-Path -LiteralPath (Join-Path $GamePath $rel) -PathType Leaf
        if ($existed -and -not (Test-Path -LiteralPath (Join-Path $FilesDir $rel) -PathType Leaf)) { throw "no before-copy of $rel; refusing to write the companion test configs" }
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $digest = ([BitConverter]::ToString($sha.ComputeHash($utf8.GetBytes([string]$Texts[$rel])))).Replace('-', '').ToLowerInvariant() } finally { $sha.Dispose() }
        $plan.Add([ordered]@{ Rel = $rel; Existed = [bool]$existed; ShaWritten = $digest })
    }
    return $plan.ToArray()
}

# Writes the planned texts (UTF-8 without a BOM) and a copy of each into $EvidenceDir\<rel>.
function Write-CompanionConfigs([string]$GamePath, $Texts, [string]$EvidenceDir) {
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    foreach ($rel in @($Texts.Keys)) {
        foreach ($target in @((Join-Path $GamePath $rel), (Join-Path $EvidenceDir $rel))) {
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
            [IO.File]::WriteAllText($target, [string]$Texts[$rel], $utf8)
        }
    }
}

<#
  Puts the author's companion configs back, whatever happened to the launch: each written file's state at this point is
  kept in $RunDir\companion-after\<rel> (ShaAtExit), then a file that existed is put back from its before-copy (with
  its time stamp, so the launch listing matches again) and a file the runner created is moved to $RunDir\game-created.
  One record per file: { Rel; ShaWritten; ShaAtExit; Action; Ok }. Nothing is deleted.
#>
function Restore-CompanionWrites([string]$GamePath, $Writes, [string]$FilesDir, [string]$RunDir) {
    $out = New-Object System.Collections.Generic.List[object]
    foreach ($w in @($Writes)) {
        if ($null -eq $w) { continue }
        $rel = [string]$w.Rel
        $live = Join-Path $GamePath $rel
        $rec = [ordered]@{ Rel = $rel; ShaWritten = [string]$w.ShaWritten; ShaAtExit = $null; Action = ''; Ok = $true }
        try {
            if (Test-Path -LiteralPath $live -PathType Leaf) {
                $rec.ShaAtExit = Get-FileSha256 $live
                $after = Join-Path (Join-Path $RunDir 'companion-after') $rel
                New-Item -ItemType Directory -Path (Split-Path -Parent $after) -Force | Out-Null
                Copy-Item -LiteralPath $live -Destination $after -Force
            }
            if ([bool]$w.Existed) {
                $copy = Join-Path $FilesDir $rel
                if (-not (Test-Path -LiteralPath $copy -PathType Leaf)) { $rec.Action = 'no before-copy: left as it is'; $rec.Ok = $false }
                else {
                    New-Item -ItemType Directory -Path (Split-Path -Parent $live) -Force | Out-Null
                    Copy-Item -LiteralPath $copy -Destination $live -Force
                    (Get-Item -LiteralPath $live).LastWriteTimeUtc = (Get-Item -LiteralPath $copy).LastWriteTimeUtc
                    $rec.Action = 'put back from the before-copy'
                }
            }
            elseif (Test-Path -LiteralPath $live -PathType Leaf) {
                $dst = Join-Path (Join-Path $RunDir 'game-created') $rel
                New-Item -ItemType Directory -Path (Split-Path -Parent $dst) -Force | Out-Null
                Move-Item -LiteralPath $live -Destination $dst -Force
                $rec.Action = "created by the runner: moved to $dst"
            }
            else { $rec.Action = 'created by the runner and already gone: nothing to put back' }
        }
        catch { $rec.Action = "FAILED: $($_.Exception.Message)"; $rec.Ok = $false }
        $out.Add([pscustomobject]$rec)
    }
    return $out.ToArray()
}

# ---- 0.1.69: APIShared's data folder (Documents\SHCDE) ---------------------------------------------------------------
# APIShared and the Serp mods keep their data outside the game and user folders: every launch creates
# Documents\SHCDE\APIShared\Inst\<id>\RestartPreparation.json.migration.json and may rewrite <mod>_Serp\settings.msgpack
# (rig2, 2026-12-04; twelve Inst files since 2026-12-03). The runner lists that folder right before the launch, before-copies
# its small files, lists it again at exit, and with the attributed restore (Get-RestorePlan: only changes inside the
# game's lifetime are the run's) moves run-created files into <run>\apishared-created and puts changed ones back. A file
# the author's own session wrote before the launch or after the exit is never touched. Empty folders stay.

function Get-SharedDataDir([string]$Documents = [Environment]::GetFolderPath('MyDocuments')) {
    if ([string]::IsNullOrWhiteSpace($Documents)) { return $null }
    return (Join-Path $Documents 'SHCDE')
}

function Get-SharedListing([string]$Dir) {
    if (-not $Dir -or -not (Test-Path -LiteralPath $Dir -PathType Container)) { return [ordered]@{} }
    return (Get-ZoneSignatures -Root $Dir -Sub @('') -Mode Listing)
}

# The relative paths of a listing ("<length>|<ticks>") whose files are at most $MaxBytes: the ones that get a before-copy.
function Get-SmallListedFiles($Listing, [long]$MaxBytes = 64MB) {
    $out = New-Object System.Collections.Generic.List[string]
    if ($null -eq $Listing) { return $out.ToArray() }
    foreach ($k in @($Listing.Keys)) {
        $len = [long]-1
        if ([long]::TryParse("$($Listing[$k])".Split('|')[0], [ref]$len) -and $len -ge 0 -and $len -le $MaxBytes) { $out.Add([string]$k) }
    }
    return $out.ToArray()
}

# ---- T1 recruit (tools/selftest/run_t1_recruit.ps1): two launches, GameActionHook Auto then Own ---------------------------

# The run folder of a detached run_headless.ps1 ("DETACHED: ... Run folder <path>"); $null when it did not detach.
function Get-DetachedRunFolder($Output) {
    foreach ($line in @($Output)) { if ("$line" -match '^DETACHED: .*Run folder (.+?)\s*$') { return $Matches[1] } }
    return $null
}

# The Tweaker's OUTCOME lines of a result file (HeadlessSelfTest.Recruit: "OUTCOME <part>; <part>; ...").
function Get-RecruitOutcomes([string]$Text) {
    if (-not $Text) { return @() }
    return @($Text.Replace("`r`n", "`n").Split("`n") | Where-Object { $_.StartsWith('OUTCOME ') } | ForEach-Object { $_.Trim() })
}

<#
  Verdict over the two recruit launches ({ Hook; Run; Overall; Outcomes; Detail } each, $null when not run):
  REFUSED when a launch was refused, never started, or ended in an environment abort (retry later); PASS when both are
  OVERALL PASS with identical, non-empty OUTCOME lines; FAIL otherwise (crusader-de-tweaker's own runner rule).
#>
function Get-RecruitVerdict($Auto, $Own) {
    foreach ($r in @($Auto, $Own)) {
        if ($null -eq $r) { return [pscustomobject]@{ Status = 'REFUSED'; Detail = 'a launch was not run (the one before it was refused or aborted)' } }
        if ($r.Overall -eq 'REFUSED' -or $r.Overall -eq 'OVERALL REFUSED' -or "$($r.Detail)" -match 'environment abort') {
            return [pscustomobject]@{ Status = 'REFUSED'; Detail = "launch $($r.Hook) refused or aborted by the environment: $($r.Detail)" }
        }
    }
    $a = (@($Auto.Outcomes) -join ' | '); $o = (@($Own.Outcomes) -join ' | ')
    $both = $Auto.Overall -eq 'OVERALL PASS' -and $Own.Overall -eq 'OVERALL PASS'
    $same = $a -and $a -ceq $o
    $why = @()
    if (-not $both) { $why += "Auto $($Auto.Overall), Own $($Own.Overall)" }
    if (-not $a) { $why += 'no OUTCOME line from Auto' } elseif (-not $o) { $why += 'no OUTCOME line from Own' } elseif (-not $same) { $why += 'the OUTCOME lines differ' }
    return [pscustomobject]@{ Status = $(if ($both -and $same) { 'PASS' } else { 'FAIL' }); Detail = "$(if ($why.Count) { ($why -join '; ') + '; ' })Auto '$a'; Own '$o'" }
}

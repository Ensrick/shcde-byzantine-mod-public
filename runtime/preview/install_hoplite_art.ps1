<#
.SYNOPSIS
    Replaces only the installed Hoplite main atlas for one-change-at-a-time art QA.

.DESCRIPTION
    Requires a verified existing ByzantinePreview install and a complete Hoplite body_pikeman
    atlas. Verifies every installed file against installed.json, validates the candidate's
    manifest, PNG pairs and frames.tsv, and requires the same carrier slot coverage. The entire
    old plugin folder and receipt are backed up before the swap. The DLL, audio, config and all
    other files are carried from the old install and verified byte-for-byte. Never starts the game.
    -DryRun performs all read-only preflight checks without making a backup or writing any file.

.EXAMPLE
    pwsh -NoProfile -File runtime\preview\install_hoplite_art.ps1 -DryRun

.EXAMPLE
    pwsh -NoProfile -File runtime\preview\install_hoplite_art.ps1
#>
[CmdletBinding()]
param(
    [string]$GamePath,
    [string]$AtlasPath,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
if (-not $AtlasPath) { $AtlasPath = Join-Path $PSScriptRoot 'out\units\Hoplite\body_pikeman' }
$AtlasPath = [IO.Path]::GetFullPath($AtlasPath).TrimEnd('\')
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$atlasPrefix = 'units\Hoplite\body_pikeman\'
$culture = [Globalization.CultureInfo]::InvariantCulture

function Assert-EqualHash([string]$path, [string]$expected) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or
        -not [string]::Equals((Get-Sha $path), $expected, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Missing file or SHA-256 mismatch: $path"
    }
}

function Get-PngDimensions([string]$path) {
    # PNG IHDR is cheap to inspect; System.Drawing then forces an IDAT decode so a
    # self-consistent manifest cannot bless a truncated or otherwise unreadable page.
    $stream = [IO.File]::OpenRead($path)
    try {
        $head = New-Object byte[] 24
        $read = $stream.Read($head, 0, 24)
        $signature = [byte[]]@(137,80,78,71,13,10,26,10)
        $signatureMatches = $true
        for ($i = 0; $i -lt $signature.Length; $i++) {
            if ($head[$i] -ne $signature[$i]) { $signatureMatches = $false; break }
        }
        if ($read -ne 24 -or -not $signatureMatches -or
            $head[12] -ne 73 -or $head[13] -ne 72 -or $head[14] -ne 68 -or $head[15] -ne 82) {
            throw "Invalid PNG header: $path"
        }
        $w = [long]$head[16] * 16777216 + [long]$head[17] * 65536 + [long]$head[18] * 256 + $head[19]
        $h = [long]$head[20] * 16777216 + [long]$head[21] * 65536 + [long]$head[22] * 256 + $head[23]
        if ($w -lt 1 -or $h -lt 1 -or $w -gt 4096 -or $h -gt 4096) { throw "Invalid PNG dimensions: $path ($w x $h)" }
        try {
            Add-Type -AssemblyName System.Drawing
            $bitmap = [System.Drawing.Bitmap]::new($path)
            try {
                if ($bitmap.Width -ne $w -or $bitmap.Height -ne $h) {
                    throw 'Decoder dimensions differ from PNG header.'
                }
                [void]$bitmap.GetPixel([int]($w - 1), [int]($h - 1))
            }
            finally { $bitmap.Dispose() }
        }
        catch { throw "PNG cannot be decoded: $path ($($_.Exception.Message))" }
        [pscustomobject]@{ Width = $w; Height = $h }
    }
    finally { $stream.Dispose() }
}

function Read-Atlas([string]$folder) {
    if (-not (Test-Path -LiteralPath $folder -PathType Container)) { throw "Atlas folder is missing: $folder" }
    $manifestPath = Join-Path $folder 'manifest.json'
    $tablePath = Join-Path $folder 'frames.tsv'
    $m = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if ($m.schema -cne 'byzantine_preview_assets/1' -or $m.unit -cne 'Hoplite' -or
        $m.file -cne 'body_pikeman') { throw "Not a Hoplite body_pikeman atlas: $manifestPath" }
    if (@($m.pages).Count -lt 1 -or [int]$m.frames -ne ([int]$m.normal + [int]$m.alternate) -or
        [int]$m.normal -lt 1 -or [int]$m.alternate -lt 0 -or
        [double]$m.spriteScale -le 0 -or [double]$m.teamMaskStrength -le 0 -or
        [double]$m.teamMaskStrength -gt 1 -or [long]$m.teamMaskRedPixels -le 0) {
        throw "Incomplete or invalid atlas metadata: $manifestPath"
    }
    Assert-EqualHash $tablePath $m.framesSha256
    $names = New-Object System.Collections.Generic.HashSet[string]([StringComparer]::OrdinalIgnoreCase)
    [void]$names.Add('manifest.json'); [void]$names.Add('frames.tsv')
    $sizes = @()
    for ($i = 0; $i -lt @($m.pages).Count; $i++) {
        $p = $m.pages[$i]
        if ($p.name -cne "page$i.png" -or $p.mask -cne "page${i}_m.png") {
            throw "Atlas pages must be contiguous pageN.png/pageN_m.png pairs: $manifestPath"
        }
        [void]$names.Add($p.name); [void]$names.Add($p.mask)
        $colour = Join-Path $folder $p.name
        $mask = Join-Path $folder $p.mask
        Assert-EqualHash $colour $p.sha256
        Assert-EqualHash $mask $p.maskSha256
        $a = Get-PngDimensions $colour
        $b = Get-PngDimensions $mask
        if ($a.Width -ne $b.Width -or $a.Height -ne $b.Height -or
            $a.Width -ne [long]$p.width -or $a.Height -ne [long]$p.height) {
            throw "Colour, mask, and manifest dimensions disagree on page $i."
        }
        $sizes += $a
    }
    $actualNames = @(Get-ChildItem -LiteralPath $folder -File -Force | ForEach-Object { $_.Name })
    if ($actualNames.Count -ne $names.Count -or @($actualNames | Where-Object { -not $names.Contains($_) }).Count -gt 0 -or
        @(Get-ChildItem -LiteralPath $folder -Directory -Force).Count -gt 0) {
        throw "Atlas contains missing or unexpected files: $folder"
    }
    $lines = [IO.File]::ReadAllText($tablePath).Replace("`r`n", "`n").Split("`n")
    if ($lines[0] -cne "slot`talt`tpage`tx`ty`tw`th`tpivot_x`tpivot_y`tppu") {
        throw "Invalid frames.tsv header: $tablePath"
    }
    $slots = New-Object System.Collections.Generic.HashSet[string]([StringComparer]::Ordinal)
    $normal = 0; $alternate = 0
    for ($row = 1; $row -lt $lines.Length; $row++) {
        if ($lines[$row] -eq '') { continue }
        $f = $lines[$row].Split("`t")
        if ($f.Length -ne 10) { throw "frames.tsv row $($row + 1) has $($f.Length) columns." }
        try {
            $slot = [int]::Parse($f[0], $culture); $alt = [int]::Parse($f[1], $culture)
            $page = [int]::Parse($f[2], $culture); $x = [int]::Parse($f[3], $culture)
            $y = [int]::Parse($f[4], $culture); $w = [int]::Parse($f[5], $culture)
            $h = [int]::Parse($f[6], $culture)
            $px = [double]::Parse($f[7], $culture); $py = [double]::Parse($f[8], $culture)
            $ppu = [double]::Parse($f[9], $culture)
        }
        catch { throw "frames.tsv row $($row + 1) contains a non-numeric field." }
        if ($slot -lt 0 -or $slot -gt 1177 -or ($alt -ne 0 -and $alt -ne 1) -or
            $page -lt 0 -or $page -ge $sizes.Count -or $w -le 0 -or $h -le 0 -or
            $x -lt 0 -or $y -lt 0 -or ([long]$x + $w) -gt $sizes[$page].Width -or
            ([long]$y + $h) -gt $sizes[$page].Height -or
            [double]::IsNaN($px) -or [double]::IsInfinity($px) -or
            [double]::IsNaN($py) -or [double]::IsInfinity($py) -or
            [double]::IsNaN($ppu) -or [double]::IsInfinity($ppu) -or $ppu -le 0) {
            throw "frames.tsv row $($row + 1) has an invalid slot, page, rectangle, pivot, or PPU."
        }
        $key = "$slot/$alt"
        if (-not $slots.Add($key)) { throw "Duplicate carrier slot in frames.tsv: $key" }
        if ($alt -eq 0) { $normal++ } else { $alternate++ }
    }
    if ($normal -ne [int]$m.normal -or $alternate -ne [int]$m.alternate) {
        throw "Atlas frame counts disagree with frames.tsv ($normal normal, $alternate alternate)."
    }
    $files = @($actualNames | Sort-Object | ForEach-Object {
        $source = Join-Path $folder $_
        [pscustomobject]@{ path = $atlasPrefix + $_; source = $source; sha256 = Get-Sha $source;
            bytes = (Get-Item -LiteralPath $source).Length }
    })
    [pscustomobject]@{ Manifest = $m; Slots = $slots; Files = $files }
}

Assert-GameClosed
$paths = Get-PreviewPaths $GamePath
if ($AtlasPath.StartsWith($paths.Target + '\', [StringComparison]::OrdinalIgnoreCase) -or
    [string]::Equals($AtlasPath, $paths.Target, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'The candidate atlas must be outside the installed plugin folder.'
}
$previous = Read-Record
$receiptHash = Get-Sha $RecordPath
if (-not $previous -or -not $previous.installed -or
    $previous.schema -cne 'byzantine_preview_installed/1' -or
    -not [string]::Equals([IO.Path]::GetFullPath($previous.game).TrimEnd('\'), $paths.Game,
        [StringComparison]::OrdinalIgnoreCase) -or
    $previous.pluginFolder -cne 'BepInEx\plugins\ByzantinePreview') {
    throw 'installed.json does not describe an installed preview in this game folder.'
}
if (-not (Test-Path -LiteralPath $paths.Target -PathType Container)) { throw 'The recorded preview plugin folder is missing.' }
$oldFiles = @($previous.files)
if ($oldFiles.Count -lt 1) { throw 'installed.json has no file inventory.' }
$oldPaths = New-Object System.Collections.Generic.HashSet[string]([StringComparer]::OrdinalIgnoreCase)
foreach ($entry in $oldFiles) {
    $relative = [string]$entry.path
    if ($relative -eq '' -or [IO.Path]::IsPathRooted($relative) -or
        $relative -match '(^|[\\/])\.\.([\\/]|$)' -or -not $oldPaths.Add($relative)) {
        throw "Invalid or duplicate path in installed.json: $relative"
    }
    $path = Join-Path $paths.Target $relative
    Assert-EqualHash $path $entry.sha256
    if ((Get-Item -LiteralPath $path).Length -ne [long]$entry.bytes) {
        throw "Installed size differs from installed.json: $relative"
    }
}
$actual = @(Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force)
if ($actual.Count -ne $oldFiles.Count -or
    @($actual | Where-Object { -not $oldPaths.Contains($_.FullName.Substring($paths.Target.Length + 1)) }).Count -gt 0) {
    throw 'The installed plugin contains unrecorded files or is missing recorded files.'
}
$oldAtlasFolder = Join-Path $paths.Target 'units\Hoplite\body_pikeman'
$oldAtlas = Read-Atlas $oldAtlasFolder
$newAtlas = Read-Atlas $AtlasPath
$hopliteSummaries = @($previous.units | Where-Object { $_.unit -ceq 'Hoplite' -and $_.file -ceq 'body_pikeman' })
if ($hopliteSummaries.Count -ne 1) { throw 'installed.json must have exactly one Hoplite body_pikeman summary.' }
if ($oldAtlas.Slots.Count -ne $newAtlas.Slots.Count -or
    @($oldAtlas.Slots | Where-Object { -not $newAtlas.Slots.Contains($_) }).Count -gt 0) {
    throw 'The candidate changes carrier slot coverage; use the full installer after reviewing the runtime route.'
}
foreach ($track in @('body_pikeman_alert', 'body_pikeman_rest', 'body_pikeman_dig')) {
    $trackManifestPath = Join-Path $paths.Target "units\Hoplite\$track\manifest.json"
    if (Test-Path -LiteralPath $trackManifestPath) {
        $trackManifest = Get-Content -LiteralPath $trackManifestPath -Raw | ConvertFrom-Json
        if ([double]$trackManifest.spriteScale -ne [double]$newAtlas.Manifest.spriteScale -or
            [double]$trackManifest.teamMaskStrength -ne [double]$newAtlas.Manifest.teamMaskStrength) {
            throw "Installed $track would no longer match main Hoplite scale/team mask."
        }
    }
}
if (-not (Test-Path -LiteralPath $paths.ConfigFile -PathType Leaf)) { throw 'The installed preview config is missing.' }
$configHash = Get-Sha $paths.ConfigFile
$retained = @($oldFiles | Where-Object { -not $_.path.StartsWith($atlasPrefix, [StringComparison]::OrdinalIgnoreCase) })
if (@($retained | Where-Object { $_.path -ceq 'ByzantinePreview.dll' }).Count -ne 1) {
    throw 'The current install has no recorded DLL to retain.'
}
$newFiles = @($retained | ForEach-Object { [ordered]@{ path = $_.path; sha256 = $_.sha256; bytes = $_.bytes } }) +
    @($newAtlas.Files | ForEach-Object { [ordered]@{ path = $_.path; sha256 = $_.sha256; bytes = $_.bytes } })
$changes = @($newAtlas.Files | Where-Object {
    $candidate = $_
    -not @($oldFiles | Where-Object {
        $_.path -ceq $candidate.path -and $_.sha256 -ceq $candidate.sha256
    }).Count
})
$removals = @($oldAtlas.Files | Where-Object {
    $old = $_
    -not @($newAtlas.Files | Where-Object { $_.path -ceq $old.path }).Count
})
Write-Host ("Hoplite art preflight passed: {0} frames, {1} atlas files, {2} changed/new files; {3} non-art files retained." -f
    $newAtlas.Slots.Count, $newAtlas.Files.Count, $changes.Count, $retained.Count)
foreach ($file in $changes) { Write-Host ("  art change: {0}" -f $file.path) }
foreach ($file in $removals) { Write-Host ("  old art page removed: {0}" -f $file.path) }
if ($DryRun) { Write-Host 'Dry run only: no backup, install, or receipt was written.'; return }
if ($changes.Count -eq 0 -and $oldAtlas.Files.Count -eq $newAtlas.Files.Count) {
    Write-Host 'The candidate atlas is already installed; nothing changed.'
    return
}

# Recheck the mutable inputs just before the swap. All later copies come from the verified backup.
Assert-GameClosed
if ((Get-Sha $RecordPath) -ne $receiptHash) {
    throw 'The install receipt changed during preflight.'
}
foreach ($file in $newAtlas.Files) { Assert-EqualHash $file.source $file.sha256 }
foreach ($entry in $oldFiles) { Assert-EqualHash (Join-Path $paths.Target $entry.path) $entry.sha256 }
$before = Get-OthersFingerprint $paths
$backup = New-BackupFolder 'hoplite-art'
$moved = Join-Path $backup 'plugins\ByzantinePreview'
$oldReceiptBackup = Join-Path $backup 'installed.json'
$receiptTmp = Join-Path $PSScriptRoot 'installed.json.art.tmp'
$wasMoved = $false
try {
    Copy-Item -LiteralPath $RecordPath -Destination $oldReceiptBackup
    New-Item -ItemType Directory -Path (Join-Path $backup 'plugins') | Out-Null
    # Detect a concurrent installer or manual edit before moving any game file.
    if ((Get-Sha $RecordPath) -ne $receiptHash -or (Get-Sha $paths.ConfigFile) -ne $configHash) {
        throw 'The receipt or config changed during preflight.'
    }
    Move-Item -LiteralPath $paths.Target -Destination $moved
    $wasMoved = $true
    foreach ($entry in $retained) {
        $destination = Join-Path $paths.Target $entry.path
        New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
        Copy-Item -LiteralPath (Join-Path $moved $entry.path) -Destination $destination
    }
    foreach ($file in $newAtlas.Files) {
        $destination = Join-Path $paths.Target $file.path
        New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
        Copy-Item -LiteralPath $file.source -Destination $destination
    }
    $installedFiles = @(Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force)
    if ($installedFiles.Count -ne $newFiles.Count) { throw 'Installed file count differs from the art-only plan.' }
    foreach ($entry in $newFiles) {
        $destination = Join-Path $paths.Target $entry.path
        Assert-EqualHash $destination $entry.sha256
        if ((Get-Item -LiteralPath $destination).Length -ne [long]$entry.bytes) {
            throw "Installed size differs from the art-only plan: $($entry.path)"
        }
    }
    if ((Get-Sha $paths.ConfigFile) -ne $configHash) { throw 'The preview config changed during the swap.' }
    $after = Get-OthersFingerprint $paths
    $otherChanges = @(Compare-Fingerprint $before $after)
    if ($otherChanges.Count -ne 0) { throw 'Other BepInEx plugins/configs changed during the art-only swap.' }
    $now = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    Write-Json (Join-Path $backup 'backup.json') ([ordered]@{
        kind = 'hoplite-art'; at = $now; holds = 'The complete verified previous preview install and installed.json';
        replacedRecord = $previous; artOnly = $true
    })
    $updated = $previous
    $updated.installedAt = $now
    $updated.backup = $backup.Substring($repo.Length + 1)
    $updated.replacedEarlierInstall = $true
    $updated.files = $newFiles
    $updated.config.sha256 = $configHash
    $summary = $hopliteSummaries[0]
    $summary.frames = [int]$newAtlas.Manifest.normal
    $summary.inBetweens = [int]$newAtlas.Manifest.alternate
    $summary.pages = @($newAtlas.Manifest.pages).Count
    $summary.source = $newAtlas.Manifest.source
    $summary.framesFrom = $newAtlas.Manifest.framesFrom
    $summary.replacements = $(if ($newAtlas.Manifest.replacements) { @($newAtlas.Manifest.replacements) } else { @() })
    $updated.validation.build = 'carried from verified previous install; DLL SHA-256 unchanged'
    $updated.validation.offlineChecks = 'Hoplite atlas hashes, dimensions, table and slot coverage passed'
    $updated.validation.otherFilesCompared = $after.Count
    $updated.validation.otherFilesChanged = @()
    $updated | Add-Member -NotePropertyName assetOnlyCorrection -NotePropertyValue 'Hoplite main atlas only; all non-art files retained from verified previous install.' -Force
    $updated | Add-Member -NotePropertyName artSourceDirectory -NotePropertyValue $AtlasPath -Force
    Write-Json $receiptTmp $updated
    Move-Item -LiteralPath $receiptTmp -Destination $RecordPath -Force
    Write-Host "Installed Hoplite art only; prior complete install and receipt backed up at $backup. The game was not started."
}
catch {
    $failure = $_.Exception.Message
    if ($wasMoved) {
        if (Test-Path -LiteralPath $paths.Target) {
            $failed = Join-Path $backup 'failed\ByzantinePreview'
            New-Item -ItemType Directory -Path (Split-Path $failed -Parent) -Force | Out-Null
            Move-Item -LiteralPath $paths.Target -Destination $failed
        }
        Move-Item -LiteralPath $moved -Destination $paths.Target
        Copy-Item -LiteralPath $oldReceiptBackup -Destination $RecordPath -Force
    }
    throw "Art-only install failed and the previous install was restored: $failure"
}
finally {
    if (Test-Path -LiteralPath $receiptTmp) { Remove-Item -LiteralPath $receiptTmp }
}

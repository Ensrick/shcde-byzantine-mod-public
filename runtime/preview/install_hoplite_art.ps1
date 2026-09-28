<#
.SYNOPSIS
    Replaces the installed Hoplite main atlas, optionally with alert, rest, and dig, for art QA.

.DESCRIPTION
    Requires a verified existing ByzantinePreview install and a complete Hoplite body_pikeman
    atlas. Optional -AlertAtlasPath, -RestAtlasPath, and -DigAtlasPath stage private tracks in
    the same atomic swap. Verifies every installed file against installed.json, validates all
    candidate manifests, PNG pairs and frames.tsv, and requires exact carrier slot coverage.
    The entire old plugin folder and receipt are backed up before the swap. The DLL, audio,
    config and all other files are carried from the old install and verified byte-for-byte.
    Never starts the game.
    -DryRun performs all read-only preflight checks without making a backup or writing any file.
    -OnlyRest -RestAtlasPath <folder> -RuntimeDllPath <dll> -AllowRestExpansion is a
    deliberately narrow exception for the 32-to-256 directional rest upgrade or a later
    DLL-only refresh using a byte-identical installed 256-frame atlas. It replaces only
    body_pikeman_rest and ByzantinePreview.dll, retaining every other installed file.
    -OnlyRestArt -RestAtlasPath <folder> updates just the complete 256-frame rest atlas;
    the installed DLL, main/alert/dig art and every other file remain byte-identical.

.PARAMETER AtlasPath
    Complete Hoplite body_pikeman candidate folder; defaults to out\units\Hoplite\body_pikeman.

.PARAMETER AlertAtlasPath
    Optional complete body_pikeman_alert candidate folder. When supplied, both atlases are
    validated and replaced together; when omitted, the installed alert atlas is retained.

.PARAMETER RestAtlasPath
    Optional complete 32-frame body_pikeman_rest candidate folder.

.PARAMETER DigAtlasPath
    Optional complete 120-frame body_pikeman_dig candidate folder.

.PARAMETER OnlyRest
    Select only the Hoplite rest atlas. Requires -RestAtlasPath, -RuntimeDllPath and
    -AllowRestExpansion; forbids main, alert and dig candidates.

.PARAMETER OnlyRestArt
    Update only a complete 256-frame rest atlas. Requires -RestAtlasPath; forbids DLL
    changes, expansion and all other atlas candidates.

.PARAMETER RuntimeDllPath
    Release-built ByzantinePreview.dll compiled for the 256-frame directional rest route.

.PARAMETER AllowRestExpansion
    Explicitly permit a private rest 32-to-256 upgrade, or a DLL refresh with byte-identical
    256-frame rest art. This never permits changing already-installed 256-frame art.

.EXAMPLE
    pwsh -NoProfile -File runtime\preview\install_hoplite_art.ps1 -AlertAtlasPath C:\candidate\body_pikeman_alert -DryRun

.EXAMPLE
    pwsh -NoProfile -File runtime\preview\install_hoplite_art.ps1
#>
[CmdletBinding()]
param(
    [string]$GamePath,
    [string]$AtlasPath,
    [string]$AlertAtlasPath,
    [string]$RestAtlasPath,
    [string]$DigAtlasPath,
    [switch]$OnlyRest,
    [switch]$OnlyRestArt,
    [string]$RuntimeDllPath,
    [switch]$AllowRestExpansion,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
if ($OnlyRest -and $OnlyRestArt) { throw 'OnlyRest and OnlyRestArt are mutually exclusive.' }
if ($OnlyRestArt) {
    if ($AtlasPath -or $AlertAtlasPath -or $DigAtlasPath -or -not $RestAtlasPath -or
        $RuntimeDllPath -or $AllowRestExpansion) {
        throw 'OnlyRestArt requires RestAtlasPath and forbids a DLL, expansion, or other atlas paths.'
    }
} elseif ($OnlyRest) {
    if ($AtlasPath -or $AlertAtlasPath -or $DigAtlasPath -or -not $RestAtlasPath -or
        -not $RuntimeDllPath -or -not $AllowRestExpansion) {
        throw 'OnlyRest requires RestAtlasPath, RuntimeDllPath and AllowRestExpansion, and forbids other atlas paths.'
    }
} elseif ($RuntimeDllPath -or $AllowRestExpansion) {
    throw 'RuntimeDllPath and AllowRestExpansion are valid only with OnlyRest.'
}
if (-not $OnlyRest -and -not $OnlyRestArt -and -not $AtlasPath) {
    $AtlasPath = Join-Path $PSScriptRoot 'out\units\Hoplite\body_pikeman'
}
if ($AtlasPath) { $AtlasPath = [IO.Path]::GetFullPath($AtlasPath).TrimEnd('\') }
if ($AlertAtlasPath) { $AlertAtlasPath = [IO.Path]::GetFullPath($AlertAtlasPath).TrimEnd('\') }
if ($RestAtlasPath) { $RestAtlasPath = [IO.Path]::GetFullPath($RestAtlasPath).TrimEnd('\') }
if ($DigAtlasPath) { $DigAtlasPath = [IO.Path]::GetFullPath($DigAtlasPath).TrimEnd('\') }
if ($RuntimeDllPath) { $RuntimeDllPath = [IO.Path]::GetFullPath($RuntimeDllPath) }
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$culture = [Globalization.CultureInfo]::InvariantCulture

function Assert-EqualHash([string]$path, [string]$expected) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or
        -not [string]::Equals((Get-Sha $path), $expected, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Missing file or SHA-256 mismatch: $path"
    }
}

function Test-KnownGeneratedConfigRewrite([string]$path, [string]$recordedHash) {
    # BepInEx appends newly bound default sections on the next game launch. Accept only
    # these exact generated blocks and only when removing them reconstructs the prior
    # recorded file byte-for-byte. Never normalize a user's value or arbitrary edit.
    $bytes = [IO.File]::ReadAllBytes($path)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191) {
        return [pscustomobject]@{ Accepted = $false; Sections = @() }
    }
    $utf8 = [Text.UTF8Encoding]::new($false, $true)
    $raw = $utf8.GetString($bytes)
    $expected = @{
        Hoplite = (@(
            '[Hoplite]', '',
            '## Read-only 180-second TSV trace of exact Hoplites and stock Pikemen, Archers and Crossbowmen. No jog or speed change. Off by default.',
            '# Setting type: Boolean', '# Default value: false', 'MovementTrace = false', '',
            "## Off (default), Trace (native callbacks forward unchanged), or Enabled (experimental single-player exact-Hoplite ladder climb; requires the complete private climb atlas). Takes effect next game start.",
            '# Setting type: String', '# Default value: Off', 'LadderMode = Off', '', ''
        ) -join "`n")
        Editor = (@(
            '[Editor]', '',
            "## Enable the native Byzantine menu's additional stock/Byzantine Cheer callback. Off preserves that menu's Hoplite/Pikeman-only action; the existing small developer Cheer button is unchanged. Takes effect next game start.",
            '# Setting type: Boolean', '# Default value: false', 'BroadCheer = false', '', ''
        ) -join "`n")
    }
    foreach ($names in @(@('Hoplite'), @('Editor'), @('Hoplite', 'Editor'))) {
        $prior = $raw
        $valid = $true
        foreach ($name in $names) {
            $matches = [regex]::Matches($prior, "(?ms)^\[$name\]\r?\n.*?(?=^\[[^\]]+\]|\z)")
            if ($matches.Count -ne 1 -or
                $matches[0].Value.Replace("`r`n", "`n") -cne $expected[$name]) {
                $valid = $false
                break
            }
            $prior = $prior.Remove($matches[0].Index, $matches[0].Length)
        }
        if (-not $valid) { continue }
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $reconstructed = [BitConverter]::ToString($sha.ComputeHash($utf8.GetBytes($prior))).Replace('-', '') }
        finally { $sha.Dispose() }
        if ([string]::Equals($reconstructed, $recordedHash, [StringComparison]::OrdinalIgnoreCase)) {
            return [pscustomobject]@{ Accepted = $true; Sections = $names }
        }
    }
    [pscustomobject]@{ Accepted = $false; Sections = @() }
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

function Read-Atlas([string]$folder, [string]$track) {
    if (-not (Test-Path -LiteralPath $folder -PathType Container)) { throw "Atlas folder is missing: $folder" }
    $manifestPath = Join-Path $folder 'manifest.json'
    $tablePath = Join-Path $folder 'frames.tsv'
    $m = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if ($m.schema -cne 'byzantine_preview_assets/1' -or $m.unit -cne 'Hoplite' -or
        $m.file -cne $track) { throw "Not a Hoplite $track atlas: $manifestPath" }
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
        [pscustomobject]@{ path = "units\Hoplite\$track\$_"; source = $source; sha256 = Get-Sha $source;
            bytes = (Get-Item -LiteralPath $source).Length }
    })
    [pscustomobject]@{ Manifest = $m; Slots = $slots; Files = $files }
}

if (-not $DryRun) { Assert-GameClosed }
$paths = Get-PreviewPaths $GamePath
foreach ($candidatePath in @($AtlasPath, $AlertAtlasPath, $RestAtlasPath, $DigAtlasPath)) {
    if (-not $candidatePath) { continue }
    if ($candidatePath.StartsWith($paths.Target + '\', [StringComparison]::OrdinalIgnoreCase) -or
        [string]::Equals($candidatePath, $paths.Target, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Candidate atlases must be outside the installed plugin folder.'
    }
}
if ($RuntimeDllPath) {
    if (-not (Test-Path -LiteralPath $RuntimeDllPath -PathType Leaf) -or
        $RuntimeDllPath.StartsWith($paths.Target + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'The candidate DLL must be a file outside the installed plugin folder.'
    }
    if ([Reflection.AssemblyName]::GetAssemblyName($RuntimeDllPath).Name -cne 'ByzantinePreview') {
        throw 'The candidate DLL is not the ByzantinePreview assembly.'
    }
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
$candidates = @()
if (-not $OnlyRest -and -not $OnlyRestArt) {
    $candidates += [pscustomobject]@{ Track = 'body_pikeman'; Folder = $AtlasPath }
}
if ($AlertAtlasPath) {
    $candidates += [pscustomobject]@{ Track = 'body_pikeman_alert'; Folder = $AlertAtlasPath }
}
if ($RestAtlasPath) {
    $candidates += [pscustomobject]@{ Track = 'body_pikeman_rest'; Folder = $RestAtlasPath }
}
if ($DigAtlasPath) {
    $candidates += [pscustomobject]@{ Track = 'body_pikeman_dig'; Folder = $DigAtlasPath }
}
$artPlans = @()
foreach ($candidate in $candidates) {
    $track = $candidate.Track
    $prefix = "units\Hoplite\$track\"
    $oldFolder = Join-Path $paths.Target "units\Hoplite\$track"
    $oldAtlas = if (Test-Path -LiteralPath $oldFolder -PathType Container) {
        Read-Atlas $oldFolder $track
    } else { $null }
    $newAtlas = Read-Atlas $candidate.Folder $track
    $summaries = @($previous.units | Where-Object { $_.unit -ceq 'Hoplite' -and $_.file -ceq $track })
    if ($summaries.Count -gt 1 -or (($null -eq $oldAtlas) -ne ($summaries.Count -eq 0))) {
        throw "Installed Hoplite $track folder and receipt summary disagree."
    }
    if ($null -ne $oldAtlas) {
        if ($OnlyRestArt -and $track -ceq 'body_pikeman_rest') {
            if ([int]$oldAtlas.Manifest.normal -ne 256 -or [int]$oldAtlas.Manifest.alternate -ne 0 -or
                $oldAtlas.Slots.Count -ne 256 -or [int]$newAtlas.Manifest.normal -ne 256 -or
                [int]$newAtlas.Manifest.alternate -ne 0 -or $newAtlas.Slots.Count -ne 256) {
                throw 'OnlyRestArt requires complete installed and candidate 256-frame rest atlases.'
            }
            for ($slot = 0; $slot -lt 256; $slot++) {
                if (-not $oldAtlas.Slots.Contains("$slot/0") -or -not $newAtlas.Slots.Contains("$slot/0")) {
                    throw "OnlyRestArt requires the same normal rest slot $slot/0."
                }
            }
        } elseif ($OnlyRest -and $track -ceq 'body_pikeman_rest') {
            if ([int]$newAtlas.Manifest.normal -ne 256 -or [int]$newAtlas.Manifest.alternate -ne 0 -or
                $newAtlas.Slots.Count -ne 256) {
                throw 'OnlyRest requires a complete 256-frame candidate atlas.'
            }
            for ($slot = 0; $slot -lt 256; $slot++) {
                if (-not $newAtlas.Slots.Contains("$slot/0")) { throw "Directional rest lacks slot $slot/0." }
            }
            if ([int]$oldAtlas.Manifest.normal -eq 32 -and [int]$oldAtlas.Manifest.alternate -eq 0 -and
                $oldAtlas.Slots.Count -eq 32) {
                for ($slot = 0; $slot -lt 32; $slot++) {
                    if (-not $oldAtlas.Slots.Contains("$slot/0")) { throw "Installed rest lacks slot $slot/0." }
                }
            } elseif ([int]$oldAtlas.Manifest.normal -eq 256 -and [int]$oldAtlas.Manifest.alternate -eq 0 -and
                $oldAtlas.Slots.Count -eq 256) {
                for ($slot = 0; $slot -lt 256; $slot++) {
                    if (-not $oldAtlas.Slots.Contains("$slot/0")) { throw "Installed rest lacks slot $slot/0." }
                }
                # A later runtime fix may retain the approved art, but it may not silently
                # replace any of the already-installed 256-frame sprites or metadata.
                if ($oldAtlas.Files.Count -ne $newAtlas.Files.Count) {
                    throw 'DLL-only refresh requires byte-identical installed rest art.'
                }
                foreach ($oldFile in $oldAtlas.Files) {
                    if (@($newAtlas.Files | Where-Object {
                        $_.path -ceq $oldFile.path -and $_.sha256 -ceq $oldFile.sha256 -and
                        [long]$_.bytes -eq [long]$oldFile.bytes
                    }).Count -ne 1) {
                        throw "DLL-only refresh changes installed rest art: $($oldFile.path)"
                    }
                }
            } else {
                throw 'OnlyRest requires an installed complete 32- or 256-frame rest atlas.'
            }
        } elseif ($oldAtlas.Slots.Count -ne $newAtlas.Slots.Count -or
            @($oldAtlas.Slots | Where-Object { -not $newAtlas.Slots.Contains($_) }).Count -gt 0) {
            throw "The $track candidate changes carrier slot coverage; use the full installer after reviewing the runtime route."
        }
    } elseif ($track -cin @('body_pikeman_rest', 'body_pikeman_dig')) {
        $expectedCount = if ($track -ceq 'body_pikeman_rest') { 32 } else { 120 }
        if ([int]$newAtlas.Manifest.normal -ne $expectedCount -or
            [int]$newAtlas.Manifest.alternate -ne 0 -or
            $newAtlas.Slots.Count -ne $expectedCount) {
            throw "New $track must contain exactly $expectedCount normal slots and no alternates."
        }
        for ($slot = 0; $slot -lt $expectedCount; $slot++) {
            if (-not $newAtlas.Slots.Contains("$slot/0")) { throw "New $track is missing slot $slot/0." }
        }
    } else {
        throw "The $track atlas is not installed; use the full installer to add this track."
    }
    $artPlans += [pscustomobject]@{
        Track = $track; Prefix = $prefix; Folder = $candidate.Folder
        Old = $oldAtlas; New = $newAtlas; Summary = $(if ($summaries.Count) { $summaries[0] } else { $null })
    }
}
$mainManifest = if ($OnlyRest -or $OnlyRestArt) {
    $installedMain = Join-Path $paths.Target 'units\Hoplite\body_pikeman\manifest.json'
    if (-not (Test-Path -LiteralPath $installedMain -PathType Leaf)) { throw 'Installed Hoplite main atlas is missing.' }
    Get-Content -LiteralPath $installedMain -Raw | ConvertFrom-Json
} else { $artPlans[0].New.Manifest }
foreach ($track in @('body_pikeman_alert', 'body_pikeman_rest', 'body_pikeman_dig')) {
    $replacement = @($artPlans | Where-Object { $_.Track -ceq $track })
    if ($replacement.Count) {
        $trackManifest = $replacement[0].New.Manifest
    } else {
        $trackManifestPath = Join-Path $paths.Target "units\Hoplite\$track\manifest.json"
        if (-not (Test-Path -LiteralPath $trackManifestPath)) { continue }
        $trackManifest = Get-Content -LiteralPath $trackManifestPath -Raw | ConvertFrom-Json
    }
    if ([double]$trackManifest.spriteScale -ne [double]$mainManifest.spriteScale -or
        [double]$trackManifest.teamMaskStrength -ne [double]$mainManifest.teamMaskStrength -or
        [long]$trackManifest.teamMaskRedPixels -le 0) {
        throw "Hoplite $track would not match the main atlas scale/team mask."
    }
}
if (-not (Test-Path -LiteralPath $paths.ConfigFile -PathType Leaf)) { throw 'The installed preview config is missing.' }
$configHash = Get-Sha $paths.ConfigFile
if (-not $previous.config -or $previous.config.path -cne 'BepInEx\config\ByzantinePreview.cfg') {
    throw 'The installed preview config receipt is missing or has an unexpected path.'
}
$configRewrite = [pscustomobject]@{ Accepted = $false; Sections = @() }
if (-not [string]::Equals($configHash, [string]$previous.config.sha256,
    [StringComparison]::OrdinalIgnoreCase)) {
    if ($OnlyRest -or $OnlyRestArt) {
        $configRewrite = Test-KnownGeneratedConfigRewrite $paths.ConfigFile ([string]$previous.config.sha256)
    }
    if (-not $configRewrite.Accepted) {
    throw 'The installed preview config does not match installed.json.'
    }
    Write-Host ("  verified BepInEx default config addition: {0}; existing values reconstruct the prior receipt exactly." -f
        ($configRewrite.Sections -join ', '))
}
$oldDll = @($oldFiles | Where-Object { $_.path -ceq 'ByzantinePreview.dll' })
if ($oldDll.Count -ne 1) { throw 'The current install has no unique recorded DLL.' }
$newDll = if ($OnlyRest) {
    [pscustomobject]@{
        path = 'ByzantinePreview.dll'; source = $RuntimeDllPath
        sha256 = Get-Sha $RuntimeDllPath; bytes = (Get-Item -LiteralPath $RuntimeDllPath).Length
    }
} else { $null }
if ($OnlyRest -and $newDll.sha256 -ceq $oldDll[0].sha256) {
    throw 'Directional rest needs a newly built DLL; candidate matches the installed DLL.'
}
$retained = @($oldFiles | Where-Object {
    $relative = $_.path
    (-not $OnlyRest -or $relative -cne 'ByzantinePreview.dll') -and
    -not @($artPlans | Where-Object { $relative.StartsWith($_.Prefix, [StringComparison]::OrdinalIgnoreCase) }).Count
})
if (-not $OnlyRest -and @($retained | Where-Object { $_.path -ceq 'ByzantinePreview.dll' }).Count -ne 1) {
    throw 'The current install has no recorded DLL to retain.'
}
$newArtFiles = @($artPlans | ForEach-Object { $_.New.Files })
$oldArtFiles = @($artPlans | Where-Object { $null -ne $_.Old } | ForEach-Object { $_.Old.Files })
$newFiles = @($retained | ForEach-Object { [ordered]@{ path = $_.path; sha256 = $_.sha256; bytes = $_.bytes } }) +
    @($newArtFiles | ForEach-Object { [ordered]@{ path = $_.path; sha256 = $_.sha256; bytes = $_.bytes } })
if ($OnlyRest) {
    $newFiles += [ordered]@{ path = $newDll.path; sha256 = $newDll.sha256; bytes = $newDll.bytes }
}
$changes = @($newArtFiles | Where-Object {
    $candidateFile = $_
    -not @($oldFiles | Where-Object {
        $_.path -ceq $candidateFile.path -and $_.sha256 -ceq $candidateFile.sha256
    }).Count
})
$removals = @($oldArtFiles | Where-Object {
    $old = $_
    -not @($newArtFiles | Where-Object { $_.path -ceq $old.path }).Count
})
$frameCount = 0
foreach ($artPlan in $artPlans) { $frameCount += $artPlan.New.Slots.Count }
Write-Host ("Hoplite art preflight passed: {0} track(s), {1} frames, {2} atlas files, {3} changed/new files; {4} other files retained." -f
    $artPlans.Count, $frameCount, $newArtFiles.Count, $changes.Count, $retained.Count)
if ($OnlyRest) { Write-Host "  runtime DLL change: $($oldDll[0].sha256) -> $($newDll.sha256)" }
foreach ($file in $changes) { Write-Host ("  art change: {0}" -f $file.path) }
foreach ($file in $removals) { Write-Host ("  old art page removed: {0}" -f $file.path) }
if ($DryRun) { Write-Host 'Dry run only: no backup, install, or receipt was written.'; return }
if (-not $OnlyRest -and $changes.Count -eq 0 -and $oldArtFiles.Count -eq $newArtFiles.Count) {
    Write-Host 'The candidate atlas is already installed; nothing changed.'
    return
}

# Recheck the mutable inputs just before the swap. All later copies come from the verified backup.
Assert-GameClosed
if ((Get-Sha $RecordPath) -ne $receiptHash) {
    throw 'The install receipt changed during preflight.'
}
foreach ($file in $newArtFiles) { Assert-EqualHash $file.source $file.sha256 }
if ($OnlyRest) { Assert-EqualHash $newDll.source $newDll.sha256 }
foreach ($entry in $oldFiles) { Assert-EqualHash (Join-Path $paths.Target $entry.path) $entry.sha256 }
$before = Get-OthersFingerprint $paths
$backup = New-BackupFolder $(if ($OnlyRest) { 'hoplite-rest-runtime' } elseif ($OnlyRestArt) {
    'hoplite-rest-art'
} else { 'hoplite-art' })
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
    foreach ($file in $newArtFiles) {
        $destination = Join-Path $paths.Target $file.path
        New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
        Copy-Item -LiteralPath $file.source -Destination $destination
    }
    if ($OnlyRest) {
        Copy-Item -LiteralPath $newDll.source -Destination (Join-Path $paths.Target $newDll.path)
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
        kind = $(if ($OnlyRest) { 'hoplite-rest-runtime' } elseif ($OnlyRestArt) {
            'hoplite-rest-art'
        } else { 'hoplite-art' });
        at = $now; holds = 'The complete verified previous preview install and installed.json';
        replacedRecord = $previous; artOnly = (-not $OnlyRest)
    })
    $updated = $previous
    $updated.installedAt = $now
    $updated.backup = $backup.Substring($repo.Length + 1)
    $updated.replacedEarlierInstall = $true
    $updated.files = $newFiles
    $updated.config.sha256 = $configHash
    if ($configRewrite.Accepted) {
        $updated | Add-Member -NotePropertyName configDefaultAddition -NotePropertyValue (
            'BepInEx added only these default sections after last launch: {0}; pre-addition bytes match prior receipt SHA-256.' -f
            ($configRewrite.Sections -join ', ')) -Force
    }
    foreach ($artPlan in $artPlans) {
        $summary = $artPlan.Summary
        if ($null -eq $summary) {
            $summary = [pscustomobject]@{
                unit = 'Hoplite'; file = $artPlan.Track; frames = 0; inBetweens = 0; pages = 0
                source = $null; framesFrom = $null; replacements = $null
            }
            $updated.units = @($updated.units) + @($summary)
        }
        $manifest = $artPlan.New.Manifest
        $summary.frames = [int]$manifest.normal
        $summary.inBetweens = [int]$manifest.alternate
        $summary.pages = @($manifest.pages).Count
        $summary.source = $manifest.source
        $summary.framesFrom = $manifest.framesFrom
        $summary.replacements = $(if ($manifest.replacements) { @($manifest.replacements) } else { @() })
    }
    $updated.validation.build = $(if ($OnlyRest) {
        "candidate ByzantinePreview.dll SHA-256 $($newDll.sha256); build/tests must be checked before deployment"
    } else { 'carried from verified previous install; DLL SHA-256 unchanged' })
    $updated.validation.offlineChecks = $(if ($OnlyRest) {
        '256 directional rest slots, candidate DLL identity/hash, atlas hashes/dimensions/team mask, and installed inventory passed'
    } else { 'Hoplite candidate atlas hashes, dimensions, table, scale/team mask and per-track slot coverage passed' })
    $updated.validation.otherFilesCompared = $after.Count
    $updated.validation.otherFilesChanged = @()
    if ($OnlyRest) {
        # The previous receipt may describe an earlier art-only correction. It no longer
        # describes this install once the DLL has changed.
        [void]$updated.PSObject.Properties.Remove('assetOnlyCorrection')
        $scope = if ($changes.Count -eq 0 -and $removals.Count -eq 0) {
            'ByzantinePreview.dll only; approved 256-frame Hoplite rest and all other files retained byte-for-byte.'
        } else {
            'Hoplite directional rest atlas plus ByzantinePreview.dll only; all other files retained byte-for-byte.'
        }
        $updated | Add-Member -NotePropertyName runtimeArtCorrection -NotePropertyValue $scope -Force
        $updated | Add-Member -NotePropertyName runtimeDllSource -NotePropertyValue $RuntimeDllPath -Force
        $updated | Add-Member -NotePropertyName runtimeDllSha256 -NotePropertyValue $newDll.sha256 -Force
    } elseif ($OnlyRestArt) {
        [void]$updated.PSObject.Properties.Remove('runtimeArtCorrection')
        $updated | Add-Member -NotePropertyName assetOnlyCorrection -NotePropertyValue (
            'Hoplite 256-frame rest atlas only; DLL, main/alert/dig and all other files retained byte-for-byte.') -Force
    } else {
        $updated | Add-Member -NotePropertyName assetOnlyCorrection -NotePropertyValue (
            'Hoplite {0} atlas only; all other files retained from verified previous install.' -f
            (($artPlans | ForEach-Object { $_.Track }) -join ' + ')) -Force
        $updated | Add-Member -NotePropertyName artSourceDirectory -NotePropertyValue $AtlasPath -Force
    }
    if ($AlertAtlasPath) {
        $updated | Add-Member -NotePropertyName alertArtSourceDirectory -NotePropertyValue $AlertAtlasPath -Force
    }
    if ($RestAtlasPath) {
        $updated | Add-Member -NotePropertyName restArtSourceDirectory -NotePropertyValue $RestAtlasPath -Force
    }
    if ($DigAtlasPath) {
        $updated | Add-Member -NotePropertyName digArtSourceDirectory -NotePropertyValue $DigAtlasPath -Force
    }
    Write-Json $receiptTmp $updated
    Move-Item -LiteralPath $receiptTmp -Destination $RecordPath -Force
    if ($OnlyRest) {
        $label = if ($changes.Count -eq 0 -and $removals.Count -eq 0) { 'runtime DLL only' } else { 'Hoplite directional rest and runtime DLL' }
        Write-Host "Installed $label; prior complete install and receipt backed up at $backup. The game was not started."
    } elseif ($OnlyRestArt) {
        Write-Host "Installed Hoplite rest art only; runtime DLL and all other files retained. Prior complete install and receipt backed up at $backup. The game was not started."
    } else {
        Write-Host "Installed Hoplite art only; prior complete install and receipt backed up at $backup. The game was not started."
    }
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

<#
.SYNOPSIS
    Installs one completed ByzantineUnits identity atlas for in-game art QA.

.DESCRIPTION
    Keeps the installed DLL, other units, editor icons, audio and config byte-identical.
    Checks the entire installed file inventory against installed.json, the candidate atlas
    against its manifest and source record, and its carrier slots against the installed
    atlas. Backs up the old atlas and receipt. Never starts the game. -DryRun is read-only.
    This deliberately installs one atlas at a time so each visual change can be reviewed.

.EXAMPLE
    pwsh -File runtime/units/install_unit_art.ps1 -Unit Vanguard -AtlasPath C:\candidate\body_skirmisher -DryRun

.EXAMPLE
    pwsh -File runtime/units/install_unit_art.ps1 -Unit Varangian -Loadout danish_axe -AtlasPath C:\candidate\body_swordsman

.EXAMPLE
    pwsh -File runtime/units/install_unit_art.ps1 -Unit IconBearer -AtlasPath runtime/preview/out/identity_units/IconBearer/body_bedouin_healer -DryRun

.NOTES
    A Sentinel candidate is either a surgical jog-only repack of the installed atlas (framesFrom
    names "atlas") or a full identity build, which is checked like the other units against its
    sources.json. The Icon Bearer shows no third-party gear, so its source record may list none.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [ValidateSet('Vanguard', 'Varangian', 'Sentinel', 'IconBearer', 'FireSiphoner')] [string]$Unit,
    [ValidateSet('danish_axe', 'sword_shield', 'one_hand_axe')] [string]$Loadout,
    [Parameter(Mandatory)] [string]$AtlasPath,
    [string]$GamePath,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
if ($Unit -eq 'Varangian' -and -not $Loadout) { throw 'Varangian requires -Loadout.' }
if ($Unit -ne 'Varangian' -and $Loadout) { throw "$Unit does not use -Loadout." }
$atlasName = switch ($Unit) {
    Vanguard { 'body_skirmisher' } Varangian { 'body_swordsman' } Sentinel { 'body_archer' } IconBearer { 'body_bedouin_healer' }
    FireSiphoner { 'body_arab_grenadier' }
}
$unitFolder = if ($Loadout) { "Varangian\$Loadout" } else { $Unit }
$atlasRelative = "units\$unitFolder\$atlasName"
$AtlasPath = [IO.Path]::GetFullPath($AtlasPath).TrimEnd('\')
$paths = Get-UnitsPaths $GamePath
$target = Join-Path $paths.Target $atlasRelative
if ($AtlasPath.StartsWith($paths.Target + '\', [StringComparison]::OrdinalIgnoreCase) -or
    [string]::Equals($AtlasPath, $paths.Target, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'The candidate must be outside the installed plugin.'
}

function Assert-Hash([string]$path, [string]$expected) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or
        -not [string]::Equals((Get-Sha $path), $expected, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Missing file or SHA-256 mismatch: $path"
    }
}
function Get-PngSize([string]$path) {
    $stream = [IO.File]::OpenRead($path)
    try {
        $b = New-Object byte[] 24
        if ($stream.Read($b, 0, 24) -ne 24 -or
            ($b[0..7] -join ',') -cne '137,80,78,71,13,10,26,10' -or
            ($b[12..15] -join ',') -cne '73,72,68,82') {
            throw "Invalid PNG header: $path"
        }
        $w = [long]$b[16] * 16777216 + [long]$b[17] * 65536 + [long]$b[18] * 256 + $b[19]
        $h = [long]$b[20] * 16777216 + [long]$b[21] * 65536 + [long]$b[22] * 256 + $b[23]
        Add-Type -AssemblyName System.Drawing
        $bitmap = [System.Drawing.Bitmap]::new($path)
        try {
            if ($bitmap.Width -ne $w -or $bitmap.Height -ne $h) { throw "PNG size mismatch: $path" }
            [void]$bitmap.GetPixel([int]($w - 1), [int]($h - 1))
        }
        finally { $bitmap.Dispose() }
        [pscustomobject]@{ Width = $w; Height = $h }
    }
    finally { $stream.Dispose() }
}
function Read-Atlas([string]$folder) {
    if (-not (Test-Path -LiteralPath $folder -PathType Container)) { throw "Atlas is missing: $folder" }
    $mp = Join-Path $folder 'manifest.json'
    $tp = Join-Path $folder 'frames.tsv'
    $m = Get-Content -LiteralPath $mp -Raw | ConvertFrom-Json
    $expectedUnit = if ($Loadout) { "Varangian/$Loadout" } else { $Unit }
    if ($m.schema -cne 'byzantine_preview_assets/1' -or $m.unit -cne $expectedUnit -or
        $m.file -cne $atlasName -or @($m.pages).Count -lt 1 -or
        [int]$m.frames -ne ([int]$m.normal + [int]$m.alternate) -or
        [int]$m.normal -lt 1 -or [int]$m.alternate -lt 0) {
        throw "Wrong or incomplete $Unit manifest: $mp"
    }
    Assert-Hash $tp $m.framesSha256
    $expected = New-Object System.Collections.Generic.HashSet[string]([StringComparer]::OrdinalIgnoreCase)
    [void]$expected.Add('manifest.json'); [void]$expected.Add('frames.tsv')
    for ($i = 0; $i -lt @($m.pages).Count; $i++) {
        $p = $m.pages[$i]
        if ($p.name -cne "page$i.png" -or $p.mask -cne "page${i}_m.png" -or
            [int]$p.width -lt 1 -or [int]$p.height -lt 1 -or
            [int]$p.width -gt 4096 -or [int]$p.height -gt 4096) {
            throw "Invalid page naming/dimensions in $mp"
        }
        [void]$expected.Add($p.name); [void]$expected.Add($p.mask)
        $colourPath = Join-Path $folder $p.name
        $maskPath = Join-Path $folder $p.mask
        Assert-Hash $colourPath $p.sha256
        Assert-Hash $maskPath $p.maskSha256
        $colourSize = Get-PngSize $colourPath
        $maskSize = Get-PngSize $maskPath
        if ($colourSize.Width -ne [int]$p.width -or $colourSize.Height -ne [int]$p.height -or
            $maskSize.Width -ne [int]$p.width -or $maskSize.Height -ne [int]$p.height) {
            throw "PNG sizes do not match manifest page ${i}: $folder"
        }
    }
    # build_identity.ps1 writes coverage.json beside the package. It is a build
    # report, not a runtime atlas file, so validate its presence but don't ship it.
    $coveragePath = Join-Path $folder 'coverage.json'
    $coverage = $null
    if (Test-Path -LiteralPath $coveragePath -PathType Leaf) {
        $coverage = Get-Content -LiteralPath $coveragePath -Raw | ConvertFrom-Json
        if ($coverage.schema -cne 'byzantine_identity_coverage/1' -or
            $coverage.unit -cne $expectedUnit -or -not $coverage.complete -or
            [int]$coverage.frames -ne [int]$m.frames -or
            @($coverage.partial).Count -gt 0 -or @($coverage.missing).Count -gt 0 -or
            $coverage.framesSha256 -cne $m.framesSha256) {
            throw "Candidate coverage report is incomplete: $coveragePath"
        }
    }
    $allFiles = @(Get-ChildItem -LiteralPath $folder -File -Force)
    $files = @($allFiles | Where-Object { $_.Name -ne 'coverage.json' })
    if ($files.Count -ne $expected.Count -or
        @($files | Where-Object { -not $expected.Contains($_.Name) }).Count -gt 0 -or
        @(Get-ChildItem -LiteralPath $folder -Directory -Force).Count -gt 0) {
        throw "Atlas contains missing or unexpected files: $folder"
    }
    $lines = [IO.File]::ReadAllLines($tp)
    if ($lines[0] -cne "slot`talt`tpage`tx`ty`tw`th`tpivot_x`tpivot_y`tppu") {
        throw "Invalid frames.tsv header: $tp"
    }
    $slots = New-Object System.Collections.Generic.HashSet[string]([StringComparer]::Ordinal)
    $normal = 0; $alternate = 0
    for ($i = 1; $i -lt $lines.Length; $i++) {
        if (-not $lines[$i]) { continue }
        $f = $lines[$i].Split("`t")
        if ($f.Count -ne 10) { throw "Invalid frames.tsv columns at row $($i + 1)" }
        $v = @()
        for ($j = 0; $j -le 6; $j++) {
            $parsed = 0
            if (-not [int]::TryParse($f[$j], [ref]$parsed)) { throw "Noninteger frames.tsv value at row $($i + 1)" }
            $v += $parsed
        }
        $slot, $alt, $page, $x, $y, $w, $h = $v
        $maxSlot = switch ($Unit) { Vanguard { 3195 } Varangian { 1087 } Sentinel { 1751 } IconBearer { 1599 } FireSiphoner { 3367 } }
        if ($slot -lt 0 -or $slot -gt $maxSlot -or
            $alt -notin @(0, 1) -or $page -lt 0 -or $page -ge @($m.pages).Count -or
            $x -lt 0 -or $y -lt 0 -or $w -lt 1 -or $h -lt 1 -or
            $x + $w -gt [int]$m.pages[$page].width -or
            $y + $h -gt [int]$m.pages[$page].height) {
            throw "Invalid frames.tsv slot or rectangle at row $($i + 1)"
        }
        foreach ($j in 7..9) {
            $parsed = 0.0
            if (-not [double]::TryParse($f[$j], [Globalization.NumberStyles]::Float,
                    [Globalization.CultureInfo]::InvariantCulture, [ref]$parsed) -or
                [double]::IsNaN($parsed) -or [double]::IsInfinity($parsed) -or
                ($j -eq 9 -and $parsed -le 0)) {
                throw "Invalid frames.tsv pivot or PPU at row $($i + 1)"
            }
        }
        if (-not $slots.Add("$slot/$alt")) { throw "Duplicate frames.tsv slot $slot/$alt" }
        if ($alt -eq 0) { $normal++ } else { $alternate++ }
    }
    if ($normal -ne [int]$m.normal -or $alternate -ne [int]$m.alternate) {
        throw "Manifest and table frame counts differ in $folder"
    }
    [pscustomobject]@{ Manifest = $m; Slots = $slots; Files = $files; Coverage = $coverage }
}

if (-not $DryRun) { Assert-GameClosed }
$record = Read-Record
if (-not $record -or -not $record.installed -or
    $record.schema -cne 'byzantine_units_installed/1' -or
    $record.pluginFolder -cne 'BepInEx\plugins\ByzantineUnits' -or
    -not [string]::Equals([IO.Path]::GetFullPath($record.game).TrimEnd('\'), $paths.Game,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw 'installed.json does not describe an installed ByzantineUnits plugin in this game.'
}
$receiptSha = Get-Sha $RecordPath
$known = New-Object System.Collections.Generic.HashSet[string]([StringComparer]::OrdinalIgnoreCase)
foreach ($entry in @($record.files)) {
    $rel = [string]$entry.path
    if (-not $rel -or [IO.Path]::IsPathRooted($rel) -or
        $rel -match '(^|[\\/])\.\.([\\/]|$)' -or -not $known.Add($rel)) {
        throw "Invalid or duplicate receipt path: $rel"
    }
    $file = Join-Path $paths.Target $rel
    Assert-Hash $file $entry.sha256
    if ((Get-Item -LiteralPath $file).Length -ne [long]$entry.bytes) {
        throw "Installed size differs from receipt: $rel"
    }
}
$actual = @(Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force)
if ($actual.Count -ne $known.Count -or
    @($actual | Where-Object { -not $known.Contains($_.FullName.Substring($paths.Target.Length + 1)) }).Count -gt 0) {
    throw 'Installed plugin has unrecorded or missing files.'
}
$old = Read-Atlas $target
$new = Read-Atlas $AtlasPath
# A jog-only Sentinel repack takes its other frames from the installed atlas; a full build does not.
$sentinelJogOnly = $Unit -eq 'Sentinel' -and $null -ne $new.Manifest.framesFrom -and
    $null -ne $new.Manifest.framesFrom.PSObject.Properties['atlas']
if (-not $sentinelJogOnly -and -not $new.Coverage) { throw 'Candidate lacks a complete coverage.json report.' }
$oldMissing = @($old.Slots | Where-Object { -not $new.Slots.Contains($_) })
if ($oldMissing.Count -gt 0 -or
    ($Unit -in @('Varangian', 'Sentinel', 'IconBearer') -and $old.Slots.Count -ne $new.Slots.Count) -or
    ($Unit -eq 'Vanguard' -and $new.Slots.Count -notin @($old.Slots.Count, 3544))) {
    throw "Carrier slot coverage changed unexpectedly ($($old.Slots.Count) -> $($new.Slots.Count))."
}
if ($Unit -eq 'Vanguard' -and $new.Slots.Count -eq 3544) {
    # The 16-phase spin fills only half of its reserved 256-slot block.
    # The two 32-phase sword clips fill their blocks completely.
    foreach ($s in @(2428..2555) + @(2684..3195)) {
        if (-not $new.Slots.Contains("$s/0")) { throw "Missing Vanguard private idle slot $s" }
    }
    if ([version]$record.version -lt [version]'0.1.23') {
        throw 'Vanguard private idle clips require ByzantineUnits 0.1.23 or newer.'
    }
    if (@($new.Coverage.clips | Where-Object { $_.status -cne 'complete' }).Count -ne 0 -or
        @($new.Coverage.clips).Count -ne 3) {
        throw 'Vanguard private idle clips lack complete coverage reports.'
    }
}
if ($Unit -eq 'FireSiphoner') {
    if ($new.Slots.Count -ne 3496 -or @($new.Coverage.clips).Count -ne 8 -or
        @($new.Coverage.clips | Where-Object { $_.status -cne 'complete' }).Count -gt 0) {
        throw 'Fire Siphoner requires the complete native atlas and all eight private banks (3496 frames).'
    }
    foreach ($s in 1256..3367) {
        if (-not $new.Slots.Contains("$s/0")) { throw "Missing Fire Siphoner private slot $s" }
    }
    if (-not $DryRun -and [version]$record.version -lt [version]'0.1.38') {
        throw 'Fire Siphoner private banks require ByzantineUnits 0.1.38; use install_fire_siphoner_assembly.ps1 for the first install.'
    }
}
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$sourceRecordPath = $null
$sourceRecordSha = $null
if ($sentinelJogOnly) {
    # This is a surgical jog-only atlas assembled from the exact installed
    # Sentinel. Prove every non-jog crop, mask, pivot and PPU is unchanged.
    $sources = @($new.Manifest.replacements)
    if ($sources.Count -ne 1 -or $sources[0].group -cne 'run' -or
        [int]$sources[0].frames -ne 256 -or @($sources[0].sources).Count -ne 1 -or
        [int]$new.Manifest.framesFrom.atlas -ne 1623 -or [int]$new.Manifest.framesFrom.run -ne 256) {
        throw 'Sentinel candidate is not a 256-slot jog-only repack.'
    }
    $blend = $sources[0].sources[0]
    $reviewedSource = switch ($blend.source) {
        'art/sentinel/jog_candidate/Sentinel_Actions_Grounded.blend' { 'grounded' }
        'art/sentinel/jog_candidate/Sentinel_Actions_Double_Cadence.blend' { 'double_cadence' }
        default { throw 'Sentinel jog source is not a reviewed action.' }
    }
    Assert-Hash (Join-Path $repo ($blend.source -replace '/', '\')) $blend.sha256
    $index = [string]$new.Manifest.source.index
    $expectedIndex = if ($reviewedSource -eq 'double_cadence') {
        Join-Path $repo 'runtime\preview\out\sentinel_double_candidate\installed_base_index.json'
    } else {
        Join-Path $repo 'art\sentinel\jog_candidate\installed_base_index.json'
    }
    if (-not [string]::Equals([IO.Path]::GetFullPath($index),
            $expectedIndex,
            [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Sentinel candidate names an unexpected base index.'
    }
    Assert-Hash $index $new.Manifest.source.indexSha256
    if ($reviewedSource -eq 'double_cadence') {
        $baseIndex = Get-Content -LiteralPath $index -Raw | ConvertFrom-Json
        if (-not [string]::Equals([IO.Path]::GetFullPath([string]$baseIndex.base), $target,
                [StringComparison]::OrdinalIgnoreCase) -or
            -not [string]::Equals([string]$baseIndex.receiptSha256, $receiptSha,
                [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Sentinel double-cadence candidate was not based on this installed receipt and atlas.'
        }
    }
    $validator = Join-Path $PSScriptRoot 'checks\verify_sentinel_run_only.py'
    $proof = Invoke-Native 'py' @('-3.13', '-B', $validator, $target, $AtlasPath)
    if ($proof.ExitCode -ne 0 -or $proof.Output -notmatch '"non_run_identical": 1623') {
        throw "Sentinel run-only proof failed:`n$($proof.Output)"
    }
    Write-Host "Sentinel run-only proof: $($proof.Output.Trim())"
} else {
    # Full identity builds write sources.json beside the atlas. Check all inputs
    # and prepared gear, so a source edit after rendering fails preflight.
    $sourceRecordPath = Join-Path (Split-Path $AtlasPath -Parent) 'sources.json'
    if (-not (Test-Path -LiteralPath $sourceRecordPath -PathType Leaf)) {
        throw "Missing candidate source record: $sourceRecordPath"
    }
    $sourceRecordSha = Get-Sha $sourceRecordPath
    $sourceRecord = Get-Content -LiteralPath $sourceRecordPath -Raw | ConvertFrom-Json
    if ($sourceRecord.unit -cne $(if ($Loadout) { "Varangian/$Loadout" } else { $Unit }) -or
        $sourceRecord.file -cne $atlasName) {
        throw 'Candidate source record is for another atlas.'
    }
    $sourceBlocks = @($sourceRecord.blocks | Sort-Object)
    $atlasBlocks = @($new.Manifest.framesFrom.PSObject.Properties.Name | Sort-Object)
    if (($sourceBlocks -join '|') -cne ($atlasBlocks -join '|')) {
        throw 'Candidate source record and atlas block list differ.'
    }
    if (@($sourceRecord.inputs.PSObject.Properties).Count -lt 1 -or
        ($Unit -notin @('IconBearer', 'FireSiphoner') -and @($sourceRecord.gear).Count -lt 1)) {
        throw 'Candidate source record must name its input files and prepared gear.'
    }
    foreach ($property in $sourceRecord.inputs.PSObject.Properties) {
        $rel = $property.Name.Replace('/', '\')
        if ([IO.Path]::IsPathRooted($rel) -or $rel -match '(^|[\\/])\.\.([\\/]|$)') {
            throw "Invalid source input path: $rel"
        }
        Assert-Hash (Join-Path $repo $rel) $property.Value.sha256
    }
    foreach ($gear in @($sourceRecord.gear)) {
        $rel = [string]$gear.path
        if ([IO.Path]::IsPathRooted($rel) -or $rel -match '(^|[\\/])\.\.([\\/]|$)') {
            throw "Invalid prepared gear path: $rel"
        }
        Assert-Hash (Join-Path $repo $rel) $gear.sha256
    }
}
$prefix = $atlasRelative + '\'
$oldEntries = @($record.files | Where-Object { $_.path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) })
if ($oldEntries.Count -ne $old.Files.Count) { throw 'Receipt and installed atlas file counts differ.' }
$newEntries = @($new.Files | ForEach-Object {
    [pscustomobject][ordered]@{ path = "$prefix$($_.Name)"; sha256 = Get-Sha $_.FullName; bytes = $_.Length }
})
$different = @($newEntries | Where-Object {
    $entry = $_
    -not @($oldEntries | Where-Object { $_.path -ceq $entry.path -and $_.sha256 -ceq $entry.sha256 }).Count
}).Count
Write-Host "$Unit$(if ($Loadout) { " / $Loadout" }) atlas: $($old.Slots.Count) -> $($new.Slots.Count) slots, $different changed files."
Write-Host "Candidate: $AtlasPath"
if ($sourceRecordPath) { Write-Host "Source record: $sourceRecordPath" }
Write-Host "Preserved: $($known.Count - $oldEntries.Count) other plugin files, config, other plugins."
if ($DryRun) { Write-Host 'DRY RUN: no game, backup or receipt files changed.'; return }
if ($different -eq 0) { throw 'The candidate is byte-identical to the installed atlas.' }
Assert-GameClosed
if ((Get-Sha $RecordPath) -ne $receiptSha) { throw 'Install receipt changed during preflight.' }
if ($sourceRecordPath -and (Get-Sha $sourceRecordPath) -ne $sourceRecordSha) {
    throw 'Candidate source record changed during preflight.'
}
$otherBefore = Get-OthersFingerprint $paths
$configSha = if (Test-Path -LiteralPath $paths.ConfigFile -PathType Leaf) { Get-Sha $paths.ConfigFile } else { $null }
$backup = New-BackupFolder 'unit-art'
$backupAtlas = Join-Path $backup 'previous_atlas'
$stage = Join-Path $backup 'staged_atlas'
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
New-Item -ItemType Directory -Path $stage | Out-Null
foreach ($entry in $newEntries) {
    $name = Split-Path $entry.path -Leaf
    Copy-Item -LiteralPath (Join-Path $AtlasPath $name) -Destination (Join-Path $stage $name)
    Assert-Hash (Join-Path $stage $name) $entry.sha256
}
$wasMoved = $false
try {
    Assert-GameClosed
    Move-Item -LiteralPath $target -Destination $backupAtlas
    $wasMoved = $true
    Move-Item -LiteralPath $stage -Destination $target
    foreach ($entry in $newEntries) { Assert-Hash (Join-Path $paths.Target $entry.path) $entry.sha256 }
    foreach ($entry in @($record.files | Where-Object { -not $_.path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) })) {
        Assert-Hash (Join-Path $paths.Target $entry.path) $entry.sha256
    }
    if ($configSha) { Assert-Hash $paths.ConfigFile $configSha }
    elseif (Test-Path -LiteralPath $paths.ConfigFile) { throw 'The plugin config appeared during the art swap.' }
    $otherAfter = Get-OthersFingerprint $paths
    $external = @(Compare-Fingerprint $otherBefore $otherAfter)
    if ($external.Count) { throw "Other plugin/config files changed: $($external -join '; ')" }
    $record.files = @($record.files | Where-Object { -not $_.path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) }) + $newEntries
    $record.installedAt = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    $record.gameStarted = $false
    $record.backup = $backup
    $record.replacedEarlierInstall = $true
    # @() around the whole if: with exactly one earlier update, the if would unroll it to a single
    # object, and "$history + $update" below would then fail (PSObject has no op_Addition).
    $history = @(if ($record.PSObject.Properties['artUpdates']) { $record.artUpdates | Where-Object { $_ } })
    $update = [pscustomobject][ordered]@{ at = $record.installedAt; unit = $Unit; loadout = $Loadout
        atlas = $atlasRelative; source = $AtlasPath; sourceRecordSha256 = $sourceRecordSha
        candidateManifestSha256 = Get-Sha (Join-Path $AtlasPath 'manifest.json')
        previousReceiptSha256 = $receiptSha; changedFiles = $different; backup = $backup }
    $record | Add-Member -NotePropertyName artUpdates -NotePropertyValue @($history + $update) -Force
    $summaryName = if ($Loadout) { "Varangian ($Loadout)" } else { $Unit }
    $summary = @($record.units | Where-Object { $_.unit -ceq $summaryName -and $_.file -ceq $atlasName })
    if ($summary.Count -eq 1) {
        $summary[0].frames = [int]$new.Manifest.normal
        $summary[0].inBetweens = [int]$new.Manifest.alternate
        $summary[0].from = $AtlasPath
        $summary[0].files = $newEntries.Count
        $summary[0].teamColour = [string]$new.Manifest.teamColour
        $summary[0].megabytes = [math]::Round((($newEntries | Measure-Object -Property bytes -Sum).Sum / 1MB), 1)
        if ($new.Coverage) {
            $summary[0].slots = $(if ($Unit -eq 'Vanguard' -and $new.Slots.Count -eq 3544) {
                'carrier coverage complete; private idle clips in reserved slots 2428-3195'
            } else { 'carrier coverage complete' })
            $summary[0].blocks = (@($new.Coverage.covered) +
                @($new.Coverage.clips | Where-Object { $_.status -ceq 'complete' } | ForEach-Object { $_.clip })) -join '; '
        } elseif ($sentinelJogOnly) {
            $summary[0].blocks = 'Installed carrier coverage retained; only grounded jog slots 128-255 plus alternates changed'
        }
    } else {
        throw "Expected one installed unit summary for $summaryName, found $($summary.Count)."
    }
    $receiptTemp = Join-Path $backup 'new_installed.json'
    Write-Json $receiptTemp $record
    Move-Item -LiteralPath $receiptTemp -Destination $RecordPath -Force
    foreach ($entry in @($record.files)) { Assert-Hash (Join-Path $paths.Target $entry.path) $entry.sha256 }
    Write-Host "INSTALLED: $Unit$(if ($Loadout) { " / $Loadout" }) art only. Backup: $backup"
    Write-Host "Verified $($record.files.Count) installed plugin files; other plugins/config unchanged. The game has not been started."
}
catch {
    $reason = $_
    if ($wasMoved) {
        $failed = Join-Path $backup 'failed_atlas'
        if (Test-Path -LiteralPath $target) { Move-Item -LiteralPath $target -Destination $failed }
        if (Test-Path -LiteralPath $backupAtlas) { Move-Item -LiteralPath $backupAtlas -Destination $target }
        Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    }
    throw "Art install rolled back: $reason"
}

<#
.SYNOPSIS
    Restore the immediately preceding single-unit art atlas without changing other plugin files.

.DESCRIPTION
    Uses the latest backup recorded by install_unit_art.ps1. Requires the current install and
    backup to match their receipts. Refuses while the game is running. Never starts the game.
    -DryRun verifies and prints the plan without writing anything.
#>
[CmdletBinding()]
param([string]$GamePath, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
if (-not $DryRun) { Assert-GameClosed }
$paths = Get-UnitsPaths $GamePath
$current = Read-Record
if (-not $current -or -not $current.installed -or
    $current.schema -cne 'byzantine_units_installed/1' -or
    -not [string]::Equals([IO.Path]::GetFullPath($current.game).TrimEnd('\'), $paths.Game,
        [StringComparison]::OrdinalIgnoreCase) -or
    -not $current.PSObject.Properties['artUpdates'] -or
    @($current.artUpdates | Where-Object { $_ }).Count -lt 1) {
    throw 'No installed single-unit art update is recorded for this game.'
}
$latest = @($current.artUpdates)[-1]
$backupsRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'backups')).TrimEnd('\')
$backup = [IO.Path]::GetFullPath([string]$latest.backup).TrimEnd('\')
if (-not $backup.StartsWith($backupsRoot + '\', [StringComparison]::OrdinalIgnoreCase) -or
    -not (Test-Path -LiteralPath (Join-Path $backup 'previous_atlas') -PathType Container) -or
    -not (Test-Path -LiteralPath (Join-Path $backup 'installed.json') -PathType Leaf)) {
    throw 'The recorded backup is missing or outside runtime/units/backups.'
}
$before = Get-Content -LiteralPath (Join-Path $backup 'installed.json') -Raw | ConvertFrom-Json
$prefix = [string]$latest.atlas + '\'
$target = Join-Path $paths.Target ([string]$latest.atlas)
$previousAtlas = Join-Path $backup 'previous_atlas'
if ($current.pluginFolder -cne 'BepInEx\plugins\ByzantineUnits' -or
    $before.pluginFolder -cne $current.pluginFolder -or
    $before.game -cne $current.game -or
    [string]$current.backup -cne $backup -or
    $latest.previousReceiptSha256 -cne (Get-Sha (Join-Path $backup 'installed.json'))) {
    throw 'Current and backup receipts do not describe the same art update.'
}
function Assert-Inventory($receipt, [string]$root, [switch]$full) {
    $subset = @($receipt.files | Where-Object { $full -or $_.path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) })
    if ($subset.Count -lt 1) { throw 'Receipt lacks the target atlas.' }
    foreach ($entry in $subset) {
        $path = Join-Path $root ([string]$entry.path)
        if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or
            (Get-Sha $path) -cne [string]$entry.sha256 -or
            (Get-Item -LiteralPath $path).Length -ne [long]$entry.bytes) {
            throw "File differs from receipt: $path"
        }
    }
    if ($full) {
        $actual = @(Get-ChildItem -LiteralPath $root -Recurse -File -Force)
        if ($actual.Count -ne @($receipt.files).Count) { throw 'Installed plugin file count differs from receipt.' }
    }
}
Assert-Inventory $current $paths.Target -full
$oldEntries = @($before.files | Where-Object { $_.path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) })
if ($oldEntries.Count -ne @(Get-ChildItem -LiteralPath $previousAtlas -File -Force).Count) {
    throw 'Backup atlas file count differs from the prior receipt.'
}
foreach ($entry in $oldEntries) {
    $path = Join-Path $previousAtlas (Split-Path ([string]$entry.path) -Leaf)
    if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or
        (Get-Sha $path) -cne [string]$entry.sha256) {
        throw "Backup atlas differs from prior receipt: $path"
    }
}
$configSha = if (Test-Path -LiteralPath $paths.ConfigFile -PathType Leaf) { Get-Sha $paths.ConfigFile } else { $null }
Write-Host "Restore $($latest.unit)$(if ($latest.loadout) { " / $($latest.loadout)" }) from $backup"
if ($DryRun) { Write-Host 'DRY RUN: no game, backup or receipt files changed.'; return }
$receiptSha = Get-Sha $RecordPath
$otherBefore = Get-OthersFingerprint $paths
$superseded = Join-Path $backup 'superseded_atlas'
if (Test-Path -LiteralPath $superseded) { throw "A prior rollback already left $superseded" }
$wasMoved = $false
try {
    Assert-GameClosed
    if ((Get-Sha $RecordPath) -ne $receiptSha) { throw 'Receipt changed during preflight.' }
    Move-Item -LiteralPath $target -Destination $superseded
    $wasMoved = $true
    Move-Item -LiteralPath $previousAtlas -Destination $target
    Assert-Inventory $before $paths.Target -full
    if ($configSha) {
        if ((Get-Sha $paths.ConfigFile) -cne $configSha) { throw 'Plugin config changed.' }
    } elseif (Test-Path -LiteralPath $paths.ConfigFile) { throw 'Plugin config appeared during rollback.' }
    if (@(Compare-Fingerprint $otherBefore (Get-OthersFingerprint $paths)).Count) {
        throw 'Other plugins or configs changed during rollback.'
    }
    Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    Write-Host "RESTORED previous atlas and receipt. Superseded atlas remains at $superseded. Game not started."
}
catch {
    $reason = $_
    if ($wasMoved) {
        if (Test-Path -LiteralPath $target) { Move-Item -LiteralPath $target -Destination $previousAtlas }
        if (Test-Path -LiteralPath $superseded) { Move-Item -LiteralPath $superseded -Destination $target }
    }
    throw "Unit art rollback failed and current atlas was restored: $reason"
}

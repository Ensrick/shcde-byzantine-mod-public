<#
.SYNOPSIS
    Removes the Byzantine units plugin from the game in one command. Deletes nothing.

.DESCRIPTION
    Moves BepInEx\plugins\ByzantineUnits into runtime\units\backups\<stamp>-rollback\, and
    BepInEx\config\ByzantineUnits.cfg too unless that file existed before our first install. This
    leaves the game as it was before the plugin was installed. Refuses while the game is running and
    never starts it. Checks that no other file under BepInEx\plugins or BepInEx\config changed, and
    records the result in installed.json. install.ps1 puts the plugin back. Units placed with the
    Byzantine buttons stay in their maps as ordinary carriers with stock art; their saved tags are
    kept in the map files and apply again after a reinstall.

.PARAMETER GamePath
    The game folder. Default: the Steam install on C:.

.PARAMETER DryRun
    Print what would be moved and change nothing.

.EXAMPLE
    pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\units\rollback.ps1
#>
[CmdletBinding()]
param(
    [string]$GamePath,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent

if (-not $DryRun) { Assert-GameClosed }
$paths = Get-UnitsPaths $GamePath
$previous = Read-Record
$configIsOurs = -not ($previous -and $previous.config -and $previous.config.existedBeforeFirstInstall)
$hasPlugin = Test-Path -LiteralPath $paths.Target
$moveConfig = $configIsOurs -and (Test-Path -LiteralPath $paths.ConfigFile)
if (-not $hasPlugin -and -not $moveConfig) {
    Write-Host 'Nothing to roll back: Byzantine units is not installed.'
    return
}
if ($DryRun) {
    if ($hasPlugin) {
        $count = @(Get-ChildItem -LiteralPath $paths.Target -Recurse -File).Count
        Write-Host "DRY RUN: would move $($paths.Target) ($count files) into runtime\units\backups\<stamp>-rollback\plugins\."
    }
    if ($moveConfig) { Write-Host "DRY RUN: would move $($paths.ConfigFile) into runtime\units\backups\<stamp>-rollback\config\." }
    Write-Host 'Nothing was moved or recorded.'
    return
}

$before = Get-OthersFingerprint $paths
$backup = New-BackupFolder 'rollback'
$movedFiles = @()
if ($hasPlugin) {
    $movedFiles += @(Get-ChildItem -LiteralPath $paths.Target -Recurse -File | ForEach-Object {
        [ordered]@{ path = 'plugins\ByzantineUnits\' + $_.FullName.Substring($paths.Target.Length + 1); sha256 = (Get-Sha $_.FullName) }
    })
    New-Item -ItemType Directory -Path (Join-Path $backup 'plugins') | Out-Null
    Move-Item -LiteralPath $paths.Target -Destination (Join-Path $backup 'plugins\ByzantineUnits')
}
if ($moveConfig) {
    $movedFiles += [ordered]@{ path = 'config\ByzantineUnits.cfg'; sha256 = (Get-Sha $paths.ConfigFile) }
    New-Item -ItemType Directory -Path (Join-Path $backup 'config') | Out-Null
    Move-Item -LiteralPath $paths.ConfigFile -Destination (Join-Path $backup 'config\ByzantineUnits.cfg')
}

if (Test-Path -LiteralPath $paths.Target) { throw "The plugin folder is still there: $($paths.Target)" }
if ($moveConfig -and (Test-Path -LiteralPath $paths.ConfigFile)) { throw "The config is still there: $($paths.ConfigFile)" }
foreach ($m in $movedFiles) {
    if ((Get-Sha (Join-Path $backup $m.path)) -ne $m.sha256) { throw "A moved file changed on the way: $($m.path)" }
}
$after = Get-OthersFingerprint $paths
$changed = @(Compare-Fingerprint $before $after)

$now = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
Write-Json (Join-Path $backup 'backup.json') ([ordered]@{
    kind = 'rollback'; at = $now
    holds = 'What the rollback took out of the game; install.ps1 builds and installs the plugin again.'
    files = $movedFiles; removedRecord = $previous
})
Write-Json $RecordPath ([ordered]@{
    schema = 'byzantine_units_installed/1'
    installed = $false
    rolledBackAt = $now
    game = $paths.Game
    movedToBackup = $backup.Substring($repo.Length + 1)
    filesMoved = $movedFiles.Count
    configMoved = [bool]$moveConfig
    config = [ordered]@{ existedBeforeFirstInstall = -not $configIsOurs }
    validation = [ordered]@{ otherFilesCompared = $after.Count; otherFilesChanged = $changed }
    lastInstall = $previous
    gameStarted = $false
})

Write-Host ("Byzantine units removed: {0} files moved to {1}. Nothing was deleted." -f $movedFiles.Count, $backup)
if ($moveConfig) { Write-Host 'BepInEx\config\ByzantineUnits.cfg was moved there too.' }
if ($changed.Count -eq 0) { Write-Host "Other plugins and configs: $($after.Count) files compared, none changed." }
else { Write-Warning ("Files outside this plugin changed during the rollback (not by this script):`n" + ($changed -join "`n")) }
Write-Host 'The game is back to its state before the plugin. The game was not started.'

[CmdletBinding()]
param([string]$GamePath)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
Assert-GameClosed
$paths=Get-PreviewPaths $GamePath;$record=Read-Record
if(-not $record.hoplitePlaybackInstall){throw 'No Hoplite playback update is recorded.'}
$backup=[IO.Path]::GetFullPath($record.hoplitePlaybackInstall.backup)
$base=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'backups'))+'\'
if(-not $backup.StartsWith($base,[StringComparison]::OrdinalIgnoreCase)){throw 'Backup is outside preview backups.'}
$prior=Get-Content -LiteralPath (Join-Path $backup 'installed.json') -Raw | ConvertFrom-Json
$names=@('ByzantinePreview.dll','SpearAudio\SpearImpacts.dat')
foreach($file in $record.files){if((Get-Sha (Join-Path $paths.Target $file.path)) -cne $file.sha256){throw "Installed drift: $($file.path)"}}
foreach($name in $names){
    $saved=Join-Path $backup ([IO.Path]::GetFileName($name));$entry=@($prior.files | Where-Object {$_.path -ceq $name})
    if($entry.Count -ne 1 -or (Get-Sha $saved) -cne $entry[0].sha256){throw 'Backup failed verification.'}
}
Assert-GameClosed
foreach($name in $names){Copy-Item -LiteralPath (Join-Path $backup ([IO.Path]::GetFileName($name))) -Destination (Join-Path $paths.Target $name) -Force}
$prior.config.sha256=Get-Sha $paths.ConfigFile
Write-Json $RecordPath $prior
Write-Host 'Prior runtime and spear bank restored; sprites/config unchanged. Game not started.'

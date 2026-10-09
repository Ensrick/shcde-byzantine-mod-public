[CmdletBinding()]
param([string]$GamePath)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '..\units\common.ps1')
if (-not $GamePath) {$GamePath=$DefaultGamePath}
$paths=Get-UnitsPaths $GamePath
$paths.Target=Join-Path $paths.Plugins 'ByzantineIconBearerController'
$paths.ConfigFile=Join-Path $paths.Config 'ByzantineIconBearerController.cfg'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$recordFile=Join-Path $PSScriptRoot 'installed.json'
$record=Get-Content -LiteralPath $recordFile -Raw | ConvertFrom-Json
$backup=[IO.Path]::GetFullPath((Join-Path $repo $record.backup))
$allowed=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'backups')).TrimEnd('\')+'\'
if (-not $backup.StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase)) {throw 'Rollback backup escapes this add-on.'}
Assert-GameClosed
$lockTool=Join-Path $repo 'tools/game_install/install_lock.py'
$locked=Invoke-Native py @('-3.13','-B',$lockTool,'acquire','--game',$paths.Game,'--session','Sol Icon Bearer rollback','--purpose','Restore exact previous companion with whole-install ABI')
if($locked.ExitCode -ne 0){throw $locked.Output};$token=$locked.Output.Trim()
try {
Assert-GameClosed
& (Join-Path $PSScriptRoot 'checks/check_installed_abi.ps1') -GamePath $paths.Game -RepoPath $repo -OutputPath (Join-Path $backup 'abi-before-rollback.json')
$before=Get-OthersFingerprint $paths
if ($record.hadPrevious -and -not (Test-Path -LiteralPath (Join-Path $backup 'previous'))) {throw 'Previous version is missing; do not move the live folder.'}
foreach ($file in $record.files) {
 $target=[IO.Path]::GetFullPath((Join-Path $paths.Target $file.name))
 if (-not $target.StartsWith($paths.Target+'\',[StringComparison]::OrdinalIgnoreCase) -or (Get-Sha $target) -ine $file.sha256) {throw 'Live add-on differs from this receipt; refusing to roll back another install.'}
}
$aside=Join-Path $backup ('rolled-back-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
if (Test-Path -LiteralPath $aside) {throw 'Rollback destination already exists.'}
Move-Item -LiteralPath $paths.Target -Destination $aside
if ($record.hadPrevious) {Move-Item -LiteralPath (Join-Path $backup 'previous') -Destination $paths.Target}
if ((Compare-Fingerprint $before (Get-OthersFingerprint $paths)).Count) {throw 'Other installed files changed during rollback.'}
if (Test-Path -LiteralPath (Join-Path $backup 'installed.json')) {
 Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $recordFile -Force
} else {
 $record.state='ROLLED_BACK';Write-Json $recordFile $record
}
Write-Host 'Icon Bearer controller rolled back. No other plugin or game asset was changed.'

& (Join-Path $PSScriptRoot 'checks/check_installed_abi.ps1') -GamePath $paths.Game -RepoPath $repo -OutputPath (Join-Path $backup 'abi-after-rollback.json')
$abi=Get-Content -LiteralPath (Join-Path $backup 'abi-after-rollback.json') -Raw | ConvertFrom-Json
$journal=Invoke-Native py @('-3.13','-B',$lockTool,'record','--game',$paths.Game,'--session','Sol Icon Bearer rollback',
 '--summary','Restored exact previous companion; protected files unchanged and whole-install ABI passes.','--receipt','runtime/icon-bearer/installed.json',
 '--abicheck',('PASS: '+$abi.Summary.Targets+' assemblies; '+$abi.Summary.Warnings+' warnings.'))
if($journal.ExitCode -ne 0){throw $journal.Output}
} finally {
 $released=Invoke-Native py @('-3.13','-B',$lockTool,'release','--game',$paths.Game,'--token',$token)
 if($released.ExitCode -ne 0){Write-Warning $released.Output}
}

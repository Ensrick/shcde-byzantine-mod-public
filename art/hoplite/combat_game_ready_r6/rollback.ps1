<# Restore this installation only, before any later preview update. #>
[CmdletBinding()]param()
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$preview=Join-Path $repo 'runtime/preview'
. (Join-Path $preview 'common.ps1')
Assert-GameClosed
$paths=Get-PreviewPaths $DefaultGamePath
$installed=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'installation.json') -Raw | ConvertFrom-Json
$record=Read-Record
if($record.installedAt -cne $installed.at -or (Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')) -ine $installed.dllSha256){throw 'Preview updated since this install; preserve later work.'}
$backup=[IO.Path]::GetFullPath($installed.backup)
if(-not $backup.StartsWith([IO.Path]::GetFullPath((Join-Path $preview 'backups'))+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Backup outside preview backups.'}
$export=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'receipt.json') -Raw | ConvertFrom-Json
$unit=Join-Path $paths.Target 'units/Hoplite';$repoUnit=Join-Path $preview 'out/units/Hoplite'
foreach($p in $export.after.PSObject.Properties){if((Get-Sha (Join-Path $unit $p.Name)) -ine $p.Value -or (Get-Sha (Join-Path $repoUnit $p.Name)) -ine $p.Value){throw 'Attack installation drift; preserve changes.'}}
foreach($rel in $export.changed | Where-Object {$_ -ne 'assets.sha256'}){
 if($rel -notmatch '^(variants/[a-z_]+/)?body_pikeman_combat/(manifest\.json|frames\.tsv|page\d+(_m)?\.png)$'){throw 'Outside rollback scope.'}
 foreach($rootPath in @($unit,$repoUnit)){
  $target=[IO.Path]::GetFullPath((Join-Path $rootPath $rel))
  if(-not $target.StartsWith([IO.Path]::GetFullPath($rootPath)+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Unsafe rollback file.'}
  Remove-Item -LiteralPath $target
 }
}
foreach($rootPath in @($unit,$repoUnit)){
 $folders=@('body_pikeman_combat')+@($export.changed | ForEach-Object {if($_ -match '^(variants/[a-z_]+/body_pikeman_combat)/'){$Matches[1]}} | Select-Object -Unique)
 foreach($rel in $folders){
  $target=[IO.Path]::GetFullPath((Join-Path $rootPath $rel))
  if(-not $target.StartsWith([IO.Path]::GetFullPath($rootPath)+'\',[StringComparison]::OrdinalIgnoreCase) -or $rel -notmatch '^(variants/[a-z_]+/)?body_pikeman_combat$'){throw 'Unsafe rollback directory.'}
  if(@(Get-ChildItem -LiteralPath $target -Force).Count){throw 'Unexpected file in rollback directory.'}
  Remove-Item -LiteralPath $target
 }
}
Copy-Item -LiteralPath (Join-Path $backup 'game-assets.sha256') -Destination (Join-Path $unit 'assets.sha256') -Force
Copy-Item -LiteralPath (Join-Path $backup 'repo-assets.sha256') -Destination (Join-Path $repoUnit 'assets.sha256') -Force
Copy-Item -LiteralPath (Join-Path $backup 'ByzantinePreview.dll') -Destination (Join-Path $paths.Target 'ByzantinePreview.dll') -Force
Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
Write-Output 'Prior Hoplite attack runtime and inventory restored; other assets retained. Game not launched.'

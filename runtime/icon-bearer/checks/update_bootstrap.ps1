# Current supported BepInEx5 bundle only; preserve config and every plugin.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$GamePath,[Parameter(Mandatory)][string]$PackagePath,
      [Parameter(Mandatory)][string]$BackupPath,[Parameter(Mandatory)][string]$OutputPath)
$ErrorActionPreference='Stop'
function Closed {if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){throw 'Game is running; bootstrap update refused.'}}
Closed
$game=[IO.Path]::GetFullPath($GamePath).TrimEnd('\');$backup=[IO.Path]::GetFullPath($BackupPath).TrimEnd('\')
if($backup.StartsWith($game+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $backup)){throw 'Use a fresh backup outside the game.'}
$official=Invoke-RestMethod 'https://api.github.com/repos/BepInEx/BepInEx/releases/latest'
if($official.prerelease -or $official.draft -or $official.tag_name -notmatch '^v5\.4\.'){throw 'Official supported bootstrap authority changed.'}
$asset=@($official.assets|Where-Object name -eq ('BepInEx_win_x64_'+$official.tag_name.TrimStart('v')+'.zip'))
if($asset.Count -ne 1 -or $asset[0].digest -notmatch '^sha256:[0-9a-f]{64}$' -or
 ('sha256:'+(Get-FileHash -LiteralPath $PackagePath).Hash.ToLowerInvariant()) -cne $asset[0].digest){throw 'Official bootstrap package authenticity failed.'}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip=[IO.Compression.ZipFile]::OpenRead($PackagePath);$plan=New-Object System.Collections.Generic.List[object]
try{
 foreach($e in $zip.Entries){
  if($e.FullName.EndsWith('/') -or $e.FullName -in @('doorstop_config.ini','changelog.txt')){continue}
  if($e.FullName -notmatch '^(BepInEx/core/[A-Za-z0-9_.-]+|winhttp\.dll|\.doorstop_version)$'){throw 'Unexpected bootstrap executable layout.'}
  $path=[IO.Path]::GetFullPath((Join-Path $game $e.FullName));$save=[IO.Path]::GetFullPath((Join-Path $backup $e.FullName))
  if(-not $path.StartsWith($game+'\',[StringComparison]::OrdinalIgnoreCase) -or -not $save.StartsWith($backup+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Resolved bootstrap path escapes owner.'}
  $stream=$e.Open();$mem=New-Object IO.MemoryStream
  try{$stream.CopyTo($mem);$bytes=$mem.ToArray()}finally{$stream.Dispose();$mem.Dispose()}
  $hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($bytes)).Replace('-','')
  $prior=if(Test-Path -LiteralPath $path){(Get-FileHash -LiteralPath $path).Hash}else{$null}
  $plan.Add([pscustomobject]@{relative=$e.FullName;target=$path;backup=$save;bytes=$bytes;sha256=$hash;prior=$prior})
 }
}finally{$zip.Dispose()}
# Full protection inventory is hashed; no plugin/config or launcher config writes.
$protected=@(Get-ChildItem -LiteralPath (Join-Path $game 'BepInEx/plugins'),(Join-Path $game 'BepInEx/config'),(Join-Path $game 'BepInEx/patchers') -Recurse -File | ForEach-Object { @{path=$_.FullName;sha=(Get-FileHash -LiteralPath $_.FullName).Hash} })
$switches=Get-FileHash -LiteralPath (Join-Path $game 'doorstop_config.ini')
New-Item -ItemType Directory -Path $backup | Out-Null
$written=New-Object System.Collections.Generic.List[object]
try{
 foreach($item in $plan){
  Closed
  $live=if(Test-Path -LiteralPath $item.target){(Get-FileHash -LiteralPath $item.target).Hash}else{$null}
  if($live -cne $item.prior){throw 'Bootstrap baseline changed during staging.'}
  if($item.prior){New-Item -ItemType Directory -Force -Path (Split-Path $item.backup) | Out-Null;Copy-Item -LiteralPath $item.target -Destination $item.backup}
  $written.Add($item);[IO.File]::WriteAllBytes($item.target,$item.bytes)
  if((Get-FileHash -LiteralPath $item.target).Hash -cne $item.sha256){throw 'Bootstrap installed checksum mismatch.'}
 }
 foreach($item in $protected){if((Get-FileHash -LiteralPath $item.path).Hash -cne $item.sha){throw 'Protected plugin/config changed.'}}
 if((Get-FileHash -LiteralPath $switches.Path).Hash -cne $switches.Hash){throw 'Doorstop configuration changed.'}
 $record=@{schema='icon-bearer-bootstrap-update/1';state='INSTALLED';tag=$official.tag_name;officialRelease=$official.html_url;archiveSha256=$asset[0].digest.Substring(7);
  files=@($plan|ForEach-Object {@{path=$_.relative;sha256=$_.sha256;priorSha256=$_.prior}});protectedUnchanged=$true;liveAcceptance='pending'}
 [IO.File]::WriteAllText([IO.Path]::GetFullPath($OutputPath),($record|ConvertTo-Json -Depth 8))
 Write-Output "BOOTSTRAP INSTALLED $($official.tag_name): complete official bundle; plugins, patchers and configuration preserved."
}catch{
 if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){throw 'Game started; further writes stopped. Restore from retained bootstrap backup after it closes.'}
 foreach($item in $written){if($item.prior){Copy-Item -LiteralPath $item.backup -Destination $item.target -Force}else{Remove-Item -LiteralPath $item.target}}
 throw
}

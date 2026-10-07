<#
Remove only the withdrawn Fire Siphoner attack-sound producer from installed 0.1.48.
Build the committed installed baseline plus the committed removal delta; never read
dirty Sentinel/Garrison source. Verify every unrelated compiled method and asset.
No game launch, closure, desktop control or replacement audio implementation.
#>
[CmdletBinding()]
param([string]$GamePath,[switch]$DryRun,[string]$SourceCommit='HEAD',
 [string]$BaselineSource=(Join-Path $PSScriptRoot '..\economy\recruitment-release\units-source-20261004-163020-237513\runtime\units\src'))
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
$paths=Get-UnitsPaths $GamePath
$repo=Split-Path (Split-Path $PSScriptRoot)
$commit=(& git -C $repo rev-parse $SourceCommit).Trim()
if($LASTEXITCODE){throw 'Cannot resolve committed removal source.'}
$baselineCommit='f033dc8be97483807e69859bda2c39f11fcd6ab2'
$baselineHash='A433D2F7C8073BB935350BECE327A14397224639D96F8359C356A96925DC7424'
$installedDll=Join-Path $paths.Target 'ByzantineUnits.dll'
$before=Read-Record
if((Get-Sha $installedDll) -cne $baselineHash -or $before.version -cne '0.1.48'){
 throw 'Installed baseline changed; re-audit before removing audio. No files replaced.'
}
if(-not $DryRun){Assert-GameClosed}
$receiptHash=Get-Sha $RecordPath
$run=Join-Path ([IO.Path]::GetTempPath()) ('shcde-siphoner-audio-removal-'+$commit.Substring(0,10)+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
$source=Join-Path $run 'src'; New-Item -ItemType Directory -Path $source -Force | Out-Null
$baselinePaths=@('runtime/units','runtime/shared','runtime/preview/src','runtime/fire-siphoner-flame/FlamePlan.cs',
 'art/cataphract/lamellar/material_mask.py','art/cataphract/lamellar/render_lamellar_masks.py','art/cataphract/lamellar/recolor_lamellar.py')
$tar=Join-Path $run 'baseline.tar'
$export=Invoke-Native 'git' (@('-C',$repo,'archive','--format=tar','-o',$tar,$baselineCommit,'--')+$baselinePaths)
if($export.ExitCode){throw "Baseline export failed: $($export.Output)"}
$unpack=Invoke-Native 'tar.exe' @('-xf',$tar,'-C',$source)
if($unpack.ExitCode){throw 'Baseline unpack failed.'}
$deltaPaths=@('runtime/units/src/FireSiphonerMelee.cs','runtime/units/src/UnitsPlugin.cs',
 'runtime/units/ByzantineUnits.csproj','runtime/units/info.json','runtime/units/checks/FireStreamChecks.cs',
 'runtime/units/attack-audio-removal-check')
$delta=Join-Path $run 'delta.tar'
$export=Invoke-Native 'git' (@('-C',$repo,'archive','--format=tar','-o',$delta,$commit,'--')+$deltaPaths)
if($export.ExitCode){throw "Removal export failed: $($export.Output)"}
$unpack=Invoke-Native 'tar.exe' @('-xf',$delta,'-C',$source)
if($unpack.ExitCode){throw 'Removal unpack failed.'}
[IO.File]::WriteAllText((Join-Path $source 'Directory.Build.props'),'<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>',$Utf8NoBom)
$units=Join-Path $source 'runtime/units'
$pinned=@{
 'GarrisonReceiptBridge.cs'='B8A62372AA671B74499D601B3CE2B149767CB94E80285A1D054E962A71036049'
 'GarrisonEquipmentContract.cs'='C8DD3B45C287E227ED8B62D638ED3B3DCD58353622360762CAFBFACD72637784'
}
foreach($name in $pinned.Keys){
 $inputFile=Join-Path $BaselineSource $name
 if((Get-Sha $inputFile) -cne $pinned[$name]){throw "Preserved installed source differs: $name"}
 Copy-Item -LiteralPath $inputFile -Destination (Join-Path $units "src/$name") -Force
}
foreach($project in @('ByzantineUnits.csproj','checks/UnitsChecks.csproj')){
 $build=Invoke-Native 'dotnet' @('build',(Join-Path $units $project),'-c','Release','--nologo','--no-incremental',"-p:GameDir=$($paths.Game)")
 [IO.File]::WriteAllText((Join-Path $run (($project -replace '[\\/]','_')+'.log')),$build.Output,$Utf8NoBom)
 if($build.ExitCode -or $build.Output -notmatch '(?m)^\s*0 Warning\(s\)'){throw "Build failed/warned: $($build.Output)"}
}
$dll=Join-Path $units 'bin/Release/net481/ByzantineUnits.dll'; $info=Join-Path $units 'info.json'
if([Reflection.AssemblyName]::GetAssemblyName($dll).Version -ne [version]'0.1.49.0' -or
 (Get-Content -LiteralPath $info -Raw | ConvertFrom-Json).Version -cne '0.1.49'){throw 'Expected committed 0.1.49.'}
$scope=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'attack-audio-removal-check/AttackAudioRemovalCheck.csproj'),
 '-c','Release',"-p:GameDir=$($paths.Game)",'--',$installedDll,$dll,$paths.Game,(Join-Path $run 'compiled-scope.json'))
[IO.File]::WriteAllText((Join-Path $run 'compiled-scope.log'),$scope.Output,$Utf8NoBom)
if($scope.ExitCode){throw "Compiled removal/preservation failed: $($scope.Output)"}
Write-Host $scope.Output
$check=Invoke-Native 'dotnet' @((Join-Path $units 'checks/bin/Release/net9.0/UnitsChecks.dll'),$paths.Game,$units,(Join-Path $paths.Target 'units'),'installed')
[IO.File]::WriteAllText((Join-Path $run 'preflight.log'),$check.Output,$Utf8NoBom)
if($check.ExitCode -or $check.Output -notmatch 'ALL CHECKS PASSED'){throw "Offline preflight failed: $($check.Output)"}
$passed=[regex]::Matches($check.Output,'(?m)^PASS ').Count
Write-Host "$passed offline checks passed; zero build warnings. Build: $run"
if($DryRun){Write-Host 'DRY RUN: only DLL/info would change; custom Siphoner attack audio removed.'; return}
Assert-GameClosed
$backup=New-BackupFolder 'fire-siphoner-attack-audio-removal'
$changedPaths=@('ByzantineUnits.dll','info.json')
$unchanged=@(Get-ChildItem -LiteralPath $paths.Target -Recurse -File | Where-Object {
 $_.FullName -notin @($installedDll,(Join-Path $paths.Target 'info.json'))
} | ForEach-Object { [pscustomobject]@{path=$_.FullName;sha256=Get-Sha $_.FullName} })
$external=Get-OthersFingerprint $paths
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
foreach($name in $changedPaths){Copy-Item -LiteralPath (Join-Path $paths.Target $name) -Destination (Join-Path $backup $name)}
$changed=$false
try{
 Assert-GameClosed
 if((Get-Sha $RecordPath) -cne $receiptHash -or (Get-Sha $installedDll) -cne $baselineHash){throw 'Another release changed runtime/receipt during preflight.'}
 $changed=$true
 Copy-Item -LiteralPath $dll -Destination $installedDll -Force
 Copy-Item -LiteralPath $info -Destination (Join-Path $paths.Target 'info.json') -Force
 if((Get-Sha $installedDll) -cne (Get-Sha $dll) -or (Get-Sha (Join-Path $paths.Target 'info.json')) -cne (Get-Sha $info)){throw 'Copied runtime hash mismatch.'}
 foreach($entry in $unchanged){if((Get-Sha $entry.path) -cne $entry.sha256){throw "Unrelated installed asset changed: $($entry.path)"}}
 if(@(Compare-Fingerprint $external (Get-OthersFingerprint $paths)).Count){throw 'Other plugin/config changed.'}
 $entries=@($changedPaths | ForEach-Object {
  $file=Get-Item -LiteralPath (Join-Path $paths.Target $_)
  [pscustomobject]@{path=$_;sha256=Get-Sha $file.FullName;bytes=$file.Length}
 })
 $before.files=@($before.files | Where-Object {$_.path -notin $changedPaths})+$entries
 $before.version='0.1.49';$before.sourceCommit=$commit;$before.installedAt=(Get-Date).ToString('o')
 $before.buildFolder=$source;$before.gameStarted=$false
 $before.builtFrom='Committed installed 0.1.48 baseline plus scoped attack-audio removal; all unrelated compiled methods verified against actual installed DLL'
 $event=[pscustomobject]@{at=(Get-Date).ToString('o');version='0.1.49';sourceCommit=$commit;assemblySha256=Get-Sha $dll;
  backup=$backup;offlineChecks=$passed;compiledScopeReport=(Join-Path $run 'compiled-scope.json');gameStarted=$false;
  customAttackSoundsRemoved=$true;replacementSoundFixAttempted=$false;visualCadenceRetained=$true;meleeDpsChanged=$false;liveAcceptance='pending author next session'}
 $history=@(if($before.PSObject.Properties['fireSiphonerAttackAudioRemovals']){$before.fireSiphonerAttackAudioRemovals})
 $before | Add-Member -NotePropertyName fireSiphonerAttackAudioRemovals -NotePropertyValue @($history+$event) -Force
 Write-Json $RecordPath $before
 Write-Json (Join-Path $backup 'removal_receipt.json') $event
 Copy-Item -LiteralPath (Join-Path $run 'compiled-scope.json') -Destination (Join-Path $backup 'compiled-scope.json')
 Copy-Item -LiteralPath (Join-Path $run 'preflight.log') -Destination (Join-Path $backup 'preflight.log')
 Write-Host "INSTALLED 0.1.49: all custom Siphoner attack sounds removed. Backup: $backup"
 Write-Host 'All unrelated installed art/audio/config preserved. No replacement sound fix; game not launched.'
}
catch{
 $reason=$_
 if($changed){
  foreach($name in $changedPaths){Copy-Item -LiteralPath (Join-Path $backup $name) -Destination (Join-Path $paths.Target $name) -Force}
  Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
 }
 throw "Removal installation stopped/restored: $reason"
}

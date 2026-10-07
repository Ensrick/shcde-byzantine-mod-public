<#
Build a committed Sentinel-only runtime delta and install its atlas atomically.
Keep every other installed troop asset, voice, icon and config byte-identical.
Never starts or closes the game. -DryRun prepares and verifies a concrete build.
#>
[CmdletBinding()]
param([string]$AtlasPath,[string]$GamePath,[switch]$DryRun,[switch]$BuildOnly,[string]$SourceCommit='HEAD')
$ErrorActionPreference='Stop'
if(-not $DryRun -and -not $BuildOnly){
 throw 'R67 melee playback was rejected on 2026-10-07 (sparse poses and reversed primary attack). Deployment is disabled. Review the dense R68 candidate and pass its release preflight before a replacement installation.'
}
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
$paths=Get-UnitsPaths $GamePath
$repo=Split-Path (Split-Path $PSScriptRoot)
$commit=(& git -C $repo rev-parse $SourceCommit).Trim()
$before=Read-Record
function Assert-Within([string]$root,[string]$child){
 $r=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
 $c=[IO.Path]::GetFullPath($child)
 if(-not $c.StartsWith($r,[StringComparison]::OrdinalIgnoreCase)){throw "Path escapes intended directory: $child"}
}
$receiptHash=Get-Sha $RecordPath
$installedDll=Join-Path $paths.Target 'ByzantineUnits.dll'
if($before.version -cne '0.1.47' -or (Get-Sha $installedDll) -cne 'BFC571D4AA66C82A1D7F071637ED5FC5358A08639ACF5AA58911893754929C65'){
    throw 'Installed runtime baseline changed; re-audit before replacing it.'
}
if(-not $DryRun -and -not $BuildOnly){Assert-GameClosed}
if(-not $BuildOnly){
 if(-not $AtlasPath){throw 'Pass a completed Sentinel atlas.'}
 $AtlasPath=[IO.Path]::GetFullPath($AtlasPath)
 if($AtlasPath.StartsWith($paths.Target+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Candidate must be outside installed plugin.'}
 $manifest=Get-Content -LiteralPath (Join-Path $AtlasPath 'manifest.json') -Raw | ConvertFrom-Json
 $marker=Get-Content -LiteralPath (Join-Path $AtlasPath 'sentinel_r67.json') -Raw | ConvertFrom-Json
 if($manifest.spriteScale -ne 0.85 -or $marker.sweep_entries -ne 6 -or $marker.native_contact_counter -ne 4){throw 'Expected 85-percent R67 atlas with six forward sweep entries.'}
 $coverage=Get-Content -LiteralPath (Join-Path $AtlasPath 'coverage.json') -Raw | ConvertFrom-Json
 if($coverage.normal -ne 13272 -or $coverage.alternate -ne 1792 -or @($coverage.banks).Count -ne 7 -or
     @($coverage.banks | Where-Object status -ne 'complete').Count){throw 'Incomplete Sentinel action/pattern banks.'}
 $inputs=Get-Content -LiteralPath (Join-Path $AtlasPath 'export_inputs.json') -Raw | ConvertFrom-Json
 if($inputs.unit -cne 'Sentinel' -or $inputs.file -cne 'body_archer'){throw 'Wrong candidate input record.'}
 foreach($property in $inputs.inputs.PSObject.Properties){
  $path=if([IO.Path]::IsPathRooted($property.Name)){$property.Name}else{Join-Path $repo $property.Name}
  if((Get-Sha $path) -ine $property.Value.sha256){throw "Rendered source changed: $path"}
 }
}
$run=Join-Path ([IO.Path]::GetTempPath()) ('shcde-sentinel-'+$commit.Substring(0,10)+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
$source=Join-Path $run 'src';New-Item -ItemType Directory -Force $source | Out-Null
$archive=Join-Path $run 'source.tar'
$export=Invoke-Native 'git' @('-C',$repo,'archive','--format=tar','-o',$archive,$commit,'--','runtime/units','runtime/shared','runtime/preview/src','runtime/fire-siphoner-flame/FlamePlan.cs',
 'art/cataphract/lamellar/material_mask.py','art/cataphract/lamellar/render_lamellar_masks.py','art/cataphract/lamellar/recolor_lamellar.py')
if($export.ExitCode){throw 'Committed source export failed.'}
$unpack=Invoke-Native 'tar.exe' @('-xf',$archive,'-C',$source)
if($unpack.ExitCode){throw 'Source unpack failed.'}
[IO.File]::WriteAllText((Join-Path $source 'Directory.Build.props'),'<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>',$Utf8NoBom)
$units=Join-Path $source 'runtime/units'
$priorSource=Join-Path ([string]$before.buildFolder) 'runtime/units/src'
$pinned=@{
 'GarrisonReceiptBridge.cs'='B8A62372AA671B74499D601B3CE2B149767CB94E80285A1D054E962A71036049'
 'GarrisonEquipmentContract.cs'='C8DD3B45C287E227ED8B62D638ED3B3DCD58353622360762CAFBFACD72637784'
}
foreach($name in $pinned.Keys){
 $inputFile=Join-Path $priorSource $name
 if((Get-Sha $inputFile) -cne $pinned[$name]){throw "Installed source snapshot differs: $name"}
 Copy-Item -LiteralPath $inputFile -Destination (Join-Path $units "src/$name") -Force
}
foreach($project in @('ByzantineUnits.csproj','checks/UnitsChecks.csproj')){
 $b=Invoke-Native 'dotnet' @('build',(Join-Path $units $project),'-c','Release','--nologo','--no-incremental',"-p:GameDir=$($paths.Game)")
 [IO.File]::WriteAllText((Join-Path $run (($project -replace '[\\/]','_')+'.log')),$b.Output,$Utf8NoBom)
 if($b.ExitCode -or $b.Output -notmatch '(?m)^\s*0 Warning\(s\)'){throw "Committed build failed/warned: $($b.Output)"}
}
$dll=Join-Path $units 'bin/Release/net481/ByzantineUnits.dll'
$info=Join-Path $units 'info.json'
if([Reflection.AssemblyName]::GetAssemblyName($dll).Version -ne [version]'0.1.48.0'){throw 'Expected committed 0.1.48.'}
$scope=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'sentinel-r67-release-check/SentinelReleaseCheck.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$installedDll,$dll,$paths.Game,(Join-Path $run 'compiled-scope.json'))
[IO.File]::WriteAllText((Join-Path $run 'compiled-scope.log'),$scope.Output,$Utf8NoBom)
if($scope.ExitCode){throw "Compiled preservation failed: $($scope.Output)"}
Write-Host $scope.Output
if($BuildOnly){Write-Host "BUILD ONLY: committed Sentinel runtime verified; game unchanged. Build: $run";return}
# A full read-only staging copy gives the production verifier the candidate art
# alongside the exact installed other units and voice packs.
$stage=Join-Path $run 'staged-plugin'
Copy-Item -LiteralPath $paths.Target -Destination $stage -Recurse
$stageAtlas=Join-Path $stage 'units/Sentinel/body_archer'
Assert-Within $stage $stageAtlas
Assert-Within $run (Join-Path $run 'old-staged-sentinel')
Move-Item -LiteralPath $stageAtlas -Destination (Join-Path $run 'old-staged-sentinel')
Copy-Item -LiteralPath $AtlasPath -Destination $stageAtlas -Recurse
Copy-Item -LiteralPath $dll -Destination (Join-Path $stage 'ByzantineUnits.dll') -Force
Copy-Item -LiteralPath $info -Destination (Join-Path $stage 'info.json') -Force
$check=Invoke-Native 'dotnet' @((Join-Path $units 'checks/bin/Release/net9.0/UnitsChecks.dll'),$paths.Game,$units,(Join-Path $stage 'units'),'installed')
[IO.File]::WriteAllText((Join-Path $run 'preflight.log'),$check.Output,$Utf8NoBom)
if($check.ExitCode -or $check.Output -notmatch 'ALL CHECKS PASSED'){throw "Production preflight failed: $($check.Output)"}
$passed=[regex]::Matches($check.Output,'(?m)^PASS ').Count
Write-Host "Sentinel 0.1.48: $passed offline checks passed. Concrete build: $run"
if($DryRun){Write-Host 'DRY RUN: DLL/info and Sentinel atlas only; game unchanged.';return}
$targetAtlas=Join-Path $paths.Target 'units/Sentinel/body_archer'
$prefix='units\Sentinel\body_archer\'
$changed=@('ByzantineUnits.dll','info.json')
$unrelated=@(Get-ChildItem -LiteralPath $paths.Target -Recurse -File | Where-Object {
 $rel=$_.FullName.Substring($paths.Target.Length+1)
 $rel -notin $changed -and -not $rel.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)
} | ForEach-Object { [pscustomobject]@{path=$_.FullName;sha256=Get-Sha $_.FullName} })
$external=Get-OthersFingerprint $paths
$backup=New-BackupFolder 'sentinel-r67'
Assert-Within $paths.Target $targetAtlas
Assert-Within $PSScriptRoot $backup
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
foreach($name in $changed){Copy-Item -LiteralPath (Join-Path $paths.Target $name) -Destination (Join-Path $backup $name)}
$moved=$false
try{
 Assert-GameClosed
 if((Get-Sha $RecordPath) -cne $receiptHash -or (Get-Sha $installedDll) -cne 'BFC571D4AA66C82A1D7F071637ED5FC5358A08639ACF5AA58911893754929C65'){throw 'Runtime/receipt changed during preflight.'}
 Move-Item -LiteralPath $targetAtlas -Destination (Join-Path $backup 'body_archer');$moved=$true
 Copy-Item -LiteralPath $stageAtlas -Destination $targetAtlas -Recurse
 Copy-Item -LiteralPath $dll -Destination (Join-Path $paths.Target 'ByzantineUnits.dll') -Force
 Copy-Item -LiteralPath $info -Destination (Join-Path $paths.Target 'info.json') -Force
 foreach($entry in $unrelated){if((Get-Sha $entry.path) -cne $entry.sha256){throw "Unrelated file changed: $($entry.path)"}}
 if(@(Compare-Fingerprint $external (Get-OthersFingerprint $paths)).Count){throw 'Other plugin/config changed.'}
 foreach($file in Get-ChildItem -LiteralPath $stageAtlas -File){
  if((Get-Sha (Join-Path $targetAtlas $file.Name)) -cne (Get-Sha $file.FullName)){throw "Copied atlas hash mismatch: $($file.Name)"}
 }
 if((Get-Sha (Join-Path $paths.Target 'ByzantineUnits.dll')) -cne (Get-Sha $dll) -or
    (Get-Sha (Join-Path $paths.Target 'info.json')) -cne (Get-Sha $info)){throw 'Copied runtime hash mismatch.'}
 $post=Invoke-Native 'dotnet' @((Join-Path $units 'checks/bin/Release/net9.0/UnitsChecks.dll'),$paths.Game,$units,(Join-Path $paths.Target 'units'),'installed')
 [IO.File]::WriteAllText((Join-Path $run 'installed-checks.log'),$post.Output,$Utf8NoBom)
 if($post.ExitCode -or $post.Output -notmatch 'ALL CHECKS PASSED'){throw 'Installed production checks failed.'}
 $entries=@(Get-ChildItem -LiteralPath $paths.Target -Recurse -File | Where-Object {
  $rel=$_.FullName.Substring($paths.Target.Length+1)
  $rel -in $changed -or $rel.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)
 } | ForEach-Object { [pscustomobject]@{path=$_.FullName.Substring($paths.Target.Length+1);sha256=Get-Sha $_.FullName;bytes=$_.Length} })
 $before.files=@($before.files | Where-Object { $_.path -notin $changed -and -not $_.path.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase) })+$entries
 $before.version='0.1.48';$before.sourceCommit=$commit;$before.installedAt=(Get-Date).ToString('o');$before.buildFolder=$source
 $before.builtFrom='Committed Sentinel routing plus pinned installed Medium/Garrison source snapshot; unrelated compiled methods preserved'
 $event=[pscustomobject]@{sourceCommit=$commit;at=(Get-Date).ToString('o');backup=$backup;assemblySha256=Get-Sha $dll;
  atlasManifestSha256=Get-Sha (Join-Path $targetAtlas 'manifest.json');offlineChecks=$passed;gameStarted=$false;
  patterns=7;sizeFactor=0.85;movement='walk at live Crossbowman base';secondAttack='six forward R53 entries';killAudio='native axe banks';digFill='stationary visible placeholder';liveAcceptance='pending author test';compiledScopeReport=(Join-Path $run 'compiled-scope.json')}
 $history=@(if($before.PSObject.Properties['sentinelAnimationUpdates']){$before.sentinelAnimationUpdates})
 $before | Add-Member -NotePropertyName sentinelAnimationUpdates -NotePropertyValue @($history+$event) -Force
 Write-Json $RecordPath $before
 Write-Host "INSTALLED Sentinel 0.1.48. Backup: $backup"
}catch{
 $reason=$_
 if($moved){
  if(Test-Path -LiteralPath $targetAtlas){Move-Item -LiteralPath $targetAtlas -Destination (Join-Path $backup 'failed-candidate')}
  Move-Item -LiteralPath (Join-Path $backup 'body_archer') -Destination $targetAtlas
  foreach($name in $changed){Copy-Item -LiteralPath (Join-Path $backup $name) -Destination (Join-Path $paths.Target $name) -Force}
  Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
 }
 throw "Sentinel update restored: $reason"
}

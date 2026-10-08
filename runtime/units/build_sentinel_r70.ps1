param([string]$GamePath,[string]$SourceCommit='HEAD',[switch]$WorkingCandidate,[string]$OutputPlanPath)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
$paths=Get-UnitsPaths $GamePath;$before=Read-Record
$baselineHash='A4289025483D1566E725F9FB2E9A06058FC707AC172A5E4558EF78F8D55B140D'
$installedDll=Join-Path $paths.Target 'ByzantineUnits.dll'
if($before.version -cne '0.1.49' -or (Get-Sha $installedDll) -cne $baselineHash){throw 'Installed baseline changed; re-audit before building.'}
$repo=Split-Path (Split-Path $PSScriptRoot);$commit=(& git -C $repo rev-parse $SourceCommit).Trim()
$run=Join-Path ([IO.Path]::GetTempPath()) ('shcde-sentinel-r70-'+$commit.Substring(0,10)+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
$source=Join-Path $run 'src';New-Item -ItemType Directory -Force $source | Out-Null
$baselineSource=[string]$before.buildFolder
if(-not (Test-Path -LiteralPath (Join-Path $baselineSource 'runtime/units/src/FireSiphonerMelee.cs'))){throw 'Installed source snapshot missing.'}
# Copy the actual installed build sources; preserve its Garrison and withdrawn
# Fire Siphoner audio. Build products are ignored. No shared dirty rebuild.
foreach($file in Get-ChildItem -LiteralPath $baselineSource -Recurse -File){
 $relative=$file.FullName.Substring($baselineSource.TrimEnd('\').Length+1)
 if($relative -match '(^|[\\/])(bin|obj)([\\/]|$)'){continue}
 $dest=Join-Path $source $relative;New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
 Copy-Item -LiteralPath $file.FullName -Destination $dest
}
$delta=@('runtime/units/src/UnitSprites.cs','runtime/units/src/SentinelSlots.cs','runtime/units/src/SentinelMeleeAnimation.cs',
 'runtime/units/src/UnitsPlugin.cs','runtime/units/ByzantineUnits.csproj','runtime/units/info.json',
 'runtime/units/checks/UnitsChecks.csproj','runtime/units/sentinel-melee-checks','runtime/units/sentinel-r70-release-check')
if($WorkingCandidate){
 foreach($relative in $delta){
  $from=Join-Path $repo $relative;$dest=Join-Path $source $relative
  if(Test-Path -LiteralPath $from -PathType Container){
   foreach($file in Get-ChildItem -LiteralPath $from -Recurse -File){
    if($file.FullName -match '[\\/](bin|obj)[\\/]'){continue}
    $to=Join-Path $dest $file.FullName.Substring($from.TrimEnd('\').Length+1)
    New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null;Copy-Item -LiteralPath $file.FullName -Destination $to -Force
   }
  }else{Copy-Item -LiteralPath $from -Destination $dest -Force}
 }
}else{
 $tar=Join-Path $run 'delta.tar';$export=Invoke-Native 'git' (@('-C',$repo,'archive','--format=tar','-o',$tar,$commit,'--')+$delta)
 if($export.ExitCode){throw 'Committed Sentinel delta export failed'}
 $unpack=Invoke-Native 'tar.exe' @('-xf',$tar,'-C',$source);if($unpack.ExitCode){throw 'Committed delta unpack failed'}
}
[IO.File]::WriteAllText((Join-Path $source 'Directory.Build.props'),'<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>',$Utf8NoBom)
$units=Join-Path $source 'runtime/units'
foreach($name in 'GarrisonReceiptBridge.cs','GarrisonEquipmentContract.cs','FireSiphonerMelee.cs'){
 if((Get-Sha (Join-Path $units "src/$name")) -cne (Get-Sha (Join-Path $baselineSource "runtime/units/src/$name"))){throw "Protected installed source changed: $name"}
}
# Keep the production suite paired with the installed baseline. The committed
# project-file delta adds the Sentinel selector reference only; unrelated checks
# from newer work must not be layered over older preserved runtime sources.
foreach($file in Get-ChildItem -LiteralPath (Join-Path $baselineSource 'runtime/units/checks') -Recurse -File){
 if($file.FullName -match '[\\/](bin|obj)[\\/]' -or $file.Name -eq 'UnitsChecks.csproj'){continue}
 $relative=$file.FullName.Substring($baselineSource.TrimEnd('\').Length+1)
 if((Get-Sha (Join-Path $source $relative)) -cne (Get-Sha $file.FullName)){throw "Protected baseline check changed: $relative"}
}
foreach($project in 'ByzantineUnits.csproj','checks/UnitsChecks.csproj'){
 $build=Invoke-Native 'dotnet' @('build',(Join-Path $units $project),'-c','Release','--nologo','--no-incremental',"-p:GameDir=$($paths.Game)")
 [IO.File]::WriteAllText((Join-Path $run (($project -replace '[\\/]','_')+'.log')),$build.Output,$Utf8NoBom)
 if($build.ExitCode -or $build.Output -notmatch '(?m)^\s*0 Warning\(s\)'){throw "Build failed/warned: $($build.Output)"}
}
$dll=Join-Path $units 'bin/Release/net481/ByzantineUnits.dll'
if([Reflection.AssemblyName]::GetAssemblyName($dll).Version -ne [version]'0.1.50.0'){throw 'Expected Sentinel 0.1.50'}
$scope=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'sentinel-r70-release-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$installedDll,$dll,$paths.Game,(Join-Path $run 'compiled-scope.json'))
[IO.File]::WriteAllText((Join-Path $run 'compiled-scope.log'),$scope.Output,$Utf8NoBom)
if($scope.ExitCode){throw "Compiled preservation failed: $($scope.Output)"}
Write-Host $scope.Output
$trace=Join-Path $run 'playback_trace.json'
$check=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'sentinel-melee-checks/Checks.csproj'),'-c','Release','--',$trace)
if($check.ExitCode){throw "Actual selector regression failed: $($check.Output)"}
Write-Host $check.Output
$plan=[pscustomobject]@{version='0.1.50';sourceCommit=$commit;workingCandidate=[bool]$WorkingCandidate;run=$run;source=$source;units=$units;dll=$dll;info=(Join-Path $units 'info.json');
 baselineSha256=$baselineHash;baselineRecordSha256=(Get-Sha $RecordPath);dllSha256=(Get-Sha $dll);trace=$trace;compiledScope=(Join-Path $run 'compiled-scope.json');gameStarted=$false}
Write-Json (Join-Path $run 'build.json') $plan
if($OutputPlanPath){Write-Json $OutputPlanPath $plan}
Write-Host "BUILD PLAN: $(Join-Path $run 'build.json')"

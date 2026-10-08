# Scoped offline candidate. Reads the actual installed build snapshot, then
# applies only committed flame changes. Does not launch/control/write the game.
[CmdletBinding()]
param([string]$GamePath,[string]$SourceCommit='HEAD',[switch]$WorkingCandidate,[string]$OutputPlanPath)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
$paths=Get-UnitsPaths $GamePath; $before=Read-Record
$repo=Split-Path (Split-Path $PSScriptRoot)
$commit=(& git -C $repo rev-parse $SourceCommit).Trim()
$run=Join-Path ([IO.Path]::GetTempPath()) ('shcde-fire-incident-'+$commit.Substring(0,10)+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
$source=Join-Path $run 'src'; New-Item -ItemType Directory -Force $source | Out-Null
. (Join-Path $repo 'tools/dependencies/check_script_extender.ps1')
$seCurrency=Test-ScriptExtenderCurrency -GamePath $paths.Game
Write-Json (Join-Path $run 'script-extender-currency.json') $seCurrency
if(-not $seCurrency.passed){throw "Required dependency currency blocked: $($seCurrency.reason)"}
$delta=@('runtime/units/fire-stream-incident-release.json','runtime/units/src/FireAimRule.cs',
 'runtime/units/src/FireStreamRule.cs','runtime/units/src/FireSiphonerCombat.cs','runtime/units/src/FireSiphonerRange.cs',
 'runtime/units/src/FireSiphonerFlames.cs','runtime/units/src/FireDamageHook.cs',
 'runtime/units/checks/FireStreamChecks.cs','runtime/units/fire-stream-incident-check','runtime/units/fire-stream-scope-check')
$installedDll=Join-Path $paths.Target 'ByzantineUnits.dll'
$baselineHash=Get-Sha $installedDll; $recordHash=Get-Sha $RecordPath
$baselineSource=[string]$before.buildFolder
if(-not(Test-Path -LiteralPath (Join-Path $baselineSource 'runtime/units/src/FireSiphonerMelee.cs'))){throw 'Actual installed source snapshot missing; preserve/reconstruct before building.'}
foreach($file in Get-ChildItem -LiteralPath $baselineSource -Recurse -File){
 $relative=$file.FullName.Substring($baselineSource.TrimEnd('\').Length+1)
 if($relative -match '(^|[\\/])(bin|obj)([\\/]|$)'){continue}
 $to=Join-Path $source $relative; New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null
 Copy-Item -LiteralPath $file.FullName -Destination $to
}
if($WorkingCandidate){
 foreach($relative in $delta){
  $from=Join-Path $repo $relative; $to=Join-Path $source $relative
  if(Test-Path -LiteralPath $from -PathType Container){
   foreach($file in Get-ChildItem -LiteralPath $from -Recurse -File){
    if($file.FullName -match '[\\/](bin|obj)[\\/]'){continue}
    $dest=Join-Path $to $file.FullName.Substring($from.TrimEnd('\').Length+1)
    New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null; Copy-Item -LiteralPath $file.FullName -Destination $dest -Force
   }
  }else{Copy-Item -LiteralPath $from -Destination $to -Force}
 }
}else{
 $tar=Join-Path $run 'delta.tar'
 $export=Invoke-Native 'git' (@('-C',$repo,'archive','--format=tar','-o',$tar,$commit,'--')+$delta)
 if($export.ExitCode){throw 'Committed flame export failed.'}
 $unpack=Invoke-Native 'tar.exe' @('-xf',$tar,'-C',$source);if($unpack.ExitCode){throw 'Committed flame unpack failed.'}
}
$units=Join-Path $source 'runtime/units'
$release=Get-Content (Join-Path $units 'fire-stream-incident-release.json') -Raw | ConvertFrom-Json
if($before.version -cne $release.baselineVersion -or $baselineHash -cne $release.baselineSha256){throw 'Installed baseline changed; re-audit/rebase release descriptor. No files replaced.'}
# Version metadata in the shared tree is held by the Sentinel release. Change it
# only in this exported build, as specified by the committed release descriptor.
foreach($relative in @('ByzantineUnits.csproj','src/UnitsPlugin.cs','info.json')){
 $path=Join-Path $units $relative; $text=[IO.File]::ReadAllText($path)
 if(-not $text.Contains($release.baselineVersion)){throw "Expected baseline version in $relative"}
 [IO.File]::WriteAllText($path,$text.Replace([string]$release.baselineVersion,[string]$release.version),$Utf8NoBom)
}
[IO.File]::WriteAllText((Join-Path $source 'Directory.Build.props'),'<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>',$Utf8NoBom)
foreach($project in @('ByzantineUnits.csproj','checks/UnitsChecks.csproj')){
 $build=Invoke-Native 'dotnet' @('build',(Join-Path $units $project),'-c','Release','--nologo','--no-incremental',"-p:GameDir=$($paths.Game)")
 [IO.File]::WriteAllText((Join-Path $run (($project -replace '[\\/]','_')+'.log')),$build.Output,$Utf8NoBom)
 if($build.ExitCode -or $build.Output -notmatch '(?m)^\s*0 Warning\(s\)'){throw "Build failed/warned: $($build.Output)"}
}
$dll=Join-Path $units 'bin/Release/net481/ByzantineUnits.dll'
$scope=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'fire-stream-scope-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$installedDll,$dll,$paths.Game,(Join-Path $run 'compiled-scope.json'),$baselineHash)
if($scope.ExitCode){throw "Compiled preservation failed: $($scope.Output)"}; Write-Host $scope.Output
$regression=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'fire-stream-incident-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$dll,$paths.Game)
if($regression.ExitCode){throw "Incident regression failed: $($regression.Output)"};Write-Host $regression.Output
[IO.File]::WriteAllText((Join-Path $run 'regression.log'),$regression.Output,$Utf8NoBom)
$check=Invoke-Native 'dotnet' @((Join-Path $units 'checks/bin/Release/net9.0/UnitsChecks.dll'),$paths.Game,$units,(Join-Path $paths.Target 'units'),'installed')
[IO.File]::WriteAllText((Join-Path $run 'preflight.log'),$check.Output,$Utf8NoBom)
if($check.ExitCode -or $check.Output -notmatch 'ALL CHECKS PASSED'){throw "Production preflight failed: $($check.Output)"}
$passed=[regex]::Matches($check.Output,'(?m)^PASS ').Count
if((Get-Sha $RecordPath) -cne $recordHash -or (Get-Sha $installedDll) -cne $baselineHash -or
 (Get-Sha (Join-Path $paths.Game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -cne $seCurrency.installedSha256){throw 'Installed runtime/dependency baseline changed during build; re-audit.'}
$plan=[pscustomobject]@{version=$release.version;sourceCommit=$commit;workingCandidate=[bool]$WorkingCandidate;run=$run;source=$source;units=$units;dll=$dll;info=(Join-Path $units 'info.json');
 baselineVersion=$before.version;baselineSha256=$baselineHash;baselineRecordSha256=$recordHash;dllSha256=Get-Sha $dll;infoSha256=Get-Sha (Join-Path $units 'info.json');compiledScope=(Join-Path $run 'compiled-scope.json');compiledScopeSha256=Get-Sha (Join-Path $run 'compiled-scope.json');offlineChecks=$passed;scriptExtender=$seCurrency;gameStarted=$false}
Write-Json (Join-Path $run 'build.json') $plan
if($OutputPlanPath){Write-Json $OutputPlanPath $plan}
Write-Host "PASS $passed production checks; scoped candidate $($release.version): $(Join-Path $run 'build.json')"

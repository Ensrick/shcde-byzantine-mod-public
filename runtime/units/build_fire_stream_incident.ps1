# Scoped offline candidate. Reads the actual installed build snapshot, then
# applies only committed flame changes. Does not launch/control/write the game.
[CmdletBinding()]
param([string]$GamePath,[string]$SourceCommit='HEAD',[switch]$WorkingCandidate,[switch]$OfflineDependencyDiagnostic,[string]$PythonPath='python',[string]$OutputPlanPath)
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
if(-not $seCurrency.passed -and -not $OfflineDependencyDiagnostic){throw "Required dependency currency blocked: $($seCurrency.reason)"}
# Export only the correction and its checks. In particular, never overlay stale
# shared Fire/other-unit files onto the exact installed SE2.14 source snapshot.
$delta=@('runtime/units/fire-stream-incident-release.json',
 'runtime/units/src/FireSiphonerRange.cs','runtime/units/src/FireSiphonerPlanner.cs',
 'runtime/units/fire-startup-check','runtime/units/fire-stream-incident-check','runtime/units/fire-stream-scope-check',
 'runtime/units/checks/fire_release_receipts.py','runtime/units/checks/fire_siphoner_range_harness.py',
 'runtime/units/checks/fire_siphoner_native_harness.py')
$installedDll=Join-Path $paths.Target 'ByzantineUnits.dll'
$baselineHash=Get-Sha $installedDll; $recordHash=Get-Sha $RecordPath
$baselineInfoHash=Get-Sha (Join-Path $paths.Target 'info.json')
$nativeDll=Join-Path $paths.Game 'CrusaderDE.dll'
if(-not(Test-Path -LiteralPath $nativeDll)){$nativeDll=Join-Path $paths.Game 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'}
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
$receipts=Join-Path $units 'checks/fire_release_receipts.py'
$environmentBefore=Join-Path $run 'environment-before.json'
$envBefore=Invoke-Native $PythonPath @($receipts,'environment',$paths.Game,$environmentBefore)
if($envBefore.ExitCode){throw "Initial environment fingerprint failed: $($envBefore.Output)"}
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
$scope=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'fire-stream-scope-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$installedDll,$dll,$paths.Game,(Join-Path $run 'compiled-scope.json'),$baselineHash,$release.version)
if($scope.ExitCode){throw "Compiled preservation failed: $($scope.Output)"}; Write-Host $scope.Output
$regression=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'fire-stream-incident-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$dll,$paths.Game)
if($regression.ExitCode){throw "Incident regression failed: $($regression.Output)"};Write-Host $regression.Output
[IO.File]::WriteAllText((Join-Path $run 'regression.log'),$regression.Output,$Utf8NoBom)
$check=Invoke-Native 'dotnet' @((Join-Path $units 'checks/bin/Release/net9.0/UnitsChecks.dll'),$paths.Game,$units,(Join-Path $paths.Target 'units'),'installed')
[IO.File]::WriteAllText((Join-Path $run 'preflight.log'),$check.Output,$Utf8NoBom)
if($check.ExitCode -or $check.Output -notmatch 'ALL CHECKS PASSED'){throw "Production preflight failed: $($check.Output)"}
$passed=[regex]::Matches($check.Output,'(?m)^PASS ').Count
$requiredChecks=New-Object System.Collections.Generic.List[object]
function Add-Check([string]$name,[string]$raw,[string[]]$scenarios,[string]$limits,[string]$producer,[string[]]$command,[string[]]$additionalCommand=@()){
 $out=Join-Path $run ($name+'-receipt.json')
 $arguments=@('-I',$receipts,'check',$name,$dll,$commit,(Join-Path $paths.Game 'BepInEx/plugins/000shcdese/SHCDESE.dll'),$raw,$out,'--limits',$limits,'--producer',$producer,'--command-json',(ConvertTo-Json -InputObject @($command) -Compress),'--exit-code','0')
 if($additionalCommand.Count){$arguments+=@('--command-json',(ConvertTo-Json -InputObject @($additionalCommand) -Compress))}
 foreach($scenario in $scenarios){$arguments+=@('--scenario',$scenario)}
 $result=Invoke-Native $PythonPath $arguments
 if($result.ExitCode){throw "Evidence wrapper failed: $($result.Output)"}
 $requiredChecks.Add([pscustomobject]@{name=$name;path=$out;sha256=Get-Sha $out})
}
Add-Check 'scope' (Join-Path $run 'compiled-scope.json') @('unrelated compiled methods/layouts identical','withdrawn custom attack audio remains absent') 'Compiled IL preservation, not live gameplay.' (Join-Path $units 'fire-stream-scope-check/bin/Release/net9.0/Checks.dll') @('dotnet','run','--project',(Join-Path $units 'fire-stream-scope-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$installedDll,$dll,$paths.Game,(Join-Path $run 'compiled-scope.json'),$baselineHash,$release.version)
Add-Check 'incident' (Join-Path $run 'regression.log') @('compiled eight-facing reach and pursuit policy','render/damage handoff and pulse contract') 'Offline compiled policy tests; does not exercise map traversal.' (Join-Path $units 'fire-stream-incident-check/bin/Release/net9.0/Checks.dll') @('dotnet','run','--project',(Join-Path $units 'fire-stream-incident-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$dll,$paths.Game)
Add-Check 'production' (Join-Path $run 'preflight.log') @('production assets masks voices and route policies') 'Offline installed-asset checks; no game launch.' (Join-Path $units 'checks/bin/Release/net9.0/UnitsChecks.dll') @('dotnet',(Join-Path $units 'checks/bin/Release/net9.0/UnitsChecks.dll'),$paths.Game,$units,(Join-Path $paths.Target 'units'),'installed')
# These two suites execute the pinned native instruction stream in isolated
# Unicorn memory, with their simulated callback/pathfinding boundaries recorded.
foreach($suite in @(@('native-range','fire_siphoner_range_harness.py'),@('native-burn','fire_siphoner_native_harness.py'))){
 $raw=Join-Path $run ($suite[0]+'.json')
 $nativeArgs=@('-I',(Join-Path $units ('checks/'+$suite[1])),$nativeDll)
 if($suite[0] -eq 'native-burn'){$nativeArgs+=@('--output',$raw)}else{$nativeArgs+=@($raw)}
 $native=Invoke-Native $PythonPath $nativeArgs
 if($native.ExitCode){throw "$($suite[0]) failed: $($native.Output)"}
 Add-Check $suite[0] $raw @('pinned native instruction cases') 'Native code emulated offline; managed callbacks/external callees and pathfinding success are explicitly simulated in raw receipt.' (Join-Path $units ('checks/'+$suite[1])) (@($PythonPath)+$nativeArgs)
}
$startupRaw=Join-Path $run 'startup-and-planner.json'
$startup=Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'fire-startup-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$dll,$paths.Game,$startupRaw)
[IO.File]::WriteAllText((Join-Path $run 'startup-and-planner.log'),$startup.Output,$Utf8NoBom)
if($startup.ExitCode){throw "Production startup/projectile/planner gate failed: $($startup.Output)"}
$startupReceipt=Get-Content -LiteralPath $startupRaw -Raw | ConvertFrom-Json
if($startupReceipt.schema -cne 'fire_production_startup_checks/1' -or
 $startupReceipt.passed -isnot [bool] -or -not $startupReceipt.passed -or
 $startupReceipt.actualProductionConstructorSucceeded -isnot [bool] -or -not $startupReceipt.actualProductionConstructorSucceeded -or
 $startupReceipt.actualRegisteredSESubject -isnot [bool] -or -not $startupReceipt.actualRegisteredSESubject -or
 $startupReceipt.candidateSha256 -cne (Get-Sha $dll) -or
 $startupReceipt.scriptExtenderSha256 -cne $seCurrency.installedSha256 -or
 @($startupReceipt.startupScenarios).Count -eq 0 -or @($startupReceipt.plannerScenarios).Count -eq 0 -or
 @($startupReceipt.scenarios | Where-Object {$_.passed -isnot [bool] -or -not $_.passed}).Count){throw 'Production startup/planner result schema, scenarios or identity mismatch.'}
$startupCommand=@('dotnet','run','--project',(Join-Path $units 'fire-startup-check/Checks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$dll,$paths.Game,$startupRaw)
Add-Check 'startup' $startupRaw @($startupReceipt.startupScenarios | ForEach-Object {$_.name}) 'Process-local native fixture and real production constructors/subscriptions; game engine/map state is simulated, no game launch.' (Join-Path $units 'fire-startup-check/bin/Release/net9.0/Checks.dll') $startupCommand
Add-Check 'planner' $startupRaw @($startupReceipt.plannerScenarios | ForEach-Object {$_.name}) 'Actual SE wrapper and production adapter with isolated native planner stub; no live pathfinding claim.' (Join-Path $units 'fire-startup-check/bin/Release/net9.0/Checks.dll') $startupCommand
$abi=Join-Path $repo 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
$abiRaw=Join-Path $run 'candidate-abi.json'
$abiCandidate=Invoke-Native 'dotnet' @($abi,'--game',$paths.Game,'--native','--env',$dll,'--plugin',$dll,'--json',$abiRaw)
if($abiCandidate.ExitCode){throw "Candidate ABI failed: $($abiCandidate.Output)"}
$abiStack=Invoke-Native 'dotnet' @($abi,'--game',$paths.Game,'--native','--env',$dll,'--json',(Join-Path $run 'candidate-stack-abi.json'))
if($abiStack.ExitCode){throw "Assembled-stack ABI failed: $($abiStack.Output)"}
[IO.File]::WriteAllText((Join-Path $run 'candidate-abi.log'),($abiCandidate.Output+[Environment]::NewLine+$abiStack.Output),$Utf8NoBom)
Add-Check 'candidate-abi' (Join-Path $run 'candidate-abi.log') @('candidate native/managed ABI','all installed dependents resolve against candidate') 'Binding/native ownership inventory; runtime startup covered separately.' $abi @('dotnet',$abi,'--game',$paths.Game,'--native','--env',$dll,'--plugin',$dll,'--json',$abiRaw) @('dotnet',$abi,'--game',$paths.Game,'--native','--env',$dll,'--json',(Join-Path $run 'candidate-stack-abi.json'))
$environment=Join-Path $run 'environment.json'
$envResult=Invoke-Native $PythonPath @($receipts,'environment',$paths.Game,$environment)
if($envResult.ExitCode){throw "Environment fingerprint failed: $($envResult.Output)"}
if((Get-Sha $environment) -cne (Get-Sha $environmentBefore)){throw 'Game environment changed during build/tests; discard staging and rebuild.'}
if((Get-Sha $RecordPath) -cne $recordHash -or (Get-Sha $installedDll) -cne $baselineHash -or
 (Get-Sha (Join-Path $paths.Game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -cne $seCurrency.installedSha256){throw 'Installed runtime/dependency baseline changed during build; re-audit.'}
$plan=[pscustomobject]@{version=$release.version;sourceCommit=$commit;workingCandidate=[bool]$WorkingCandidate;offlineDependencyDiagnostic=[bool]$OfflineDependencyDiagnostic;promotable=([bool]$seCurrency.passed -and -not $WorkingCandidate -and -not $OfflineDependencyDiagnostic);run=$run;source=$source;units=$units;dll=$dll;info=(Join-Path $units 'info.json');
 baselineVersion=$before.version;baselineSha256=$baselineHash;baselineInfoSha256=$baselineInfoHash;baselineRecordSha256=$recordHash;dllSha256=Get-Sha $dll;infoSha256=Get-Sha (Join-Path $units 'info.json');compiledScope=(Join-Path $run 'compiled-scope.json');compiledScopeSha256=Get-Sha (Join-Path $run 'compiled-scope.json');offlineChecks=$passed;scriptExtender=$seCurrency;requiredChecks=@($requiredChecks.ToArray());environmentReceipt=[pscustomobject]@{path=$environment;sha256=Get-Sha $environment};releaseDescriptor=[pscustomobject]@{path=(Join-Path $units 'fire-stream-incident-release.json');sha256=Get-Sha (Join-Path $units 'fire-stream-incident-release.json')};abiCheckSha256=Get-Sha $abi;gameStarted=$false}
Write-Json (Join-Path $run 'build.json') $plan
if($OutputPlanPath){Write-Json $OutputPlanPath $plan}
Write-Host "PASS $passed production checks; scoped candidate $($release.version): $(Join-Path $run 'build.json')"

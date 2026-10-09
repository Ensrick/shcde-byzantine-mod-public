# Failed 0.1.3 production controller/order eligibility and settled attack tail RED; candidate GREEN.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$GamePath,[string]$RepoPath,
      [string]$BaselineCommit='2d8f133257801baf8f6e7cbe0b2f3dd24606c24d')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '..\..\units\common.ps1')
if(-not $RepoPath){$RepoPath=(Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path}
$candidate=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$run=Join-Path ([IO.Path]::GetTempPath()) ('icon-chaining-regression-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run | Out-Null
$export=Invoke-Native git @('-C',$RepoPath,'archive','--format=tar','-o',(Join-Path $run 'baseline.tar'),$BaselineCommit,'--','runtime/icon-bearer/src')
if($export.ExitCode -ne 0){throw $export.Output}
$extract=Invoke-Native tar.exe @('-xf',(Join-Path $run 'baseline.tar'),'-C',$run)
if($extract.ExitCode -ne 0){throw $extract.Output}
foreach($name in @('IconBearerController.cs','IconBearerRule.cs')) {
 Copy-Item -LiteralPath (Join-Path $run ('runtime\icon-bearer\src\'+$name)) -Destination (Join-Path $run $name)
}
foreach($name in @('Program.cs','TestEnvironment.cs','NativeOrderChecks.cs')) {
 Copy-Item -LiteralPath (Join-Path $candidate ('checks\'+$name)) -Destination (Join-Path $run $name)
}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot '..\..\units\src\NativeGuard.cs') -Destination (Join-Path $run 'NativeGuard.cs')
$proj=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'ControllerChecks.csproj')).Replace('../src/','').Replace('../../units/src/','')
[IO.File]::WriteAllText((Join-Path $run 'ControllerChecks.csproj'),$proj,$Utf8NoBom)
function Run-Case {
 $build=Invoke-Native dotnet @('build',(Join-Path $run 'ControllerChecks.csproj'),'-c','Release','--no-incremental',"-p:GameDir=$GamePath")
 if($build.ExitCode -ne 0){throw $build.Output}
 return Invoke-Native dotnet @('run','--no-build','--project',(Join-Path $run 'ControllerChecks.csproj'),'-c','Release','--',$GamePath,'--chaining-regression')
}
$red=Run-Case
[IO.File]::WriteAllText((Join-Path $run 'baseline-red.log'),$red.Output,$Utf8NoBom)
if($red.ExitCode -ne 17 -or $red.Output -notmatch 'EXPECTED_HEALER_ONLY_ORDER_REJECTION' -or $red.Output -notmatch 'EXPECTED_SETTLED_POSE_GAP') {throw "Unexpected baseline result: $($red.Output)"}
Write-Output 'RED: committed 0.1.3 rejects native enemy attack cursor/order and plays the settled-pose tail.'
foreach($name in @('IconBearerController.cs','IconBearerRule.cs')) {Copy-Item -LiteralPath (Join-Path $candidate ('src\'+$name)) -Destination (Join-Path $run $name) -Force}
$green=Run-Case
[IO.File]::WriteAllText((Join-Path $run 'candidate-green.log'),$green.Output,$Utf8NoBom)
if($green.ExitCode -ne 0 -or $green.Output -notmatch 'ATTACK_ORDER_PASS' -or $green.Output -notmatch 'CHAIN_TAIL_PASS' -or $green.Output -notmatch 'NATIVE_ORDER queued=1 command=4 target=2 global=102') {throw $green.Output}
Write-Output 'GREEN: actual native cursor, right-click order construction and exact selection gate pass; R19 full cut recovery chains after61 beats; original thrust tail excluded.'

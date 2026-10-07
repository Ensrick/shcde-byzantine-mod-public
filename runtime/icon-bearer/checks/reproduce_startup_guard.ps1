# Run the same production-adapter regression against the failed commit and candidate.
[CmdletBinding()]
param([string]$BaselineCommit='c7baa4980d221a8ce0e3e7545c49a5073374f157')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '..\..\units\common.ps1')
$repo=if ($env:ICON_BEARER_REGRESSION_REPO) {$env:ICON_BEARER_REGRESSION_REPO} else {(Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path}
$candidate=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$run=Join-Path ([IO.Path]::GetTempPath()) ('icon-guard-regression-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run | Out-Null
$export=Invoke-Native git @('-C',$repo,'archive','--format=tar','-o',(Join-Path $run 'baseline.tar'),$BaselineCommit,'--','runtime/icon-bearer/src/IdentityAdapter.cs')
if ($export.ExitCode -ne 0) {throw $export.Output}
$extract=Invoke-Native tar.exe @('-xf',(Join-Path $run 'baseline.tar'),'-C',$run)
if ($extract.ExitCode -ne 0) {throw $extract.Output}
Copy-Item -LiteralPath (Join-Path $candidate 'startup-checks\TestEnvironment.cs') -Destination (Join-Path $run 'TestEnvironment.cs')
Copy-Item -LiteralPath (Join-Path $candidate 'src\IconBearerRule.cs') -Destination (Join-Path $run 'IconBearerRule.cs')
[IO.File]::WriteAllText((Join-Path $run 'Guard.csproj'),@'
<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net9.0</TargetFramework><EnableDefaultCompileItems>false</EnableDefaultCompileItems><TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup><ItemGroup><Compile Include="Program.cs"/><Compile Include="TestEnvironment.cs"/><Compile Include="IconBearerRule.cs"/><Compile Include="IdentityAdapter.cs"/></ItemGroup></Project>
'@,$Utf8NoBom)
[IO.File]::WriteAllText((Join-Path $run 'Program.cs'),@'
using System;
using BepInEx.Bootstrap;
using ByzantineIconBearer;
using ByzantineUnits;
internal static class Program {
 static int Main() {
  UnitSprites.Reset();var owner=new UnitsPlugin{Destroyed=true};
  Chainloader.PluginInfos["ByzantineUnits"]=new PluginInfo{Instance=owner};
  if(owner!=null||ReferenceEquals(owner,null))throw new Exception("Invalid fixture");
  if(!new IdentityAdapter().Initialize()){
   Console.Error.WriteLine("EXPECTED_BASELINE_DEFECT: actual adapter rejected surviving managed owner state.");return 17;
  }
  Console.WriteLine("GUARD_INITIALIZED: actual adapter accepts surviving managed owner state.");return 0;
 }
}
'@,$Utf8NoBom)
Copy-Item -LiteralPath (Join-Path $run 'runtime\icon-bearer\src\IdentityAdapter.cs') -Destination (Join-Path $run 'IdentityAdapter.cs')
$built=Invoke-Native dotnet @('build',(Join-Path $run 'Guard.csproj'),'-c','Release','--no-incremental')
if ($built.ExitCode -ne 0) {throw $built.Output}
$red=Invoke-Native dotnet @('run','--no-build','--project',(Join-Path $run 'Guard.csproj'),'-c','Release')
[IO.File]::WriteAllText((Join-Path $run 'baseline-red.log'),$red.Output,$Utf8NoBom)
if ($red.ExitCode -ne 17 -or $red.Output -notmatch 'EXPECTED_BASELINE_DEFECT') {throw "Unexpected baseline result; not evidence of the known defect: $($red.Output)"}
Write-Host 'RED: failed committed production adapter reproduces the exact startup rejection.'
Copy-Item -LiteralPath (Join-Path $candidate 'src\IdentityAdapter.cs') -Destination (Join-Path $run 'IdentityAdapter.cs') -Force
# Copy-Item preserves source mtime; the candidate can be older than the baseline
# build. Force recompilation so stale incremental output cannot fake RED/GREEN.
$built=Invoke-Native dotnet @('build',(Join-Path $run 'Guard.csproj'),'-c','Release','--no-incremental')
if ($built.ExitCode -ne 0) {throw $built.Output}
$green=Invoke-Native dotnet @('run','--no-build','--project',(Join-Path $run 'Guard.csproj'),'-c','Release')
[IO.File]::WriteAllText((Join-Path $run 'candidate-green.log'),$green.Output,$Utf8NoBom)
if ($green.ExitCode -ne 0 -or $green.Output -notmatch 'GUARD_INITIALIZED') {throw $green.Output}
Write-Host 'GREEN: candidate production adapter passes the same regression. No game launched.'

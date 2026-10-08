# Same actual production entry/identity/loader/paint: absent 0.1.4 RED, approved R11 GREEN.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$AtlasPath,[Parameter(Mandatory)][string]$VictoryPath,
      [Parameter(Mandatory)][string]$GamePath,[string]$RepoPath,
      [string]$BaselineCommit='470c62bcac08f046f399633dbf2f6fd90bdd4ffb')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '../../units/common.ps1')
if(-not $RepoPath){$RepoPath=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path}
$candidate=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$run=Join-Path ([IO.Path]::GetTempPath()) ('icon-victory-regression-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run | Out-Null
$export=Invoke-Native git @('-C',$RepoPath,'archive','--format=tar','-o',(Join-Path $run 'baseline.tar'),$BaselineCommit,'--','runtime/icon-bearer/src')
if($export.ExitCode){throw $export.Output}
$extract=Invoke-Native tar.exe @('-xf',(Join-Path $run 'baseline.tar'),'-C',$run)
if($extract.ExitCode){throw $extract.Output}
$managed=@('Plugin.cs','IdentityAdapter.cs','IconBearerRule.cs','Diagnostics.cs','AttackArt.cs','AtlasJson.cs','AttackManifest.cs','SpriteScale.cs')
foreach($name in $managed){Copy-Item -LiteralPath (Join-Path $run ('runtime/icon-bearer/src/'+$name)) -Destination (Join-Path $run $name)}
Copy-Item -LiteralPath (Join-Path $candidate 'src/VictorySequence.cs') -Destination (Join-Path $run 'VictorySequence.cs')
foreach($name in @('Program.cs','TestEnvironment.cs','VictoryChecks.cs')){Copy-Item -LiteralPath (Join-Path $candidate ('startup-checks/'+$name)) -Destination (Join-Path $run $name)}
[IO.File]::WriteAllText((Join-Path $run 'Victory.csproj'),@'
<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net9.0</TargetFramework><EnableDefaultCompileItems>false</EnableDefaultCompileItems><TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup><ItemGroup><Compile Include="*.cs"/></ItemGroup></Project>
'@,$Utf8NoBom)
$prior=$env:ICON_BEARER_TEST_VICTORY_ATLAS
try{
 $env:ICON_BEARER_TEST_VICTORY_ATLAS=[IO.Path]::GetFullPath($VictoryPath)
 $build=Invoke-Native dotnet @('build',(Join-Path $run 'Victory.csproj'),'-c','Release','--no-incremental');if($build.ExitCode){throw $build.Output}
 $red=Invoke-Native dotnet @('run','--no-build','--project',(Join-Path $run 'Victory.csproj'),'-c','Release','--',$AtlasPath,'--victory-regression')
 if($red.ExitCode -ne 17 -or $red.Output -notmatch 'EXPECTED_MISSING_PRIVATE_VICTORY_ROUTE'){throw "Unexpected baseline result: $($red.Output)"}
 [IO.File]::WriteAllText((Join-Path $run 'baseline-red.log'),$red.Output,$Utf8NoBom)
 Write-Output 'RED: actual committed 0.1.4 paints idle after developer Cheer; no private victory route.'
 foreach($name in $managed){Copy-Item -LiteralPath (Join-Path $candidate ('src/'+$name)) -Destination (Join-Path $run $name) -Force}
 $build=Invoke-Native dotnet @('build',(Join-Path $run 'Victory.csproj'),'-c','Release','--no-incremental');if($build.ExitCode){throw $build.Output}
 $green=Invoke-Native dotnet @('run','--no-build','--project',(Join-Path $run 'Victory.csproj'),'-c','Release','--',$AtlasPath,'--victory-regression')
 [IO.File]::WriteAllText((Join-Path $run 'candidate-green.log'),$green.Output,$Utf8NoBom)
 if($green.ExitCode -or $green.Output -notmatch 'ALL ICON BEARER VICTORY CHECKS PASSED'){throw $green.Output}
 Write-Output $green.Output
}finally{$env:ICON_BEARER_TEST_VICTORY_ATLAS=$prior}

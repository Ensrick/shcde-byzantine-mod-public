# Same actual loader source in the game's Mono: failed release RED, candidate GREEN.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$GamePath,
      [Parameter(Mandatory=$true)][string]$AtlasPath,
      [string]$RepoPath,
      [string]$BaselineCommit='d414e3b9e4414ed5773196752e9ace76bbd4c28a')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '..\..\units\common.ps1')
if(-not $RepoPath){$RepoPath=(Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path}
$candidate=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$run=Join-Path ([IO.Path]::GetTempPath()) ('icon-serialization-regression-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run | Out-Null
$export=Invoke-Native git @('-C',$RepoPath,'archive','--format=tar','-o',(Join-Path $run 'baseline.tar'),$BaselineCommit,'--','runtime/icon-bearer/src/AttackArt.cs')
if($export.ExitCode -ne 0){throw $export.Output}
$extract=Invoke-Native tar.exe @('-xf',(Join-Path $run 'baseline.tar'),'-C',$run)
if($extract.ExitCode -ne 0){throw $extract.Output}
Copy-Item -LiteralPath (Join-Path $candidate 'startup-checks\TestEnvironment.cs') -Destination (Join-Path $run 'TestEnvironment.cs')
foreach($name in @('IdentityAdapter.cs','IconBearerRule.cs','AtlasJson.cs','AttackManifest.cs','VictorySequence.cs')) {
 Copy-Item -LiteralPath (Join-Path $candidate ('src\'+$name)) -Destination (Join-Path $run $name)
}
Copy-Item -LiteralPath (Join-Path $run 'runtime\icon-bearer\src\AttackArt.cs') -Destination (Join-Path $run 'AttackArt.cs')
[IO.File]::WriteAllText((Join-Path $run 'Loader.csproj'),@'
<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net481</TargetFramework><LangVersion>latest</LangVersion><TreatWarningsAsErrors>true</TreatWarningsAsErrors><EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup><ItemGroup><Compile Include="*.cs"/><Reference Include="System.Runtime.Serialization"/><Reference Include="System.Memory"><HintPath>$(GameDir)/BepInEx/plugins/000shcdese/System.Memory.dll</HintPath><Private>false</Private></Reference></ItemGroup></Project>
'@,$Utf8NoBom)
[IO.File]::WriteAllText((Join-Path $run 'Program.cs'),@'
using System;
using System.IO;
using System.Runtime.CompilerServices;
using ByzantineIconBearer;
internal static class Program {
 [MethodImpl(MethodImplOptions.NoInlining)] private static void Load(string atlas){using(var art=new AttackArt(atlas)) {}}
 static int Main(string[] args) {
  try {Load(args[0]);Console.WriteLine("ACTUAL_ATTACK_ART_MONO_LOADED");return 0;}
  catch(FileNotFoundException ex) {
   if(ex.FileName==null||!ex.FileName.StartsWith("System.Runtime.Serialization",StringComparison.Ordinal))throw;
   Console.WriteLine("EXPECTED_MONO_SERIALIZATION_FAILURE: "+ex.FileName);return 17;
  }
 }
}
'@,$Utf8NoBom)
function Run-LoaderFixture {
 $build=Invoke-Native dotnet @('build',(Join-Path $run 'Loader.csproj'),'-c','Release','--no-incremental',"-p:GameDir=$GamePath")
 if($build.ExitCode -ne 0){throw $build.Output}
 return Invoke-Native py @('-3.13','-B',(Join-Path $candidate 'checks\run_game_mono.py'),'--game',$GamePath,
  '--assembly',(Join-Path $run 'bin\Release\net481\Loader.exe'),'--atlas',$AtlasPath)
}
$red=Run-LoaderFixture
[IO.File]::WriteAllText((Join-Path $run 'baseline-red.log'),$red.Output,$Utf8NoBom)
if($red.ExitCode -ne 17 -or $red.Output -notmatch 'EXPECTED_MONO_SERIALIZATION_FAILURE') {
 throw "Unexpected baseline result, not the known live failure: $($red.Output)"
}
Write-Output 'RED: committed 0.1.1 production AttackArt throws the exact missing-serialization error in installed game Mono.'
Copy-Item -LiteralPath (Join-Path $candidate 'src\AttackArt.cs') -Destination (Join-Path $run 'AttackArt.cs') -Force
$green=Run-LoaderFixture
[IO.File]::WriteAllText((Join-Path $run 'candidate-green.log'),$green.Output,$Utf8NoBom)
if($green.ExitCode -ne 0 -or $green.Output -notmatch 'ACTUAL_ATTACK_ART_MONO_LOADED'){throw $green.Output}
Write-Output 'GREEN: candidate production AttackArt loads the unchanged attack atlas in the same installed Mono runtime.'

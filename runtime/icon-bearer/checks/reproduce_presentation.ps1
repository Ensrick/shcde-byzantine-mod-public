# Production entry/painting and clocks: installed 0.1.2 RED, requested tuning GREEN.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$AtlasPath,
      [string]$RepoPath,
      [string]$BaselineCommit='2bd8453bd8172e1b0c19ac7cad793e598c842a38')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '..\..\units\common.ps1')
if(-not $RepoPath){$RepoPath=(Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path}
$candidate=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$run=Join-Path ([IO.Path]::GetTempPath()) ('icon-presentation-regression-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run | Out-Null
$export=Invoke-Native git @('-C',$RepoPath,'archive','--format=tar','-o',(Join-Path $run 'baseline.tar'),$BaselineCommit,'--','runtime/icon-bearer/src')
if($export.ExitCode -ne 0){throw $export.Output}
$extract=Invoke-Native tar.exe @('-xf',(Join-Path $run 'baseline.tar'),'-C',$run)
if($extract.ExitCode -ne 0){throw $extract.Output}
$managed=@('Plugin.cs','IdentityAdapter.cs','IconBearerRule.cs','Diagnostics.cs','AttackArt.cs','AtlasJson.cs','AttackManifest.cs')
foreach($name in $managed){Copy-Item -LiteralPath (Join-Path $run ('runtime\icon-bearer\src\'+$name)) -Destination (Join-Path $run $name)}
Copy-Item -LiteralPath (Join-Path $candidate 'src\SpriteScale.cs') -Destination (Join-Path $run 'SpriteScale.cs')
Copy-Item -LiteralPath (Join-Path $candidate 'src\VictorySequence.cs') -Destination (Join-Path $run 'VictorySequence.cs')
Copy-Item -LiteralPath (Join-Path $candidate 'startup-checks\VictoryChecks.cs') -Destination (Join-Path $run 'VictoryChecks.cs')
foreach($name in @('Program.cs','TestEnvironment.cs')){Copy-Item -LiteralPath (Join-Path $candidate ('startup-checks\'+$name)) -Destination (Join-Path $run $name)}
[IO.File]::WriteAllText((Join-Path $run 'Presentation.csproj'),@'
<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net9.0</TargetFramework><EnableDefaultCompileItems>false</EnableDefaultCompileItems><TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup><ItemGroup><Compile Include="*.cs"/></ItemGroup></Project>
'@,$Utf8NoBom)
$built=Invoke-Native dotnet @('build',(Join-Path $run 'Presentation.csproj'),'-c','Release','--no-incremental')
if($built.ExitCode -ne 0){throw $built.Output}
$red=Invoke-Native dotnet @('run','--no-build','--project',(Join-Path $run 'Presentation.csproj'),'-c','Release','--',$AtlasPath,'--presentation-regression')
[IO.File]::WriteAllText((Join-Path $run 'baseline-red.log'),$red.Output,$Utf8NoBom)
if($red.ExitCode -ne 17 -or $red.Output -notmatch 'EXPECTED_PREVIOUS_SIZE' -or $red.Output -notmatch 'EXPECTED_PREVIOUS_TIMING'){throw "Unexpected baseline failure: $($red.Output)"}
Write-Output 'RED: committed 0.1.2 production painting keeps full size and attack clocks remain 195/98 beats.'
foreach($name in $managed){Copy-Item -LiteralPath (Join-Path $candidate ('src\'+$name)) -Destination (Join-Path $run $name) -Force}
$built=Invoke-Native dotnet @('build',(Join-Path $run 'Presentation.csproj'),'-c','Release','--no-incremental')
if($built.ExitCode -ne 0){throw $built.Output}
$green=Invoke-Native dotnet @('run','--no-build','--project',(Join-Path $run 'Presentation.csproj'),'-c','Release','--',$AtlasPath,'--presentation-regression')
[IO.File]::WriteAllText((Join-Path $run 'candidate-green.log'),$green.Output,$Utf8NoBom)
if($green.ExitCode -ne 0 -or $green.Output -notmatch 'PRESENTATION_SIZE_PASS' -or $green.Output -notmatch 'PRESENTATION_TIMING_PASS'){throw $green.Output}
Write-Output 'GREEN: same production Paint uses95% geometry, R19 cut61-beat clock and unchanged64-beat thrust; original pivots/materials retained.'

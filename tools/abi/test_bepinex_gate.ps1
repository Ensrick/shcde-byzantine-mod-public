[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$GamePath,   # the game: only read (its BepInEx core is copied, never changed)
 [Parameter(Mandatory=$true)][string]$WorkRoot,   # fresh folder for the candidate cores and reports
 [string]$OldCore                                 # optional: a previous official core (for example the 5.4.23.4 backup), expected to pass
)
# Tests check_candidate_bepinex.py (AUDIT_2026-10-08.md D6) without touching the game:
#   1. the installed core as its own candidate passes (no false alarm);
#   2. a core whose BepInEx.dll lost BaseUnityPlugin.get_Logger fails and names the plugins that use it;
#   3. a core without Mono.Cecil.dll fails and names the assemblies that reference it;
#   4. (with -OldCore) the previous official core passes.
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$game=[IO.Path]::GetFullPath($GamePath)
$core=Join-Path $game 'BepInEx/core'
if(Test-Path -LiteralPath $WorkRoot){throw 'Use a fresh work root.'}
$work=[IO.Path]::GetFullPath($WorkRoot)
if($work.StartsWith($game,[StringComparison]::OrdinalIgnoreCase)){throw 'Work root must be outside the game.'}
New-Item -ItemType Directory -Path $work | Out-Null
$gate=Join-Path $repo 'tools/abi/check_candidate_bepinex.py'
function CopyCore([string]$name,[string[]]$skip){
 $d=Join-Path $work $name; New-Item -ItemType Directory -Path $d | Out-Null
 Get-ChildItem -LiteralPath $core -File | Where-Object { $skip -notcontains $_.Name } | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $d }
 return $d
}
function Gate([string]$candidate,[string]$name){
 $out=& py -3 $gate --game $game --candidate-core $candidate --json (Join-Path $work "$name.json") 2>&1 | Out-String
 [IO.File]::WriteAllText((Join-Path $work "$name.txt"),$out)
 return @{Code=$LASTEXITCODE;Out=$out}
}
$pass=0

# 1. Same core: no false alarm.
$r=Gate (CopyCore 'same' @()) 'same'
if($r.Code -ne 0 -or $r.Out -notmatch 'GATE PASS'){throw "FAIL 1: the installed core as candidate did not pass:`n$($r.Out)"}
Write-Output 'PASS 1: the installed core as its own candidate passes'; $pass++

# 2. API break inside BepInEx.dll.
dotnet build (Join-Path $repo 'tools/abi/AbiTests/AbiTests.csproj') -c Release -nologo -v q | Out-Null
$mut=CopyCore 'renamed-logger' @('BepInEx.dll')
& dotnet (Join-Path $repo 'tools/abi/AbiTests/bin/Release/net9.0/AbiTests.dll') rename-member (Join-Path $core 'BepInEx.dll') (Join-Path $mut 'BepInEx.dll') 'BepInEx.BaseUnityPlugin' 'get_Logger' 'get_Logger_removed_by_test' | Out-Null
if($LASTEXITCODE -ne 0){throw 'FAIL 2: could not write the mutated BepInEx.dll'}
$r=Gate $mut 'renamed-logger'
if($r.Code -ne 2 -or $r.Out -notmatch 'NEW .*MISSING-METHOD: \[BepInEx\].*BaseUnityPlugin::get_Logger'){throw "FAIL 2: a removed BaseUnityPlugin.Logger was not reported:`n$($r.Out)"}
$n=([regex]::Matches($r.Out,'(?m)^NEW ')).Count
Write-Output "PASS 2: a core that drops BaseUnityPlugin.Logger fails with $n new break(s), each naming the plugin"; $pass++

# 3. Missing core assembly.
$r=Gate (CopyCore 'no-cecil' @('Mono.Cecil.dll')) 'no-cecil'
if($r.Code -ne 2 -or $r.Out -notmatch 'NEW .*MISSING-ASSEMBLY: Mono\.Cecil'){throw "FAIL 3: a core without Mono.Cecil was not reported:`n$($r.Out)"}
Write-Output 'PASS 3: a core without Mono.Cecil.dll fails and names its users'; $pass++

# 4. Previous official core.
if($OldCore){
 $r=Gate ([IO.Path]::GetFullPath($OldCore)) 'old-core'
 if($r.Code -ne 0){throw "FAIL 4: the previous official core did not pass:`n$($r.Out)"}
 Write-Output 'PASS 4: the previous official core passes'; $pass++
}
Write-Output "PASS $pass BepInEx gate scenarios (reports in $work)"

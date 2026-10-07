param([Parameter(Mandatory)][string]$PythonPath,
 [Parameter(Mandatory)][string]$OutputRoot)
$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$trace=Join-Path $OutputRoot 'playback_trace.json'
# No game mutation is permitted before this command succeeds. Compile current
# selector source; an old saved trace is insufficient to bless changed code.
& dotnet run --project "$repoRoot/runtime/units/sentinel-melee-checks/Checks.csproj" -- $trace
if($LASTEXITCODE){throw 'Dense melee selector regression checks failed'}
& $PythonPath "$repoRoot/tools/check_animation_playback.py" --contract "$PSScriptRoot/playback_contract.json" --trace $trace --root $OutputRoot --release --report "$OutputRoot/release_gate.json"
if($LASTEXITCODE){throw 'Sentinel playback release gate failed. Read release_gate.json; missing author review or incomplete frames is not approval.'}
Write-Output 'Dense Sentinel playback release preflight passed. Installation and live-game acceptance remain separate.'

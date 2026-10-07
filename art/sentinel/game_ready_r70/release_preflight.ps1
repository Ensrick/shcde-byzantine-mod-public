param([Parameter(Mandatory)][string]$PythonPath,
 [Parameter(Mandatory)][string]$OutputRoot,[Parameter(Mandatory)][string]$CompiledTrace)
$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path (Split-Path $PSScriptRoot))
# Installer passes the trace emitted by the isolated committed runtime build.
# It must match the exact trace used for the complete equipped pixel review.
& $PythonPath "$repoRoot/tools/check_animation_playback.py" --contract "$PSScriptRoot/playback_contract.json" --trace $CompiledTrace --root $OutputRoot --release --in-game-review --report "$OutputRoot/release_gate.json"
if($LASTEXITCODE){throw 'R70 full-bank playback release gate failed; installation is blocked.'}
Write-Output 'Complete dense banks passed for the explicit author-requested in-game review. Live acceptance remains pending.'

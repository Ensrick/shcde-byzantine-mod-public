# Complete R59 walking review; headless, one Blender job at a time, no runtime install.
param([string]$Python='py')
$ErrorActionPreference='Stop'
$taskBase='art/cataphract/review/fitted_walk_barding_r59'
function RunPy([string[]]$ArgsList) {
    $taskPyArgs=if([IO.Path]::GetFileNameWithoutExtension($Python) -eq 'py'){@('-3')}else{@()}
    & $Python @taskPyArgs @ArgsList
    if($LASTEXITCODE -ne 0){throw "Python stage failed: $ArgsList"}
}
function RunBlend([string]$Script,[string]$Tag,[string[]]$ArgsList) {
    & ./art/varangian/gear/run_blender.ps1 -Script "$taskBase/$Script" -Tag "cat_r59_$Tag" -ScriptArgs $ArgsList -TimeoutSec 1500
    if($LASTEXITCODE -ne 0){throw "Blender stage failed: $Script"}
}
RunPy @('-c','import numpy, scipy, PIL; print("Dependencies ready")')
RunPy @("$taskBase/inputs.py")
RunBlend 'bake.py' 'armor' @('gait=walk','extra_cycles=2')
RunPy @("$taskBase/select_window.py")
RunPy @("$taskBase/close_loop.py",'gait=walk','anchor=start')
RunBlend 'simulate_cape.py' 'cape' @()
RunPy @("$taskBase/prepare_cape.py")
RunBlend 'build.py' 'build' @('gait=walk')
RunBlend 'verify.py' 'verify' @('gait=walk')
RunPy @("$taskBase/analyze.py",'gait=walk')
RunPy @("$taskBase/gate.py")
RunBlend 'render.py' 'review' @('gait=walk','mode=gif','views=quarter+flank')
RunPy @("$taskBase/compose.py")

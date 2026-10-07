param([Parameter(Mandatory=$true)][string]$PythonPath)
$ErrorActionPreference = 'Stop'
$round = 'art/cataphract/review/soft_melee_cape_r58'
$settings = 'tag=soft_clear_04,wind_speed=1.5,drag=5,pressure=1,flutter_period=36,cycles=18,iters=32,friction=0.2,goal=0.0003,goal_frame=-1,goal_rows=0,bend=0.001,bend_compress=0.1,damp=0.1,shear=0.5,margin=0.055'
& ./art/varangian/gear/run_blender.ps1 -Script "$round/solve.py" -Tag cat_r58_solve -TimeoutSec 5400 -ScriptArgs $settings
& $PythonPath "$round/prepare.py" soft_clear_04 --loop-fit
if ($LASTEXITCODE -ne 0) { throw 'R58 prepare gate failed' }
& ./art/varangian/gear/run_blender.ps1 -Script "$round/review.py" -Tag cat_r58_review -TimeoutSec 5400 -ScriptArgs 'review,cloth=soft_clear_04/cloth_loop.npz,views=right+cape_side+cape_rear,out=full,checks=full_checks.json,persist=1'
& $PythonPath "$round/compose.py" full soft
if ($LASTEXITCODE -ne 0) { throw 'R58 composition failed' }
& ./art/varangian/gear/run_blender.ps1 -Script "$round/reopen.py" -Tag cat_r58_reopen -TimeoutSec 1800

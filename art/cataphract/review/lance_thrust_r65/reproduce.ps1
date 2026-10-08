param([switch]$Render)
$ErrorActionPreference='Stop'
$round='art/cataphract/review/lance_thrust_r65'
$scratch='D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_thrust_r65'
& ./art/varangian/gear/run_blender.ps1 -Script "$round/inventory.py" -Tag cat_r65_inventory
& ./art/varangian/gear/run_blender.ps1 -Script "$round/melee.py" -Tag cat_r65_solve -ScriptArgs solve
& ./art/varangian/gear/run_blender.ps1 -Script "$round/melee.py" -Tag cat_r65_capture -ScriptArgs capture
& ./art/varangian/gear/run_blender.ps1 -Script "$round/cloth_solve.py" -Tag cat_r65_cape -TimeoutSec 5400 -ScriptArgs "inputs=$scratch,tag=soft11,wind_speed=1.5,drag=5,pressure=1,flutter_period=36,cycles=8,iters=32,friction=0.2,goal=0.0003,goal_frame=-1,goal_rows=0,bend=0.001,bend_compress=0.1,damp=0.1,shear=0.5,margin=0.055,back_margin=0.01"
& ./art/varangian/gear/run_blender.ps1 -Script "$round/plume_baseline.py" -Tag cat_r65_plume_baseline
py -3 "$round/transfer_plume.py"
if ($LASTEXITCODE -ne 0) { throw 'Plume transfer failed' }
py -3 "$round/prepare_cloth.py"
if ($LASTEXITCODE -ne 0) { throw 'Cloth preparation failed' }
if ($Render) {
 & ./art/varangian/gear/run_blender.ps1 -Script "$round/melee.py" -Tag cat_r65_full -TimeoutSec 5400 -ScriptArgs 'review,cloth=cloth_loop.npz,views=right+front_right+arm,out=full,checks=full_checks.json,persist=1'
 py -3 "$round/compose.py"
 if ($LASTEXITCODE -ne 0) { throw 'Media composition failed' }
 & ./art/varangian/gear/run_blender.ps1 -Script "$round/reopen.py" -Tag cat_r65_reopen -TimeoutSec 1800
}

# Run from repository root. Headless, sequential; no game/deployment writes.
$ErrorActionPreference = 'Stop'
$cheerFolder = Join-Path (Get-Location) 'art/cataphract/review/cheer_r73'
$cheerInput = (Join-Path $cheerFolder '_work').Replace('\','/')
$cheerWrapper = 'art/varangian/gear/run_blender.ps1'
if (Test-Path (Join-Path $cheerFolder '_work/cloth_loop.npz')) {
    throw 'Full reproduction requires fresh private scratch. Preserve this reviewed cache/scene; use reopen/render/compose to review the existing frozen candidate.'
}
py -3 "$cheerFolder/period_regression.py"
if ($LASTEXITCODE) { throw 'Production action-clock regression failed' }
foreach ($cheerMode in @('solve','check','capture')) {
    & $cheerWrapper -Script "$cheerFolder/motion.py" -Tag "cat_cheer_r73_$cheerMode" -TimeoutSec 2700 -ScriptArgs $cheerMode
    if ($LASTEXITCODE) { throw "Cheer $cheerMode failed" }
}
& $cheerWrapper -Script "$cheerFolder/cape.py" -Tag cat_cheer_r73_cape -TimeoutSec 2700 -ScriptArgs "tag=cape,wind_speed=1.5,drag=5,pressure=1,flutter_period=60,cycles=10,iters=32,substeps=10,friction=0.2,goal=0.0003,goal_frame=-1,goal_rows=0,bend=0.001,bend_compress=0.1,damp=0.1,shear=0.5,margin=0.055,inputs=$cheerInput"
if ($LASTEXITCODE) { throw 'Cape failed' }
& $cheerWrapper -Script "$cheerFolder/plume.py" -Tag cat_cheer_r73_plume -TimeoutSec 1800 -ScriptArgs "tag=plume,wind_speed=1.5,drag_rate=4.5,gust=0.1,yaw_deg=2,flutter_deg=3,flutter_period=60,bend_root=0.08,bend_tip=0.01,substeps=12,cycles=8,inputs=$cheerInput"
if ($LASTEXITCODE) { throw 'Plume failed' }
py -3 "$cheerFolder/prepare.py"
if ($LASTEXITCODE) { throw 'Cloth closure checks failed' }
foreach ($cheerStage in @('save','reopen','render')) {
    & $cheerWrapper -Script "$cheerFolder/$cheerStage.py" -Tag "cat_cheer_r73_$cheerStage" -TimeoutSec 2700
    if ($LASTEXITCODE) { throw "Cheer $cheerStage failed" }
}
py -3 "$cheerFolder/compose.py"
if ($LASTEXITCODE) { throw 'Media assembly failed' }

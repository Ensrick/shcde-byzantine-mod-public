param([switch]$Render)
$ErrorActionPreference='Stop'
$base='art/cataphract/review/border_lance_r66'
$scratch='D:/CodexScratch/shcde-byzantine-mod/cataphract/border_lance_r66'
function Invoke-ReviewBlender {
    param([string]$Script,[string]$Tag,[string]$ArgsText='',[int]$Timeout=1600)
    & art/varangian/gear/run_blender.ps1 -Script "$base/$Script" -Tag $Tag -TimeoutSec $Timeout -ScriptArgs $ArgsText
    if ($LASTEXITCODE) {throw "$Tag failed"}
}
function Invoke-ReviewPython {
    param([string]$Script)
    py -3 "$base/$Script"
    if ($LASTEXITCODE) {throw "$Script failed"}
}
Invoke-ReviewBlender inspect_donor.py cat_r66_donor
Invoke-ReviewBlender melee.py cat_r66_solve solve
Invoke-ReviewBlender melee.py cat_r66_check check
$preflight=Get-Content "$base/geometry_preflight.json" -Raw | ConvertFrom-Json
if ($preflight.fault_frames.Count) {throw 'Body/lance preflight failed'}
Invoke-ReviewBlender melee.py cat_r66_capture capture
Invoke-ReviewBlender melee.py cat_r66_proxy proxy
Invoke-ReviewBlender plume_baseline.py cat_r66_plume_source
Invoke-ReviewPython transfer_plume.py
# Preserve the exact warm-start dependency chain; do not substitute a failed trial.
$common="wind_speed=1.5,drag=5,pressure=1,flutter_period=50,cycles=4,iters=32,substeps=10,friction=0.2,goal=0.0003,goal_frame=-1,goal_rows=0,bend=0.001,bend_compress=0.1,shear=0.5,margin=0.055,back_margin=0.01,inputs=$scratch"
Invoke-ReviewBlender cloth_solve_closed.py cat_r66_soft2 "tag=soft2,damp=0.1,gust=0.15,yaw_deg=3,flutter_deg=5,$common"
Invoke-ReviewBlender cloth_solve_damped.py cat_r66_soft5 "tag=soft5,damp=0.16,gust=0,yaw_deg=0,flutter_deg=0,velocity_drag=12,warm_file=$scratch/soft2/cape_pbd.npz,$common"
Invoke-ReviewBlender cloth_solve_damped.py cat_r66_soft6 "tag=soft6,damp=0.16,gust=0,yaw_deg=0,flutter_deg=0,velocity_drag=24,warm_file=$scratch/soft5/cape_pbd.npz,$common"
Invoke-ReviewBlender cloth_solve_damped_periodic.py cat_r66_soft7 "tag=soft7,damp=0.16,gust=0,yaw_deg=0,flutter_deg=0,velocity_drag=24,warm_file=$scratch/soft6/cape_pbd.npz,$common"
Invoke-ReviewPython select_cycle.py
Invoke-ReviewPython prepare_cloth.py
if ($Render) {
    Invoke-ReviewBlender melee.py cat_r66_review 'review,cloth=cloth_loop.npz,out=full,views=right+front_right+arm,persist=1' 2400
    Invoke-ReviewBlender reopen.py cat_r66_reopen '' 700
    Invoke-ReviewPython compose.py
    Invoke-ReviewPython seal_review.py
}

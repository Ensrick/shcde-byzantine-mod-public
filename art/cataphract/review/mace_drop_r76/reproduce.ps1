param([switch]$FreshPhysics)
$ErrorActionPreference = 'Stop'
$folder = 'art/cataphract/review/mace_drop_r76'
New-Item -ItemType Directory -Force "$folder/_work" | Out-Null
if ($FreshPhysics) {
    & ./art/varangian/gear/run_blender.ps1 -Script "$folder/simulate.py" -Tag 'cataphract_mace_drop_r76_fresh_physics' -TimeoutSec 2400
} else {
    Copy-Item -LiteralPath "$folder/inputs/native_drop.npz" -Destination "$folder/_work/native_drop.npz"
    Copy-Item -LiteralPath "$folder/inputs/attached_mace.npz" -Destination "$folder/_work/attached_mace.npz"
}
foreach ($step in @('fit_drop','build','check','render')) {
    & ./art/varangian/gear/run_blender.ps1 -Script "$folder/$step.py" -Tag "cataphract_mace_drop_r76_$step" -TimeoutSec 2400
}
py -3 "$folder/compose.py"
if ($LASTEXITCODE -ne 0) { throw 'Mace death media composition failed' }
py -3 "$folder/audit_media.py"
if ($LASTEXITCODE -ne 0) { throw 'Mace death media decode failed' }

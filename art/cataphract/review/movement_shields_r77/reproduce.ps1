$ErrorActionPreference = 'Stop'
$folder = 'art/cataphract/review/movement_shields_r77'
New-Item -ItemType Directory -Force "$folder/_work" | Out-Null
foreach ($step in @('build','check','render')) {
    & ./art/varangian/gear/run_blender.ps1 -Script "$folder/$step.py" -Tag "cataphract_walk_shields_r77_$step" -TimeoutSec 1800
    if ($LASTEXITCODE -ne 0) { throw "R77 $step failed" }
}
py -3 "$folder/compose.py"
if ($LASTEXITCODE -ne 0) { throw 'R77 media/decode failed' }

$ErrorActionPreference = 'Stop'
$folder = 'art/cataphract/review/mace_shields_r79'
New-Item -ItemType Directory -Force "$folder/_work" | Out-Null
foreach ($step in @('build','check','render')) {
    & ./art/varangian/gear/run_blender.ps1 -Script "$folder/$step.py" -Tag "cataphract_mace_shields_r79_$step" -TimeoutSec 1800
    if ($LASTEXITCODE -ne 0) { throw "R79 $step failed" }
}
py -3 "$folder/compose.py"
if ($LASTEXITCODE -ne 0) { throw 'R79 media/decode failed' }

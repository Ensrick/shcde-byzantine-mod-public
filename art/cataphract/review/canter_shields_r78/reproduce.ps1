$ErrorActionPreference = 'Stop'
$folder = 'art/cataphract/review/canter_shields_r78'
New-Item -ItemType Directory -Force "$folder/_work" | Out-Null
foreach ($step in @('build','check','render')) {
    & ./art/varangian/gear/run_blender.ps1 -Script "$folder/$step.py" -Tag "cataphract_canter_shields_r78_$step" -TimeoutSec 1800
    if ($LASTEXITCODE -ne 0) { throw "R78 $step failed" }
}
py -3 "$folder/compose.py"
if ($LASTEXITCODE -ne 0) { throw 'R78 media/decode failed' }

param([switch]$Render)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
Push-Location $repo
try {
    $round = 'art/cataphract/review/canter_armor_review_r64'
    $runner = 'art/varangian/gear/run_blender.ps1'
    # Inventory writes the original baseline pointer. Build replaces it with R64.
    & $runner -Script "$round/inventory.py" -Tag cat_r64_inventory
    & $runner -Script "$round/build.py" -Tag cat_r64_build
    & $runner -Script "$round/verify.py" -Tag cat_r64_verify -ScriptArgs gait=canter
    py -3 "$round/analyze.py" gait=canter
    if ($LASTEXITCODE -ne 0) { throw 'Canter analysis failed' }
    & $runner -Script "$round/verify_half.py" -Tag cat_r64_half
    py -3 "$round/gate.py"
    if ($LASTEXITCODE -ne 0) { throw 'R64 sampled-contact gate failed' }
    if ($Render) {
        & $runner -Script "$round/render.py" -Tag cat_r64_render -ScriptArgs gait=canter,mode=gif,views=quarter+side+rear
        py -3 "$round/compose.py"
        if ($LASTEXITCODE -ne 0) { throw 'R64 media composition failed' }
    }
} finally { Pop-Location }

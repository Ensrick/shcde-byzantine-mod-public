# Rebuild the horse and its reviews from the repository root:
#   pwsh -File art/horse/run_horse.ps1
# Blender runs headless at below-normal priority through blender.ps1 (one process at a time). Sheets need
# Python 3 with Pillow (py -3).
$ErrorActionPreference = "Stop"
$here = "art/horse"
$base = "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"

function Invoke-Blender([string]$blend, [string]$script, [string]$log, [string[]]$scriptArgs = @()) {
    pwsh -File "$here/blender.ps1" $blend $script $log @scriptArgs
    if ($LASTEXITCODE -ne 0) { throw "$script $scriptArgs failed; see $here/_work/logs/$log.log" }
}

function Sheet([string]$state) {
    py -3 "$here/sheet.py" $state
    if ($LASTEXITCODE -ne 0) { throw "sheet for $state failed" }
}

# item 1: the source horse at real size
Invoke-Blender "$here/assets/Horse.blend" "$here/build_horse.py" "build_horse"
Invoke-Blender $base "$here/review_source.py" "review_source"
Sheet "source"
# item 2: walk, canter (derived), gallop and idle
Invoke-Blender "$here/Horse_RealSize.blend" "$here/horse_gaits.py" "horse_gaits"
Invoke-Blender "$here/Horse_Gaits.blend" "$here/review_gaits.py" "review_gaits"
foreach ($gait in "walk", "canter", "gallop", "idle") { Sheet $gait }
"horse rebuilt"

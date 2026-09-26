# Rebuild the Border Rider's reviews from the repository root:
#   pwsh -File art/border_rider/run_border_rider.ps1
# Needs art/horse/Horse_Gaits.blend (pwsh -File art/horse/run_horse.ps1). Blender runs headless at
# below-normal priority through art/horse/blender.ps1; sheets need Python 3 with Pillow (py -3).
$ErrorActionPreference = "Stop"
$here = "art/border_rider"
$base = "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"

function Invoke-Blender([string]$blend, [string]$script, [string]$log, [string[]]$scriptArgs = @()) {
    pwsh -File "art/horse/blender.ps1" $blend $script $log @scriptArgs
    if ($LASTEXITCODE -ne 0) { throw "$script $scriptArgs failed; see art/horse/_work/logs/$log.log" }
}

function Sheet([string]$state) {
    py -3 "art/horse/sheet.py" $state $here
    if ($LASTEXITCODE -ne 0) { throw "sheet for $state failed" }
}

# item 3: mounted walk and gallop
Invoke-Blender $base "$here/build_mounted.py" "br_mounted"
foreach ($state in "mounted_walk", "mounted_gallop") { Sheet $state }
# item 4: the shot, the shot while riding, the spear melee (reads item 3's calibration)
Invoke-Blender $base "$here/build_actions.py" "br_actions"
foreach ($state in "shot", "shot_riding", "melee") { Sheet $state }
# item 5: the mounted idle and the two deaths (reads item 3's calibration)
Invoke-Blender $base "$here/build_idle_death.py" "br_idle_death"
foreach ($state in "idle", "death", "death_arrow") { Sheet $state }
"border rider rebuilt"

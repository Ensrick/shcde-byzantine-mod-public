param([ValidateSet('relaxed','attentive')][string]$Kind)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$folder="equipment_${Kind}_cape_r136"
$out="art/border_rider/review/$folder"
$scratch="D:/CodexArtReviews/border_rider_review_scratch/$folder"
New-Item -ItemType Directory -Force $out,$scratch | Out-Null
if (-not (Test-Path "$out/_work")) { New-Item -ItemType Junction -Path "$out/_work" -Target $scratch | Out-Null }
[IO.File]::WriteAllText((Join-Path (Resolve-Path $out) '.gitignore'),"*`n")
$script='art/border_rider/review/equipment_idle_r136/cape_stage.py'
$run='art/varangian/gear/run_blender.ps1'
$native="art/border_rider/review/equipment_idle_r136/_work/Border_Rider_Spear_${Kind}_R136_Native.blend"
& pwsh -NoProfile -File $run -Blend $native -Script $script -Tag "br_r136_${Kind}_cape_capture" -TimeoutSec 3000 -ScriptArgs "capture,$Kind"
& pwsh -NoProfile -File $run -Blend "$out/_work/segmented/idle_shot_capture.blend" -Script $script -Tag "br_r136_${Kind}_cape_seedrefit" -TimeoutSec 5400 -ScriptArgs "refit_seed,$Kind"
& pwsh -NoProfile -File $run -Blend "$out/_work/segmented/idle_full_cycles6.blend" -Script $script -Tag "br_r136_${Kind}_cape_last_loop" -TimeoutSec 3000 -ScriptArgs "loop_last,$Kind"
"## fresh idle cape complete $Kind"

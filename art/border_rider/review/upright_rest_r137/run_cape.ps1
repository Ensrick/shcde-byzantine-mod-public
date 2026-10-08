param([ValidateSet('relaxed','lift')][string]$Kind)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$folder="upright_${Kind}_cape_r137"
$out="art/border_rider/review/$folder"
$scratch="D:/CodexArtReviews/border_rider_review_scratch/$folder"
New-Item -ItemType Directory -Force $out,$scratch | Out-Null
if (-not (Test-Path "$out/_work")) { New-Item -ItemType Junction -Path "$out/_work" -Target $scratch | Out-Null }
[IO.File]::WriteAllText((Join-Path (Resolve-Path $out) '.gitignore'),"*`n")
$script='art/border_rider/review/upright_rest_r137/cape_stage.py'
$run='art/varangian/gear/run_blender.ps1'
$native="art/border_rider/review/upright_rest_r137/_work/Border_Rider_${Kind}_Upright_R137_Native.blend"
& pwsh -NoProfile -File $run -Blend $native -Script $script -Tag "br_r137_${Kind}_capture" -TimeoutSec 3000 -ScriptArgs "capture,$Kind"
& pwsh -NoProfile -File $run -Blend "$out/_work/segmented/idle_shot_capture.blend" -Script $script -Tag "br_r137_${Kind}_seedrefit" -TimeoutSec 5400 -ScriptArgs "refit_seed,$Kind"
if ($Kind -eq 'relaxed') {
 & pwsh -NoProfile -File $run -Blend "$out/_work/segmented/idle_full_cycles6.blend" -Script $script -Tag "br_r137_${Kind}_loop" -TimeoutSec 3000 -ScriptArgs "loop_last,$Kind"
}

# Headless equipped R127 preview. Native action build/verification precede this.
param([Parameter(Mandatory = $true)][string]$BowCaseDonor)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$here = 'art/border_rider/candidates/shared_mount'
$run = 'art/varangian/gear/run_blender.ps1'
$review = 'art/border_rider/review/shoulder_draw_r127'
& $run -Script "$here/shield_swap_r117.py" -Blend "$review/_work/Border_Rider_Shoulder_Draw_R127.blend" -Tag shoulder_draw_r127_shield -ScriptArgs "$review/_work/Border_Rider_Shoulder_Draw_R127_Round_Shield.blend"
& "$here/run_high_cape_r121.ps1" -Shot rear_shot -Folder cape_shoulder_draw_r127 -Baked "$review/_work/Border_Rider_Shoulder_Draw_R127_Round_Shield.blend" -SpearInHand -FitLimit 0.13
& $run -Script "$here/case_shoulder_draw_r127.py" -Tag shoulder_draw_r127_case -ScriptArgs "$BowCaseDonor,shoulder_draw_r127"
& $run -Script "$here/check_case_shoulder_draw_r127.py" -Tag shoulder_draw_r127_case_check -ScriptArgs shoulder_draw_r127
& $run -Script "$here/render_shoulder_draw_r127.py" -Tag shoulder_draw_r127_render

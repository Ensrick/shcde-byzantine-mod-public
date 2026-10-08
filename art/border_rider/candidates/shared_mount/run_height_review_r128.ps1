param([Parameter(Mandatory=$true)][ValidateSet('high','low')][string]$Height,
      [Parameter(Mandatory=$true)][string]$BowCaseDonor)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$here='art/border_rider/candidates/shared_mount'
$run='art/varangian/gear/run_blender.ps1'
$native="art/border_rider/review/height_draw_r128/_work/Border_Rider_$($Height.Substring(0,1).ToUpper()+$Height.Substring(1))_Draw_R128_20FPS.blend"
$shield="art/border_rider/review/height_draw_r128/_work/${Height}_round_r128.blend"
& $run -Script "$here/shield_swap_r117.py" -Blend $native -Tag "height_${Height}_r128_shield" -ScriptArgs $shield
& "$here/run_high_cape_r121.ps1" -Shot rear_shot -Folder "cape_height_${Height}_r128" -Baked $shield -SpearInHand -FitLimit 0.13
& $run -Script "$here/equip_height_draw_r128.py" -Tag "height_${Height}_r128_case" -ScriptArgs "case,$Height,$BowCaseDonor"
& $run -Script "$here/equip_height_draw_r128.py" -Tag "height_${Height}_r128_check" -ScriptArgs "check,$Height"
& $run -Script "$here/equip_height_draw_r128.py" -Tag "height_${Height}_r128_render" -ScriptArgs "render,$Height"

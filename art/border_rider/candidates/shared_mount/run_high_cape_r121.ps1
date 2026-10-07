# Cape + round shield on one Border Rider action, end to end, headless:
#   pwsh -File art/border_rider/candidates/shared_mount/run_cape_action.ps1 -Shot riding_shot -Folder cape_front_right_r95 -Aim riding_diagonal_r81
# capture -> bake -> pick the cleanest loop cycle (probe) -> loop -> fresh-file audits -> video.
# Run from the repository root. Same scripts and settings as the approved R92/R94 capes.
param(
    [Parameter(Mandatory = $true)][string]$Shot,
    [Parameter(Mandatory = $true)][string]$Folder,
    [string]$Aim = '',
    [double]$ShieldClearance = 0.02,
    [switch]$SkipCapture,
    [string]$Baked = '',
    [int]$Repeats = 1,
    [switch]$SpearInHand,
    [double]$FitLimit = 0.09,
    [int]$OneShotHold = 0
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$env:BR_SHIELD_CLEARANCE = [string]$ShieldClearance
$env:BR_FIT_LIMIT = [string]$FitLimit
$env:BR_ONE_SHOT_HOLD = [string]$OneShotHold
$env:BR_SPEAR_IN_HAND = $(if ($SpearInHand) { '1' } else { '0' })
$here = 'art/border_rider/candidates/shared_mount'
$run = 'art/varangian/gear/run_blender.ps1'
$review = "art/border_rider/review/$Folder"
$scratch = "D:\CodexArtReviews\border_rider_review_scratch\$Folder"
New-Item -ItemType Directory -Force $review, $scratch | Out-Null
if (-not (Test-Path "$review/_work")) { New-Item -ItemType Junction -Path "$review/_work" -Target $scratch | Out-Null }
[IO.File]::WriteAllText((Join-Path (Resolve-Path $review) '.gitignore'), "_work/`n__pycache__/`n")
Copy-Item art/border_rider/review/mantle_motion_r89/.gitattributes "$review/.gitattributes"
$pre = $Shot.Split('_')[0]
$tail = @($Shot, $Folder, '-') + $(if ($Aim) { @($Aim) } else { @() })
$seg = "$review/_work/segmented"
if ($Baked -and -not $SkipCapture) { & pwsh -File $run -Blend $Baked -Script "$here/capture_baked_r112.py" -Tag "br_${Folder}_capture" -TimeoutSec 3000 -ScriptArgs "$Shot,$Folder,$Repeats"; $SkipCapture = $true }
if (-not $SkipCapture) { & pwsh -File $run -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$here/mantle_local_r121.py" -Tag "br_${Folder}_capture" -TimeoutSec 3000 -ScriptArgs ((@('capture') + $tail) -join ',') }
& pwsh -File $run -Blend "$seg/${Shot}_capture.blend" -Script "$here/mantle_local_r121.py" -Tag "br_${Folder}_refit" -TimeoutSec 5400 -ScriptArgs ((@('refit') + $tail) -join ',')
if ($OneShotHold -gt 0) {
    & pwsh -File $run -Blend "$seg/${pre}_full_cycles6.blend" -Script "$here/render_wide_r114.py" -Tag "br_${Folder}_wide" -TimeoutSec 3000 -ScriptArgs "$Shot,$Folder"
    & pwsh -File $run -Blend "$seg/${pre}_full_cycles6.blend" -Script "$here/verify_mantle_r89b.py" -Tag "br_${Folder}_audit_shot" -TimeoutSec 1500 -ScriptArgs "$Shot,$Folder"
    & py -3 "$here/compose_round_r92.py" $Shot $Folder
    if ($LASTEXITCODE -ne 0) { throw "compose failed for $Folder" }
    "## cape action complete $Folder one-shot"
    return
}
& pwsh -File $run -Blend "$seg/${pre}_full_cycles6.blend" -Script "$here/probe_loop_cycle_r94.py" -Tag "br_${Folder}_probe" -TimeoutSec 3000 -ScriptArgs "$Shot,$Folder"
$probe = Get-Content "$review/loop_cycle_probe.json" -Raw | ConvertFrom-Json
$clean = @($probe.cycles | Where-Object { $_.clean } | Sort-Object { $_.maximum.armor })
if ($clean.Count -eq 0) { throw "No clean loop cycle for $Folder; see $review/loop_cycle_probe.json" }
$cycle = [string]$clean[0].cycle
$loopArgs = @('loop', $Shot, $Folder, $cycle) + $(if ($Aim) { @($Aim) } else { @() })
& pwsh -File $run -Blend "$seg/${pre}_full_cycles6.blend" -Script "$here/mantle_local_r121.py" -Tag "br_${Folder}_loop" -TimeoutSec 3000 -ScriptArgs ($loopArgs -join ',')
& pwsh -File $run -Blend "$seg/${pre}_full_cycles6.blend" -Script "$here/verify_mantle_r89b.py" -Tag "br_${Folder}_audit_shot" -TimeoutSec 1500 -ScriptArgs "$Shot,$Folder"
& pwsh -File $run -Blend "$seg/${pre}_loop_fit.blend" -Script "$here/verify_mantle_r89b.py" -Tag "br_${Folder}_audit_loop" -TimeoutSec 1500 -ScriptArgs "${pre}_loop,$Folder"
& py -3 "$here/compose_round_r92.py" "${pre}_loop" $Folder
if ($LASTEXITCODE -ne 0) { throw "compose failed for $Folder" }
"## cape action complete $Folder cycle $cycle"

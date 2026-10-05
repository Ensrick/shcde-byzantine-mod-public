# Border Rider R82 — rightward shooting while riding

Next single-action review after R81's forward-right riding shot was accepted
on 2026-10-04 (“good, next”). The rider aims directly right, -90 degrees relative
to the horse. Accepted R80 forward, R81 diagonal and R79 stationary rear remain
protected checkpoints. This review changes no installed sprites or game logic.

## Source and edit scope

The full R67 shot/recovery action uses the existing R79/R80 continuous native
curve and calibrated string-reachable draw. Kenchoo's registered horse/seat
recipe supplies the independent 0.8-second gallop. Installed UAL1/UAL2/KayKit
discovery has no mounted bow donor. This is an adaptation of existing local
motion, not newly captured human animation. The inherited human-authored
model/equipment/horse provenance and actual dependency hashes are frozen in
the receipt; author approval of preceding actions is limited feedback.

Only the total connected torso turn increases from 45 to 90 degrees. The
bottom/middle/top spine share 15/45/40 percent. The turn ramps from 0.82 to
1.82 seconds with the existing decelerating curve, holds to 2.20 seconds, and
eases back by 3.0 seconds. The entire calibrated arm chains, original fingers,
bow, nock and arrow follow the evaluated chest. Do not reapply world-space
forearm roll or turn the shield independently. Exact R74 shield fitting is
applied once after the body and bow. Native pelvis/legs/seat and horse motion
are protected; reins remain saddle-side.

Source mesh/UV/material data and accepted scripts remain unchanged. Timing
stays 3.6 seconds for the shot and 0.4 seconds settled recovery, at 30fps;
release is at 2.05 seconds. This review timing does not set unit attack stats.

## Checks and inspection

Probe all 120 primary native phases and 15 phases at each of three additional
gait offsets. Use the same fixed full-horse side and game cameras as R80/R81.
Native guards measure seat alignment, original fists, complete arm transport,
unchanged lower body, limb lengths, wrist bends and separate forearm/hand twist,
nonempty weighted elbow skin against torso, physical bow/string length,
equipped shield contacts and adjacent motion. Five fresh endpoint/neighbor
samples check the loop seam. These are local rig limits and finite samples,
not clinical ROM or exhaustive collision freedom.

Produce complete native phase banks and matched R81/R82 comparison views.
Original entry/rest shield-body fitting observations and accepted back-spear
overlap are reported separately; never relabel them zero. Native media uses
rendered frames without bitmap motion interpolation. Full playback remains
for the author's review; occluded anatomy is not certified by stills.

Status: verified native candidate ready for author playback review. Not installed.
Mantle, other aims/horse facings, coats/loadouts, sprite-layer composition,
event timing, export and integration remain pending.

## Reproduce

From the repository root:

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_right_r82.py `
  -Tag border_rider_r82_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r82.py `
  -Tag border_rider_r82_loop -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_right_r82.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_right_r82.py
```

The compositor uses the existing scoped R78 encoder. On this workstation,
ignored R82 `_frames` is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r82_frames` to preserve C: space.
Ordinary ignored directories work on other machines; no junction is required.

## Completed evidence

All 165 equipped samples and five fresh seam samples pass. All 240 native
672-pixel RGBA images, source hashes and media hashes verify. Maximum arm
transport error is 4.77e-07; directional lower-body error is 0.
Seat error is 0.00049mm. Maximum native
adjacent step is 16.21 degrees. Physical string
length error remains below 5.66e-08m.
Sampled shield/bow, string, arrow and horse contacts are zero. Inherited
entry/rest shield-torso observations remain at
94 pairs; slung-spear clearance is not newly certified.
Loop error is 1.55e-06 with a
2.75-degree maximum immediate seam step.

Complete side/game phase banks, matched R81/R82 phases and native full-draw
side/game images were inspected. Full horse framing and connected seated
upper body are retained through the complete turn/recovery. Occluded anatomy
and animation playback remain for author review. Decoded MP4 contains 360
native frames at 30fps, three four-second repetitions; GIFs retain four-second
timing. No generated motion intermediates.

This larger local turn retains the source arm chains with the chest, verified
by the same native transport and lower-body checks. That does not certify
larger rear aims or arbitrary loadouts without fresh equipped review.

Storage: completed ignored R78 frames were preserved at
`D:\CodexArtReviews\border_rider_review_scratch\r78_frames`, with a junction
at the original `_frames` path. Tracked review/source files were unchanged.

## Author approval

2026-10-04: “Excellent, next!” The shown R82 rightward riding shot is accepted.
Other aims/horse facings, cloth, export and runtime integration remain pending.
Generation-time receipts retain their earlier pending status; this verdict
and CURRENT_ART.json record the subsequent scoped author approval.

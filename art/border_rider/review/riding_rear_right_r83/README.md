# Border Rider R83 — rear-right shooting while riding

Next action after the author accepted R82's rightward riding shot on
2026-10-04 (“Excellent, next!”). Target aim is -135 degrees relative to the
horse. Accepted R80 forward, R81 diagonal, R82 right and R79 stationary rear
remain separate protected checkpoints. This candidate changes no game art.

## Source and allowed changes

Reuse the complete R67 shooting/recovery source through the continuous native
R79/R80 curve, calibrated string-reachable draw and independent0.8-second
Kenchoo horse/seat clock. Installed UAL1/UAL2/KayKit discovery contains no
mounted bow donor. This adapts existing local motion; it is not newly captured
human animation. Inherited human-authored models, bow, horse and actual
dependency hashes are frozen in the receipt. Earlier author approval is scoped
feedback, not proof of a generally correct anatomical model.

The torso retains the prior120-degree ceiling rather than simply increasing
it to135. Its bottom/middle/top spine share15/45/40 percent. The remaining
15 degrees use a common bow/arrow target block around the shoulder centre;
both complete native arm chains are fitted to the actual wrist targets with
their calibrated elbow hinges. An iterative common reach correction is
limited to0.06m and rejected if either real wrist cannot meet its target.
Do not move the hands separately or hide unreachable grips by string stretch.

The left forearm's cylindrical grip is measured separately from the elbow
hinge. During the extra aim, its source-relative wrist twist eases toward the
same30-degree local guide used in R79, while the true hand and bow orientation
remain fixed. Original local finger poses are protected; neither fingers nor
the source mesh are reshaped. Do not rerun the rejected world-space
`roll_outward` after turning. Exact R74 shield fitting is applied once to the
evaluated forearm; no independent shield counter-rotation is added.

The full action retains source preparation, draw, release and recovery.
The turn ramps from0.82 to1.82 seconds, holds through2.20, and eases back by3.0.
The preview remains a3.6-second shot plus0.4-second settled recovery,30fps;
release is at2.05 seconds. Unit attack rate/event integration remains separate.
Horse, seat, legs, source mesh/UV/material data and accepted scripts are
protected. Reins remain saddle-side. Slung spear follows the chest.

## Verification scope

Check120 complete primary native phases plus15 phases at each of three other
horse-clock offsets. Use fixed full-horse side and game cameras. Retain native
seat/fist/length/bend/twist/elbow-skin/torso/string/equipment/continuity guards.
New checks measure actual paired wrist matrices, original finger-local bases,
the120-degree torso ceiling, bounded common reach correction and unchanged
lower body. Empty skin selections or unreachable targets are failures.
Five fresh endpoint/neighbor samples inspect the loop seam.

Render complete native phase banks and matched R82/R83 views. Local rig limits
are not clinical ROM, and finite samples are not continuous collision proof.
Inherited entry/rest shield-body observations and accepted slung-spear overlap
are reported separately, never relabelled zero. Native media uses rendered
frames without bitmap motion interpolation. Occluded anatomy and complete
playback remain for author review.

Status: verified native candidate ready for author playback review. Not installed.
Mantle/cloth, other aims and horse facings, coats/loadouts, native sprite-layer
composition, runtime timing, export and installation remain pending.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_rear_right_r83.py `
  -Tag border_rider_r83_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r83.py `
  -Tag border_rider_r83_loop -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_rear_right_r83.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_rear_right_r83.py
```

The compositor uses the existing scoped R78 encoder. On this workstation the
ignored `_frames` directory is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r83_frames`. Ordinary ignored
frame directories work elsewhere without junctions. No desktop or game launch.

## Completed evidence

All165 equipped samples and five fresh seam samples pass. All240 native
672-pixel RGBA frames, frozen source hashes and media hashes verify. Maximum
actual wrist target matrix error is 1.67e-06;
original finger-local error is 1.04e-06.
Maximum torso turn is 120.00 degrees. The paired
grips were reachable without any common translation (maximum measured reach
correction 0m).

Seat position error is 0.00049mm;
maximum adjacent native step is 16.21 degrees.
Sampled shield/bow, string, arrow and horse contacts are zero. Inherited
shield-torso observations remain at 94 pairs
in entry/rest; every matched R83 sample is no greater than its R82 baseline.
The verifier freezes that baseline's path/hash separately. Slung-spear
clearance is not newly certified. Loop matrix error is
1.55e-06, immediate seam step
2.75 degrees.

Complete phase banks, matched R82/R83 views and native full-draw side/game
frames were inspected. Horse framing and connected seated body are retained
through entry, draw, release, turn and recovery. Occluded anatomy and actual
playback remain for author review. MP4 decodes360 frames at30fps, three complete
four-second repetitions; GIFs preserve four seconds. No generated intermediates.

Process lesson: a larger relative aim need not increase the prior trunk-turn
ceiling. Use common weapon/real wrist targets and calibrated complete arm
chains for the remaining aim, then independently verify both wrists, original
finger bases, native lengths, twist/bend, actual skin contacts and recovery.
The added matched shield/torso regression distinguishes inherited entry/rest
fitting from new interference; a maximum contact count alone cannot do that.
This is a limited local result, not a universal human-motion solver.

## Author approval

2026-10-04: “Good! Next!” The shown R83 rear-right riding shot is accepted.
Other aims/horse facings, cloth, export and runtime integration remain pending.
Generation-time receipts retain their earlier pending status; this verdict
and CURRENT_ART.json record the subsequent scoped author approval.

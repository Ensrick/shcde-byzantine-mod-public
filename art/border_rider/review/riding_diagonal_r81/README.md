# Border Rider R81 — diagonal shooting while riding

Next single-action review after the author accepted R80's forward riding shot
on 2026-10-04 (“Looking good, next”). R80 and accepted R79 stationary rear
shooting remain separate checkpoints. This candidate fires forward-right,
-45 degrees relative to the horse, with a gradual turn and complete recovery.
No game export or installation is authorized by this review.

## Source and allowed changes

R67 shooting keys through the continuous R79/R80 pose curve supply the existing
coordinated motion. Native Kenchoo horse samples and the connected seat recipe
retain their independent 0.8-second gallop. Installed UAL1/UAL2/KayKit discovery
has no mounted bow donor. This adapts existing local action, not a new captured
human animation; human-authored model/horse/equipment provenance is inherited
and frozen in the renderer's source receipt. Previous local approval is scoped
author feedback, not general anatomical certification.

The only motion change is a -45-degree connected torso turn. It ramps from
0.82 to 1.82 seconds using the existing decelerating curve, holds through
2.20 seconds, and returns smoothly by 3.0 seconds. Spine joints share the turn
15/45/40 percent from bottom to top. Original calibrated arms and local fingers
remain fixed relative to the chest. Bow, nock, arrow and slung spear use the same
chest transform. Do not repeat the world-space forearm-roll shortcut after
turning: it previously deformed the arm and spun the shield. R74 shield fitting
is applied once after the equipped body evaluation.

Source meshes, UVs, materials, original fists, horse action, native arm lengths,
pelvis/legs and accepted source scripts are protected. Reins stay saddle-side.
The 3.6-second shot plus 0.4-second settled recovery is preview timing; runtime
attack rate and event timing remain separate. The arrow releases at 2.05 seconds.

## Verification and review scope

Same fixed side and game-angle full-horse cameras as R80. Render all 120 native
30fps phases, including entry and recovery, and check 15 phases at each of
three additional gait offsets. Original R80 guards inspect seat alignment,
nonempty weighted elbow skin/torso contact, native lengths, wrist bend and
separate forearm/hand twist, bow string length and equipped shield contacts.
New guards compare all arm/finger descendants to the exact chest-carried source
and confirm the directional turn leaves the lower body unchanged.

Five fresh native samples inspect the loop endpoints and immediate neighbors.
All media comes from native rendered frames without bitmap motion interpolation.
Numerical bounds are local rig controls, not clinical joint limits; finite
samples are not exhaustive continuous collision checks. Accepted back-spear
overlap and inherited shield-body observations are reported without calling
them zero. Mantle animation, other aims/horse facings, coats/loadouts and native
sprite-layer composition remain pending.

Status: verified native candidate ready for author playback review. Not exported or installed.

## Reproduce

From the repository root:

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_diagonal_r81.py `
  -Tag border_rider_r81_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r81.py `
  -Tag border_rider_r81_loop -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_diagonal_r81.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_diagonal_r81.py
```

The compositor reuses the scoped R78 imageio-ffmpeg encoder. On this workstation
the ignored R81 `_frames` directory is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r81_frames` to avoid filling C:.
Completed R80 ignored frames were preserved similarly at `r80_frames`; original
receipt paths still resolve. On another workstation, ordinary ignored frame
directories work without junctions. No tracked source or review asset was moved.

## Completed evidence

All 165 equipped samples and five fresh seam samples pass. All 240 native
672-pixel RGBA images, source hashes and media hashes verify. Maximum arm
transport error is 4.77e-07; directional lower-body error is 0.
Seat position error is 0.00049mm; wrist bends
remain left 28.06/right 25.69 degrees.
Maximum native adjacent step is 16.21 degrees.
Sampled shield/bow, string, arrow and horse contacts are zero; inherited
shield-torso observations remain at 94 pairs in entry/rest fitting. Slung-spear
clearance is not newly certified. Loop matrix error is
1.55e-06 with a 2.75-degree maximum immediate seam step.

Both complete phase banks, matched R80/R81 game-camera phases and native
full-draw side/game images were inspected. The horse stays in frame and the
seated upper body stays connected through entry, turn and recovery. Occluded
anatomy and animation playback remain for author review. MP4 decoding verifies
360 native frames at 30fps (three four-second repetitions); GIF timing remains
four seconds. No generated motion intermediates.

Process lesson: for this moderate directional turn, carrying the complete
calibrated arm chains with the chest preserves their original local alignment.
Both this transport and unchanged pelvis/legs are measured in the new adapter.
Do not treat this limited pass as permission to rotate the shield independently
or to apply the old outward-roll rule again after a torso turn.

Storage: completed ignored R75 native frames were also preserved at
`D:\CodexArtReviews\border_rider_review_scratch\r75_frames` with a junction
at their original path; tracked assets/source files were unchanged.

## Author approval

2026-10-04: “good, next.” The shown R81 diagonal riding shot is accepted.
Acceptance is scoped to this forward-right action. Other aims, horse facings,
cloth, export and runtime integration remain pending. Generation-time receipts
retain their earlier pending status; this verdict and CURRENT_ART.json record
the subsequent author approval.

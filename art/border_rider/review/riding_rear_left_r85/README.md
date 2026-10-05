# Border Rider R85 — rear-left shooting while riding

Status: verified native candidate ready for author playback review. Not installed.
No export or installation. The author accepted the shown R84 straight-rear
riding shot on 2026-10-04 (“Excellent! Next”). This next action aims diagonally
behind the rider's left shoulder, +135 degrees relative to the horse.

## Source and allowed changes

Reuse the complete R67/R80 shooting and recovery source, its calibrated
string-reachable draw and continuous native rotation curves. Keep the independent
0.8-second moving horse/seat clock. Adapt the R83 common weapon/real wrist-target
recipe to a leftward 120-degree trunk turn plus 15 degrees of complete paired
arm aim. This is native 3D rotation/fitting, not a mirrored image or skeleton.

The spine shares 15/45/40 percent bottom-to-top. The bow, arrow and actual wrist
targets turn as one block about the shoulder centre. Complete arm chains use
their original calibrated elbow hinges; unreachable targets fail. Common reach
adjustment is bounded to 0.06m. Preserve original local finger poses, native
lengths and source-relative cylindrical grasp. Do not rerun world-space outward
roll after the torso turns or rotate the shield independently around the arm.
Use the exact R74 forearm/shield fitting [13, .010, -4, .004, .002].

The shot remains 3.6 seconds plus 0.4 seconds settled recovery at 30fps. Turn
ramps from 0.82 to 1.82 seconds, holds to 2.20, and returns by 3.0. Release
remains at 2.05 seconds; runtime attack rate and release-event integration are
separate. Native connected seat and legs stay synchronized to the horse.
Reins remain saddle-side; slung spear follows the chest. Model, UVs, materials,
horse and accepted prior actions remain protected.

Installed UAL1/UAL2/KayKit discovery has no mounted bow donor. This adapts the
existing local action rather than claiming new human motion capture. Existing
human-authored models, bow and horse retain their provenance/dependency hashes.
Prior approval is scoped author feedback, not general anatomical certification.

## Verification and review

Evaluate 120 complete primary equipped poses and 15 each at three other gait
offsets, plus five fresh endpoint/seam samples. Retain native seat, original
fist, limb length, upper-body transport, bend/twist/hinge, nonempty elbow skin
contacts, bow length/string/grip, shield/equipment and continuity guards.
Verify actual paired wrist matrices and finger-local bases. Reject torso turns
outside 0–120 degrees and shield/torso crossings during the turn. Compare torso
contacts to matched R80 source poses; inherited entry/rest observations remain
reported separately. Slung-spear overlap retains its earlier scoped acceptance.

Render all 240 native full-horse side/game PNGs with production Cycles lighting
and materials. Review complete phase banks, matched preceding-action phases and
critical native draw views before sharing the looping MP4. Finite samples and
local bounds are not continuous collision proof or clinical ROM. Actual playback,
occluded anatomy, mantle/cloth, remaining directions/horse facings, coats/loadouts,
native sprite-layer composition, export and runtime installation remain pending.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_rear_left_r85.py `
  -Tag border_rider_r85_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r85.py `
  -Tag border_rider_r85_loop -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_rear_left_r85.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_rear_left_r85.py
```

Uses the existing scoped R78 encoder. Here ignored `_frames` is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r85_frames`; ordinary ignored
directories work elsewhere. All Blender work is headless.

## Completed evidence

All165 equipped samples and five fresh seam samples pass. All240 native
672-pixel RGBA frames, frozen source hashes and media hashes verify. Maximum
actual wrist target matrix error is 1.91e-06;
original finger-local error is 1.06e-06.
Maximum torso turn is 120.00 degrees. The paired
grips were reachable without any common translation (maximum measured reach
correction 0m).

Seat position error is 0.00049mm;
maximum adjacent native step is 16.21 degrees.
Sampled shield/bow, string, arrow and horse contacts are zero. Inherited
shield-torso observations remain at 94 pairs
in entry/rest; every matched R85 sample is no greater than its R80 baseline.
The verifier freezes that baseline's path/hash separately. Slung-spear
clearance is not newly certified. Loop matrix error is
1.55e-06, immediate seam step
2.75 degrees.

Complete phase banks, matched R84/R85 views and native full-draw side/game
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

2026-10-04: “Good, next!” The shown R85 rear-left riding shot is accepted.
Other aims/horse facings, cloth, export and runtime integration remain pending.
Generation-time receipts retain their earlier pending status; this verdict
and CURRENT_ART record subsequent scoped approval.

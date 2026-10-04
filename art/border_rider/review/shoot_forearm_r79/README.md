# Border Rider R79 — shield/forearm twist correction

Author rejected the R78 turning arm: it twists flat, and the shield rolls around the forearm into bow/body. The R78 numeric pose pass did not cover axial forearm rotation or wrist twist. R78 is preserved, not approved.

## Cause and correction

`baseline_twist.json` measures nineteen native R78 poses. Its old shoulder-outward projection drives the lower-arm deformation bone through almost 180 degrees, while the wrist counter-twist grows past170 degrees. The earlier check measured wrist bend only and missed this separate rotation. The original elbow hinge still measures zero error; that does not establish a natural or undistorted limb.

R79 retains the full R78 action and its actual left palm/bow matrices, shoulder/elbow/wrist positions, arm lengths, source fists/fingers, source models/materials/UVs, horse/seat/legs and seven other aims. It changes the forearm radial orientation coherently around its real elbow-to-wrist axis, easing toward30 degrees of hand-relative twist during the turn/draw and holding that relationship longer through recovery. The hand transform and all finger local poses remain unchanged. The shield follows the corrected forearm through the exact R74 rigid fitting; there is no separate per-frame shield counter-rotation.

The correction eases in over.82–1.50 seconds, holds through2.60, and eases out by3.00. Entry/idle/loop poses retain their original forearm orientation. An earlier return began restoring the old orientation at2.20; five native poses80–84 exceeded the inherited85-degree local roll bound (max87.4). `initial_recovery_roll_failures.json` preserves those failures; that trial emitted no final PNGs. The corrected recovery must pass all108 poses again.

## Checks and review

The existing nonempty weighted sleeve/torso, palm, fist, arm-length, lower-body, wrist-bend and loop checks remain. New gates explicitly reject forearm axial roll over85 degrees, wrist twist over70 degrees, nonneutral elbow hinge/off-axis swing and large adjacent native steps. These are inherited local rig bounds, not clinical human ROM. Sampled bow/shield and string/shield crossings must be zero throughout the action; shield/body crossings must be zero during the actual turn/return(.82–3.00). Existing entry/rest body observations remain separate.

The complete108-pose 30fps action is rendered from the same two fixed close cameras, using the established production Cycles lighting/materials. `forearm_two_views.mp4` repeats it three times. GIFs and complete phase banks are supplied. Additional matched front, true-side and quarter stills show before/after arm chains, with equipped and shield-hidden diagnostic versions; hiding is render-only and does not establish clearance.

## Sources and reproduce

Existing complete procedural mounted action and inherited human-authored model/equipment, not a new motion donor. Local UAL1/UAL2/KayKit source discovery still has no mounted bow clip. The inspected World Archery unmounted form reference is not evidence for mounted rear-shooting technique. Exact scripts/source/model paths and hashes are frozen in the render receipt; the original source files are not changed.

Use headless `art/varangian/gear/run_blender.ps1` with the shared uniform-scale candidate and `render_shoot_forearm_r79.py`, then `review_shoot_forearm_r79.py` for matched anatomical proof. Compose with `compose_shoot_forearm_r79.py`, verify with `verify_shoot_forearm_r79.py`, using bundled Python. The composer reuses the existing scoped R78 imageio-ffmpeg0.6.0 encoder; no new global package or visible app. Native images are ignored scratch, but their hashes and all final review media are retained. No sprite export, game launch, installation or desktop control.

Process lesson: measure pronation/supination and hand-relative axial twist separately from wrist bend and elbow flexion. Do not continually point a strapped shield toward an unrelated shoulder-derived world direction while preserving a counter-rotated hand. Check the whole recovery, actual skinned arm silhouette and equipped contacts. A limit or contact pass alone does not establish acceptable motion; author review remains required.

Status: shown action accepted by author on 2026-10-04, with back-spear clipping accepted at the game angle; not exported or installed.

## Release-string trial

The first complete bounded20-degree candidate cleared the bow and turning body but retained14 post-release string pairs. Its exact source snapshot and receipts are retained as `initial_twist20_*`. `string_orientation_trials.json` compares four grip-relative orientations at four native moments;30 degrees cleared those bow/string/body cases without leaving the existing twist bounds. The final candidate uses that orientation and reruns every native pose with explicit bow/string and turning-body rejection gates. It does not modify the shield's rigid fitting or the bow-hand transform.

The final30-degree full-action probe reports zero shield/bow, shield/string and shield/arrow crossings across108 poses, and zero shield/torso crossings during.82–3.00 seconds. Maximum absolute forearm axial roll is76.44 degrees, wrist twist65.58 degrees, and the loop matrix error2.51e-6. Entry/rest torso observations remain at a maximum94 pairs in the unchanged fitting; they do not occur in the turn/return. These finite checks are not full continuous collision freedom or visual approval.

## Final verification and visual review

All 108 evaluated poses pass. All 216 native 512-pixel RGBA frames and frozen source hashes verify. Wrist bends remain within the retained 35-degree gate; maximum native rotation step is 16.32 degrees. No weighted elbow-sleeve/chest triangle crossings occur. Minimum elbow margins are left 62.73mm and right 20.30mm. Original-fist error is 2.10 micrometres and actual transported palm error 0.48 micrometres.

Both complete phase banks and the matched anatomical comparisons were visually inspected. The formerly collapsed elbow/forearm is fuller in the matched views; the shield follows that corrected arm through the turn and recovery. The 48 additional native proofs cover front, true side and quarter views at four action moments, equipped and shield-hidden. Shield hiding is diagnostic only; equipped geometry supplies the contact checks. This inspection does not replace author playback review. The MP4 decodes all 324 frames at 30fps (three repetitions); GIFs preserve a 3.6-second action. No synthetic image interpolation is used.

Run from the repository root. Rendering and proof generation are sequential headless jobs; the scoped R78 encoder must already be installed as documented in that checkpoint.

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shoot_forearm_r79.py `
  -Tag border_rider_r79_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/review_shoot_forearm_r79.py `
  -Tag border_rider_r79_anatomy -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_shoot_forearm_r79.py
& $taskPython art/border_rider/candidates/shared_mount/compose_forearm_proof_r79.py
& $taskPython art/border_rider/candidates/shared_mount/verify_shoot_forearm_r79.py
```

This is only the rear aim with one stationary horse facing. Seven other aims remain at their existing checkpoint and are not certified by this correction. Moving shots, full horse/firing-facing coverage, mantle, transitions, runtime release/timing integration and game export remain pending.

## Author verdict, 2026-10-04

Accepted the shown stationary rear shooting and arm correction: the shield clips with the spear on his back, but the author considers it acceptable and unnoticeable at the game angle. Preserve this checkpoint and move on. Earlier zero bow/string observations do not test that slung spear; do not claim all equipment contacts are zero. This approval does not cover moving shots, other facings, mantle integration or game deployment.

# Border Rider R8: correct the visible wrist bend

Author correction: "His wrist is now bent the opposite way."

R7 (`eb39e8f`) is rejected for this wrist alignment. Its elbow relocation is
retained for this bounded correction, but that is not approval of the whole
pose. R6 (`7eb8c12`) preserves the previously accepted right arm and matte brown
armor. No shield fitting, gait, shooting or production sprite changes belong
to this round.

## Edit contract

Baseline: reproduce R6 from its frozen sources, then apply R7 independently to
each original idle phase. Do not compound a correction on a saved posed scene.

Allowed: rotate the left hand as a rigid unit about the wrist, with the bow and
bowstring following the same transform. Protected: the left shoulder, elbow,
forearm and wrist position; all finger-local matrices; every other body bone;
all geometry, UVs, materials, textures, quiver, horse and timing. The same
palm-to-bow transform must remain exact.

## Diagnosis and recipe

R7 set the hand to `br_common.load_grip()`'s mirrored straight-wrist channel.
The resulting scalar diagnostic was zero but the author could see a bent hand.
That result validates the calibration against itself, not the anatomy. Do not
reuse that scalar as a success criterion for the visible wrist.

`wrist_r8.py` instead identifies the actual proximal middle-finger knuckle
(`middle_01_l`) relative to the wrist (`hand_l`). It minimally rotates the whole
hand to align that wrist-to-knuckle ray with the elbow-to-wrist ray. Curled
fingertips are excluded from this alignment. Original finger channels stay
untouched. This is a metacarpal alignment test, not a complete anatomical
evaluation of pronation, palm placement or motion quality.

The original human-authored Quaternius hand/rig supplies the landmarks and mesh.
The inherited mounted idle is procedural; R6 and R7 are preservation history,
not human motion references. There is no new clip or downloaded asset.

## Review and checks

Real Cycles renders use the existing sprite lights and retained materials.
Four matched views and three tighter wrist views expose the whole sleeve/fist
relationship; inspect these before spending time on the two-camera idle loop.
Check all 32 existing phases for metacarpal alignment, protected bone/finger
matrices, material signatures, selected forearm/body and bow/string/equipment
triangle contacts. Keep raw broader shoulder/sleeve contacts in the report.
Sampled triangle checks do not guarantee continuous clearance or anatomy.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/wrist_r8.py -ScriptArgs proof -Tag border_wrist_r8_proof
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/wrist_r8.py -ScriptArgs loop -Tag border_wrist_r8_loop
python art/border_rider/candidates/shared_mount/compose_wrist_r8.py
```

Outputs: `art/border_rider/review/wrist_r8/`.
Author review pending. No sprites exported or installed.

## Initial proof result

The inherited R7 wrist-to-knuckle ray was about 108 degrees away from the
forearm continuation; setting the old calibration to zero did not remove that.
R8's whole-hand reorientation makes those rays parallel. This is a correction
between candidates, not an animated 108-degree swing or an allowable wrist
range. Front, true-left and back-left close-ups were inspected before the full
loop render. The bow is now upright; its relationship to the original curled
hand remains exact. No finger posing or hand mesh warping was used.

All 32 initial proof phases retain zero selected forearm/body, bow/horse,
bow/outfit, bow/spear and the corresponding bowstring triangle pairs. Broader
sleeve/shoulder garment contacts still peak at 149, unchanged from R7; no
whole-body clearance claim. These counts do not replace the author's review.

Repeatable safeguard: identify the visible hand on the evaluated masked mesh,
require a nonempty left-hand skin-weight selection, record the actual wrist
and middle-knuckle anchors, and inspect two orthogonal close-ups. Compare the
metacarpal ray with the forearm rather than trusting a pose-channel calibration.
This identifies and addresses this local wrist fault; a general joint-limit or
anatomical animation validator is not implemented by this recipe.

The final two-camera loop renders all 32 phases. Each phase identifies 1,114
vertices on the visible evaluated left hand, preserves all 20 finger-local
matrices and every bone outside the hand subtree, and keeps the original
palm-to-bow transform. The same targeted contact counts remain zero. Original
texture hashes match R6; the source hashes and all material signatures match
before/after. `package_check.json` records the final frame hashes and verifies
the unchanged 10.65-second carrier-table playback. Stills use the same correction
formula; source-hash and evaluated-selection validation were added before the
final loop. Author review remains pending.

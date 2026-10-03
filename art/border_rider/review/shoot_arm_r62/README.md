# R62 — bow arm correction

Author rejected R61 on 2026-10-03: the complete left arm twists upside down.
This supersedes earlier acceptance of the distant shooting preview. Candidate
only, no sprites, installation or desktop activity.

Source: R57/R61 equipped 32-phase action, current R51 Sentinel Chi-Rho shield,
original uniform-scale body and its baked fists. Motion and appearance are
resolved separately. Horse, seated lower body, right draw arm, torso/head,
equipment geometry, team materials, original fingers and shot timing are
protected. Left shoulder/elbow/hand pose and grip rotation about the unchanged
bow handle may change. The new mantle is still not animated into shooting.

## Diagnosis and failed tests

- `rejected_audit.json`: all 32 original poses. The real rest elbow hinge is
  55.8 degrees from local X. The old hinge solver assumes X, causing that same
  mismatch throughout the action. Its wrist cost explicitly excludes axial
  rotation; the old local wrist reaches about 150 degrees in draw poses.
- `failed_constant_grip.json`: corrected elbow frame but fixed resting grip
  required excessive physical wrist bends. Rejected, never shown as corrected.
- `failed_hinge_only.json`: preserving the old hand targets with the corrected
  hinge still required excessive physical wrist bends. Rejected.

These reports also expose a calibration trap: a raw hand-bone quaternion is
not a physical wrist frame on this baked rig. The new fitting measures actual
knuckle-row and wrist-to-knuckle directions separately from legacy channel
diagnostics. It fits the coupled elbow direction and handle roll continuously,
rather than forcing the hand independently or editing fingers. Every original
bone segment retains its length and connection. The actual calibrated hinge
is mapped to the posed bend plane, replacing the arbitrary local-X assumption.
Bounds and measurements are local diagnostic guards, not a clinical envelope
or proof of natural animation.

## Reference and coverage

Original human-authored Quaternius body/rest geometry supplies the measured
joint/fist frame. No matching mounted shield-and-bow donor was found in installed
UAL1/UAL2/KayKit action-name discovery. This is a local correction preserving the
existing complete shot, not a new donor-backed performance.

[Online Archery Academy elbow-rotation drill](https://www.onlinearcheryacademy.com/elbow-rotation-drill/)
and [World Archery technique guidance](https://www.worldarchery.sport/news/149488/9-common-recurve-archery-mistakes-and-how-fix-them)
were consulted for qualitative alignment guidance. The linked drill GIF and
World Archery photograph failed web-tool access; their pixels were not inspected.
Do not claim a matched photographic/motion comparison. Those sporting references
also do not establish this mounted shield loadout's historical technique.

## Candidate and actual review

`fit_probe.json` is the reusable 32-pose correction record: calibrated arm-local
rotations, corrected bow/arrow transforms and grip-roll observations. The final
solver retains admissible anchor solutions and chooses a whole-action path.
Phases 7–11 and 25–31 required a new connected lift/return between corrected
anchors; preserving their old bow trajectory forced the failed wrist bends.
Bow follows the hand, and the held arrow aims at the new bow during those
transitions. Torso/head, draw-arm and fixed seated lower motion are retained.
Preparation and final pose use the same corrected arm solution.

`full_review_receipt.json` records fresh FK replay, 140 native Cycles images,
all 32 phases in front/side/quarter/game views, matched original comparisons at
9/21/28, and three unobstructed full-draw views. GPU OptiX was used headlessly
with the original unit lights/materials and 8 samples. GIFs use the original
39-entry table: 1.95 seconds. All four complete phase sheets, the three matched
comparisons and the unobstructed arm sheet were opened and inspected. Image-tool
inspection does not claim real-time GIF playback. Author review is pending.

The inverted bow-arm pose is absent in these inspected views; the corrected
arm extends and returns with its original fist. The lower arm follows the actual
rest hinge, rather than local X. Measured keyed physical wrist bend is
3.51–28.36 degrees and signed physical roll is -65.01–66.94 degrees. Original
rigid fist error is at most 1.88 micrometres; connection gap 0.51 micrometres;
protected non-arm matrix error 1.20e-6. The keyed loop closes at zero measured
rotation. These are local diagnostics, not anatomical certification.

The initial receipt's raw quaternion step fields include equivalent sign wraps
(for example 348 degrees can mean 12). Use the shortest physical differences
in `physical_checks.json`, not those raw representation angles, for continuity.
That fresh sweep also recomputes the knuckle-derived wrist frame at keys and
half phases, rather than trusting the fit's reported roll values.
It passed 63 poses: 32 keys and 31 half phases, with maximum bend 28.36 degrees
and absolute physical roll 66.94 degrees. Maximum half-phase physical steps are
12.68/15.36/9.77 degrees for upper arm/forearm/hand. The actual rejected original
hinge and a deliberate 180-degree hand turn are detected. No native joint-limit
constraints were installed; this guard applies to the scoped fitting/replay.

**Still unresolved:** shield fitting/clearance. Raw maxima are bow 617 surface
pairs, string 42, arrow 80, upper garment 251 and horse 0. Upper garment includes
the supported forearm, so its count is not a torso-only collision report. The
new arm orientation exposes the old shield mount's limitations; a natural arm
does not imply the board fits the bow. This candidate is not game-ready and
must not replace deployed sprites without review and further fitting. New cape,
moving gait, independent horse/aim clocks and all eight relative aim headings
remain separate integration work. Source models and old motion remain intact.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/shoot_arm_r62.py -Tag br_r62_fit -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/render_shoot_arm_r62.py -Tag br_r62_review -TimeoutSec 2000
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/verify_shoot_arm_r62.py -Tag br_r62_verify -TimeoutSec 1400
```

Then run `compose_shoot_arm_r62.py` with Python/Pillow. The fitter overwrites its
owned probe/fit record; copy any candidate that needs preservation before a new
experiment. Frozen source files are not saved or edited. `--audit` reproduces
the rejected original diagnosis without a correction.

# Border Rider: second low spear jab R45

**R45 rejected (2026-10-02):** "His elbow is twisted inward too far, we need
more motion, more use of the body." The numerical hinge/grip passes below did
not certify pose quality. [R46](../body_jab_r46/README.md) adds a posed-chest
elbow guide and coordinated spine motion; that correction awaits review.

**Historical R45 build/review notes below; the subsequent verdict is rejection.** The author
approved the R44 right-arm foundation and requested a new jab driven by the
whole arm and shoulder. That approval does not reinstate rejected R43.

The weapon hand stays near belt/hip height with the palm down. It draws back,
reaches forward, briefly holds contact, and recovers completely to its start.
The shoulder and upper arm move through the action, with a small coordinated
chest turn. The mounted pelvis, legs, horse, saddle, harness and draped reins
remain anchored for this isolated attack study. The first attack is untouched.

## Review files

- `border_rider_second_jab_two_views_r45.gif`: true side and three-quarter arm views.
- `border_rider_second_jab_full_horse_r45.gif`: complete horse and spear at the game-camera inclination.
- `second_jab_key_poses_r45.jpg`: draw back, reach and recovery in three views.
- `second_jab_extra_angles_r45.jpg`: front, back and shield-hidden arm views.
- `build_receipt.json`, `saved_checks.json`, `media_receipt.json`: source, recipe, saved-scene and review-media hashes.
- Local candidate: `_work/Border_Rider_Low_Second_Jab_R45.blend` (ignored binary, reproducible using commands below).

The 49 keyed frames run at 24 fps, with 48 intervals = two seconds. GIFs sample
every other frame and close at the identical start pose. This is **review
timing**, not a claim that the native two-hit carrier is already mapped. The
early hold and later recovery make each part easy to inspect.

## Motion source and adaptation

Quaternius, [Universal Animation Library 1](https://quaternius.com/packs/universalanimationlibrary.html),
Standard `Punch_Cross`, frames 0–10. File:
`art/shared_humanoid/assets/UAL1_Standard.glb`. License: CC0; the pack's local
`LICENSE_AnimationLibrary.txt` is retained with the asset. Exact file hash is
recorded in `build_receipt.json`. `Punch_Jab` is a left-hand jab and is not the
source of this right-hand action.

The donor supplies coordinated extension/recovery, elbow progression and chest
motion. The high unarmed hand path is moved into a low mounted corridor, fitted
using the constrained native R44 arm controls. One quarter of the source chest
rotation is applied at `spine_02`; the donor's standing pelvis and legs are not
retargeted. The weapon is fitted as a rigid object inside the original cupped
fist, preserving the palm center and every original finger-local pose. This is
an adaptation of an authored clip, not mounted-combat motion capture or proof of
historical spear technique.

## Safety and edit contract

- Start from the verified R44 native `.blend`, not any R41–R43 attack matrix.
- Drive `ANAT_R44_R_Shoulder`, `ANAT_R44_R_Elbow_Hinge`,
  `ANAT_R44_R_Forearm_Twist`, `ANAT_R44_R_Wrist`. The stricter art fitting profile
  stays inside the unmodified R44 constraint limits. Do not widen those guards.
- The calibrated elbow hinge supplies flexion; forearm pronation uses its own
  helper and weights. Never approximate the elbow axis with the old bone X.
- Do not translate, scale or independently rotate the original upper arm,
  forearm, hand or fingers. No reins are attached to the weapon hand.
- Render `Warrior_Part_*_R44_Live` meshes. The legacy posed outfit caches remain
  hidden; calling old drape/update functions would reintroduce frozen sleeves.
- Spear and shield use native bone parenting, with the Blender bone-tail offset
  cancelled explicitly. Their evaluated transforms are checked against the
  expected hand/forearm sockets on every sampled frame.
- The old shoulder carry strap is hidden while the spear is wielded. Its mesh
  remains available; a hanging/carry strap animation is outside this candidate.

Checks cover 97 integer/half-frame samples: actual evaluated hinge plane and
limits, fixed limb lengths, unchanged fist in hand-local space, rigid grip,
shaft-to-wrist clearance, wrist-skin intersections, intersections with the
actual visible horse/tack/live clothing/shield, fixed seat and horse, rotation
continuity and loop closure. Mesh selections must be nonempty. Finger contact
inside the original cupped fist is intentional; wrist geometry is not excluded
under a broad grip-radius exemption. The rejected R43 records still fail the
hinge/wrist diagnostics. Material content and protected mesh geometry are
checked again after reopening the file.

These are sampled checks on this rig and action. They are not a universal
whole-body anatomy certification. Read the reported maximum angular speed as
a fixture discontinuity check, not a universal physiological motion limit.
Visual author review is still required.

## Reproduce headlessly

From the repository root, using Blender 4.4 and the existing R44 candidate:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/border_rider/review/arm_controls_r44/_work/Border_Rider_Arm_Controls_R44.blend `
  -Script art/border_rider/candidates/shared_mount/build_low_jab_r45.py `
  -ScriptArgs '--checks-only' -Tag br_low_jab_r45_build

pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/border_rider/review/low_jab_r45/_work/Border_Rider_Low_Second_Jab_R45.blend `
  -Script art/border_rider/candidates/shared_mount/verify_low_jab_r45.py `
  -Tag br_low_jab_r45_saved_review

python art/border_rider/candidates/shared_mount/compose_low_jab_r45.py
```

Use a Python environment with Pillow for the final command. The compositor
only adds a neutral background, labels and GIF timing to actual Cycles frames;
it never changes the rendered anatomy or synthesizes frames. Source scene,
clip, recipe, loaded dependencies and candidate hashes are in the receipts.
Do not launch the game or control the desktop for these commands.

After approval, decide the transition from the first attack/idle, map the
second hit/contact and recovery into the native melee carrier, review the
eight sprite facings, then separately export and install. None of those steps
is silently performed by this candidate.

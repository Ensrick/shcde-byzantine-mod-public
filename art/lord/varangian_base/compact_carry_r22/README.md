# Lord compact carry R22 — static pose for author review

Author correction: sleeves loose around the bicep; right elbow down and inward,
left elbow toward his left side, mace closer to his chest rather than arms extended.
This candidate changes the paired arm pose and modestly narrows the existing
visible padded upper sleeves. It is not a completed walking animation.

## Authority and protected inputs

Source: R21 `Lord_Elbow_Join_R21.blend`, SHA256
`647893d61da1358c96745c23663c8dae0428e37c872011fc81384eb38788a7e8`.
The source remains unchanged. Original body/model provenance is the Quaternius
CC0 male peasant; its existing complete walk is retained as the motion reference.
R21's restored elbow/forearm coverage, original fists, deform weights, rest rig,
native arm constraints, chest, waist, belt, legs, head, weapon geometry, materials
and cape are protected. No sprite export, installation, game launch or desktop use.

The scene uses the VG_ANAT arm controls, not the old LORD_R7 guard rig.
The R16 guard's fail-closed comparison helpers are reused, but its old
NativeGuard profiles cannot truthfully be claimed initialized on this skeleton.
The actual current calibration, limits, rest, controls and original fists are
sealed before changes. Bounds are never widened. This is not a clinical
certification of human joint movement.

## Selected candidate

`C:/CodexArtBackups/lord-varangian/compact_carry_r22/fitted_v3/Lord_Compact_Carry_R22_Fitted.blend`.
`PROPOSED_REVIEW.json` pins its bytes and saved-scene audit.
`static_v4/fit.json` records the common weapon transform and both arm controls.
The weapon moves approximately 9.4 cm toward the chest. The right elbow flexion
is approximately102 degrees and left52 degrees; the actual side views, not these
numbers alone, determine whether the carrying posture works.

Only donor `Varangian_Armour_Torso` visible upper-sleeve vertices change, with
at most8 mm displacement and the shoulder seam pinned. The mesh is copied
before editing because historical collision objects share its original datablock.
The rig's active action is cleared for this static240 pose; all original action
curves are retained. This is deliberately not the old walk played with fixed arms.
The cape remains the original frame240 surface, not a new cloth simulation.

## Reproduce and review

Use headless `art/lord/animation_review/run_review.ps1` with a fresh output
directory for each run:

1. R21 source + `fit_static.py`: bounded, paired-arm/rigid-weapon solve.
2. Selected static result + `tailor.py`: isolated, modest upper-sleeve fit.
3. Selected fitted result + `audit_static.py`: reopen source and candidate,
   compare raw geometry/UV/weights/material slots, all original action curves,
   native constraints/rest, protected bone bases, actual saved palms/fists and
   full rigid mace surface. Disclose chest triangle contacts separately.
4. Selected result + `review.py`: full front/quarter/side views and close arm
   diagnostics with the cape hidden for those diagnostic renders only.
5. `finalize.py`: freeze reports, recipe hashes and Downloads review images.

`diagnose_fist.py` is read-only and localizes finger-bone and mesh differences.
The reviewed PNGs are actual Blender renders, with no image generation or retouch.
Visible shoulder underarmor intersections and existing hand/forearm seams are
still present; no collision-free or whole-model approval is claimed.

## Failed trials and hardened checks

All trials/recipes/logs remain under the external R22 root and
`art/varangian/_scratch/logs/Lord_Compact_Carry_R22*`.

- static_v1: fixed translation required an unacceptable shaft-axis error; no
  candidate promoted. static_v2 was an insufficiently compact trial.
- static_v3: applying the transform to an already bone-transported mace double
  moved the weapon. Side render rejected it despite solver target checks.
  static_v4 caches the original weapon world matrix before changing the rig.
  Saved full weapon geometry is checked, not just proposed palm targets.
- fitted_v1: excessive sleeve shrink opened the shoulder seam. Reject the broad
 32.8 mm displacement; cap the selected local adjustment at8 mm.
- fitted_v2: editing a shared mesh also altered historical hidden colliders.
  fitted_v3 copies the donor mesh first. Audit every mesh, including hidden ones.
- audit_v2/v3: a false fist deformation report arose from mixing world-space mesh
  coordinates with rig-space hand matrices. The rig has a nonzero world Z offset.
  The diagnostic showed unchanged relative finger joints and a uniform offset.
  Correct to `hand_inverse @ rig_world_inverse @ evaluated_mesh_world @ vertex`.
  Conjugate the rigid weapon transform into world space too. Keep the original
  tolerances; do not widen them to conceal a coordinate-frame error.

## Next gate

Author reviews compact carry and sleeve fit in these static views. Then integrate
the approved paired carry into the complete walk, independently review the full
cycle/recovery from multiple angles, and solve/audit cloth against that motion.
Other actions, sprite export and game acceptance remain separate open gates.

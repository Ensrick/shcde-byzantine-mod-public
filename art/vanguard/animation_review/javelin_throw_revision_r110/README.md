# Vanguard: wider braced javelin throw, R110

Separate complete **3D review candidate**, not exported or installed. Current
author request: outward throwing elbow, quicker arm lowering after release,
and wider legs/feet during the backstep. The R109 source remains unchanged.
See [failure review](FAILURE_REVIEW.md) for exact feedback and protected scope.

## Changes

- Keep the complete existing withdrawal, forward step, torso/hip drive and
  release frame. Solve the right upper arm, forearm and hand together at the
  existing actual palm socket, aiming for 45mm more outward elbow travel in
  the loaded phase. Bound additional shoulder axial rotation and calibrated
  wrist deviation. Original finger poses and grip geometry stay untouched.
- Move the rear ankle 140mm farther outward during its lifted backstep;
  keep that wider support through the forward step/throw and return during
  recovery. Solve the entire fixed-length leg with its calibrated knee hinge.
  The front support foot remains planted. Actual lateral spacing increases
  from approximately 212mm to 352mm, not a torso-rotated proxy distance.
- Shorten the lowering interval from 1 second to 0.45 second. Resample the
  body and independent spare actions with the same continuous-derivative
  time map. The complete action now lasts 2.5 seconds at 40fps. Release remains
  frame 58; independent preview flight remains visible until frame 62 and is
  rebased onto the revised palm pose.
- Preserve R109 actual wooden-shaft fitting, shield mount and left wrist,
  original meshes, skin weights, UVs and material values. R105 relaxed idle
  and R108 lower attentive idle approvals are independent and retained.

## Source and inspection

This is an adjustment of the current equipped complete action, descended from
Quaternius UAL2 `OverhandThrow`, CC0. Source asset:
`art/shared_humanoid/assets/UAL2_Standard.glb`, SHA256
8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8.
The original human-authored source's front/right/rear/left/quarter phase sheet
was reinspected at `art/reference_workflow/cases/vanguard-javelin-r74-donor/OverhandThrow_overview.jpg`.
It establishes coupled stepping/body movement; it is not a shield-equipped
throw. Do not transfer its raw local rotations onto the altered display rig.

The current 66-bone FK display rig is distinct from the retained native rig.
This correction does not finish native export migration or event mapping.

## Reproduce

Use headless Blender 4.4 via `../victory_dig_r70/run.ps1`, with the exact frozen
R109 scene/hash from `manifest.json` as input. Call the PowerShell function
directly so `-ScriptArgs` forwards every requested view.

1. `diagnose.py` on R109 reproduces original timing and world-space stance.
2. `build.py` on R109 writes a separate full R110 scene and manifest. It invokes
   `dense_protected.apply` before saving. Do not edit the R109 source scene.
3. `verify.py` on the saved R110 scene independently reopens both sources,
   checks mapped protected channels, original kit and solved action, and writes
   `saved_checks.json`. A failed assertion stops the runner.
4. `render.py` on R110 with `probe front_quarter sword_side side` gives
   entry/withdrawal/release/lowering/recovery stills. Then render complete
   `front_quarter side sword_side rear_quarter game` views with the same script.
5. Run `compose.py` with matching view arguments in bundled Python/Pillow.
   It verifies every decoded GIF image and 50ms duration. Each complete view
   contains 50 images, with the full 2500ms motion and recovery.
6. Inspect all phase sheets and complete clips. Only after inspection, run
   `record.py --review-inspected` to record PROPOSED, never author approval.

`dense_protected.py` also supports applying the protected-channel resampling
to a saved pre-verification trial. A source action with no users can disappear
on save; this standalone path explicitly loads the original actions from the
hash-pinned R109 library rather than guessing an action name in the candidate.

## Coverage and process correction

The first saved regression rejected coarse quarter-frame resampling of protected
channels. Its evidence is retained in `rejected_coarse_resampling_checks.json`.
Uniform samples alone omitted original source F-curve corners, producing up to
0.00416 local-matrix error. The correction includes original source corners,
accounts for Blender's nearby-key merging, and samples protected channels every
sixteenth frame. Changed arm/leg rotations
remain quarter-frame solves. Bound their interpolated palm-point drift separately
at 1.2mm and held-axis deviation at 0.15 degrees; these are numerical interpolation
bounds, not evidence of human anatomy. Do not weaken protected-channel tests.

A second independent check exposed Blender's nearby-key merging: `Fcurve.update`
could keep an earlier key time with a later key's value. Evidence is retained in
`rejected_merged_key_checks.json` and `protected_channel_probe.json`. Extra uniform
samples now avoid original corners within 0.011 frame, and every surviving key's
value is re-evaluated at its actual time and asserted before save. Verify actual
location/scale channels separately; column norms of interpolated quaternion
matrices are not the bone's explicit scale channels.

Contact tests cover the named surfaces at integer frames, excluding grasping
hand/finger triangles. They do not establish continuous collision freedom or
closed-volume containment. Calibrated joint checks and visual self-review do not
replace the author's multi-angle verdict. Game timing, ammo-count variants,
native control migration and final eight-facing sprite banks remain separate.

Status: author review pending. No game files touched.

The three `*_probe_receipt.json` records describe preliminary, pre-regression
stills with earlier R110 hashes. They are retained as investigation evidence;
the five complete-view receipts and `media_review.json` identify the final
saved candidate. Do not mix those preliminary stills into a current review.

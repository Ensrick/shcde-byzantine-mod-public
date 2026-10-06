# Lord authoring protection R16

User direction: protect the model from extraordinary movement that breaks human
motion. Scope: enforceable authoring checks, not a corrected attack animation.

`guard.py` supplies `NativeGuard` and `equipped_observation`. Initialize the guard
on the untouched approved source **before** fitting, configuring or changing any
controls. For this case that source is R13 overhead preparation, SHA256
`a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511`.
Never initialize it on a relaxed diagnostic rig and call those limits approved.
`native_profile.json` freezes the actual protected source constraints, rest
skeleton, controller transforms and fists. Initialization compares against it,
so restarting the guard after widening limits is also rejected. The test runner
does not regenerate or overwrite this authority record.

Before keying, use `attempt_pose(apply_pose, observe_equipment, previous,
delta_frames)` for a coupled complete-pose fit. It checks both arms and actual
equipped observations together. It rejects and restores pose transforms on
failure; structural tampering invalidates the disposable scene and must not be
saved. The callbacks must not change geometry, constraints, rest data or keys.
Only after success may the caller write keys and advance `previous`.

Implemented checks:

- Seal existing local rotation/location/scale constraints; reject changed,
  inactive, missing or weakened limits. Check raw authoring rotations too.
- Preserve rest skeleton, forty original finger poses, native rotation modes,
  controller locations and scales. No limb stretching to reach a weapon.
- Hard native quaternion step limit of 5 degrees per quarter frame (20 degrees
  per frame at 30 fps) for this slow trial. Time interval must be explicit.
- Positive calibrated elbow flexion 10–140 degrees, near-planar elbow hinge,
  actual glove/forearm bend at most 40 degrees, upper-arm elevation below156
  degrees and the prior body's measured elbow envelope.
- Grip roll relative to the original grasp bounded to ±30 degrees for this
  trial; reject the old165-degree roll guide. Original palm closure/channel
  requirements remain separate from orientation and native bounds.
- Require nonempty visible/evaluated upper-arm, forearm, bracer and hand surface
  selections, zero torso crossings and explicit containment clearance. Missing
  physical evidence is a rejection, never a pass.

These are conservative **Lord trial authoring limits**, not universally
validated human anatomy. Existing source Euler ranges are not newly certified
shoulder physiology. A combination inside the bounds can still look wrong.
Bodies, shoulders, hips, feet, timing, source fidelity, action recovery, collision
sampling and visual review remain necessary. No old solver is made safe merely
by importing this module. R15's separated arm solver is rejected and must be
replaced; its historical scripts remain reproducible negative evidence.

Blender's [Limit Rotation documentation](https://docs.blender.org/manual/en/4.4/animation/constraints/transform/limit_rotation.html)
explains why rendered clamping alone does not establish that the raw authoring
values are valid, and why built-in IK needs its own limit settings. This Lord
uses native FK controllers fitted by Python; do not assume adding a Blender
constraint automatically bounds an external optimizer.

## Actual verification

`probe.py` loaded the approved source headlessly, exercised its real native
controls and original fists in memory, then checked the source file hash.
`verification.json` records22 successful tests, including failed-pose rollback
and refusal to legitimize wider limits by reinitializing the guard.
Equipment tests are explicitly synthetic negative fixtures for fail-closed
plumbing, not proof of candidate collision clearance. Actual R15 saved failures
are retained: the right-arm discontinuity at31 and44 distal left upper-arm/chest
intersections in the source entry. No candidate animation is accepted here.
There is no baseline contact exemption; source clothing fitting still needs work.

Rollback restores exact authored rotation/location/scale channels rather than
decomposing `matrix_basis`. Repeated float32 matrix decomposition had introduced
tiny scale drift after rejected fits. A 128-rejection regression now checks exact
channel equality after every rollback; no constraint or tolerance was widened.

Run from the repository root:

```powershell
./art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/overhead_r13/raised/Lord_R13_Overhead_Preparation.blend -Script art/lord/animation_review/motion_safety_r16/probe.py -Mode audit -Tag lord_r16_motion_safety_probe
```

No scene, source action, geometry, material or game asset was saved or changed.
The next coupled Lord solver must integrate this guard before authoring keys;
independent reopened checks and full motion inspection remain required afterward.

## Author decision 2026-10-05: wider wrists for the R22 strike

The author asked for the arms and elbows to come in and for a fuller follow-through
("Bring his arms and elbows in more for the strike, make him follow through more,
make it smooth"). Measured on R21: the left wrist sits at its sealed limits
(+-12 deg bend, +-10 deg tilt) through the whole downswing, so the mace could not
pitch below about 23 deg up without the elbows flaring. Asked, the author chose
"Widen wrists": only the two native wrist axes of each arm go to +-45 deg bend and
+-30 deg tilt. `approved_r22.py` applies exactly that after the unchanged R16
initialisation, and verifies nothing else changed. `guard.py` and
`native_profile.json` are untouched. The measured wrist-bend bound follows the
approval (53 deg). Every other R16 rule still applies.

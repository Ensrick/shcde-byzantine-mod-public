# Cataphract right-arm rest guard

The author rejected the arm entering the chest in the Varangian torso close-ups.
The earlier pose put the elbow 91 mm **inward** from the shoulder and enclosed
161 sampled visible forearm vertices in the evaluated chest envelope. A wrist
angle or triangle-intersection test alone was inadequate.

This separate candidate opens the whole right arm, preserves the original fist,
and fits the mace using the unchanged hand-local grip. It does not edit the
standing body, torso geometry, UVs, materials, original bone rest matrices,
other limbs, horse, shield or cloak cache. No sprites or game files are changed.

The native control implementation is a scoped copy/adaptation of
`art/vanguard/animation_review/arm_guard_r55/controls.py`. Its presence did not
establish reliability: this Cataphract rig is independently reopened and tested.
The original shared humanoid is the human-authored Quaternius source recorded
in the repository credits. These controls are not motion capture, and this rest
fit is not an approved animation.

## Implemented rules

- Named shoulder, calibrated elbow hinge, distal forearm roll, and wrist controls.
- Elbow total flexion 5–130 degrees; no elbow side bend or axial rotation.
- Distal forearm roll limited to ±50 degrees, progressively applied toward the
  wrist rather than twisting the entire elbow surface.
- Wrist flexion ±25 degrees and deviation ±15 degrees; axial wrist roll locked.
- Shoulder control bounds ±110 / ±75 / ±100 degrees in its calibrated local
  frame. These are conservative authoring bounds, **not** a universal anatomical
  certificate or sufficient shoulder-clearance test.
- Native locks enforce zero translation, unit scale and no rotation on the
  original three deform bones. The original bind matrices/lengths remain intact.
- Original finger-local poses and mesh coordinates are protected by hashes and
  saved-scene verification. No finger manipulation is used to fix this arm.
- An actual native palm socket makes the mace follow the evaluated hand without
  changing the hand-local mounting matrix.
- Rest-specific gate: elbow stays outward of the shoulder, below the shoulder,
  and its sleeve/forearm capsule and actual sampled visible forearm stay outside
  a **closed** envelope of the evaluated chest core.
- The setter rejects disabled/widened/unexpected constraints. It rolls back an
  angle-legal edit that fails chest clearance instead of silently accepting it.

The envelope is a conservative convex hull of 692 torso-core vertices selected
by weights and anatomical height. Sleeve vertices are excluded. This detects
contained geometry even without surface crossings, but is not an exact torso
collision simulation. The geometry test currently checks elbow/forearm, not all
body parts. A shoulder socket is deliberately allowed to join the torso. Visual
front/side/back review remains mandatory.

## Editing safely

In headless Blender with this candidate open:

```python
import json, bpy
import safe_pose
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
setup = json.loads(rig['cataphract_arm_guard_setup'])
safe_pose.set_rest(rig, setup, proximal=(4.1, -16.7, -20.8),
                   flex=75.0, twist=20, end=(0, 0, 0))
safe_pose.require_safe(rig, setup)  # Required before saving/exporting this rest.
```

Use the native controls rather than writing the old arm deform bones or moving
the hand independently. Do not bypass a failed gate or widen limits to make a
pose pass. Inspect the selection and change the whole chain or dependent hold.
A new action needs its own clearance profile and full keyed/half-frame review.
Do not assess an overhead attack using this relaxed-rest profile.

Native angle constraints also protect raw Blender edits, but angle constraints
alone cannot prevent every shoulder-to-body combination. Deliberately removing
all protections is not something a Blender file can make impossible. Export
scripts must call the validation gate, which rejects changed guard structure.

## Reproduce

From the repository root, using headless Blender 4.4:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/varangian_torso_r1/_work/cataphract_varangian_native_cloak_PROOF.blend -Script art/cataphract/candidates/right_arm_guard_r1/build.py -Tag cat_arm_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/right_arm_guard_r1/_work/cataphract_guarded_rest_r1.blend -Script art/cataphract/candidates/right_arm_guard_r1/verify.py -Tag cat_arm_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/right_arm_guard_r1/_work/cataphract_guarded_rest_r1.blend -Script art/cataphract/candidates/right_arm_guard_r1/verify.py -ScriptArgs check-only -Tag cat_arm_reopen
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/right_arm_guard_r1/_work/cataphract_guarded_rest_r1.blend -Script art/cataphract/candidates/right_arm_guard_r1/render_comparison.py -Tag cat_arm_compare
```

Then run `compose.py` with Python/Pillow. The verification includes the real
rejected scene, direct invalid native-control/legacy-bone writes, four independent
pure-hinge fixtures, nonempty visible forearm movement, attachment following,
disabled/widened guards, an angle-legal unsafe edit and rollback, geometry/bind/
other-body/digit preservation. `saved_checks.json` records actual results.

Coverage is **one static mace rest**. Historical actions, the lance version,
other limbs and the changed-pose cloak collisions are not yet migrated or checked.
The old native cloak bake remains preserved; it must be rechecked/rebaked after
this pose is approved. The inherited shield/rein-arm shortfall and original
forearm texture/underlayer seams remain separate fitting work. Numeric passes
do not replace the author's visual approval.

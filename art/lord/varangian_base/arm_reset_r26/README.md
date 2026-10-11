# Lord original Quaternius arms reset R26

Author 2026-10-10: restore the Quaternius arms and start over; the left wrist
must not be bent/deformed. This is a **proposed model reset**, not acceptance of
the prior arm animation or cape. No sprite export, installation, game launch or
desktop interaction. See PROPOSED_REVIEW.json for the selected scene and checks.

## Original source, rather than the rejected pose

Frozen rejected R25: commit 65102942c2,
C:/CodexArtBackups/lord-varangian/shoulder_legs_r25/native_v1/Lord_R25_Walk_Native_Cape.blend,
SHA256 ae491780a446ff7c42036d4e226b63dd3d2e06679306fc8a855e78d49bf49860.
Its scene, previews and receipts remain intact. REJECTED_R25.json records why
preserving that posed wrist was the wrong success criterion.

reset.py reimports untouched CC0 art/shared_humanoid/assets/Male_Peasant.gltf
and its binary. It uses the original arm mesh, topology, UVs, deform weights and
source-rest skeleton. The arm rig has one uniform .93 placement scale; vertices
are not scaled/reshaped individually. One original Armature modifier uses
Preserve Volume. Material assignments retain the Lord's red sleeves/gloves.
The previous posed/reweighted arm mesh and its wrist remapping are hidden.

The original glTF bind hands are not assumed to be closed fists. A human-authored
**Quaternius UAL2 Idle_Shield_Loop, first frame** supplies the equipped finger
pose, transferred with anim_cookbook.retarget_action's bind-aware mapping.
That pose is frozen. No finger rotation solver, hand mesh edit, or weight
edit is used to make the mace fit. The open crate-carry grip and direct source
channel copying were unsuitable and are not the selected method. Both asset
licenses are CC0; original hashes are recorded in the review receipt.

## Anatomy and attachments

| Part | Object/control and policy |
| --- | --- |
| Existing body, head and legs | Shared_Humanoid_CC0_Rig; original action/bones retained |
| New source arms | Lord_R26_Original_Quaternius_Arm_Rig and Lord_R26_Original_Quaternius_Arms |
| Shoulder controls | Lord_R26_L_Shoulder, Lord_R26_R_Shoulder: bounded source-frame rotations |
| Elbow controls | Lord_R26_L_Elbow, Lord_R26_R_Elbow: one hinge axis, 15–120 degree actual bend |
| Forearm controls | Lord_R26_L_Pronation, Lord_R26_R_Pronation: axial rotation, ±55 degrees |
| Wrists | Original hand_l / hand_r source neutral; no extra bent hand driver |
| Fingers | Frozen bind-aware human equipped preset; mesh/weights unchanged |
| Metal bracers | Lord_R26_Rigid_Bracer_l/r, rigid bone parents on the new forearms |
| Mace | Lord_Mace, rigid parent to the **new** hand_r |
| Arm rig attachment | Bone parent to the **existing body's** spine_03 |

Do not select the hidden old hand bones just because their names match. New
arm rig properties identify the body rig, source frame, wrist policy and guard.
No translations or limb stretch are permitted. Native Blender channel locks
and constraints implement the limits; guard.source_guard rejects bypasses,
changed weights/bind/geometry, and raw out-of-bounds values before accepting a
candidate. This is a conservative carrying-case envelope, not a clinical
anatomy certification or a promise that arbitrary future animations are safe.

Future animation scripts must solve human-reference arm targets through these
new controls and call the guard before keying. Directly retargeting arbitrary
library channels onto the locked original deform bones is unsupported and will
be rejected. Do not re-enable the inherited old hand neutral/remap driver.

fit.py solves both complete arm chains and one rigid mace together. Real
source finger joints define the palm channels. If fit/contact goals conflict,
change the weapon/arm target rather than bend the wrist or loosen the limits.
An elliptical body-clearance guide is only a fitting hint: actual equipped
forearm **and rigid bracer** surface tests must pass separately.

coverage.py restores original rear jacket torso coverage exposed when R25
hid the entire jacket. It keeps the old duplicate short sleeves and already
covered front/lower hem hidden with source face masks. It changes no arm vertices, skin
weights or original body action. Old cape replays remain hidden deliberately:
they were solved for the rejected arms, and must not masquerade as current cloth.

## Reproduce and verify headlessly

Use art/lord/animation_review/run_review.ps1, a fresh output directory and unique
tag per invocation. Failed outputs are evidence, not overwrite targets.

1. Run inspect.py on frozen R25 to compare the real donor/bind/weights.
2. Run reset.py on R25. Selected source reset authority is
   C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json.
3. Run fit.py on the reset; selected fit is fit_clear_v10. It uses frozen mace
   calibration D:/CodexArtBackups/lord-varangian/diagonal_r1/body_r4/calibration.json.
4. Run audit.py on that fit. audit_v4 verifies actual equipped surfaces.
5. Run bind.py on that fit. bound_v3 attaches arms/mace and checks 25 torso-follow
   samples from the existing walking body, frames 240–360.
6. Run coverage.py on that bound scene. Selected final model is covered_v5.
7. Reopen the final model with audit.py. audit_v8 is the independent final check.
   **Nonzero forearm/bracer contacts block acceptance.**
8. Review actual front, quarter, side and both wrist PNGs. Full new motion and
   cape simulation follow only after author model review.

The paths identify the frozen baseline and current authority; do not recapture
guard limits from a trial. Input/output hashes are in the selected receipt.
The 25 torso-follow samples are binding checks, not a complete-action visual
review. No repaired walking/cape acceptance is claimed by them.

## Regressions and limits

- Original mesh/UV/deform weights compare exactly to the untouched glTF.
- Original weighted bind matrices use a 2e-6 float32 matrix tolerance;
  Blender rebuilds one leaf at 1.01328e-6. This is recorded, not a widened pose bound.
- Bone parenting preserves fitted surfaces to 0.02 mm tolerance;
  measured maximum is 0.01262 mm. Source raw mesh/weights still match exactly.
- Normalize palm directions after uniform scale. Forgetting this produced a
  false 21.565-degree angle on both hands; no joint bounds were relaxed.
- Protect fingers **after correct bind-aware retargeting**, rather than protecting
  an inherited wrist/hand calibration from a rejected model.
- When testing parent-binding failures, restore the parent object, bone type,
  bone name, inverse and basis together. Restoring only the object leaves a
  broken fixture because Blender clears bone binding metadata on detachment.
- The final native guard rejects bent wrist, sideways elbow, stretch, translation,
  muted/widened/disabled limits, changed fingers/mesh/weights, changed skinning,
  detached torso rig, old-hand mace binding and nonuniform rig scale.
- Triangle tests cover selected forearms/bracers against chest, waist and neck
  guard at the review pose. They do not prove closed-volume containment, all
  equipment clearance, all-action anatomy or a flowing cape.
- Shoulder coverage and source hands require the author's visual verdict.
  Native limits reduce avoidable failures; they do not replace multi-angle review.

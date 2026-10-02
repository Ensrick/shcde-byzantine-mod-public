# Border Rider R34 - sitting upright when attentive

2026-10-01. Author: "Can we have him sitting up straight for the attentive
stance?" This correction supersedes R33's claim that its neutral torso was
already upright. R33 is a preservation checkpoint, not a posture benchmark.
R34 is a separate static candidate, pending author review; not installed.

## Scope and reproduction

Preserve the R28 approved relaxed idle, R33 raised-bow elbow, original fists,
wrists and bow socket, seated pelvis/legs, horse, equipment and materials.
Change only sagittal rotations of the three spine bones, neck and head. Carry
the arms and bow through the hierarchy, the slung spear through the chest frame,
and rebuild its strap and existing R32 reins from their original anchors.
No hand translation, finger posing, bone scaling, mesh editing or new animation.
Shield remains hidden pending its separate fitting work.

Source scene: `art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`.
Exact scene/helper hashes are in `upright_selected_r34_receipt.json`.
Static R33 selected pose is produced from R28 phase 1, not a new donor action.
The human-authored original Warrior outfit/PBR model by den4ikk669 and original
baked standing fist remain the geometry references (source provenance in R4/R19).
Anatomical quality is judged from the actual multi-angle renders; no published
animation method is claimed to be reproduced by these rotations.

Run `render_upright_selected_r34.py` using the existing headless Blender 4.4
runner and source scene above; then run `compose_upright_selected_r34.py` with
Pillow. Outputs: `art/border_rider/review/upright_selected_r34/`.
No private assembled model is saved or distributed.

## Implemented correction and evidence

The rig/world frames were probed and verified identical; horse forward is -Y,
up is +Z. Each connected upward spine/neck/head bone axis is aligned vertically
in that sagittal plane without changing its lateral/yaw component. Axis pitch
is a repeatable diagnostic, not a full human joint limit or eye-gaze measure.
Visual review must decide whether the result sits naturally.

Local rotations around world X, applied in chain order: spine 1 -8.271 degrees,
spine 2 -.244, spine 3 +10.559, neck -20.005, head +11.943. These are corrections
against a bent source posture, not suggested animated excursions. Head joint
moves 47.725 mm backward and 6.093 mm upward; pelvis and legs remain fixed.

Fresh checks cover the relaxed neutral, R33 selected and R34 selected statics:

- Original left fist core differs by .646 micrometres in R34; both wrists and
  all fingers retain their local bases. Non-edited local basis max error
  5.74e-7; original bow-to-hand socket max matrix error 1.12e-7.
- Bone lengths/scales and connections are preserved. Left elbow internal angle
  remains 98.094 degrees; metacarpal/forearm proxy remains 33.374 degrees.
  This proxy is not an anatomical wrist-flexion measurement.
- Tested bow/string to outfit, horse, tack, quiver, spear and non-grip hand
  intersections: zero. Forearm/body: zero. Layered shoulder/strap intersections
  are separately recorded, not silently treated as a clean whole-body pass.
- Reins/neck and reins/full-horse triangle crossings: zero. Sampled local neck
  normal margin 8.471 mm. This does not prove global containment clearance.
- Evaluated saddle/pelvis error .000238 mm, 0 degrees. Rear saddle join gaps
  zero. Forty-two mesh/topology/weights/UV fingerprints match when returned to
  the same relaxed neutral; the display garment is re-draped per pose.

All four matched close views and eight whole-figure turnaround views were
rendered in Cycles with sprite-config lighting and inspected. Side views show
the waist/head correction while both hands remain attached. Team cloth, padded
surfaces, helmet shine, patterned blanket and harness remain present.

Only statics are tested. No transition, new attentive loop, gaits or attack
certification; no runtime selection routing or atlas/deployment. R33's exact-tag
two-layer selection plan still applies after art review. Relaxed motion remains
the accepted R28 implementation.

## Process lesson

Do not infer "upright" from keeping a previously accepted pose unchanged.
Measure the actual spine/neck chain, identify the coordinate frame, carry all
dependent gear and show matched true-side images. Protect non-edited local
transforms and seated pelvis in world space; these are different invariants.
This layer implements those scoped checks, not a general posture solver.

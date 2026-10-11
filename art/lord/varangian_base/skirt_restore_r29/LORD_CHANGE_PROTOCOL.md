# Lord correction protocol: protect behavior before fitting

Author 2026-10-11: each failure caused by our implementation must harden the
process against recurrence; research, QA/QC and engineering review accompany
each correction. This document is for agents. The author gives ordinary-language
direction and reviews native rendered output, not technical forms.

## Why this Lord has been failing

Observed, not a claim that this conversation/model is inherently broken:

* The current equipped model uses a moving Quaternius body rig, a separately
  bound source-arm rig, imported hard armor, skinned clothing and previously
  baked cape replays. Inspection finds 16 visible skinned meshes. Two additional
  donor rigs are reference objects, not the equipped body's animation owners.
  Adjacent parts do not necessarily share the same deformation binding.
* R27 diagnosis found a generic nearest-body transfer had given waist padding
  thigh weights. Restoring the donor's lumbar binding fixed the folds, but
  changed its relationship with the still-articulated skirt. Such a neighboring
  garment is a dependency, not an unrelated object to omit from the check.
* R28's optimizer minimized crossings without protecting skirt size and motion.
  The allowed edit scope was too broad: shrink/compression, a lumbar blend over
  most of the skirt, then a 15% thigh cap. Its preservation test deliberately
  excluded the damaged fields. A numeric pass and the agent's impression of
  isolated motion were therefore incapable of catching the requested regression.
* Moving the whole arm rig cleared torso contacts but detached its sleeves.
  Hiding old sleeve caps without correct source-bound replacements exposed holes.
  Those rejected probes show why an attachment operation must also test the
  neighboring surface and anatomical connection.

The current inventory does not demonstrate nonuniform-scale shear or missing
deformation bones as the skirt cause. Weighted groups such as
Lord_Body_Shown are intentional visibility masks, not absent skeleton bones.
Do not diagnose every non-bone group as a broken rig, or globally change scale
inheritance because it might help. Whole-model rebuilds are not the response to
a localized garment error.

## Primary-source research and its actual application

* [Blender Armature modifier](https://docs.blender.org/manual/en/4.5/modeling/modifiers/deform/armature.html):
  bone weights define deformation; Preserve Volume uses quaternion skinning.
  The fitting guide must match the actual native skinning mode. Neither mode
  certifies collision clearance or natural animation. Current skirt is linear,
  source arms are Preserve Volume; do not silently switch either globally.
* [Blender bone relations](https://docs.blender.org/manual/en/4.5/animation/armatures/bones/properties/relations.html):
  child transforms inherit parent rotation/scale; nonuniform scale plus rotation
  can shear. Audit the real hierarchy and matrices before a binding correction.
  This is a diagnostic consideration, not a measured current Lord defect.
* [Blender shape-key driver workflow](https://docs.blender.org/manual/id/4.5/animation/drivers/workflow_examples.html):
  corrective shapes can address pose-specific intersections without replacing
  the Basis mesh, with activation blended by a driver. Candidate for a remaining
  local seam error, not an implemented solution in R29. A one-channel driver
  can be too weak to describe the complete pose; it still needs motion QA.
* [Blender Corrective Smooth](https://docs.blender.org/manual/id/4.5/modeling/modifiers/deform/corrective_smooth.html):
  smoothing can reduce distortion after skinning, can be restricted to a vertex
  group, and may lose volume. Do not globally smooth the armored skirt or treat
  this as a collision solver. Current correction does not apply this modifier.
* [Blender cloth collisions](https://docs.blender.org/manual/nl/4.5/physics/cloth/settings/collisions.html):
  collision behavior requires a participating Cloth simulation and colliders.
  A Collision modifier on skinned armor is a cape collider; it does not by itself
  stop two armature-deformed garments from intersecting. This matches the actual
  skirt/padding stacks: Armature plus Collision, without Cloth.

These are official Blender 4.5 manual references; local execution is Blender
4.4. No upgrade was made. Relevant features must be inspected in the installed
native API. Research provides techniques and known limits, not proof that an
untested proposal works on this model.

## Required loop for every new author correction

1. Resolve the author words and current part-specific authority. Freeze the
   source scene/commit, body action, equipment/cloth sources and source hashes.
   Never choose a scene by highest revision number or silently broaden a
   partial approval. A rejected outfit can retain approved body motion.
2. Preserve the failed native scene, actual renders, receipts and logs. State
   whether anything was installed. Record the implementation error separately
   from the visible report. Reopen the corresponding model/action evidence.
3. Trace the actual attachment/deformation path: mesh coordinates and bind frame,
   object/parent inverse, rest skeleton, native controllers, modifier ordering,
   skin weights, material/UV/team attributes, neighboring meshes and cloth bake.
   Name the part's allowed bones and affected anatomy. Do not use whole-mesh
   nearest-body weighting to repair one accessory.
4. Define protected behavior BEFORE editing. Freeze raw shape/topology/UV/materials,
   joint/fist guards and relevant evaluated motion. Whitelist the specific
   editable field and nonempty vertex region. Excluding the entire problem
   object from preservation is not an acceptable whitelist.
5. Write the regression that rejects the previous failure. Prove RED on its
   actual native source; deliberately inject the same destructive operation
   into a disposable candidate and prove rejection. Restore the test edit.
   Never rebuild authority from the damaged candidate to make it pass.
6. Apply one narrow change in a separate scene. Inspect labeled selections and
   fixed-camera source/candidate phases before expensive final rendering. A
   fitting cost must include preservation as a hard condition, not an optional
   penalty that can trade away a working skirt to reduce contacts.
7. Reopen the saved scene. Run protected raw/bind/material/action checks and
   evaluated complete-motion checks. Classify hidden assembly intersections
   separately from visible seam escape; do not require zero overlaps by making
   clothing too small. Do not silently omit hands, seams or empty selections.
8. Inspect the complete motion, extremes, joins and recovery from multiple fixed
   views with production lighting/tint/materials. Source/candidate overlays and
   frame sheets supplement GIFs. Compare the preserved motion with the source,
   rather than accepting any nonzero movement. All symptoms reported in the
   prompt must be checked; disclose unrelated or deferred coverage.
9. Freeze the recipe/check/render hashes, update only owned work-item evidence,
   commit through the shared-checkout isolated row tool, and show the concrete
   result. Author review remains separate from an agent numerical/visual pass.
   No game/desktop control. No sprite installation until the art is approved and
   the project's committed-source deployment gates are satisfied.

## Implemented R29 protection

protected_skirt.py now checks every original skirt coordinate, topology, UV,
material and all skin outside the explicit upper-attachment region. Lower leg
influence cannot be capped. audit.py proves the failed R28 is RED, then rejects
deliberate shrinking and lower-panel leg suppression. It compares actual native
trajectories of 1,192 protected lower-panel vertices against the original across
121 phases, rather than merely checking that the skirt moves. Existing original
source-arm/fist/wrist/clavicle guards remain active at 241 half-frame phases.

model_signature.py compares other raw meshes/skins, object attachments, actions,
rig/rest/pose data and material node inputs with the protected R28 carry. This is
declared field coverage, not proof of all possible modifiers/drivers or anatomy.
The chosen operation only changes declared skirt skin; geometry stays original.
evidence.py fixes the recurring NumPy triangle-ID JSON boundary with a strict
serializer; test_evidence.py checks NumPy scalars/arrays and rejects nonfinite
measurements. inspection_v1's failed serialization log is retained, not erased.

Only the waist-band attachment prototype is being considered. Restored original
skirt and failed R28 remain independent checkpoints. Cape solve and other Lord
actions remain separate open work, not collateral changes in this correction.

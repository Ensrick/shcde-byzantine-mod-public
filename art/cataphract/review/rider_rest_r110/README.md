# Cataphract R110 — more rider movement in relaxed rest

Author: “Good, more movement from the rider at rest.” R109 is preserved as the
shown baseline. This request changes rider motion; it does not approve final
sprite/game integration. This candidate is proposed pending complete visual review.

Use the complete R109 gentle rest action, ultimately derived from the native
human-authored idle through R46/R48/R97. Do not replace it with a different donor
or invent one-limb motion. The measured source spine rotations are under 1 degree
at each of three joints, while neck/head already reach 5 degrees each. Multiply
the existing source-relative rotations at spine_01/02/03 by 3. Keep the original
neck/head local motion, horse/body clock, rider world/seat coupling and every
limb/finger basis, bone translation, scale and rotation mode. Arms and held
equipment follow the moving upper body through their original hierarchy.

Original meshes/UVs/weights, material/texture graphs, all existing actions,
rest rigs and equipment attachments remain protected. New motion goes in a
private action copy. Original cape/plume caches remain archived intact; separate
visible copies follow the measured new chest/helmet frames. The cape's sewn 30
points follow fully, with a smooth height-based falloff to the horse-supported
hem. The original ring plume's relative motion is transported without a new
simulation. This is source-cache fitting, not fresh cloth physics.

Save/reopen the candidate, check the entire 289 integer/half-frame action,
original limb bases and bone translations, source-specific right-arm enclosure,
left elbow range and actual rendered cape/current equipment contacts. The
unchanged R90 authored collar exclusion remains the only nonzero seam allowance.
Record visible arm/scale-torso contact counts separately and inspect the complete
shoulder-to-hand chain in actual production-material views. Counts and preserved
source poses do not certify general anatomy or continuous collision.

Native motion review uses exactly R109's fixed three-camera/light bank, with the
old frame hashes checked before reuse in the before/after comparison. Every
decoded phase and rider closeup must be inspected. No facing rotation of the live
hierarchy, image painting, model/material change, game/desktop or install work.
Renders stay in the owned ignored work area; Downloads is not scratch.

## Initial report-serialization failure

`coupled_saved_checks.*` rejected object state comparison before motion/contact
validation. Exact failed script is `_work/check_exact_states_failed.py`.
`state_diagnostic.json` reproduces the same false differences on the untouched
source: JSON converts native tuple entries to lists. Their actual modifier,
material and matrix values are identical. The corrected comparison uses canonical
serialization hashes, with no numerical tolerance or attachment allowance added.
The candidate's only actual differences are the declared private rider action
and hiding the two archived caches in favor of their visible transported copies.
All failure evidence remains; no rejected report is promoted into acceptance.

## Result and reproduction

This is one motion correction to the shown rest baseline, using the current
steel scale outfit, mace, small round flower shield and Black horse. The three
source-relative spine motions are increased together, with the original 3.6-second
loop and slower head glance retained. Every local arm, leg, wrist and finger pose,
bone translation, native seat and horse action remains intact. Do not interpret
the shoulder movement as a separate new arm animation.

`scene_receipt.json` identifies the stronger gentle rest native. The separate
`rare_scene_receipt.json` identifies the same rider correction with the original
rare horse lift/shake/lower action. Before applying the shared correction,
`apply_rare.py` compares every source rider basis, world transform, chest, helmet,
raw cape and plume against the gentle source at all 145 integer phases. All six
maximum differences are exactly zero. The horse action is preserved separately.

Use headless Blender 4.4 through `run.ps1`. In a restored review folder with no
existing output paths, run `probe.py`, `build.py`, `check.py`, `render.py`, then
`py -3 compose.py`. Run `apply_rare.py`, and `check.py`/`render.py` with
`-TaskArgs rare`, then `py -3 compose.py rare`. Give each runner invocation a
unique log tag. The runner refuses an already running owned job or existing logs;
scripts refuse to replace native scenes or rendered frames. `source_contact.py`
compares actual arm/torso surface diagnostics against the unchanged gentle source.
The verified private backup contains the exact final scenes, inputs and evidence;
restore it under this folder to inspect them without rebuilding.

`rest_all_angles.mp4` shows the corrected gentle action. `rest_before_after.mp4`
puts the original above the correction using identical cameras, lighting, native
phases and validated PNG hashes. `rare_rest_all_angles.mp4` shows the separate rare
idle. Captions/background/layout are the only image operations. Review every
decoded phase and the rider closeups, as listed in `self_review.json`.

Checks are source preservation, source-specific arm guards, finite sampled
equipment contacts and actual multi-angle agent review. The original tucked sewn
cape contacts and nested arm/sleeve/glove surface overlaps remain recorded; they
are not claimed as zero contacts or a universal human-anatomy proof. There is no
fresh cloth simulation. The retained secondary motion is transported to the new
torso/head pose, with the horse-supported cape hem left supported.

The author's positive comment identifies R109 as the shown baseline and requests
this increase; R110 remains proposed for author review. Other finishes, weapons,
shield types and horse coats are unchanged. Sprite export/routing, gameplay and
in-game acceptance remain open. No game files or dependencies were changed.

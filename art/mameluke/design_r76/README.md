# R76 Mameluke coordinated riding balance

The author rejected R75 because its complete static rider was carried rigidly
through the horse's pitch. Intake binds that actual scene, GIF and complaint;
R75 and R74 approved relaxed idles remain unchanged.

Run with headless Blender 4.4, using the shared repository's
art/varangian/gear/run_blender.ps1 and absolute owned script paths, unique log
tags and one writer at a time. Start with inventory.py. motion.py applies small
world-pitch counter-rotations distributed through spine_01 (.38), spine_02
(.24), spine_03 (.13), neck_01 (.12), on the actual original complete 0.8-second
stride. These are visual fitting weights, not a clinical joint-limit model.
Pelvis/legs/arm controls/finger bases remain source-identical. Lance follows
the original rigid palm mount. No weapon roll, hand deformation or stretch.

bake.py creates a separate native action and saves it, keeping original source
actions. The first run reached its final preservation check, where it compared
computed posed bone-length floats exactly. signature_diagnostic.py shows only
submicrometre arithmetic variation, ZERO real bind-length changes and no other
signature changes. audit_saved.py rechecks the unchanged saved candidate with
actual Bone.length values, exact bind/control signatures, original mesh/shader
and action hashes, saddle/leg/finger/grip checks and actual equipped native
contacts at all65 half phases. See INCIDENT.md. No runtime failure is inferred.

render.py opens that actual audited saved file. Use original Cycles sprite
lighting/materials, with the licensed detailed bow inserted only in memory
and never saved/distributed. All32 native phases are rendered from game,
side and front cameras. compose.py uses fixed crops/scales and exact hashed
R75 PNGs for the simultaneous original/candidate comparison. No raster repaint.
Inspect all six complete phase sheets, critical native PNGs and decoded media
start/middle/end before finish.py records a clearly labelled self-review.

Reference: [Olivier et al. 2017, head/trunk coordination in riders](https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2017.00011/full).
The published simulator gallop measurements support coordinated trunk/head
balance. They do not prescribe these weights, supply a weapon-bearing rider
clip, or certify this adaptation. Human native review is still required.

Original CC0-derived horse stride/barding/tack and existing rear wrap seam are
retained. Only current representative plain-lance/ruddy/gold appearance is
covered. No sprite export, runtime change, deployment, game or desktop control.
External source inputs stay hash-pinned; the saved native is a local checkpoint,
not a standalone public asset pack.

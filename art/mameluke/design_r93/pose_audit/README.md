# Independent head/neck posture and authored-source audit

R92 is rejected by the author. This folder is a read-only source investigation
and disposable in-memory fitting audit, not a native candidate or acceptance.
It does not touch the game, desktop, sprites, other units or shared tracking.

## Reproduced causes

- R92 and R89 have identical neck/Head/spine positions and orientations. The
  body copy did not correct the inherited forward neck/head posture. Neck axis
  leans forward17.3607 degrees and Head axis6.01755 degrees in sagittal view.
- Native neck and Head lengths are74.926 and74.576 mm, not scaled long bones.
  R92 lengthened170 existing lower-skin vertices by up to60 mm. The apparent
  elongated neck therefore comes from the mesh extension and garment interface,
  rather than a neck bone length change.
- The existing neck was destructively cut from the original complete CC0 body
  at source bind Z1.535. The scale collar does not meet that cut. Its original
  actual39-vertex lower boundary is centered at world(0.001963,-0.289039,2.057355)
  and spansZ2.041539..2.077649. The donor's helmet conceals this interface.
- The obsolete scalp MASK also hides appended source vertices unless the mask
  is removed/disabled or its membership is intentionally corrected. The append
  exercise catches this: raw topology grows but evaluated counts stay fixed.
  The root's separate topology audit owns the scalp correction.

## Actual original-source recovery

`recovery_payload.py` reproduces the historical skin freeze from the original
complete Quaternius `Superhero_Male_FullBody.gltf` and `.bin`, via the original
unbaked `shared_spearman.blend` standing rig. Set the imported fullbody's parent,
parent inverse and local basis to the original retained head's, rather than
preserving the freshly imported object's world matrix. Reassign its Armature
modifier to that original rig with preserve-volume enabled, evaluate the skin,
then apply the original rig's world linear transform (the90%height bake, without
its ground translation). The uniform-scale builder made precisely this freeze.

All1603 retained raw vertices match exactly; all2896 polygon indices/order,
both UV loop layers and every actual skeletal skin weight also match exactly.
The exact ordered correspondence avoids ambiguous welding at duplicated UV
seam coordinates. Current Mameluke restored head and uniform head are identical.

`original_neck_payload.json` contains source hashes, per-source vertex IDs and
weights, source/baked coordinates, actual original lower-neck faces/UV loops,
color layers, and complete bake matrices. It includes source faces down to
bindZ1.45 so bounded depths can be compared from actual authored geometry.

`append_authored_neck.apply(head, source_floor=1.49)` appends only selected actual
source faces/vertices. It requires the original neck stretch to have been undone.
The first height-only selection was rejected in this investigation: source arms
in T-pose reach neck height too, so exact source recovery also produced remote
skin strips over shoulders and near the forearm. The corrected selection bounds
every actual source face vertex to145mm in X, excludes arm influence above5%,
and retains only original topology connected to the existing head IDs. It adds
72verts/120faces at1.50,81/140 at1.49,92/160 at1.47. The three native red selection
proofs show the actual central neck interface and were opened before adoption.

The helper preserves all existing vertices/faces/edge-loop indices/UVs/skin/color
values, materials, transforms and modifiers. It changes no rig or equipment.
Source native file hashes remain unchanged. Raw preservation is not visual or
motion acceptance. The source skull mask must be removed/disabled by the owner.

The actual `custom_normal` attribute is CORNER/INT16_2D. Calling
`normals_split_custom_set` after append re-encoded all old corners unnecessarily:
old encoded values changed, and strongest-Head decoded face directions drifted
by0.000452 per component. The corrected helper retains all8688 original encoded
corner values exactly, leaving native default encoding on new corners. At1.49,
the new corner count is9108; strongest-Head face decoded directions remain exact.
Decoded directions at the lower-neck seam change with newly adjacent geometry
(up to0.141868 per component), so do not claim all decoded old normals unchanged.
The raw encoded preservation and face-direction measurements were verified in
`normal_encoding_probe.json` against both implementations.

## Posture auditions, reviewed images

`trial.py` shows source neck restored, then a native world-X neck-axis correction
of-17.3607 degrees. The Head follows its parent's natural endpoint and optionally
receives-6.01755 degrees world-X to level its axis. No face vertex translation,
bone scale or finger adjustment is used. The head moves rearward22.357 mm and
upward3.413 mm naturally. The original cut remains visible, so posture alone
does not solve the missing interface.

`seating.py` additionally compares20 and30 mm native neck seating downward.
The skin-weighted collar follows the native neck control.20 mm changes actual
armor coordinates by up to18.344 mm;30 mm by22.897 mm.30 mm would place the neck
origin below its parent's spine03 tail by6.45 mm, so15–20 mm is a more conservative
first fitting audition than30 mm. This is a modeling choice, not a clinical ROM
claim or proven final pose. Root owns candidate assembly and final review.

Head parts already follow the same native carrier: eyes/eyebrows are Head-weighted
skins; beard is a Head-weighted skin via `Hoplite head follow`; helmet and rim wrap
are Head bone parents. Do not move these props independently while correcting
the neck. The scale torso has real neck weights and must be reviewed in the
corrected pose; copying an identical raw body does not imply unchanged deformation.

All audition images used native Cycles8–10 samples, one CPU thread, `hoplite-b`
sprite lights. The four original side views and all three seating comparisons
were opened. Native masks were preserved there to expose the existing defect;
`recovered_neck_probe.py` disabled them only in memory and exposed the rejected
height-only shoulder selection. Its three images remain failed evidence.
`selection_proof.py` creates the corrected red source-face selection in memory
without appending it to the actual head; its three native proof views were opened.
Root owns all final corrected-neck pose and native fitting review.

## Preserved failed probes

The first simple original-sourceZ*0.9 comparison was insufficient because the
standing pose had also been baked. A world-preserving import into the already
height-scaled rig then produced2–13 mm error; copying the retained head's native
parent/basis/inverse restored exact correspondence. The first payload skin test
incorrectly compared nonbone mask groups to the original skeleton; the corrected
test scopes actual bone weights and separately preserves current mask groups.
The first append used direct assignment to read-only `MeshPolygon.loop_total`;
corrected code uses native `foreach_set`, as Blender's Mesh constructor does.
The source-height-only region and custom-normal re-encoding failures described
above have separate frozen scripts/logs/images. An overly strict2e-5 normal
direction assertion exposed the re-encoding problem; the remedy preserves the
actual encoded values and protects the strongest-Head face direction exactly.
Separate old/new normal probes record actual results rather than relaxing a
failed face-normal criterion. The anatomical v3 receipt superseded the preliminary
`append_exercise.json`; original unbounded numeric rows remain in `append_v2.log`.
Final independent append checks use unique versioned receipt filenames.

No source files were overwritten. No native candidate was saved. No animations,
contact checks, final variants, author acceptance or deployment are certified.

## Follow-on actual collar fit and neck shading review

The source-recovered neck was subsequently fitted to the actual armor opening
under a separately reviewed, explicit lower-neck geometry scope. See
[collar_audit/README.md](collar_audit/README.md) for the frozen shape and normal
helpers, all-around boundary measurements, uncovered native proof, source anatomy
IDs, absolute face/scalp shading protection and failed diagnostic history. The
parent owns final assembly and save/reopen review; these static results do not
extend the earlier source-recovery audit into animation or game acceptance.

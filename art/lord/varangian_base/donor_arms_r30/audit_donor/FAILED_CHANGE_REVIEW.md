# R30 donor-arm trials and preservation review

Scope: local arm/shoulder covering only, on immutable R29. Original body, waist,
skirt, cape, actions, source arm rig, fists, wrist channels, and mace are protected.
No original donor source file, shared active model, game, or desktop is modified.

## Preserved attempts

| Attempt | Actual result | Evidence |
|---|---|---|
| `arm_v1` build | In-memory original-model signatures, source arm guard and clavicle guard pass; original full arm/cap display hidden, actual donor surfaces fitted. | External `arm_v1/build.json`, immutable native SHA `3eb3f5f69226c83cb1ae9cc48ee66f9bd646c6351e476d0f89ff0db745928e77`. |
| `arm_review_v1` | Rejected before rendering: ten original keyed-mesh **rows** differed. Initial inference of raw-coordinate differences was incorrect; later field/type diagnosis found JSON list/tuple inequality. No mesh was waived or rewritten. | Preserved `review_arm_failed_memory_baseline.py`; log `art/varangian/_scratch/logs/lord_r30_donor_arms_review_v1.err`. |
| `save_diagnosis_v1` | Independently reopened R29 and arm_v1 at frame 240 match every original mesh/key array, action, rig and material; only declared two hide bindings differ. | `save_diagnosis_v1/diagnosis.json` and `fresh_original_signature.json`. |
| `startup_diagnosis_v1` | Startup pre-frame, startup 240, reopened R29, and reopened arm_v1 all match raw/key arrays and all key values. | `startup_diagnosis_v1/report.json` and four full capture JSON files. |
| `arm_fit_preview_v1` | Actual native front/quarter fit promising; side/rear reveal an open proximal shoulder seam under the donor plate. Not accepted as complete. | Five untouched native PNGs and `views.json`. |
| Initial `arm_v2` connector recipe | Rejected before geometry edits by the same JSON/live keyed-mesh row mismatch. No candidate saved. | Log `lord_r30_arm_shoulder_v2.err`; empty failed output directory preserved. |
| `arm_v2_paired` construction | Same-process fresh original/candidate exact gate passed; new 140-vertex source-ID proximal supports added per side. Original data untouched. | Native SHA `2460e1dde287d9e07d9eb7ab30526419ede5da7377939e8c834ffd462cffdd08`; `build.json`. |
| `arm_review_v2` | Saved exact raw/key/metadata source preservation, original fists/wrists/clavicle guards and constant finite surfaces pass on 121 native carry frames. Sampled contact counts remain diagnostics. | `arm_review_v2/audit.json`, five native views and `views.json`. |
| `arm_fit_preview_v2` / parent visual review | Rejected visually: proximal support closes the seam but makes a broad plain shoulder puff above the plates. Passing protected-model guards did not imply accepted appearance. | Five preserved fit PNGs. |
| `arm_v3` / `arm_review_v3` | New support tapered beneath real donor plates; original data remains exact. Saved paired source/key/metadata preservation and original arm/clavicle guards pass all 121 native carry frames. Root accepted five-angle local fit for combined walking review. | Native SHA `b67f5c0642929617d6c22127dcc06644a2c2f19ee7393151f96e42752b083e1f`; saved `arm_review_v3/audit.json`, five checked native PNGs, `HANDOFF_ARM_V3.md`. |

## Diagnosis

The ten repeat names are `Broad shoulder drape and clasp fronts`, `Lord_Full_Cloak`,
`Lord_R10_Native_Free_Cloak`, `Lord_R10_Raw_Cloth_Replay`,
`Lord_R11_Continuous_Cloak`, `Lord_R18_Idle_Native_Cloth_Replay`,
`Lord_R19_Idle_Native_Cloth_Replay`, `Lord_R25_Native_Cape_Replay`,
`R10 active collision Broad shoulder drape and clasp fronts`, and
`Varangian back mantle | Corrective bake`.

The independently reopened original signature equals the stored arm_v1 baseline
in a pure JSON comparison. The four-state probe also passed startup captures.
Root's independent waist-only audit saw the same ten-mesh row symptom.

The actual cause was found in the comparison utility: live `shape_keys` was a
list of `(name, coordinate_hash)` **tuples**; a JSON-loaded authority was a list of
**lists**. Python considers those containers unequal even when every element,
raw-coordinate hash and key-coordinate hash is identical. Pure Python conversion
of those entries reproduces **exactly all ten failed names**, with only the
`shape_keys` field differing by type. Evidence is external
`signature_type_diagnosis_v1.json`; the existing paired native probes independently
confirm exact stored coordinate data. This is a JSON comparison bug, not a
Blender raw-coordinate mutation or serialization defect.

Do not infer which geometry field changed from an aggregate mesh-row assertion.
Report fields and container types before describing a mesh as changed. The shared
signature utility should return JSON-stable lists and require a serialization
roundtrip equality regression. No coordinate hash, shape-key entry, or hidden
mesh is to be removed or normalized to conceal a real geometry failure.

## Hardening

The final construction and saved-candidate audit capture independently freshly
opened original R29 and candidate in the same process, evaluated at the same
frame 240. They require all original raw coordinates, every shape-key coordinate
array **and key value**, UVs, weights, modifiers, bindings, armatures, actions,
and materials to match, with only the two explicitly declared display-hide
bindings allowed. There is no hidden-cape exclusion and no raw-coordinate waiver.
The original closed-hand source guard and added clavicle guard remain unchanged.

The visible shoulder support is a declared small exact source-topology subset,
limited to the proximal upper arm beneath real donor plates. It retains original
UVs, weights, modifiers and source vertex IDs. V2 retained raw source coordinates;
V3 intentionally fits **only this new clone** by a declared radial taper about the
original rest upper-arm axis. The final guard compares its coordinates to that
declared transform, while the original hidden arm raw coordinates still must be
exact. It does not return the large separate Quaternius cap or modify the limb pose.

Final saved audit and local five-angle visual review pass for v3. Root still owns
the combined waist/arm native audit, full moving review, author approval and any
commit/export/install. The held narrow rear torso/underlayer strip is a recorded
caveat, not an excuse to edit protected body geometry in this arm task.

## Primary-source check

Read-only official Blender v4.4.3 code distinguishes raw mesh position CustomData
from separately stored KeyBlock coordinates. `MeshVertex.co` copies the position
buffer; it does not compute shape mixing. Runtime data is recreated on read but
vertex and key-coordinate data are saved separately. This supports keeping both
guards; it does not identify the cause of the observed failed checks.

- [RNA mesh position iterator and co getter](https://github.com/blender/blender/blob/v4.4.3/source/blender/makesrna/intern/rna_mesh.cc#L361)
- [Mesh position accessor](https://github.com/blender/blender/blob/v4.4.3/source/blender/blenkernel/intern/mesh.cc#L613)
- [Mesh save/read](https://github.com/blender/blender/blob/v4.4.3/source/blender/blenkernel/intern/mesh.cc#L289)
- [KeyBlock save/read](https://github.com/blender/blender/blob/v4.4.3/source/blender/blenkernel/intern/key.cc#L111)
- [ShapeKey metadata API](https://docs.blender.org/api/4.4/bpy.types.ShapeKey.html)

Research used patch 4.4.3 source; actual local native review uses Blender 4.4.0,
hash `05377985c527`. Do not claim the versions are identical. The final gate
additionally preserves key use-relative/eval-time/reference-key settings, key
order, relative-key links, mute/mask/interpolation, slider bounds, frame and
lock state where exposed by the local binary.

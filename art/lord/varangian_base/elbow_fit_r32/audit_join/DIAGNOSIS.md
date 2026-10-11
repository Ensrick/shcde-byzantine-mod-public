# R32 independent elbow-join diagnosis

Source: exact R31 `Lord_R31_Flexible_Waist.blend`, SHA256
`6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112`.
This folder contains read-only analysis. Root owns model changes, native
preservation review, visual acceptance and commits.

## What the earlier checks missed

The R30 audit checked finite vertices, constant counts, normalized same-limb
skin, preserved fists and sampled torso/mace intersections. These checks did
not measure the adjoining upper scale sleeve, lower elbow covering and rigid
cuff. Constant topology cannot establish a convincing joint connection.
Matched true-side native R31 views show a recessed triangular neck; quarter
views partly hide it. That appearance is the defect being corrected.

All 241 half-frame source phases have the same tested annular coverage pattern:
left `[32,32,32,31,29,32,32]`, right `[32,32,30,32,30,32,32]` at elbow offsets
`[-.06,-.04,-.02,0,.02,.04,.06]` metres. The source warning is spatial and
persistent, rather than intermittently disappearing mesh topology.

The raw original human sleeve has a closed 41-point elbow plane section.
The scale upper shell is an open 26-point arc; the lower shell comprises two
open 7-point arcs. Even their union has open contours. Do not use the vertex
average of these arcs as a tube centroid or declare every boundary edge a hole.
Overlapping axial bounds do not prove moving surface coverage.

## Trials retained and rejected

- Lower-shell DQS only: matched native views still show the recessed neck and
  add a pointed lower-cover protrusion toward the waist. Root rejected it.
  `capture_lower_candidate.py` was prepared before that verdict but never
  dispatched. It is not a source or accepted-candidate capture.
- Local lower-shell coordinate recenter, native SHA256
  `95a619f9b378db12404a1bf42d2514a3f7dbb055fc854973602dac16e1e0b3cc`:
  root/donor native true-side review rejected the folded profile. Independent
  actual arrays show the left true-elbow ring worsens 31 to 29 hits, while the
  +2 cm ring gains one hit. Each of the 241 phases loses two rays and gains one;
  right patterns stay unchanged. Held coordinate complements are exact
  (90 left / 93 right vertices), so preservation alone did not cure the join.

No rejected trial changes the R31 source authority.

## Exact-source patch proposal

The revised operation adds two separate, bounded original-arm elbow subsets.
It retains existing shells, cuffs, source arms, fists, rig, actions and waist.
Frozen patch plan v2 SHA256:
`34c500119a2c998fc13b1ad8f2608800a81159d3f3abf13666cf4464f80ce704`.
It adds 297 source vertices / 483 faces left and 320 vertices / 525 faces right.
V2 corrects original edge order and inherited binding metadata; vertex/face
selections, coordinates, UVs, named weights and material match v1 exactly.

The plan selects actual source-arm faces by the original rest elbow and
lower-arm axis, centroid range −7.5 to +10 cm, same-side upper/lower-arm skin
share at least .99, with hand/finger share below .001. Native existing faces
extend the actual selected vertex range to approximately −8.84 to +11.98 cm.
These are intact source faces; no generic tube, body edit or new joint pose.

The actual original-arm motion restricted to those exact subsets fills all
964 tested missing left rays over 241 phases. It fills 241 of 964 right rays.
The right residual is not a reason to broaden the patch: at five checked
phases, the full same-side source arm also has no local forward hit in those
directions. Backward source hits at phase 240 are 53.90 and 41.83 mm; one
forward full-source hit is distant at 189.23 mm. Those ray origins sit outside
the bent source contour. A one-sided ray test is not a universal hole detector.

New native geometry must still reproduce the exact captured source subset path
with the inherited source DQS binding. Root's fresh source/candidate capture
provides that check. Native multi-angle views decide whether the visible seam
and both hidden laps are convincing.

The proposed exact source path has no segment/triangle crossings with belt,
waist padding or skirt across all 241 phases. Left has no torso crossings.
Right has 13 torso crossing pairs per phase, at the proximal lap: sampled
original faces 1062–1065 lie −62.6 to −79.6 mm along the source lower-arm axis
from the elbow and contact native torso triangles 1689–1691. This is an explicit
upper-end watch for the native views, not permission to change the torso or
reject all deliberate garment overlap. Both patches intersect their unchanged
upper/lower coverings and cuff along the intended laps.

Root subsequently rejected this exact-coordinate patch from all six matched
native views: it fills the void but the original loose cloth is too bulky and
protrudes through the unchanged scale armor. Its native is a rejected trial,
not the selected model. Root authorized a new-patch-only radial inset, initially
.72, directly from the pristine selected source coordinates using the actual
upper/lower rest centerlines. Axial dimensions, source topology/UV/skin/binding
and every existing R31 surface remain protected. A fitted patch has a different
native path and requires new geometry queries; exact-source path evidence does
not transfer by identity to that fit.

`probe_native_fitted_patch.py` consumes a successful fresh saved capture and
its receipt, checks all 16 original captured surfaces and paths exactly, checks
new patch raw data against the frozen fitted plan, independently reconstructs
the prescribed inset from the original rest anatomy, and queries actual new
native geometry. `verify_actual_patch.py` is an unfitted exact-source identity
tool; it is intentionally inapplicable to a radial fit. `contact_watch.py` now
accepts only proposed source-path inputs so a filename alone cannot label
unverified arrays as actual native evidence.

Root's first fitted full preservation capture, `saved_audit_v1`, aborted at the
source-first modifier serializer because Blender Modifier does not support
that `keys()` ID-property operation. No native geometry failed or changed.
It is not an acceptance receipt. `saved_audit_v2` then stopped on a cloth
point-cache collection self-reference in the same source-first serializer,
before candidate capture. The v3 serializer represents stable same-pointer
ancestor backedges while retaining failure for unresolved depth exhaustion.
Neither failed capture supplies native geometry evidence. Independent queries
wait for the fresh v3 capture's completed successful receipt.

## Completed fitted native evidence

The completed `saved_audit_v3` PASS capture was consumed with receipt SHA256
`eab6bf12c09750102de27cf293452466ba4f6f9e59ca0bba73dac603ff3e80ff`.
Independent input checks keep all 16 original captured raw surfaces and native
world paths exact over 241 half-frame phases, including the unchanged waist,
source body, fists and adjoining shells/cuffs. The two added patches independently
reconstruct the pristine-source `.72` radial formula; maximum raw displacement
is 21.618 mm, with retained axial dimensions. Their actual native paths differ
from the rejected unfitted source by approximately 20.105 mm maximum, so the
fitted queries use new native geometry rather than transferring source hits.

Left ring coverage is now `[32,32,32,32,32,32,32]`; right is
`[32,32,30,32,32,32,32]` at the seven documented elbow offsets. These patterns
are constant over the entire captured cycle. The patches supply 964 missing
left rays and 482 missing right rays. Remaining right misses are −2 cm at
0° / 348.75°, where the source contour investigation already found ray origins
outside the bent sleeve. No geometry expansion is justified by that warning.

Actual fitted triangle queries find zero inclusive contacts with all four waist
surfaces on either side throughout the cycle. The rejected oversized patch's
right torso contacts are absent. Upper/lower/cuff contact pairs remain at
54/61/57 left and 137/99/50 right, representing intentional overlapping garment
laps. Zero tested waist crossings is bounded evidence, not a solid clearance
certificate. The two personally reviewed true-side native stills show continuous
elbow fabric; the existing narrow rear shoulder opening is outside this defect.
Root owns full three-angle walk review and the author's acceptance.

The compact hash-pinned receipt is [ACTUAL_FITTED_RESULT.json](./ACTUAL_FITTED_RESULT.json).
Full actual diagnostics are external `audit_join/native_fitted_v1/`.

## Reusable checks and their limits

1. Hash-pin the actual source and capture both adjoining surfaces plus the
   original anatomical source in one common frame. Record persistent IDs,
   original skin, binding, posed elbow/shoulder/wrist and full motion phases.
2. Use nonempty selections. `test_coverage_negative.py` runs the actual ray
   function on actual source geometry: unchanged finite topology moved away
   has zero hits, while the source elbow has 31/32. Empty selection raises.
3. Ray misses are bounded sector warnings. First hits can belong to distant
   folds; radius jumps and overlapping boxes are not anatomical certificates.
   Compare against the complete original source contour in both directions
   before increasing scope just to make every ray positive.
4. Separate raw preservation, source-subset path equality, surface crossings
   and visual quality. `contact_watch.py` uses bounds only for broadphase, then
   tests actual triangle edge/face crossings in both directions. Garment laps
   intentionally overlap. Coplanar contact and closed-volume containment are
   not certified, and a zero crossing count is not clearance acceptance.
5. Keep all rejected native trials and receipts. A passed preservation check
   is not approval of a visible model defect. Review true sides and the whole
   moving figure before selecting a native model.

## Evidence locations

External evidence root:
`C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_join/`

| Folder | Evidence |
| --- | --- |
| `annular_source_full_v2` | Actual source 241-phase rings and source-ID face neighbors; v2 fixes missing-neighbor annotations. |
| `sections_v2` | Actual closed/open raw section distinction and upper/lower union. |
| `skin_profile_v1` | Source relative elbow blend; transverse retention .821 left / .623 right at 50/50. A contributor, not the sole cause. |
| `negative_v1` | Actual-source displaced finite mesh and empty-selection negative checks. |
| `fit_v1_comparison` | Rejected coordinate-fit actual coverage and held complements. |
| `patch_expected_v1` | Exact proposed source subset mapping and actual source-path warnings. |
| `patch_remaining_v1` | Full source-arm forward/backward tests for right residual rays. |
| `patch_expected_contacts_v1` | Source-subset path crossings against all four waist surfaces and actual sleeve/cuff neighbors, 241 phases. |
| `contact_controls_v1` | Actual-source contact and near-miss triangles; winding/swap/rigid transform/displacement/empty selection controls for the fitted-native helper. |
| `native_fitted_v1` | Completed saved v3 actual fitted-patch queries; all 16 held raw/world paths exact, new patch inset reconstructed, 241-phase rings and sleeve/cuff/waist contacts. |

Source baseline, plan and actual source motion hashes are embedded in the JSON
receipts. These analyses concern the compact carry cycle; other actions and
equipped cape replay need their own later review.

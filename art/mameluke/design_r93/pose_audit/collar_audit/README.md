# R93 actual collar fit and neck shading audit

The recovered original CC0 neck now fits inside the Cataphract's actual armor
collar. The wide source chest flare no longer projects over the breastplate,
and the neck has continuous skin on the rear. A separate correction removes
the horizontal nape shading band without changing the face or scalp normals.
The parent agent opened and accepted the four uncovered fit views and both
normal v2 views. These are static art review results; they are not user approval,
game integration, animation acceptance, or proof for every future pose.

## Frozen helpers and application order

1. Open the frozen R92 scene with the parent `design_r93/fit.py` helper.
2. `fit.restore_original_neck_and_skull()` restores the 170 stretched source
   vertices and disables the obsolete R26 scalp mask in viewport and render.
3. `append_authored_neck.apply(head, 1.49)` restores the actual central source
   neck faces. Its selection excludes source arms and shoulder strips.
4. `fit.upright_native_neck(.015)` applies the reviewed native neck/head pose.
   Source bone scale and rest lengths remain exact. This is not an independent
   Head object move or another skin extension.
5. `neck_collar_fit.apply(head, torso, fit.head_frame(), .004, .007)` fits the
   reviewed lower neck into the actual collar.
6. `neck_normals.apply(head)` corrects the neck surface and posterior upper-neck
   fan shading. The parent owns final assembly, save/reopen, and dressed review.

Frozen shape helper SHA256:
`1519429a37719df989bc548c6b89a284edc3408b7c021c3460c55a9cd26b4f80`

Frozen normal helper SHA256:
`99a2d7e785dc83246a39564d37217e95e73b3fd51dcc3dd2f01b2936fa0fb79a`

Do not edit either helper or its JSON selection dependencies after this review.
Use a new version and fresh evidence directory for further changes. No native
scene was saved by this audit. The parent owns promotion and its guards.

## What the original source recovery did not solve

The source skin is a complete human neck/upper-chest surface, not a garment
collar insert. Its lower cut contains a large trapezius/chest flare. Exact source
recovery is necessary for fidelity, but does not establish fit to another armor
model. The armor collar was identified from actual evaluated welded boundary
edges, not a broad height band or a collection of bone-weighted vertices.

The actual opening is the 14-node closed central boundary on
`Mameluke_R88_Cataphract_R83_Full_Original_Torso` (5994 raw vertices,
8187 polygons). Its world center in the upright 15 mm trial is approximately
`(-0.00348, -0.27102, 2.00574)` m. It is 114.8 mm wide and 86.3 mm deep.
The front lip is at Z 1.992–1.995 m; the rear lip is at Z 2.016–2.019 m.

The recovered skin cut has 34 logical nodes, 38 actual face-bearing raw IDs,
and spans 286.1 mm by 183.5 mm. Its average Z is 2.02276 m. The diagnostic
initially also counted two coincident loose vertices in the boundary inventory;
these are not skin surface points and are excluded from the fit. Source UV
seam duplicates are linked only for diagnostic/solver connectivity. The actual
mesh vertices, topology, UV islands and original IDs are never welded.

`lower_neck_selection.json` identifies the reviewed 376 actual skin vertices:
295 original head-mesh neck vertices plus 81 recovered source vertices. The
selection uses original central-neck coordinates, actual neck/spine/clavicle
weights, arm exclusion, and topology connected to the real cut. It excludes
the face and skull. The native selection views show red neck faces, the cyan
skin cut, and the yellow actual collar lip. Those labels are diagnostic objects
only, not proposed repair geometry.

## Shape method and evidence

`neck_collar_fit.py` maps each actual skin-cut point to a corresponding radial
point on the actual 14-edge collar lip, inset by 4 mm and 7 mm below that lip.
It spreads the displacement through the reviewed neck with a harmonic surface
graph, leaving all vertices outside that anatomical region fixed. It measures
the actual native fixed-weight skinning Jacobian and inverts it to fit raw
coordinates. It neither assumes bone Z is up nor guesses a single bone inverse.
Two measured residual correction passes handle world float32 quantization.

The final native target residual is 0.302 micrometres. Raw cut endpoints are
3.99998–4.00003 mm inward and 6.99983–7.00017 mm below their corresponding lip
points. `dense_boundary_receipt.json` independently checks 306 samples across
all 34 actual cut edges and all eight radial sectors. Minimum signed interior
distance is 3.544 mm; actual lip depth ranges from 6.429 to 7.371 mm. This is an
all-around cut-boundary measurement, not a single closest-pair result.

The fit preserves all outside-region skin coordinates, all original face/skull
coordinates, polygon/loop/edge indices, UVs, skin weights, colors and packed
normal data. Armor evaluated coordinates are exactly unchanged by the local
skin fit. The approved rig pose is applied earlier; the fit changes no rig,
armor, props, fingers, horse, materials, textures, or shader graph.

The fit receipt contains every allowed/changed original ID and its actual raw
and world displacement. Approximately 100 mm of lateral flare compression is
a local fitting change to the source upper-chest patch; it is not zero geometry
change or an unchanged full-body source copy. The parent reviewer independently
checked the changed-region triangles for static degeneracy, orientation and
self-intersection. Refer to the parent's review receipt for those predicates.

Native uncovered views, all opened by this agent and the parent:

- `CodexArt/.../pose_audit/collar_audit/trial_v1/front.png`
- `CodexArt/.../pose_audit/collar_audit/trial_v1/right.png`
- `CodexArt/.../pose_audit/collar_audit/trial_v1/back.png`
- `CodexArt/.../pose_audit/collar_audit/trial_v1/posterior_quarter.png`

The companion head-topology agent reapplied this frozen fit and the parent's
uniform helmet kit. It reported zero remaining helmet/mail/head and eyes
crossings, without inflating the mail or moving ring geometry. Its independent
receipt is `design_r93/head_audit/contact_components_fitted_receipt.json`.

## Normal method and absolute protection

Packed custom normal values alone are not a proof of unchanged shading. Fitting
the neck alters its geometric normal reference basis. Eight original vertices
with strong `Head` weights are actually lower-neck side fans, below jaw/ears;
their decoded normals changed although their positions and packed values did
not. They are identified explicitly in `normal_scope_receipt.json`. A bone
weight named Head is not a sufficient face/scalp semantic label.

The first normal-only patch stopped below the visible nape stripe. It improved
some vector comparisons but did not remove the stripe in native images, and
was rejected for that goal. The preserved helper is
`neck_normals_failed_scope_v1.py`; its two native images and receipt are retained.

The adopted helper computes area-weighted smooth normals on the actual evaluated
neck, with read-only UV-seam fan correspondence. It also corrects the posterior
upper-neck fan identified from original source anatomy, actual neck influence,
and the measured normal discrepancy. That upper fan has a smooth fade before
the scalp and toward the facial skin. The actual native skinning Jacobian
transpose converts the world target to bind normals. Temporary coordinate
perturbations are restored exactly before setting normals or rendering.

Blender's whole-array custom-normal setter re-encodes entries; the helper restores
every protected face/scalp packed entry and then checks its actual decoded bind
and native world direction. It changes 2716 named neck corners and protects
6392 other corners with exactly zero decoded difference in both spaces. Geometry,
topology, UVs, weights and shader/image data remain unchanged. The maximum
target-normal angle in the neck is not zero (40.55 degrees at the worst corner);
do not claim an exact smooth normal target at every vertex. Image review is the
acceptance evidence for the nape stripe, alongside absolute protected-direction
checks, not that imperfect target-angle metric.

Both adopted native views were opened and the parent confirmed the hard band
was gone:

- `CodexArt/.../pose_audit/collar_audit/normals_v2/right.png`
- `CodexArt/.../pose_audit/collar_audit/normals_v2/back.png`

## Failed probes and process corrections

All failures occurred in separate in-memory diagnostic scenes. No failure saved
a native candidate or replaced an approved asset. Logs are retained under
`logs/` and unique result paths are used for rendered evidence.

- `diagnose_v1` used the wrong import path and stopped before reading the model.
- `selection_v1` through `selection_v4` caught boundary-connectivity/loose-point
  ambiguities. The final selection uses source seam correspondence and only
  actual face-bearing cut IDs; it never widens selection blindly by height.
- `trial_v1` caught insufficient finite-difference precision. Larger measurement
  steps and measured residual corrections improved placement without loosening
  the final bound.
- `trial_v2`/`trial_v3` caught a NumPy aliasing bug: normalizing an `asarray` ray
  mutated the caller's vector. The frozen helper uses a copied array. The guards
  rejected those trials before any fitted replacement image was rendered.
- `normals_v1` preserved the protected normals but failed the visual stripe goal.
  The first selected region was too low; its vector improvement was not treated
  as visual completion.
- The first atlas hypothesis and albedo diagnostic were invalid. The rendered
  head uses an OBJECT-linked `Mameluke_Deeper_Brown_Skin_R14` slot, while
  `head.data.materials[0]` is an unused CC0 material. Editing that unused data
  slot was not an appearance test. The corrected `albedo_probe_actual.py`
  assigns a diagnostic copy to the actual OBJECT slot. Constant albedo still
  shows the hard stripe; unlit original albedo does not have that sharp stripe.
  Consequently no atlas painting, global material edit, or neck recolor was
  used. Material slot linkage is now a required appearance-diagnostic check.

## Files and scope

`review_manifest.json` records the frozen helpers, source recovery dependencies
and receipts by SHA256. The important geometry and normal scopes are also in
`trial_v1_receipt.json`, `dense_boundary_receipt.json` and
`normals_v2_receipt.json`. All parent final checks must use actual saved/reopened
evaluated geometry and actual decoded normals, not only raw counts or packed
normal bytes. No motion retarget, attack/death animation, game deployment or
sprite export was performed in this audit. Those remain separate review tasks.

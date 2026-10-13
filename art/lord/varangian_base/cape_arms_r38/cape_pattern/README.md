# R38 tailored flat-pattern cape

Proposed offline arrays, not a completed drape or author-approved silhouette.
Selected version: `D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz`.
The selection is explicit because later placement experiments are rejected.

This is a new planar cut sheet: a tapered long back panel, short front flaps,
an open rounded neckline and a front split for the existing fastening. It is
not an attempted flattening of the old nondevelopable mantle. The old cape,
body, materials, source scenes, rig and actions are preserved.

## Selected v5 geometry and bindings

- 1,413 vertices, 2,629 triangles; one connected disk with 195 boundary edges.
- Area 1.15161740 m2; flat dimensions 0.8245 x 1.685 m.
- 32 mm typical spacing; minimum edge 13.306 mm; minimum angle 23.154 degrees.
- Zero reversed or degenerate rest triangles; zero strict boundary crossings.
- Boundary-edge graph equals the explicit cut boundary; triangulated area equals
  its polygon area. Euler characteristic is one; no empty selections.
- Rest metric is the actual planar `rest_flat` array, Z=0. `positions` is a
  separate loose cylindrical fold prepared for native warmup at source frame240.
- Remap in original binding order: 0->5, 1->6, 17->23, 18->24, 19->25,
  20->26, 35->42, 36->43. All eight world positions are bitwise equal to the
  original source positions; `bound`, all121 `targets`, and `transforms` are
  bitwise copies of the frozen original binding. The existing target-vs-source
  phase-zero discrepancy is 0.00017672 mm, retained rather than rederived.
- `faces` and `triangles` are identical Nx3 oriented arrays. `uv` is per triangle
  corner, `uv_vertices` is per vertex. `edges` and `boundary` are explicit.

Initial signed edge prestrain is `initial3D length / flat_rest length - 1`:
maximum +1.226303%, minimum -1.825615%. Absolute prestrain p95 is 0.192889%,
p99 0.265888%, maximum1.825615%. Initial triangle-area prestrain ranges from
-2.442710% to +0.172071%. These describe initial geometry, not settled motion.

Only the eight neckline cut controls are derived from original fastening
positions through the inverse initial rigid tilt:
`restX=sourceX-.015; restY=.160+((sourceY-.080)-.160)/cos(.240)`.
The rounded inner boundary interpolates radius between these controls, while
the rest of the cut remains analytic. No old garment surface or mantle metric
is flattened. The front initial plane is an isometric0.240-radian rigid tilt;
the long back bends as a cylindrical sheet and starts farther rear to clear
the original equipped actor. Source anchor Z residuals are fitted compactly,
with all exact source targets assigned unchanged.

Every triangle of the proposed2 mm shell (both faces and boundary walls) has
zero exact crossing pairs against all34 original R34 equipped surfaces at
frame240. This uses the SHA-frozen existing inclusive crossing predicate through
a separate generic-array caller; the old3256-node grid contract is not weakened.
This does not certify corrected armor v2, coplanar contacts, signed occupancy,
self-contact, subframes, continuous motion or a complete actor audit.

Use native vertex mass `2.6825/1413 = 0.0018984430290162775 kg` and normalized
air damping `1554/1413 = 1.099787685774947` only as the original tuning
convention, not measured wool density. Import must reuse the original cloth PBR
and team-color handling; analytic UV scale requires actual material review.

## Retained experiments

`rejected_v1` preserves the first complete arrays/receipt: 196 shell crossings
with `Varangian_Armour_BG` at the lower back/hem, submillimeter angular slivers,
and a too-wide1.369 m2 panel. Removing generated neck samples near exact pin
angles, narrowing the panelX by0.85 and placing the loose lower back farther
rear produced the static-clear v2. Earlier duplicate-angle triangulator failure is
retained as `boundary_failure.json`.

`candidate_v3` retains a rejected cubic RBF+affine anchor placement: 75 static
crossings and broadly larger prestrain. `candidate_v4` retains a rejected75 mm
Gaussian anchor placement: 123 static crossings, condition number6036 and
larger p95/p99 prestrain. Neither is suitable for native solve. V2 is retained
but superseded because its circular cut produced55.5897% maximum initial strain.
V5 resolves that mismatch with only the inverse-tilt-derived neckline controls.

The selected v5 source recipe is retained in its external version folder and
identified by its manifest hash; repo `build_pattern.py` is the same frozen
recipe. Its default output path is already populated: use a fresh owned output
location if rebuilding. Import the recipe from its recorded repository path,
assign its module `OUT` to the fresh folder, then call `main()`; the external
recipe copy is archival because helper resolution uses the recipe location.
`FREEZE.json` binds input, binding, recipe, manifest and gate
receipt checksums. No solver was run, no Blender
scene was saved and no game/source/desktop mutation was performed here.

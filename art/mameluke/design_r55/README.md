# R55: isolate the rump failure; original shape, fixed attachment

**Superseded by the author's latest review:** the apparent rise is natural horse
motion; restore R51j with R52 trim. All R55 body-binding, rigid-rear and lower-cloth
experiments are shelved. The rebuild steps below are historical, cancelled plans.
Use `../CURRENT_BARDING.json` for the selected working baseline.

R54 is rejected. This round is **diagnostic progress, not a finished garment**.
Nothing was exported, deployed, or pushed. Original R42, source horse and gait
files remain untouched. No full-scene assembly/import chain is needed for these
small proofs; they open the saved R42 directly.

## Findings and current evidence

- With the original standing rear held in place, the original galloping horse's
  upper haunch protrudes through its top. The moving surface-fit version follows
  that protrusion. Thus removing Cloth alone does not isolate the deformation.
- A separate upper-haunch skin-binding probe transfers the upper support region
  to Back while preserving its standing geometry. It affects 561 horse vertices,
  of which 324 are fully attached; the remainder is a transition. Standing shape
  changes by at most 0.000134 mm. The other 6,861 body vertices differ from the
  original captured gait by at most 0.000895 mm across 32 integer phases.
- The original R7 rear, R13 upper closure and R13 arch now have a strictly rigid
  attachment in the diagnostic: Back's pivot and polar rotation, with no
  per-vertex fitting, envelope, fairing, Cloth, or Shrinkwrap. The shape check
  covers 3,958 + 2,571 + 526 edges over all 32 native phases; edge lengths remain
  unchanged to floating-point precision. See `preservation.json`.
- Native gait skeleton landmarks match the original cache within 0.000846 mm.
  Source Back's singular values deviate from unity by only 2.05e-7: inherited
  scale is **not an observed cause here**. Polar extraction is a guard against
  future scale/shear, not an explanation for this horse's original bulge.
- Rump and side complete-stride Workbench proofs use diagnostic object colors.
  They are not replacement materials. Original armor meshes, UVs and material
  slots supply the frozen rear pieces. No AI-generated or edited images.

Useful review files in `D:/CodexArt/shcde-mameluke-design/design_r55/`:

- `support_binding_rump.gif`, `support_binding_side.gif`: the same rigid armor
  in both columns, with original horse skin on the left and the upper-haunch
  binding probe on the right. The core no longer expands, but this deliberately
  locks the hanging hem too: **moving legs still protrude through the lower
  skirt**. It is not a production solution or a full collision pass.
- `Upper_Haunch_Binding_DIAGNOSTIC.blend`: source scene plus isolated proof.
  The visible frozen phase is a diagnostic; cached frames are not a finished
  native animation bank. Body/gait source datablocks are retained in this copy.
- `rigid_baseline.npz`, `support_body_no_physics.npz`: unmodified-shape rear
  positions and the separate body-binding probe, respectively.

## Rejected lower-cloth trials

Two short native trials were retained and rejected. These are diagnostic caches,
not candidates to show as completed armor:

| Trial | Scope | Result |
|---|---|---|
| `cloth_frames`, `cloth_receipt.json` | Two cycles, initial trial settings | Loose folding, separation; 301.7 mm unclosed lower seam |
| `cloth2_frames`, `cloth2_receipt.json` | Six cycles, clean deform groups, distributed 7.5 kg mass, prior armor stiffness, 40 fps | Still folds upward badly; 357.5 mm unclosed lower seam |

The second trial clears the evaluated mesh's anonymous old deform indices before
creating Back/pin groups. Otherwise source torso weights can accidentally become
pin weights when the new object has a different group-name list. It samples the
exact 32 native source phases into a local action rather than assuming that a
generic Cycles modifier has a 32-frame period. These setup corrections did not
make its drape acceptable. Neither trial is loop-closed or geometrically fitted
after simulation. Their fixed-upper seam is zero; that alone is not acceptance.

## Next work — do not resume the failed fitting recipe

1. Preserve the original standing shape and strict rigid attachment for resting
   pieces, including the small R13 closure. Retain the upper-haunch binding probe
   separately until full equipped visual/contact review establishes it is suitable.
2. Rebuild the hanging rear as deliberate panels with explicit sewn edges and
   enough motion clearance. The crude height-based cut of the old continuous
   shell is rejected. Do not solve leg penetration by inflating/receding the top.
3. Before simulation, check actual group membership, pin targets and initial
   contacts. During evaluation, measure the sewn edge against its rigid target;
   do not treat a pin count or a Cloth setting as proof of attachment.
4. Keep the geometry-only proof fast. Only after the complete lower action is
   visually convincing should the native materials, trim, rider/saddle contacts,
   intermediate phases and other gaits be reviewed. No full sprite export yet.

## Reproduce the accepted diagnostic scope

From the shared repo, run its headless wrapper against the untouched R42 file
with this directory's `rigid_baseline.py` and `-ScriptArgs '--support'`. Then run
`verify_shape.py` and `compose.py --support` with the bundled Python. Paths are
explicit in those scripts. `inspect_scale.py` independently inventories native
Back scale; `inspect_reference.py` reads the original source shape and metadata.

The inline exploratory edge checker mistakenly indexed coordinate components
rather than edge endpoints and was discarded. The saved `verify_shape.py` uses
explicit `(edge_start, edge_end)` indices, asserts nonempty coverage, and is the
authority for the recorded preservation result.

Historical `Original_Rear_No_Physics_DIAGNOSTIC.blend` and `no_physics_*.gif`
precede the polar-frame guard. Current `support_binding_*` evidence and the
readable shape verifier supersede those for the strict rigid-shape claim.

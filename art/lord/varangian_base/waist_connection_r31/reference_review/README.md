# R31 independent waist attachment reference review

Sol subagent `donor_arm_audit`, 2026-10-11. **Read-only native inspection and
reference parameterization.** No scene was saved, no weight/geometry/action was
changed, and no sprite, game, install or desktop operation occurred. Root owns
the correction, complete motion evidence and author review. New arms are held.

Author correction: the R30 belted area remains stiff and the leg armor juts
outward on each step. Prior approval of other parts does not approve the cloak,
all actions or this attachment. The improved raw skirt geometry and original
useful leg articulation must survive the next correction. Root subsequently
measured the lower **front** sheet/trim as the actual flare contributor; its
explicit R31 scope therefore permits localized front skin correction. The
previous exact-all-lower-motion guard is historical, not the revised solution.

## Measured sources

| Reference | Native source | SHA-256 |
|---|---|---|
| Failed moving attachment, R30 | `C:/CodexArtBackups/lord-varangian/donor_arms_r30/combined_v1/Lord_R30_Shared_Waist.blend` | `160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08` |
| Original human-authored Chinese armor, textured | `art/lord/model_edits/r14/_source/model/textured.blend` | `62f7d506d6c72c6635c4e156389cb41c7dc315c81706e99febba42d58709fc7b` |

The donor is *Procedural chinese armor test 4*, ghostnoface, CC BY 4.0; its
attribution and original import are recorded in `art/lord/model_edits/r14/README.md`.
It contains **zero armatures and zero actions**. It supplies real garment form,
topology and texture landmarks; it supplies no authored animation or rigging
recipe to transplant.

The donor `Side_skirt1_low` and R30 `Lord_R12_Articulated_Lamellar_Skirt` both have
2,182 vertices and 50 connected components. Every polygon vertex-index array and
every connected-component vertex-ID array matches. Material indices differ
intentionally between metal and added team edging. Thus the exact original
topological identity is established despite the approved shortening/parting,
color edits and later binding.

The two main metal sheets are component 8, IDs 480–610, and component 33,
IDs 1571–1701; each has 131 vertices and 204 triangles. The remaining 48
components are separate edging/detail geometry. These are two textured curved
sheet surfaces, **not individually modeled armor plate rows**; texture seams
must not be confused with control mesh joints.

## Actual attachment facts

- All **428 belt vertices** have exactly one identical dictionary:
  pelvis `.2452172637`, spine_01 `.6228285432`, spine_02 `.1319541931`.
  All three bones have one segment, envelopes are disabled and linear skinning
  is enabled. This field gives the whole belt one common affine skin transform;
  it contains no spatial change in bone influence to bend one belt region
  relative to another. That is a measured mechanism compatible with stiffness,
  **not a complete proof of the author's visible cause**.
- 272 of 463 padding vertices share that same field; the upper padding has
  varying torso influences. The original skirt header instead retains its
  lumbar-dominated field. Root's separate full-walk review must measure their
  relative boundary trajectories before choosing replacement endpoints.
- The main sheet's original, unmodified UV header is `v >= .9117306`. There
  are 40 vertices on each sheet. Its top UV arc (`v=.991397`, 15 vertices) spans
  raw Z `.93343–.96753` m around the character. Its lower header UV arc
  (`v=.9117306`, 17 vertices) spans Z `.84989–.88253` m. A flat height cutoff
  cuts different fractions of this **curved original garment row**.
- The native belt occupies Z `.94509–1.02484` m, padding `.83441–1.07252` m,
  and complete skirt `.58131–.99007` m. These are measured bind bounds, not a
  prescribed transition width or moving clearance pass.

## Frozen region and normal guide

[`mount_regions.json`](mount_regions.json) records the original header IDs and
actual native weight dictionaries. `inspect_sources.py` captures both native
sources without writing a `.blend`.

`map_mount.py` prepares the independent **geometric parameter**
`alpha=clamp((plate_uv_v-.9117306)/(.991397-.9117306),0,1)`.
It does not choose weights. For 262 main-sheet vertices it uses native UVs by
exact source ID. For separate trim it projects only onto that component's
same-side actual plate triangles, recording vertex IDs, barycentric position,
raw triangle normal, signed thickness offset and projection distance. Edging
has its own UV islands, so its unrelated UV V is deliberately not interpreted
as the sheet header. All 1,192 vertices with raw Z <= `.80` retain a protected
flag. In the revised R31 scope that flag identifies the legacy lower region;
it does not prohibit the separately authorized front-sector skin correction.
Raw geometry, topology, UVs and materials remain protected everywhere.

Full map: `C:/CodexArtBackups/lord-varangian/waist_connection_r31/reference_review/mapping_v3/mount_map.json`.
814 trim vertices project into the original header. Trim projection mean is
15.63 mm, maximum 26.47 mm. These distances describe bind-layer separation;
they are **not moving intersection, grip or clearance measurements**. The map
is a source-backed interpolation guide, not proof that every nearest trim
association yields a natural deformation. Root must inspect the resulting
trim/plate pairing during complete motion.

The first map's `1e-5` UV reprojection assertion failed at a discrepancy of
`1.2278e-5`, despite sub-micrometre surface proximity. The second map records
this difference and uses exact native-ID UVs for source sheet vertices, but
failed a separate sum-to-one check on float32 barycentric coordinates. The final
map computes analytical barycentrics with float64 least-squares. Every source
row's side, triangle, UV, normal and protection-region metadata passes;
incorrect-side and lost-region injected probes fail. Native UV reprojection
error is now `1.11e-16`. No UV or scene was modified; prior dispatch/failure
evidence remains. This diagnoses mapping arithmetic, not a Blender mesh
corruption or a native fit defect. Existing native identity remains the
authoritative UV mapping; spatial reprojection is only a diagnostic.

## Revised front-sector scope supplied to root

Root independently reports raw lower front sheet/trim moving 223–245 mm
forward relative to lumbar at frame 284, with approximately `.85` thigh
influence. This subtask did not independently collect that motion; root owns
the dynamic receipt. Preserving every lower trajectory would preserve the
reported defect, so the motion acceptance rule must be narrowed explicitly.

[`front_tasset_regions.json`](front_tasset_regions.json) supplies a proposed
semantic selection derived from the **original donor** UVs, not the later
triangular front-part crop. Original U `.2265625` is the front split; `.4706`
is a front-side column; `.546814` is the neighboring back-side column. Use a
full front influence through `.4706`, a smooth fade to zero by `.546814`, and
the region below the original header UV V `.9117306`. This is a bounded edit
region suggestion, not a declaration every selected vertex is defective.

The exact main sheet front subsets contain 43 vertices each (component 8's
IDs 549–605, component 33's 1640–1696, **noncontiguous**, use the JSON arrays).
Five neighboring side-fade IDs are 542–546 and 1633–1637. The separate edging
component IDs and source-surface proximity links are recorded beside them.
There is no rigid whole-sheet attachment or generic global thigh cap.

The proposed remedy is to let this front lower sector hang from a waist/hip
attachment field with bounded useful leg following, instead of tightly
copying the thigh surface. Existing source-weight ratios may be faded toward
the actual sampled waist field only within this sector; root's analytical
trials must choose the amount and prove it clears the actual legs without
making the armor rigid or rubbery. Rear/lateral non-target motion, all raw
shape/UV/material data and improved arm/grip/action safeguards stay exact.

## Smallest correction worth testing

This is a proposal, not a saved fit or visual acceptance:

1. Use the waist reviewer's pristine human-authored Quaternius belt/torso
   samples to recover a **spatial** waist influence field. Retain the natural
   differences around and through the waist rather than replacing them with
   one global mean. That reviewer owns the actual decoded guide and motion
   residuals; this Chinese donor has no corresponding skin authority.
2. Limit the new field to the waist connector and its declared original
   header transition. Match its upper motion to the preserved torso and lower
   motion to the preserved skirt mount. The curved UV header/actual surface
   map provides a parameterization. Keep non-target lower motion exact and
   test the explicitly revised front-sector correction above. Record target
   trajectory changes rather than hiding them under an all-lower PASS.
3. Start with the existing linear modifier path. Changing an entire garment
   to Preserve Volume also changes protected motion and can produce a seam
   mismatch against adjacent linear-skinned parts. A different algorithm is
   a separate hypothesis requiring paired preservation and complete review.
4. Preserve raw coordinates, UVs, material assignments, skirt size, all source
   hands/fists/arms, skeleton and actions. Do not shrink the skirt, globally cap thigh
   weights, move the body, create new plate bodies or inflate a hidden layer to
   make an intersection counter smaller.
5. Measure fixed source boundary pairs over all carry phases: transported
   relative displacement, signed normal separation and tangential sliding.
   Review actual complete front/side/rear motion, separately reporting lower
   panel preservation, upper trim stretch and author acceptance. A mean field,
   shared dictionary or numeric contact count alone is not an attachment gate.

## Primary Blender evidence and limits

The ordinary armature path accumulates weighted bone-transformed offsets;
the Preserve Volume path accumulates dual quaternions. Equal per-vertex
influences on single-segment bones therefore give a common linear transform.
This supports the local stiffness mechanism above. It does not select our
endpoints or prove which fold the author sees.
[Blender v4.4.3 armature deformation source](https://github.com/blender/blender/blob/v4.4.3/source/blender/blenkernel/intern/armature_deform.cc#L44).

Blender distinguishes bone parenting, which transforms the child as a unit,
from armature skinning, which can change vertex positions relative to one
another. Its weight tools support local gradients. Those mechanisms justify
testing a flexible connector separately from rigid details, but the manual
does **not** prescribe a belt/fauld/tasset rig or identify our anatomical
transition. [Skinning](https://docs.blender.org/manual/en/4.4/animation/armatures/skinning/introduction.html),
[Armature modifier](https://docs.blender.org/manual/en/4.4/modeling/modifiers/deform/armature.html),
[weight tools](https://docs.blender.org/manual/en/4.4/sculpt_paint/weight_paint/tools.html).

The specialist read-only research agent supplied those manual references;
the root web fetch returned HTTP 402 on this pass. The pinned official code
was independently fetched successfully. No published armor-specific recipe
or universal fit/clearance proof is claimed.

## Reproduction and status

Run the existing checked R30 runner with the exact source/hash above,
`-Script` pointing to one of the two owned read-only inspectors and `-Out`
pointing to a new external folder. It freezes recipe bytes and refuses existing
outputs. The source remains immutable. `review_receipt.json` records outputs
and hashes. No model candidate, renders, installation or author acceptance is
produced by this reference review.

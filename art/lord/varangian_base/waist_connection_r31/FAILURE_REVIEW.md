# Waist attachment R31: failures and preventive checks

R30 is preserved as the author's failed waist-fit control. All its improved
arms, original closed hands, weapon grip, model dimensions and materials remain
the current baseline. The author identified the waist as the remaining issue.

1. The R30 belt has428 vertices with the same pelvis/spine weight vector.
   Its one-segment linear skin therefore applies one affine matrix throughout.
   Its0.246mm internal edge variation proves activity, not a natural belt fit.
   Replacement guide: interpolate spatial variation from the original Quaternius
   belt, using its actual source positions, triangles and full weight records.
   Never collapse that field into one global mean, or transfer from the nearest
   whole-body surface without anatomical restrictions.
2. The first R31 mount probe blended an already blended R29 transition again.
   That unnecessarily attenuated its remaining leg influence and worsened the
   connector's edge distortion. It was caught before a candidate save. The next
   probe starts from the pinned pre-attachment seed and replaces the old lumbar
   target, rather than blending the blend. Keep both exact recipes/dispatches.
3. The corrected upper-mount-only probe improves the rear connection but still
   leaves the front-panel flare at phase280. Native driver evidence identifies
   offending vertices below the local0.80m preservation boundary. Freezing their
   actual trajectories necessarily preserves this defect. A preservation guard
   must protect useful leg response and size, rather than canonize bad earlier
   AI-generated skin. Any lower exception must be selected semantically from
   original plate UVs and associated trim; rear/lateral behavior stays protected.
4. The first source-map spatial reprojection had float32 barycentric errors on
   thin triangles. Exact source-ID plate UVs are authoritative; trim projection
   is independently validated in float64. A relaxed assertion is not evidence
   that a mapping preserves ownership. The provisional map is not a skin recipe.
5. Spatial-belt-only review retains the bad front excursion. A35% added front
   support trial reduces it substantially, but actual front phase280 shows the
   knee penetrating the panel. This candidate is rejected, even though its
   projection metric improves. The smaller15% support trial retains85% of the
   original front leg signal and is the bounded candidate for full native review.
   This differs from the rejected R28 global15% absolute thigh cap. The unedited
   lateral/rear lower sector remains a mandatory exact-motion complement.
6. The first save recipe was stopped by the supplemental metadata guard before
   saving: copying four single-owned waist mesh datablocks added four unexpected
   layout records, despite preserving the surfaces themselves. A separate
   headless reproduction copies only those datablocks and proves that original
   layouts, shape state and image bindings remain exact. Fix: perform weight-only
   edits in place after verifying each mesh has exactly one owning object. Keep
   the layout guard intact. Frozen failed recipe/profile and diagnosis are kept;
   rebuild from the immutable source in a fresh folder. No source overwrite.

Independent matrix replay reproduces source meshes within0.000327mm, then finds
that the15% front trial reduces plate excursion223.657→190.345mm and trim
245.469→208.891mm. Upper pad/skirt same-anchor driver mismatch RMS drops
22.056→2.018mm; connector edge RMS change drops30.843→14.400mm. These are
diagnostics, with actual replay files under `audit_waist/plan_replay_v2` in the
external R31 backup. They do not establish clearance or natural motion by
themselves. Lowest source-row UVtaper cannot remove the culprit's excursion
while retaining its original motion: those offending points are on that row.

Selection requires actual saved native full-cycle review, not improved scalar
metrics alone. Keep canonical JSON signatures for hidden geometry/shape keys,
untouched donor arms, original rig/actions/materials, and upper-chest metadata.
Track clearances as diagnostics; static overlaps can be intentional layered
armor and a low overlap count alone cannot certify a moving fit.

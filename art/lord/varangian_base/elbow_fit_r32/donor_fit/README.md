# R32 elbow covering fit

Selected prototype, pending complete independent validation and author review:

`C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_v3/Lord_R32_Exact_Source_Elbow_Patches.blend`

SHA-256: `f68c4539d51339a7e89ae5d329e9bcd19549f6c6a40c0ce7c51cafedbe063ce6`.

The filename and initial `patch.json` retain wording from an earlier exact-coordinate trial. The selected new patch coordinates **are fitted**, rather than equal to the unmodified body. Exact preservation applies to every existing R31 object and to the new patch's source topology, UVs, vertex groups, weights and inherited binding. The frozen fit plan and final independent audit define acceptance.

## Source and cause

Immutable R31 source: `C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend`, SHA `6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112`.

Actual material views show a recessed black triangular area between the lower sleeve and rigid cuff, especially at the left elbow. The original R30 scale donor lower covers exist; this was not a missing mesh. Their source is NordWar's static, unrigged Fantasy Scaled Armor: source components 7/8, while the separate upper scale components are 12/11. Original donor maps and all existing gear remain unchanged.

Independent source sections found open contours in the upper/lower armor union at the actual elbow, versus a closed 41-point contour in the original Quaternius human arm. Original source anatomical geometry was a stronger reference than a vertex-mean center of the open donor arcs. Mixed-weight linear skin also contracts transversely in the compact carry, but the isolated DQS test did not solve the visible opening; it is not the sole demonstrated cause.

The new anatomy comes from Quaternius `art/shared_humanoid/assets/Male_Peasant.gltf` (SHA `8f5a6cf6c1cf96e0a0f8e1a861b4245d42b7f88d44e5076da3d48f3fc52f4e76`) and `Male_Peasant.bin` (SHA `e46bde795f7b69b351d322d7a5628e07131cfb48ed0afe366293f1b3f530433c`), via the protected R26 original-arm authority already embedded in R31. These hashes match `arm_reset_r26/reset_v5/reset.json`. Local `LICENSE_Outfits.txt` is CC0 (SHA `dfedaff6029be8abe8e86ef65a9bcec52f315e1cf96419f5d2e4acdae88df280`). Existing NordWar armor retains its separate CC BY 4.0 provenance/attribution in `donor_arms_r30/audit_donor/DONOR_INVESTIGATION.md`; no armor textures were reauthored in R32.

## Selected operation

Only two new meshes are added: `Lord_R32_Elbow_Underlay_l` and `_r`. All existing armor, gloves, fists, arms, waist/skirt, legs, controls, poses/actions and materials are held. The original hidden source arms remain unchanged and hidden. No wrist, finger or joint is edited, and no existing scale or cuff is resized.

The new underlays are exact topology subsets of `Lord_R26_Original_Quaternius_Arms`, with 297 vertices / 483 faces on the left and 320 / 525 on the right. Selected face centroids lie -7.5 to +10 cm along the actual lower-arm axis from the elbow, with same-side upper/lower group share at least 0.99 and hand/finger share at most 0.001. Existing face extents reach -8.84 to +11.98 cm; concealed ends overlap the unchanged armor/cuff. This excludes shoulders, caps and hands.

`patch_plan_v3/patch_plan.json` is frozen before model creation, SHA `7a9ef71739f9364566fb381bfd3b5b1255491b2e50ef5e17187cc739647737f7`. It records exact source vertex/face/edge IDs, raw source coordinates, prescribed fitted coordinates, UVs/weights and inherited binding.

For each original vertex q in arm-rig local coordinates, choose the upper segment if `dot(q-E, normalize(W-E)) < 0`; otherwise choose the lower segment, including ties. With segment endpoints A/B, let u be its normalized axis and c = A + dot(q-A,u)*u, without clamping. The new coordinate is float32(c + 0.72*(q-c)). The bone-axis coordinate is unchanged; maximum new-patch displacement is 21.62 mm. This is derived directly from original coordinates, never from a previous shrink. The original body itself is not inset.

Source DQS Armature binding, source-order weights/group locks, original UV buffers/layer names/active selectors and filtered original edge order are copied explicitly. The new meshes use the existing opaque `Lord_R30_Proximal_Shoulder_Leather` shader (.075/.035/.020 base color, roughness .86), with no material edits. Source IDs are stored as original indices +1 in `R32_original_arm_source_vertex` / `_face`.

## Evidence and status

All paths below are under `C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/`:

- `baseline_v1`: native source raw IDs and eight critical evaluated phases.
- `baseline_views_v1`: six source true-side/quarter/phase-284 material views.
- `patch_sides_v2`: selected 0.72 fit, identical source frame-240 true-side cameras. Root selected this for complete validation; author acceptance remains separate.
- `patch_views_v2`: selected full six-view set, pinned helper/config hashes and frozen recipe hash.
- `patch_motion_v1`: actual selected new-patch surfaces at 241 half-frame phases, original arm/clavicle guards, finite surface/area evidence. Parent's complete fresh 18-surface audit remains authoritative for whole-model preservation.

The candidate creation checked every existing canonical signature row before/after; none changed. Complete reopened-file preservation, actual garment contacts and the full walking review are separate gates. A circular centerline ray test can miss the original human contour on the tightly bent right arm; do not enlarge geometry just to force every ray to hit. Garment laps can overlap; visibility and measured contact locations matter.

The cloak remains an unrelated open issue. This does not approve other actions, sprites, deployment or the Lord as game-ready. No desktop/game launch, deployment or Git commit was performed by this subagent.

## Reproduction and hardening

Run `plan_source_patch.py <fresh-output> .72` against the pinned root baseline. `build_source_patch.py` constructs only the declared new meshes on exact R31; `preview_sides.py`, then `preview_elbow.py`, render the native candidate without saving or retouching it. `capture_patch.py` records actual half-frame motion. Use the checked headless launcher in `donor_arms_r30/run_checked.ps1`; each job retains immutable recipe snapshots and dispatch receipts. The selected actual build recipe is the frozen `patch_v3.dispatch/recipe.py`, not a later documentation-only update to the working script.

Freeze source-ID scope and expected coordinates before editing. Copy group tables, UV selectors and topology ordering explicitly instead of trusting object-copy defaults. Distinguish closed human anatomy from an open clothing arc. Preserve failed trials and test source defects, rather than relying on a global distance score or merely weakening a guard. General human joint limits are inherited from the guarded original rig; this work does not establish universal anatomical limits.

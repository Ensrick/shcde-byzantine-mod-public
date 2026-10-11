# R31 independent waist and tasset review

This folder owns read-only diagnosis and replay checks. It does not save or modify any native model. The approved raw shape, stature, materials, grip and body motion are outside the proposed change. Root owns fitting, native renders and integration.

## Source authority

- Actual saved R30: `C:/CodexArtBackups/lord-varangian/donor_arms_r30/combined_v1/Lord_R30_Shared_Waist.blend`, SHA256 `160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08`.
- Original R27 skirt seed receipt: `C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json`, file SHA256 `039db0f8336777be59ef754c0aa1cd623ed39820c4a52f271671bef6debab813`, snapshot digest `de001f2615a7a27abc1804235179bd59b51dcea32b5020a0a874b59f8efba9f7`.
- Native source carry phases 240 through 360 inclusive are captured in `C:/CodexArtBackups/lord-varangian/waist_connection_r31/audit_waist/native_capture_v1/`. Linear matrix replay reproduces all four native surfaces within 0.000327 mm.
- Pristine human-authored clothing guide: `art/shared_humanoid/assets/Male_Peasant.gltf`, SHA256 `8f5a6cf6c1cf96e0a0f8e1a861b4245d42b7f88d44e5076da3d48f3fc52f4e76`; associated bin SHA256 `e46bde795f7b69b351d322d7a5628e07131cfb48ed0afe366293f1b3f530433c`.
- Frozen decoded guide: `pristine_belt/pristine_belt_source.json`, SHA256 `b8a1765056917fe079789bbe6bc379f3a8d2a2bc6ea1d312805bfcdfeab464b0`.
- Static armor source topology guide: `C:/CodexArtBackups/lord-varangian/waist_connection_r31/reference_review/mapping_v3/mount_map.json`, SHA256 `ba6d4e89a9692e43bfbf427f341c1882fb8873e55056a48b1931d2b7e7ffaba6`. This source has authored geometry and UVs, but no authored rig or animation. Its previous nearest-body skin is not human-authored armor motion.

## What was actually wrong

The current belt's 428 vertices all share one pelvis/spine1/spine2 field. Much of the padding shares it too. Linear skinning with identical weights is one affine transform across the whole band; it cannot spatially flex with the human clothing waist. The upper skirt instead has a spine1-only mount, with a short original-to-mount blend between raw Z .80 and .87.

Actual R30 upper-skirt/padding same-anchor driver mismatch is 22.056 mm RMS and 27.864 mm maximum. This is largely a static attachment disagreement, not the entire explanation for the stride flare: its temporal vector excursion is only 2.285 mm.

The largest front projection is lower than the old .80 protection boundary. Plate ID1676, raw Z .604937, has .854494 thigh_r ownership; its forward excursion relative to the lumbar frame is 223.657 mm at phase284. Trim ID1129 at raw Z .582171 travels 245.469 mm. Keeping all 1,192 lower trajectories exactly necessarily retains those bad excursions. Root therefore explicitly superseded that local historical guard with declared source-UV front exceptions. Raw geometry remains exact; useful leg following and rear/lateral motion remain protected.

## Common spatial guide

`source_belt_field.py` is frozen at SHA256 `70ac593637b02a4d1b2d51ac928236e0c861eeee1f30b88b500608248316b984`. The adapter `pristine_field.py` is frozen at `c377d73a029761d9cb4ea16013340c796ba4b13c0223c9cd85a1581c61124c7e`. Do not change them while a recipe or render job uses those hashes.

The guide samples only pristine body belt IDs1450..2873, retaining all 1,408 source oriented triangles. Their full named skin rows match the current human body rows exactly. The current raw geometry differs from source `(X,Y,.9Z)` by at most 1.421 mm due the previously disclosed posture bake; it is not literally pristine geometry.

The mapping uses periodic angle around the pelvis/spine centerline and piecewise normalized anatomical height. At each angle it clamps height to actual source triangle support, selects the exterior geometric belt sheet, interpolates full named weights, then restricts and normalizes pelvis/spine1/spine2. Exterior-sheet selection and clamped extension outside the belt are explicit inferred policies, not authored tasset motion. The pad bottom lies about 108.5 mm below the pristine guide's height support; claims of human-authored motion cannot be extended to that region.

Source belt weights have substantial spatial variation. The guide returns pelvis .0499–.4660, spine1 .4552–.8169, spine2 .0247–.2455 across the current belt, instead of one spatially constant average. Self-checks cover all four mesh point sets and the periodic seam. The torso field eases into existing R30 weights between Z1.08 and1.12; all rows at or above1.12 must stay exact, including zero group memberships.

## Source seed and local front response

The skirt must reconstruct each change from the original R27 seed, once. Mixing the already-mounted R29 skin a second time suppresses residual thigh response by `(1-t)^2`, rather than `(1-t)`, and worsened the transition edge. Restoring all original R27 upper skin is also rejected: actual R30 native trial revealed a visible dark horizontal fold not caught by a field-only numeric check.

The tested front15 recipe uses:

```python
front = 1 - smoothstep(.4706, .546814, original_plate_u)
mount = smoothstep(.80, .87, raw_z)
alpha = mount + (1 - mount) * .15 * front
new_skin = (1 - alpha) * original_R27_skin + alpha * spatial_belt_field
```

The source-UV mapping comes from the two real plate surfaces and same-side trim correspondence. It is not a global thigh cap. Exactly632 lower-front rows change, and560 lower rear/lateral rows remain exact. A separate independent reconstruction reproduced all3,068 changed dictionaries within2.22e-16 and caught the wrong current-seed formula as a deliberately failing alternative. See `pristine_belt/plan_scope_review.md` for exact region counts and sources.

## Exact unsaved-plan replay results

The following numbers replay the root preview's actual `expected_updates` dictionaries against the complete saved source cycle. They do not assert native visual acceptance or correctness in other actions.

| Diagnostic | R30 source | Spatial field, front15 | Spatial field, front35 |
|---|---:|---:|---:|
| Worst front plate forward excursion |223.657 mm|190.345 mm|145.933 mm|
| Worst front trim forward excursion |245.469 mm|208.891 mm|160.120 mm|
| .80–.87 maximum edge-length ratio |2.246|1.639|1.620|
| .80–.87 RMS edge-length change |30.843 mm|14.400 mm|14.480 mm|
| Upper padding/mount same-anchor mismatch RMS |22.056 mm|2.018 mm|2.018 mm|
| Upper padding/mount same-anchor mismatch maximum |27.864 mm|8.407 mm|8.407 mm|
| Full-front lower original thigh response |100%|85%|65%|
| Rear/lateral lower numeric weights |source|exact|exact|

Residual shared-field mismatch is expected to be nonzero because distinct raw anchors interpolate a curved spatial field differently. Fixed nearest-surface triangles are diagnostic neighbors, not an authored sewn seam. Neither zero overlap nor internal belt motion alone determines visual quality.

Receipts are in external `audit_waist/plan_replay_v1/plan_replay.json` and `plan_replay_v2/plan_replay.json`; each includes the exact root plan's SHA256, recipe SHA and source/map hashes.

## Native knee clearance and rejected trial

`capture_leg_clearance.py` reads actual evaluated, visible `Male_Peasant_Legs` surfaces for all121 carry phases. `clearance_probe.py` compares same-side points to interior projections on actual front plate triangles. It excludes remote planes and points beyond silhouette edges, with a4 cm near-surface window. Positive signed distances indicate skin has reached the outward armor side. This is a local collision warning, not a closed-volume or pixel-level visibility test.

- Front35: actual root render shows a new left knee bite at phase280. The independent probe also detects an outward escape:2.636 mm at280;5.140 mm at284, leg vertex601 and plate triangle2158 (IDs1676/1675/1668, source V≈.506689). Sixteen vertex-frame events exceed1 mm. **Rejected even though flare and some edge metrics improve.**
- Front15: no outward events in the selected full-cycle test. The worst near/interior result stays3.678 mm behind the plate at284; at280 it stays6.302 mm behind. Actual whole-walk multi-angle native inspection remains required.
- Source R30 itself has a larger upper attachment warning, partly concealed by neighboring waist layers. A blanket zero-intersection criterion would misinterpret the source and is not used.

Receipt: external `audit_waist/clearance_v1/clearance.json`; native capture: `audit_waist/native_clearance_v1/`.

## Why a hem-zero taper was not promoted

The maximum-flare plate and trim IDs are on the surviving lowest source row V≈.455078. A source-UV support taper which returns to zero at that row keeps their original ~224/245 mm excursions. It can improve the middle connector or knee clearance while leaving the strongest measured flare untouched. Such a taper is a future bounded alternative if full-walk front15 fails, not an independently demonstrated improvement. Front15 is the smallest actually rendered tested trial with moderate flare reduction and a clear selected knee diagnostic. Front35 demonstrates why stronger support must not be promoted solely for lower excursion or edge strain.

## Remaining acceptance

Root must inspect the saved final candidate's complete walk at multiple angles, verify native scope/raw guards, and retain the author's review boundary. This diagnosis does not certify attacks, rests, cloth physics, or other actions. No native models, shared documentation, runtime files or Git state were changed by this reviewer.

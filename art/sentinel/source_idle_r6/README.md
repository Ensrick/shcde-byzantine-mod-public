# Sentinel original Quaternius stance R6

R5 rejected: pelvis/knee forward and right arm under the quiver. Author asks
to reset to the normal Quaternius stance. Do not reuse R5's mean-pose lower
body, pelvis drop, leg IK, upright spine layer, arm solver or attenuated motion.

Immutable rejected baseline: `../relaxed_r5/Sentinel_Relaxed_Idle_R5.blend`,
SHA256 `55d53537dd2444283b708270a87dc3a5de0e7283553355cb68f9a1013276aa80`.
Clean body: R3 scene, SHA256
`6c6182e5e32b9b2b467027594e5e79c6a0e2a3e460a37db367e4f854e168b652`.
Reference: Quaternius CC0 original `UAL1_Standard.glb` / `Idle_Loop`, SHA256
`69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.

Source inspection confirms stock Idle_Loop itself leans forward and flexes a
knee (also recorded in shared_humanoid/ANIMATIONS.md). To implement the requested
normal upright stance, reset core/spine/head/legs to original A_TPose; retain
the natural original Idle_Loop shoulder/arm rotations, not R5 arm solves.
Allowed: neutral-body source retarget with source idle arms. Technical
rest-rig wrist calibration only if the source hand direction is broken by the
baked target hand; preserve fingers. One whole-body vertical ground offset may
be used, never independent hip/knee/foot alteration. Fit the worn quiver/strap
behind the natural right arm, preserving body animation. Re-drape existing
helmet leather on the source stance. Protect all meshes/materials/rest rig,
original actions, steel helmet and bow grip. Show original human source and
result, and expose the right arm in a labeled unobstructed diagnostic.
No sprites or deployment; author review pending.

## Saved reset and limits

`Sentinel_Source_Idle_R6.blend` / `Sentinel_Source_Idle_R6` is a static two-key
reset study. Core, spine, head and legs use the original retargeted `A_TPose`.
Both clavicle/upperarm/lowerarm chains use original `Idle_Loop` frame 0. There
is no R5 body layer, pelvis calibration, leg IK, mean-pose blending, shoulder
abduction solver or attenuated breathing. One root translation places the whole
figure at the review floor. Wrist rotations map the source hand's actual
landmark frame through the target's baked hand rest; fingers remain unchanged.

Saved source/candidate hashes are in `manifest.json`. The clean source's mesh
data, UVs, weights, material slots, rest skeleton and old actions are unchanged.
As in previous clean animation candidates, the full Sentinel kit is dressed in
memory by `source_common.setup_after()`; no licensed model bow is stored here.
The helmet retains its human steel model/fit and the same leather parameters,
with leather re-draped onto this pose. `fit.json` sets the quiver mouth to
(-0.35, 0.16, 1.02) m in rest armature space, with 8° forward lean and no inward
lean. Its original case geometry, size, arrows and material remain; the helper
refits the same shoulder strap. This explicitly places it behind the natural
arm rather than retaining R5's across-arm case silhouette.

Fresh-reopen `audit.json`: 12 preservation/source/quiver checks pass. The entire
neutral-body rotation delta and original shoulder/elbow rotation delta are both
0°, finger change and static endpoint error are zero. Sole minima are -3.0000
and -2.9691 mm at the -3 mm review contact plane. Nonempty selected forearm/hand
counts are 1397 left and 1414 right. The quiver has zero surface triangle pairs
with both selected arms, body, chest, legs and shield; helmet leather clears the
tested head/chest/shoulder covers.

**Equipment/garment fit is not all clear.** The static contact diagnostic remains
false: the right forearm/chest has 24 surface pairs, bow/body 18, bow/legs 78.
These are retained and disclosed instead of altering the requested source body
again. A tested bow roll around the fixed grip failed to clear the anatomy; no
roll was applied. This reset completes the source-stance change, not production
equipment fitting or animation. Hand self-contact, containment, garment seams,
strap fit, full grip pressure, moving loops and transitions remain unverified.
Author review is pending. R5 is explicitly rejected by the author.

Review: `out/front_comparison.png`, `out/side_comparison.png`, all four full-kit
angles, `out/unobstructed_arm.png` with quiver/strap/shield hidden, and body-only
front/side with bow hidden too. Diagnostic original human `Idle_Loop` and
`A_TPose` views are separately labeled. Cycles/atlas lighting and the current red
team colors/helmet metal are retained. No sprites or game installation.

Reproduce headlessly: `run.ps1` for source inspection/selection;
`-Script build.py`, `-Script audit.py`, `-Script review.py`; bundled Python
`compose.py`. `bow_fit.py` is a failed diagnostic exploration, not part of the
final recipe. The intended fitting values are pinned in `fit.json`.

Local process lesson: a nearly vertical pelvis-to-neck line does not establish
a neutral pelvis and knee relationship. R5 passed that check with a bent leg
stance and the author rejected it. A literal source reset requires comparing
the complete source core/leg rotations and actual front/side silhouettes.
Likewise, zero quiver/arm surface intersections do not show which one visually
hangs in front of the other. Inspect their depth relationship from the true side.

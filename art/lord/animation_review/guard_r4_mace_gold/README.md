# Lord mace gold — R4

2026-10-02. Author: "reduce the saturation on the mace so the gold matches the armor".
Material approved by author ("Excellent") in the next correction. Approval
covers the muted gold appearance only; continue guard work from this candidate.

Source: `../guard_r3/Lord_Guard_R3_Layout.blend`, SHA256
`2390644746e2dd651a52a301ace41fc76fabc832faafac1cae7ebfd2ae4475c7`.
The R3 scene and approved R43 model checkpoint remain intact.

Only `Lord_Ornate_Mace_Gold` changes: its textured base color passes through
Hue/Saturation/Value with saturation 0.70, neutral hue and unchanged value.
The shared material covers 14,948 faces on each held, stowed and dropped mace.
Texture maps, metallic response, roughness and normals are retained. Legacy
object names still say Spathion; these three objects are the ornate mace.

`manifest.json` records source/candidate/recipe hashes and protected scene
fingerprints. `audit.json` records fresh-reopen checks, including evaluated
geometry, raw meshes/UVs/weights, actions, local joints, object transforms,
visibility, modifiers, material assignments and all other material graphs.
These establish material-edit preservation, not anatomical or motion quality.

Matched before/after images use frame96, identical cameras and fixed hoplite-b
lights, Cycles, Standard/None and red tint on the 3D team materials. Native
proof uses the Lord's 72px/m sprite scale. Render toggles are not saved.

The R3 guard's unfinished grips and sleeve/armor fitting remain pending.
No animation, sprites, game installation or desktop interaction in this pass.
Do not reinstall the old mace adapter on this scene: it regenerates the prior
more saturated gold. Preserve this material node in subsequent guard candidates.

The initial 0.45 probe looked too silver in the matched front render and was
rejected. The 0.70 candidate retains more gold warmth. Only the final front,
detail and native before/after pairs belong to this review.

From repository root, using `art/varangian/gear/run_blender.ps1` and
`../mace_gold_r4.py`: build from R3; audit and render from
`Lord_Guard_R4_Muted_Mace_Gold.blend`. Modes are `build`, `audit`, `render`.

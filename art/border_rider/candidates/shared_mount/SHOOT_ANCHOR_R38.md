# R38 — stop the shooting torso drifting off the mount

2026-10-01. Author rejected R37: upper body becomes detached, especially in the
lower row of aim directions. This correction changes render/composition anchors
only. Preserve source rig, original hands, meshes, material assignments, action
poses, R28 rest and R34/R35 candidates. No game launch or installation.

## Measured causes

`anchor_audit_r38.py` reconstructs the rejected setup and measures all 96 source
samples. The actual garment join is a nonempty set of **71 shared source vertex
indices** between the existing upper part and the skirt/leg parts.

1. R37 used `Translation(-pivot) @ Rotation`. Translation stayed in world space
   while the actor's offset pelvis rotated, producing an orbit up to **0.5 m**.
   Correct centering is `Rotation @ Translation(-pivot)`, equivalently a
   per-heading translation of `-Rotation @ pivot`.
2. Lower-body seat position changes through idle/gallop while the upper shot
   uses the reference seat. The moving join spans about **16.7 cm front/back**
   and **6.0 cm vertically**. Correct rotation alone cannot keep independently
   clocked upper/lower frames attached.

The original preservation and unrotated saddle checks could pass with both
errors. They did not validate the actual composed upper/lower garment join.

## Correction

`shoot_anchor_r38.py` reuses the existing semantic garment parts; no duplicate
body or newly deformed mesh. Before each sample, restore the turntable identity
and regenerate the current posed outfit. Measure the actual seam center. Render
upper facings about a fixed reference waist; render lower facings with correct
rotation order while leaving their horse/ground motion intact. Record evaluated
waist world coordinates and camera-projected anchors for every real render.

`compose_anchor_r38.py` attaches the current upper anchor to the current lower
anchor, selected from the independent shot and horse clocks. It translates the
whole upper layer, preserving its hands/gear/materials; it does not paint a mask,
warp a sprite, edit fingers or deform the torso. Integer raster placement leaves
at most 0.707 pixels of center error at the displayed resolution.

The initial probe inspects all 64 full-draw pairings standing, and all 64 at four
gallop samples (0, 8, 16, 24). A matched R37/R38 comparison focuses on the rejected
sideways/backward views. Full loops follow only after this fitting check.

Full run: 768 real layer renders, 96 source poses, maximum evaluated upper anchor
error 0.0006 mm and original fist core deviation 0.0016 mm. The checker evaluates
131,072 upper/lower phase and heading pairings across both movement states;
maximum composed anchor rounding error is 0.697 px at 432 px resolution, and no
local waist silhouette contacts are missing. No layer touches a canvas edge.
This local silhouette test checks adjacency in a small waist patch, not exact
boundary matching or anatomical quality. The rejected R37 control reproduces
0.5 m of facing-dependent displacement. Author review remains pending.

## Runtime requirement and limits

This preview's moving-seat compensation is **not yet implemented in the game**.
Eight reusable upper aim animations can remain, but the exact-tag Border Rider
renderer must apply the matching per-frame upper offset using both selected
lower and upper frames. Publish the anchor/pivot table with a future private atlas
and validate native primary/alternate lower selection, camera rotation, unit
scale, team tint, save/reload and unrelated Horse Archer isolation. Do not deploy
these images alone and assume the offset is present. Other routes would require
separate review if the engine cannot expose a safe upper-layer offset.

Seam-center alignment does not certify perfect boundary overlap or natural rear
torso anatomy. Those still need visual review. R36 arrow/string contacts, bow
deformation and shield fitting remain unresolved; no approval is implied.

## Reproduce

From the repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/anchor_audit_r38.py `
  -Tag br_r38_anchor_audit
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/shoot_anchor_r38.py `
  -Tag br_r38_anchor_full
python art/border_rider/candidates/shared_mount/compose_anchor_r38.py
```

For fitting first, use `-ScriptArgs --probe` on the render command and `--probe`
on composition. Inputs, actual anchors, preservation checks and failures are
recorded under `art/border_rider/review/shoot_anchor_r38/`. Do not export an
assembled licensed source model; raw layer renders stay local.

## Hardened review step

Independent-layer previews must measure an actual shared mesh attachment point
**after** every facing transform, not only a bone before rotation. Use a known
rejected transform as a negative control; it must fail the attachment test.
Check the actual composed offset at asynchronous shot/gait sample combinations.
Keep source-preservation, anatomical quality, seam center and boundary occlusion
as separate checks. Render one fitting proof before full motion. A small anchor
error is not author approval of the pose or of the complete animation.

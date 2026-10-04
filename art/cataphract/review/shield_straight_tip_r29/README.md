# Cataphract rounded cap and straight pointed lower shield — R29

Author: "come to a point more sharply instead of on a curve, from the upper
circular shape, make it quickly and sharply meet." R27's curved lower contour is
superseded. The new silhouette retains the same 10% reduction in width/height,
the original rounded cap, and two straight lower flanks meeting at the bottom.

Source libraries remain the immutable almond kite entries from the original
`art/cataphract/shields/catalog.json`, not an accumulated resize of R27. The exact
source and candidate hashes are in `manifest.json`. Source model remains mypPi's
Kite Shield, CC BY 4.0; keep its existing attribution/release registry.

`outline_probe.json` records the convex hull of the original face/rim vertices in
the existing local X/Z plane. Its widest right-hand point is at Z **0.2655569 m**,
half-width **0.2266247 m**; bottom at **−0.4095462 m**. Above that widest height,
the upper cap retains the original uniformly reduced geometry. Below it, the
new right edge follows a linear width function terminating at zero width. The
same row-wise factor shapes the board, rim and corresponding paint; the source's
near-symmetry carries the opposite edge to the point. No topology is removed.

Face/rim/boss: **4,888 selected vertices**. Pad/straps: **1,030 protected vertices**,
with zero coordinate drift. UVs, faces, indices and weights stay fixed; local
Jacobians transform custom normals. Mounted previews verify original rider/horse
mesh, rig and material hashes, as in R27. The source grip and carrier do not move.

## Procedural surface-coordinate safeguard

After nonlinear reshaping, old shader object coordinates no longer describe the
same painted surface. Each board/paint vertex stores its exact pre-edit position
in the POINT / FLOAT_VECTOR attribute `R29_Source_Local_Position`. Its interpolated
vector replaces only the old shader's used Object-coordinate outputs, keeping
boss-shadow repair footprints attached to the original material surface without
editing texture pixels. UV texture sampling and team/fixed-art flags stay intact.
`attribute_checks.json` verifies these vectors and flags in reopened libraries.
This is a local geometry/shader mapping safeguard, not a general motion/contact pass.

## Reproduce

Run from repository root, headless Blender 4.4, two CPU threads at BelowNormal:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_straight_tip_r29/probe.py -Tag cat_straight_r29_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_straight_tip_r29/build.py -Tag cat_straight_r29_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_straight_tip_r29/render.py -Tag cat_straight_r29_render
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_straight_tip_r29/verify.py -Tag cat_straight_r29_verify
python art/cataphract/candidates/shield_straight_tip_r29/compose.py
python art/cataphract/candidates/shield_straight_tip_r29/finalize.py
```

`saved_checks.json` records actual selection counts, protected grip drift,
unchanged upper geometry and right-edge line residuals. The media receipt binds
each render to its library and original mounted assembly. Composition only
lays out real renders; before is the R27 curved shield on the same Cataphract.

**Author review pending.** No original shield asset/catalog, R28 white round
design, sprite, runtime or game installation changes. Complete-action shield
clearance and cloth/collider rebakes remain separate from this static review.

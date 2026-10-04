# Cataphract smooth shoulder / pointed kite — R30

Author: "That is good, but it created an unsmooth hard angle, fix that."
R29 pointed silhouette accepted; shoulder transition reopened. R30 retains the
original rounded cap, 10% reduction in X/Z, arm attachment and sharp bottom.
Only the lower shield profile and corresponding paint are changed.

Source: immutable almond gear entries in `art/cataphract/shields/catalog.json`,
not a cumulative reshape of R29. Original model: mypPi Kite Shield, CC BY 4.0;
retain existing attribution registry. Source/candidate SHA256 in manifest.
Before review: R29's actual mounted render, same actor/camera/light setup.

## Shape and reproducibility

Named local frame X across, Z up; fixed grip (.4332,-.0063,.2927).
The old immediate change in silhouette slope made a corner at the widest row.
The saved sampled turn is reduced from 19.11 to 4.98 degrees (each design).
R30 uses a 0.28 m source-height quadratic shoulder band whose slope starts at
zero and joins the straight lower flank continuously. Lower-flank slope is
recalculated to retain the exact bottom point. Original cap above the widest
row is untouched apart from the approved .90 X/Z scaling. Y thickness remains
unchanged. This is a 3D silhouette correction, not smoothing a rendered image.

For source half-width W, widest height J, tip height L, shoulder band B:
K = W / (J-L-B/2). With D=J-Z, width is W-K*D*D/(2*B) inside the shoulder,
and K*(Z-L) below it. Width and derivative match at the lower band boundary.
Map each board/paint row by desired/source half-width. Transform custom normals
through the local Jacobian. Use `R30_Source_Local_Position` for the unchanged
procedural surface artwork; UVs, weights, topology and team flags stay fixed.

Reproduce from repository root, headless Blender 4.4:
```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_smooth_shoulder_r30/build.py -Tag cat_smooth_r30_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_smooth_shoulder_r30/render.py -Tag cat_smooth_r30_render
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_smooth_shoulder_r30/verify.py -Tag cat_smooth_r30_verify
python art/cataphract/candidates/shield_smooth_shoulder_r30/compose.py
python art/cataphract/candidates/shield_smooth_shoulder_r30/finalize.py
```
The immutable outline probe is copied from R29 (same original sources).
All seven patterns use the identical board correction. 4,888 board vertices are
selected, 1,030 pad/strap vertices protected with zero drift. Reopened libraries
check source coordinate attributes, material team flags, both saved silhouettes
against the profile and the actual sampled shoulder angle versus saved R29.
Render receipts separately verify original rider/horse meshes, rig and materials.

Process lesson: a point-preserving outline function must also match slope at
its shoulder; matching only positions creates a corner. Inspect actual sampled
silhouette, not just an analytic curve or smooth face normals.

**Author review pending.** Static mounted/close-up views only; no sprites,
runtime, deployment, motion clearance or cloth rebake in this correction.

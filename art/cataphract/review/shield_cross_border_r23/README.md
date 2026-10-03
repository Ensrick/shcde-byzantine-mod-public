# Cross extended to shield borders, R23

Author approved R22's raised centre and square four-B placement, then requested
the cross stretch to the shield borders on both shapes, 2026-10-03.

This candidate appends four paint patches to the exact saved R22 paint mesh.
All original paint vertices, faces and loop UVs remain an identical prefix,
including every B and the cross intersection. The new left/right/top/bottom
segments clip against the board's original front-face triangles, reaching the
coloured face perimeter beneath the fittings/rim. UVs and curved-face normals
are interpolated from the donor with the same 0.3 mm surface offset.

Only the old paint's visibility changes; board, boss removal, mounts, shaders,
images and rider/horse geometry, rig and materials remain unchanged. Complete
original-object checks run before save, then saved gear is reopened and checked.
After setting custom normals, reacquire the mesh's active UV layer before
checking its exact original-loop prefix; stale Blender RNA layer handles gave
a false comparison failure during this revision. The fresh layer check passes
with zero drift, and the saved-scene mesh hash is checked after reopening.
This is static equipment verification, not animation or in-game acceptance.

Reproduce headlessly via `art/varangian/gear/run_blender.ps1`: run the R23
`build.py`, `render.py`, then `finalize.py` in `art/cataphract/candidates/`.
Run `compose.py` with bundled Python/Pillow. R22 sources remain unchanged.

`cross_before_after_r23.jpg` is the matched comparison; `cross_both_shapes_r23.jpg`
shows red/blue on both shapes. Four-B positions accepted; border extension
pending visual review. No sprites exported or installed.

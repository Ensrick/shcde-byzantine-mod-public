# Cataphract broader shield bands R18

Author 2026-10-03: "stripes need to be a bit thicker and fewer on both, but
especially the straight diagonals." Both white and approved golden-yellow
options use the same revised geometry per pattern. Proposed repeat spacing:
chevrons .145 to .190m (+31%, 24% lower repeat density); diagonals .070 to .120m
(+71%, 42% lower repeat density). Both colors' widths grow by the same factor;
the fixed/team color proportions and original band slope are retained. Phase
also scales with the spacing, keeping its position within the repeating field.

Source is frozen R15 on the accepted horse/rider assembly. Exact source and
saved-scene hashes are in manifest.json. Old paint is hidden intact. New paint
is clipped to the actual curved board triangles, 0.3mm offset, with interpolated
source UVs. No change to original geometry, rigs, mount, board material, texture,
wear, normal maps or hardware. Chevron splitting applies only to chevrons;
diagonal bands remain a single continuous slope across the face. Golden-yellow
material retains R17's `(1.15, .78, .095, 1)` tint and stays non-metallic paint.
White/gold paint remains outside the team mask; board stays team-colored.

Run from repository root, one headless Blender job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_broad_r18/build.py -Tag cat_r18_broad_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_broad_r18/verify.py -Tag cat_r18_broad_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_broad_r18/render.py -Tag cat_r18_broad_render
python art/cataphract/candidates/shield_broad_r18/compose.py
```

Verification reopens all four scenes, compares original meshes/UVs/weights,
rigs, materials and object states (only old chevron visibility excepted), then
measures new paint following its board over eight viewing rotations. This does
not certify whole-unit deformations, gaits, cloth or game integration.
Production Cycles matched shield renders and small 60px-high detail proofs
remain review images; no sprite atlas or installed-game changes. Author pending.

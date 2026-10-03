# Cataphract existing Hoplite emblems R19

Author requests Chi-Rho and "cross with the b's", "same one we use on the
hoplite shield" (2026-10-03). Two additional appearance-only 3D scenes use the
existing source designs on the current Cataphract board, fixed gold over team
color. R15 source, previous shield options, rider, horse and runtime are preserved.

Chi-Rho reuses the exact packed `Downloads/Red_Chi_Rho_sign.png` from Hoplite
round2; its image is unchanged. Original green-channel background key (.025 to
.055 linear) separates the gold sign from its red background. Uniform 0.68m
square canvas is centered 0.15m above the shield center so the sign's crossing
sits above the steel boss. Its original color multiplies the existing worn paint
shader; source UVs continue to drive wear/normal detail, separate ArtworkUV
drives the motif. No image editing or generated artwork.

Cross uses the exact existing `patterns_round3/tetragrammatic_cross.svg` glyph
polygons. All four Bs retain their orientation, scaled uniformly to 90% and
translated; lower Bs move inward to fit the tapered shield. Cross bars are 50mm
wide and reach the board edges. New paint polygons are clipped to the source
curved board triangles, preserving source UV interpolation. Source designs and
their inherited user-supplied provenance are recorded by hash; this does not
establish a new source-art licence or change its release status.

The cross is partitioned into three nonoverlapping rectangles, not two full
coplanar bars. The first preview exposed a speckled intersection from duplicated
paint surfaces at the crossing; the corrected partition removes that overlap.
Keep the same rule when extending surface paint designs in later variants.

Run from repository root, one headless Blender job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_emblems_r19/build.py -Tag cat_r19_emblems_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_emblems_r19/verify.py -Tag cat_r19_emblems_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_emblems_r19/render.py -Tag cat_r19_emblems_render
python art/cataphract/candidates/shield_emblems_r19/compose.py
```

Fresh saved-scene checks preserve original geometry/UV/weights, rigs, materials
and object states except old chevron visibility. New paint rigid-follow is
measured over eight viewing rotations; source icon packed bytes and glyph
source hashes are checked. Red/blue shield close-ups and 60px shield-detail
proofs use production Cycles lighting. No complete action/cloth verification,
sprite export, runtime integration or deployment; author review pending.

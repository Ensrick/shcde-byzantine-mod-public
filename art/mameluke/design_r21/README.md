# Mameluke R21 — reverse trouser ivory and gold

The author accepts the R20 trousers and requests reversing their gold/yellow
and white areas. Start from the hash-frozen R20 scene. Copy only its active
combined material and exchange exactly two fixed MixRGB Color1 constants:

- `Muted yellow trouser yarn R20` becomes ivory `(0.72,0.68,0.58,1)`.
- `Warm white trouser yarn R20` becomes muted yellow `(0.52,0.33,0.07,1)`.

Values are linear RGB. Legacy node names identify the original source motif
classes, not their new colors. No source-pattern pixel, mask, mapping, UV,
normal, roughness, weave, team color, armor, pose or attachment changes. Torso
accents remain R18; the same named combined R20 team mask excludes both fixed
trouser accents regardless of the swap. The original R20 scene is preserved.

Use headless Blender 4.4 through the repository wrapper, one process at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r21/build.py -Tag mameluke_r21_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r21/verify.py -Tag mameluke_r21_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r21/render.py -Tag mameluke_r21_render
```

`verify.py` independently reopens both scenes. It allows only the two constants
in the copied material, preserves every original shader link and checks other
materials, geometry/UV/weights, original appearance tags and normals, rig rest/
pose, native arm constraints, object transforms and visibility. `render.py`
produces matched actual-material before/after detail and red/blue mounted views
with production hoplite-b lighting. `compose.py` only combines review images.
The rejected wooden shield is hidden in unsaved review, not removed from the
saved model. Correct Seljuk shield fitting remains unresolved.

Reopened verification passed: 113 mesh/UV/weight fingerprints, both rigs'
poses/rests, 126 transforms, appearance tags/normals, 84 unrelated node
materials, all 351 shader links and all 252 inherited nodes. Exactly the
two listed constants differ; team masks, matte finish and R19 arm guard
are unchanged.

Static appearance pending author review; no animation, sprites or deployment.
The five solid Mameluke horse coats remain queued in `../horse_palette.json`.

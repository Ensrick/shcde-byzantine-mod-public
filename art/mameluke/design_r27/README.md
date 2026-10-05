# R27 — lower turban and deeper woven team cloth

The author requested the turban closer to the forehead, darker saturated team
color on it and the sash, and more cloth texture. R26 remains frozen.

`build.py` lowers the existing folded band by 14 mm in the recorded anatomical
head frame. Each vertex keeps its radial cloth relief relative to the crown;
101 vertices below the open metal rim continue its lowest supported radius
within 15 mm above. Original helmet/head geometry, exposed-face masks and all
poses stay intact. The 90 mm cloth height and 22 mm fullness remain.

Both turban and sash bind to one copied material with the original
`SHCDE_Team_Color` input. A neutral AI-generated woven map multiplies the team
albedo, varies dry-cloth roughness and adds yarn bump atop existing relief.
The shader increases saturation to 1.32, multiplies value by .83 and reduces
Specular IOR Level to .09 so white specular wash does not make red appear pink.
Texture coordinates are local to each object, with box projection and an
80 mm tile; no shared world-space empty. Full animation/deformation texture
behavior still needs motion review. No sprite masks are painted manually.

The generated PNG is copied unchanged to `textures/ai_woven_cloth_r27.png` and
packed into the scene. `texture_receipt.json` records the built-in image_gen
prompt and original/workspace paths. No downloaded model/reference was sent
to generation. Source shader nodes remain; the source material has a fake user
so reopening does not discard the unbound original material.

Run sequentially from the private checkout using the existing headless
`art/varangian/gear/run_blender.ps1`: `build.py`, `verify.py`, `render.py`.
Use bundled Python for `compose.py` and `backup.py`. Large scenes/reviews and
backups are on D: because C: is low; manifest gives exact paths and hashes.
Reopened verification protects 113 unrelated meshes including coordinates,
UVs, weights and normals, every original shader graph, rigs, transforms,
visibility and mask modifiers. Wrap topology/skin/UVs stay fixed. Eye/face/nasal
crossings must remain zero. Actual multi-angle red/blue and small mounted
reviews are required; static fit is not a claim of complete animation readiness.

`shield_probe.py` independently imports the newly supplied Seljuk eagle shield
archive, rebuilds its original diffuse/normal/roughness links and renders its
axes. It does not alter the rider. Source receipt is on D:, license/source
identification remains recorded as pending. Shield fitting is a separate round.
No game launch, sprite build or deployment occurs in this round.

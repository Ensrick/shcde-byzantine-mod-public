# Palomino and white horse coats — R49

Author: “Ok, let's add those and then show me a preview.” Add palomino and white
to the current Border Rider review horse, retaining the original four coats.
Palomino has a muted golden coat and cream mane/tail. White is a pale grey with
darker skin and hair; retain source texture and shading rather than flat white.

This candidate reads the saved R47 Border Rider scene, SHA-256
`57ab1a783d41278846de1b9c5559bd583fa47adc42004ded57e5842b8b870ec7`.
Allowed changes: two new copied horse-body materials and three rest-mesh semantic
hair/muzzle/hoof attributes. Protected: original albedo/normal/specular images, existing four
coat textures/material recipes, all mesh coordinates/topology/UVs/weights,
rigs/actions/poses, rider, equipment, team-color assignments and installed assets.

`material_coats.py` is an opt-in six-coat selector. Existing four coats call the
original UV-material helper unchanged; new coats remap the original albedo inside
the 3D shader. Hair selection combines original neck/back/head weights, rest
locations and source-albedo darkness. This selection requires visual inspection;
its nonzero count alone does not prove that it follows every strand of hair.
Original foot-bone weights keep a neutral dark hoof material; the front of the
head retains its source nose-skin colour instead of receiving the fur tint.
Normal/specular response is preserved. No sprite painting or generated detail.

The main skin texture is interpreted in linear RGB; palette parameters are sRGB
and converted explicitly. Each call starts from the same source material,
preventing cumulative tint or shader stacking. The new materials are saved in
separate native review scenes, never over the source or the existing four coats.

Run from the repository root, headlessly:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/straight_jab_r47/_work/Border_Rider_Straight_Low_Second_Jab_R47.blend -Script art/horse/kenchoo_coats/six_coats_r49/render_preview.py -Tag br_six_coats_r49
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/horse/kenchoo_coats/six_coats_r49/_work/Border_Rider_Palomino_R49.blend -Script art/horse/kenchoo_coats/six_coats_r49/check_scene.py -Tag br_six_coats_r49_palomino_check
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/horse/kenchoo_coats/six_coats_r49/_work/Border_Rider_White_R49.blend -Script art/horse/kenchoo_coats/six_coats_r49/check_scene.py -Tag br_six_coats_r49_white_check
python art/horse/kenchoo_coats/six_coats_r49/compose_preview.py
```

Private scenes and receipts are in `_work/`; previews are under
`../review/six_coats_r49/`. Preserve the existing horse's source/credit policy in
`../README.md`. This is an appearance review before rebuilding sprites and
changing the runtime pool from four colors to six. It is not installed.

Author review pending. Static material checks are not complete motion approval.

## R49 result and coverage

Four existing coats remain byte-for-byte unchanged on disk. Both new coats are
saved as separate `.blend` candidates. Fourteen real Cycles renders use identical
frame, camera scale, source lighting and rider/team tint: two views of all six
coats, with an extra rear view of palomino and white. Entire figure retained.

Build and fresh-reopen checks compare 50 meshes (coordinates, polygons, UVs,
weights, object transforms and visibility), two rigs at frame 1, and 65 original
material graphs. Original horse textures/manifest and source scene hashes still
match. The new body's normal/specular/roughness/metallic links are unchanged.
Semantic mane/tail/forelock, hoof and muzzle regions are nonempty. These are
static preservation checks; no new collision or continuous motion sampling.

The first palomino preview tinted the hooves golden. The corrected selector
uses the original four foot bone groups to give hooves a neutral dark material,
and preserves original nose skin using a head-local front region. This is a
repeatable 3D shader correction, not painted-over preview pixels.

Visual review: front-quarter/left sheets of all six coats and rear sheet of both
new coats. Palomino is distinct from chestnut, with cream mane/tail; white is
distinct from iron grey with preserved shading/detail. Numeric checks do not
constitute author approval. Preview: `../review/six_coats_r49/palomino_white.jpg`;
all six: `../review/six_coats_r49/all_six_coats.jpg`.

## Integration after appearance review

Use `material_coats.apply_coat(body, coat_name, original_default_material)` when
rendering the updated horse. The opt-in selector accepts all six names and resets
to the original material before each application. Leave the old four-coat helper
alone; adding names there would affect other candidates during their own review.

Still pending: rebuild all actions/coats from an approved complete unit, extend
the Border Rider runtime enum/save validation/pool to six entries, update loader
and installer checks, then deploy and test a six-spawn cycle plus save/reload.
The current game still uses its existing four-coat set. Cataphract's 56-card
appearance distribution is a separate integration and must not change silently.

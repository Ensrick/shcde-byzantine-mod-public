# Kenchoo Cataphract horse coats (private candidate)

## Current Black correction (2026-10-04)

The author approved the five other coats in the Cataphract R41 comparison and
requested a darker Black on both Cataphract and Border Rider. The shared
R42 was still too light. `apply_coat.py` now applies a 0.15 linear-RGB multiplier
to Black Base Color and a 0.35 multiplier to its source specular intensity.
Source textures, specular-tint map, normals and roughness stay unchanged. Both
correction nodes are removed before each application, so Black does not compound
and switching coats removes it. R49's six-coat selector inherits this change
for Black. See [matched native previews and checks](darker_black_r43/README.md).
Frozen scenes, cached frames and the older texture-delta atlases do not update
automatically; this is a source-material review, not a game install.

This is a separate coat path for the **Kenchoo textured horse body**. The
Quaternius horse-coat script selects Blender material IDs and cannot recolour
this body's single UV-mapped `defaultMat`. These scripts keep the body's
`UVMap`, eye objects, normal map, tack and armour intact. They produce Bay,
Black, IronGrey and Chestnut albedos for a native-camera candidate preview and
for the candidate Cataphract atlas compositor. The production Cataphract and
game install are untouched by this path.

The [Kenchoo source and license](../candidates/kenchoo_body/README.md) and
[composite proof](../candidates/kenchoo_composite/README.md) are documented
separately. The model page states **CC BY-NC-SA**, with a Sid Ahearne basemesh
credit. Consequently the source, generated texture images, candidate masks and
previews stay in ignored local `_work/` and `review/` folders. These scripts
alone do not confer permission to distribute the derivative horse sprites.

## Rebuild and inspect

Run from the repository root in PowerShell. First extract the archived original
texture and build the composite proof, if they are not present, using those
directories' READMEs. The extracted `horse_2.png` is under
`art/horse/candidates/kenchoo_body/_work/source/textures/`; the composite proof
is `art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend`.
The proof's **packed** `horse` albedo is vertically flipped relative to the
extracted PNG. The Blender proof renders the packed orientation, so
`export_uv.py` also exports `_work/textures/kenchoo_source_packed.png` directly
from the proof. That packed image is the canonical base for this pipeline.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
& $blender --background -t 1 --factory-startup --python-exit-code 1 --python art/horse/kenchoo_coats/export_uv.py
py -3.13 art/horse/kenchoo_coats/build_textures.py
py -3.13 art/horse/kenchoo_coats/check_textures.py
& $blender --background -t 1 --factory-startup --python-exit-code 1 --python art/horse/kenchoo_coats/render_coat_preview.py
py -3.13 art/horse/kenchoo_coats/make_review_sheet.py
```

`_work/uv_triangles.npz` records the original mesh's 13,443 UV triangles and
its proof SHA-256. `build_textures.py` checks this hash before deriving four
1024-pixel albedos in `_work/textures/`. The manifest records both original
and packed source SHA-256s and checks their vertical-flip relationship.
**Bay is byte-identical to the packed proof albedo**, so choosing
Bay cannot change the candidate's base appearance. The body's lower-leg
weights identify dark points on black and iron grey; chestnut retains its source white socks. Existing dark
mane/tail texels, eyes and texture detail survive. `check_textures.py` checks
the manifest hashes, confirms that the eye island and all pixels outside the
horse UV remain byte-for-byte unchanged, and rejects indistinct coat means.
The review contact sheet is
`review/kenchoo_four_coats.png`, two native-camera facings per coat at 2×
sprite resolution. The current sheet shows four visibly distinct horses, with
iron grey darker than a white coat.

The proof material's `Mix` node has Factor 1, showing vertex colour rather
than the UV albedo. A one-frame material comparison found the source UV
albedo and vertex colour differ by at most two 8-bit RGB levels in that
preview. `apply_coat.py` copies `defaultMat`, selects the chosen coat image in
the existing `Image Texture` node and sets `Mix.inputs['Factor']` to 0. It does
not touch the normal/specular nodes or any non-body object. A candidate
renderer can call `apply_coat(body, 'Bay')` after appending the proof horse.

## Exact-camera body-mask check

`render_frame_masks.py` uses the candidate Cataphract pose planner, sprite
camera and 384×384 output. In a flat material-ID render, visible body is red,
lower legs green, and rider/gear occluders black. Transparent pixels have a
white RGB background, so always require **alpha > 0** when reading IDs. The
mask is an independent registration check; the native direct-16 coat delta
path retains UV texture markings in the atlases. Render the first walk phase
in all eight facings and compare it to the candidate beauty frames:

```powershell
& $blender --background -t 1 --factory-startup --python-exit-code 1 --python art/horse/kenchoo_coats/render_frame_masks.py -- --blocks walk_A --keys walk_A_p00_f0 walk_A_p00_f1 walk_A_p00_f2 walk_A_p00_f3 walk_A_p00_f4 walk_A_p00_f5 walk_A_p00_f6 walk_A_p00_f7 --out art/horse/kenchoo_coats/_work/facing_masks
py -3.13 art/horse/kenchoo_coats/check_frame_masks.py
```

The eight sampled ID masks had 93.16–95.99% of their high-confidence body
pixels over nontransparent beauty pixels, allowing for different edge
antialiasing between Workbench and Cycles. The check fails under 90% or if
body/leg IDs disappear. It depends on candidate beauty frames at
`runtime/preview/out/cataphract_kenchoo/raw/walk_A/`. Other blocks can be
passed via `--blocks`; as in the base Cataphract renderer, death blocks use a
separate Blender process.

The four generated coat textures feed the private render and composition
workflow in [DIRECT_DELTA_ATLAS.md](DIRECT_DELTA_ATLAS.md). Its four atlases
must pass the full slot, source, alpha and team-mask checks before any separate
game promotion. The per-spawn saved four-card selection bag is implemented by
the existing shared coat runtime; this path supplies its Kenchoo art, with
identical coat names and atlas slot structure.

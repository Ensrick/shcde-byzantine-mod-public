# Rack R2 — original skirt and clearer plate detail

Author requested the original skirt and clearer, sharpened artwork, then
clarified: "Still, very good" and "Just needs clarity and longer." Keep the
R1 rack layout, wooden frame/platform, shoulder style, spacing and steel finish.
This correction is confined to the rack appearance. Carry R3 remains approved
and unchanged; no game files are installed.

## Garment edit

Restore original source components 0 and 1 without the previous waist cut,
plus component 2 (the original skirt lining). These come from Nordwar's
`art/varangian/gear/_source/prepared/varangian_armour.blend`, SHA-256
`cd989efeaa02505c8d46a3909f7a2f85dfe4257814af3900a295b18d99b92c96`.
The hem returns from z=0.975 to z=0.66622, adding about 0.309 m of original
garment below the former cut. No stretching or procedural replacement panels.
The original skirt has quilted brown lower panels and the center split.

The restored front/back mesh has 899 vertices; lower lining has 166. Existing
shoulder meshes and R3 shader remain. The old trimmed chest stays hidden in the
new local scene as a preservation reference. Upper chest vertex/UV corners above
the former cut are checked against it on a fresh saved-scene reload.

Human-authored asset: [Viking lamellar armor by nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Blur diagnosis and correction

The previous recipe set `scene.render.filter_size`. In Blender 4.4 Cycles,
the active width is `scene.cycles.filter_width`, which remained at its default
1.5 pixels. That wider filter softened the tiny plate rows. R2 explicitly uses
Cycles Gaussian width 0.45, 128 samples, and no denoising. Camera, scale and
lights remain fixed. A matched long-garment comparison records the original
1.5 filter, narrower filter and a 3x/downsample control.

The final native prop also uses the repository's `finish_body` interior-only
sharpening: gamma 1, saturation 1, sharp amount 1.2. Its luminance adjustment
is bounded to +/-8/255 and alpha is exactly preserved. This is a pixel-size
finishing step authorized by the request for clarity, not a color/material
redesign. Preview enlargements use nearest-neighbor sampling.

## Evidence and review scope

- `build_rack_r2.py`: source restoration, matched sampling tests, full-length
  detail render, native prop, longer shadow and saved local Blender candidate.
- `preview_rack_r2.py`: same R1 clean plate and all 16 slot positions, longer
  rack PNGs, before/after GIF and stills, native-size strip and contact sheet.
- `verify_rack_r2.py`: fresh saved-scene verification of original upper corners,
  both shoulder meshes/UVs, material settings, source hashes and actual filter.
- `rack_r2_validation.json`: exact alpha bounds/finish policy, 16 distinct stages,
  GIF decoding/duration/bytes and preserved clean-plate digest.

Review entry: `_native/rack_r2/index.html`; native-derived pixels remain ignored.
The GIF steps through storage appearances, not in-game animation or a verified
resource-quantity mapping. Source assets and R1 review remain intact. No atlas,
runtime or workbench changes. R2 author review remains pending.

## Later author verdict

R2 garment clarity and original skirt length were accepted. The same review
questioned the outer rack mounting, and the author explicitly clarified that
the other end of the rack sequence is not approved. R3 addresses only that
far-row placement/overlap. Preserve the first-eight R2 stages. Current scope
is tracked in `../../approval_status.json`; do not infer blanket rack approval.

# Rack R4: wooden posts pass through the armor

Author rejects R3 mounting: "They look like they're below the rack, not on it,
the post has to be through the armor, not on top of it". R2 garment appearance
remains accepted; far-end placement is still pending. Preserve the first eight
stock appearances and every approved garment pixel, mesh and material.

## Correction and cause

R3 lowered the far garments 5 pixels based on an incorrectly fitted proxy.
Its small rod mask left the native wooden post visibly crossing the chest.
The new candidate restores the original R2 far-row origins, raises the armor
5 pixels relative to rejected R3, and corrects which parts of the peg appear
in front of the armor. The peg runs through the arm openings, concealed behind
the opaque chest shell. The wooden spine and other foreground supports retain
their existing order.

`render_rack_support_r4.py` loads the unchanged R2 scene, SHA-256
`2b4158b45f33457e6db7f0a2eebb12bf8cb186d6cbd23fab630a54606d80f7fb`.
It renders a temporary shoulder-axis rod with and without armor holdouts.
The selected proxy radius is 0.065 m, centered at garment-local z=0.05 m,
projecting to (32, 30.008) on the 64px garment canvas. These are calibrated
mask parameters for the projected native artwork, not measurements of a full
3D game rack. Native solid wood at each central sample spans four pixels;
the previous mask did not cover its full width. No proxy rod pixels are used
in the final composite; only the existing native wood is shown. No source
mesh/material changes are saved. Alternate probe heights remain diagnostic.

`preview_rack_r4.py` reuses the R3 compositor with the corrected mask and
original R2 positions. The first section is untouched. The source garment is
`review/rack_r2/lamellar_rack_native_finished.png`, with its approved length,
clarity, shader and shoulder pieces unchanged. Platform shading remains at
its earlier position. Native wood and floor come from the existing R1 clean
plate. R2/R3 review files are preserved as history.

## Actual checks and limitations

- All 16 stage PNGs are distinct and fit the shared 152x124 canvas. All stages
  were inspected in the contact sheet, plus full-rack comparison, native-size
  strip, and an enlarged native-post contact proof.
- First eight stages are pixel-identical to both R2 and R3. All changed pixels
  are within the old/new far garment silhouettes.
- All four solid pixels of each central far-peg cross-section are hidden by
  the armor: eight positions checked. The test compares identical placement
  with and without peg occlusion, separately from the R3 height change.
- Approved garment bitmap, base plate, source scenes, all R2/R3 stage PNGs,
  and all 16 original native sprites compare unchanged by hash.
- The 16-frame GIF decodes fully: 9.15 seconds, 1,428,996 bytes. Geometry and
  materials are unchanged; this is a 2D fitting correction, not physical rack
  reconstruction, in-game testing, or verified resource quantity mapping.

Review: `../../_native/rack_r4/index.html`, including the close-up, full rack,
stepped fill GIF and far row with foreground garments hidden for inspection.
Receipts: `../../rack_r4_support_receipt.json`, `../../rack_r4_validation.json`.
**R4 mounting awaits author review.** No installation, workshop/carry edits or
runtime changes. Full carry walking remains separate unfinished work.

Local lesson: matching a proxy's center is insufficient when its silhouette
does not cover the original visible post. Inspect actual peg entry/exit and
the full cross-section against the native wood before claiming correct
mounting. Preservation and canvas checks cannot establish attachment quality.

Armor provenance: [Viking lamellar armor by nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Native-derived
preview images remain git-ignored.

## Author acceptance

Author: "Great, that's all the art assets, for in-game. Let's do the GUI next."
R4 far-end mounting and the complete rack appearance sequence are accepted.
The current review is GUI R1. Earlier pending statements above are historical;
production integration and in-game validation have not been performed.

# Armory lamellar rack R1 — 2026-10-02

**Author follow-up:** generally liked the rack; requested clearer/sharpened
artwork and the original skirt, then clarified "Just needs clarity and longer."
R2 preserves this layout and addresses those changes. R1 remains a checkpoint.

The author approved the R3 carried look and requested the in-Armory rack next.
Use the existing native leather-armor rack visual family `anim_goods 129–144`.
Keep the wooden stand and stone platform, replace the garments with the approved
lamellar chest and shoulder pieces, and retain its shinier steel. This is a
storage-art review candidate, not an installed replacement or an economy change.

## Sources and bounded edit

- Prop: `local_blends/medium_carry_r3.blend`, exact digest in
  `rack_r1_render_receipt.json`. Human-authored source is
  [Viking lamellar armor by nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- All three meshes / 994 vertices and UVs are preserved. R3 steel shader and
  compact 70% depth remain. Root rotates upright with Z=45 degrees, placing the
  shoulder-width axis along the native diagonal crossbars. No garment redesign.
- Same Cycles native-v7 lights, 30-degree orthographic camera, 64 samples. Rack
  sizing is 46 pixels/m, about 80% of the worker rendering scale, fitted to the
  native stored-garment width. This is a rack-specific display scale.
- Native base: local extracted `anim_goods 129`. Remove the first leather coat
  and reconstruct its obscured two front peg sections from the fully exposed
  third peg. Keep the existing beam, posts, platform and outer ground shadow.
  The clean plate and removal mask are saved for inspection. This repair is a
  local sprite composite, not a claim that a native empty-rack sprite exists.
- Fill eight near positions then eight far positions, using a (12,6) pixel
  step and (18,-10) offset between rows. Far garments render behind the native
  wooden beam; near garments in front. Necklines seat five pixels above the
  initial trial to follow the support height. Position list is in the receipt.
- Additional garment shade is projected from its mesh and confined to the
  stone platform. The native exterior shadow remains. This is an approximate
  composited stock-display shadow, not a complete 3D building light simulation.

## Outputs and checks

`build_rack_r1.py` creates a native-size upright prop, detail render and separate
shadow silhouette, saving `local_blends/medium_rack_r1.blend`. `preview_rack_r1.py`
creates all 16 stock appearances, a native/replacement GIF, full rack comparison
and contact sheets in the ignored `_native/rack_r1/` directory. Its `index.html`
is the review entry point. Native source pixels are not checked into Git.

The GIF steps through stock appearances, not animation frames or measured game
timing. Appearance number is not a verified resource quantity. The candidate
uses a fixed padded canvas and a recorded native-relative pivot for later atlas
packing; current images are review assets, not an installation package.

All 16 appearances, the empty repair, near/far transition, full comparison and
upright detail were visually inspected. Fresh Blender reload verifies 3/3
mesh/UV digests, 994 vertices and R3 shader settings, with the approved source
blend unchanged. PNG bounds, distinct stages, GIF decoding/duration/size and
unchanged native source hashes are recorded in `rack_r1_validation.json`.

Author review of this rack candidate remains pending. No game launch, runtime
changes or atlas installation. The workbench remains approved unchanged. Carry
R3 static look is approved; carry walking masks and shadow completion remain
a separate unfinished step.

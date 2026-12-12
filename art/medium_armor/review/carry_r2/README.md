# Medium armor carry R2 — 2026-10-02

Author requests: leave the native workbench alone; add shoulder bits to the
lamellar chest, lay it on its side, render eight directions and try replacing
the shield under the Armorer's arm. This is the first fitting candidate,
awaiting author review. No runtime, workshop sprites or installed files change.

## Edit contract and source

- Original donor: Nordwar's Viking lamellar armor, CC BY 4.0. See CREDITS.md.
- Source: `art/varangian/gear/_source/prepared/varangian_armour.blend`.
  SHA-256 `cd989efeaa02505c8d46a3909f7a2f85dfe4257814af3900a295b18d99b92c96`.
- Baseline: local `medium_chest_r1.blend`, named chest object, 627 vertices /
  1,039 faces. Protected: all chest positions, polygon topology, UVs and shader.
- Added selections: original donor components 3 and 4, the right and left
  shoulder caps, 181 and 186 vertices (323 and 329 faces). No sleeve, collar,
  belt, skirt or body is appended. No further shape edits to the shoulders.
- Shoulder plate continuity and retained chest shape reviewed in front,
  three-quarter and back Cycles images. Original chest mesh/UV digest checked
  before and after assembly; original source file digest unchanged.
- Source front is -Y, shoulder width +X, up +Z. Carry root maps X to +Z,
  Y to -X and Z to -Y: neck forward, front plate outward at the left side.
  Rigid translation/rotation only; no nonuniform scale or worker pose edits.

## Rendering and checks

`../../build_carry_r2.py` creates three upright fit views, eight sideways
detail views and eight 64px transparent prop canvases. Native renders use
57.37 pixels/m and the established 30-degree camera, Cycles 64 samples,
Standard/None, no denoising, native-v7 lighting. Detail views have the same
materials; output is transparent and has no ground shadow. Fixed camera and
lights, prop rotated per direction. Exact receipt: `../../carry_r2_receipt.json`.

`../../preview_carry_r2.py` builds the contact sheets, eight-view GIF and the
ignored native-pixel fitting preview in `../../_native/carry_r2/index.html`.
Eight phase-0 poses use original pivots, shield-removal masks, native empty-walk
body restoration only within explicit torso regions, and retained native
forearm pixels above the new prop. Masks and positions are local, inspectable
outputs. This is a static experiment, not an atlas export or completed walk.

**Actual coverage:** all 8 static directions visually inspected. Three upright
views inspected. The original chest geometry and UVs compare exactly. All 16
detail/native direction renders decode and contain alpha; native props stay
within their 64px canvases. GIF has 8 views. No motion/contact claim is made.

**Remaining before production:** author feedback on shoulder shape, orientation
and carry size; fit every primary/intermediate walking frame; replace the old
shield shadow; finish edge/hand occlusion cleanup and output team/cutaway masks;
validate and export the atlas. Native body reconstruction and depth vary by
view and require motion review. Native raw art stays ignored. New shoulder
candidate does not modify the Varangian equipment source or the R1 blend.

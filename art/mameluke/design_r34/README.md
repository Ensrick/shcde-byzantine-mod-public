# R34 silver ornament variants of both R33 finishes

Author requested additional silver-trim variants of both approved warm and
blue-grey R33 models. Both gold-trim sources remain immutable. R34 adds two
separate packed scenes and static review renders; no game or sprite export.

Reproduce sequentially through the headless Blender wrapper: `build.py`,
`verify.py`, `render.py`. Then use bundled Python `compose.py` for labeled
boards and the CRC/SHA-verified packed-scene/recipe/review archive on D:.
Manifest and receipts record exact scene paths and SHA256 values. Builder
and packager refuse to overwrite existing checkpoint files.

Silver replaces metal ornament on torso/shoulder armor bindings and studs,
limb armor bindings and studs, horse-armor edging, retained crown rays/tip
and other helmet decorations, six shield eagle motifs and any gold sabre
metal. Existing dark warm versus blue-grey steel, original crown alternation
and shield placement are inherited without alteration.

For torso, limb and sabre shaders, select warm gold from the **final original
metal albedo**, after earlier plate and gold-binding overlays. This includes
old gold studs that recoloring only `Warm aged gold trim R15` would miss.
Shader mask: red >.075, blue <.75*red, original final metallic >.45.
This excludes dark warm steel and nonmetal leather. Only the first metal
Principled BSDF is modified; separate padded/trouser cloth BSDFs stay exact,
including the yellow ornamental embroidery, ivory and team-color branches.
Silver follows source luminance remapped 0–.45 to .22–.62, multiplied by
(.90,.95,1), linear RGB, retaining original surface variation and shading.

Horse edging retains original grain interpolation with silver endpoints
(.18,.195,.215) and (.55,.59,.64). Existing R33 helmet tag=1 branch now uses
silver luminance from its original texture; shell and alternate tag=2 rays
remain the inherited steel. Shield's original R33 eagle region remains
exact; its ornament multiplier becomes (.50,.54,.60). No new geometry or
face masks are necessary. Roughness, metalness and normal inputs remain
unchanged, preserving the source worn surface character.

Independent reopened checks protect all 115 geometry/UV/skin/normal
fingerprints, rigs/rests/poses/transforms/visibility, all original packed
images and original material graphs. Exact R33 helmet/eagle FACE attribute
hashes and R20 trouser region hashes are checked too. Copied shader edits
are bounded to ornament albedo. Six material copies per finish are used;
every inherited nonmetal cloth node and all PBR maps remain unchanged.

Actual Cycles24 reviews use the exact R33 cameras and production lighting.
The four-panel gold-to-silver comparison reuses immutable R33 renders;
contact sheets only label/place rendered images and do not repaint pixels.
Visual review is still required before choosing default/variant game logic.

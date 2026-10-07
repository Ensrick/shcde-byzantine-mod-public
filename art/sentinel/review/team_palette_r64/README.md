# Sentinel: all eight native team colors R64

Author, 2026-10-07: "Excellent. I don't recall seeing all 8 of the game's team colors on him".
The "Excellent" approves the R63 white flower/diamonds and pale gold crosses.
Those approved finishes, the original other three patterns and current R39 idle
with R61 belt axe are retained.

The previous R62/R63 sheets used red/blue 3D review tints before lighting.
This round instead renders the neutral source and exact garment/shield tint
signals separately, then applies the native `Unlit/TeamColour` Gamma-space RGB
operation using the installed-game audit's `spriteLoader.defaultColours`.
No approximate player colors are chosen. Black is the native 0.435 multiplier.

Eight player-team entries: red, blue, orange, yellow, purple, black, cyan, green.
The source palette also contains the neutral/default index and duplicate black
entry; they are not extra player-team colors. Game settings still own the
owner-to-color remapping.

The field/garment masks come from stored `sprite_team` geometry attributes;
shield masks additionally exclude fixed artwork with the actual pattern shader's
alpha mask node. White/gold artwork, metal, straps, skin and non-team cloth are
excluded. All source poses and native candidates remain unchanged.
The bowstring uses a legacy non-node diffuse material. The mask pass temporarily
enables nodes and gives all fixed materials black emission, with an explicit
assertion for the string, then restores their original material mode.

Fifteen neutral/mask pairs yield 120 color/view/pattern proofs. Every tinted
image retains exact alpha and every zero-mask RGB pixel. `verification.json`
records the palette, shader equation, source hashes and checks. These are
offline native-shader previews, not game screenshots; filtering, terrain,
movement and installed-mask acceptance remain later game checks.

Reproduce with headless Blender 4.4 `-b -t 2 --python-exit-code 1 --python
render.py --`, then Python/Pillow/NumPy `compose.py`.
Media: `D:/CodexArtReviews/sentinel_team_palette_r64/`.
No geometry/material candidate revisions, animation changes, sprites or install.

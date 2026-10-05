# R37 darker ruddy red, both trims

Author requested a small darkening of R35's red finish. Multiply only the
existing eleven red-palette RGB inputs by 0.78 in linear space, roughly 11%
darker displayed midtones. Preserve alpha, original texture relief, metallic
and roughness inputs, gold/silver trims, cloth/team color, equipment, rigs,
pose and geometry. Both R35 source scenes stay unchanged.

Run `build.py`, `verify.py`, `render.py` through the headless Blender wrapper
sequentially, then run `compose.py` with bundled Python. Output lives on D:;
small recipes and hash receipts live here. Verification independently opens
each source and output, compares geometry/UV/skin/normals, poses/rest bones,
transforms/visibility, material bindings, packed source images and semantic
FACE masks. All shader graphs must match after undoing exactly the eleven
recorded RGB changes in memory. No game deployment or sprite changes.

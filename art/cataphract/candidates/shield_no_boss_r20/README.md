# Cataphract shield boss removal, R20

User request: remove the steel bump from the Chi-Rho and four-B cross only.
Source is the two exact R19 scene hashes in the manifest. Striped shields stay R18.

`build.py` preserves all source meshes, poses, rig transforms and original
materials. A private board copy uses a native Mask modifier for the central
boss and eight front boss rivets: 9 coordinate-connected islands, 281 vertices,
228 steel faces. Other steel fittings and all board/paint geometry remain.

First renders exposed the source's baked black circle under the boss. Two private
material copies repair that 64–80 mm radius only, borrowing adjacent albedo and
normal grain from the unchanged packed maps. The UV displacement comes from
barycentric interpolation at two physical surface points 145 mm apart. The
shader fades through a 16 mm smootherstep boundary. Original map bytes and all
original materials remain intact. This is a 3D shader edit, not painted sprites.

Run the Blender wrapper on `build.py`, `verify.py`, then `render.py`, each with a
distinct tag, one process at a time. Run `compose.py` with bundled Python/Pillow.
All scenes are in the ignored `_work` directory; recipes, receipts and review
images are versioned. Checks establish bounded static preservation only.
Author acceptance of R19 artwork does not imply acceptance of every action.

The no-boss variants are part of the Cataphract appearance set. Sprite export,
per-unit runtime selection and in-game acceptance remain pending.

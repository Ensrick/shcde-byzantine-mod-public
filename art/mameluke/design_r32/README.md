# R32 optional blue-grey steel study

Requested appearance variant of approved R31, awaiting author comparison.
Do not replace the approved default or export sprites until selected.

Run `probe.py`, `build.py`, `verify.py`, `render.py` sequentially using the
existing headless `art/varangian/gear/run_blender.ps1` wrapper. Then run
`compose.py` with bundled Python. Scenes, full-resolution real Cycles renders
and verified backup are on D:; manifest and receipts record exact hashes.
R31 remains immutable, with all earlier checkpoints preserved.

Steel albedo becomes cool blue-grey on rider lamellae, bracers/greaves,
horse armor, shield including raised eagle, nongold helmet/sabre regions,
mail and stirrups. Body/horse plate palettes use (.06,.08,.105) through
(.095,.125,.165) in linear RGB. Other steel keeps source luminance variation
with a (.64,.80,1) multiplier; ranges are explicit in `build.py`.

Original gold armor bindings are restored by their existing shader mask.
Helmet/sabre use the source blue:red ratio to exclude warm gold, and the
sabre's metallic map excludes its nonmetal grip. The shield is a full plate
recolor, including the decorative eagle, with its weathering still supplied
by original diffuse, normal and roughness maps. Original roughness,
metallic and normal connections are unchanged everywhere.

All changes use copied Blender materials. No source images or preview pixels
are recolored or painted. Cloth/team masks and gold trim remain intact;
every mesh, UV, skin weight, normal, pose, rest, transform and visibility flag
is protected by independent reopened checks. Exact original shader graphs
and packed texture data are retained. This is a static design review; no
animation changes, sprite export, desktop control or game launch.

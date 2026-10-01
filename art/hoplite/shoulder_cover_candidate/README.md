# Simple shoulder covers and softer buckle corners - 2026-10-01

Author keeps the restored original torso, declines the Quaternius Knight option,
and requests basic shoulder parts so the cuirass covers the shoulders and wraps
as a complete torso garment, plus a slightly rounder buckle. This supersedes the
narrow shoulder-strap proposal. Appearance verdict pending.

Frozen source: `../torso_restore_candidate/hoplite_original_torso_restored.blend`,
`0099b39`, SHA in `edit_contract.json`. Current original cuirass, cloth and rig are
preservation sources, not a quality benchmark. No guard/Quaternius donor import.

Two closed shoulder covers, each 594 vertices / 592 faces, curve from the actual
front armor over cloth shoulders to back armor. Existing `armor_leather` and
`armor_edge` materials are reused exactly. Narrow 60 mm ends anchor to actual
cuirass triangles; wider tops cover the shoulder with room beside the helmet mail.
Source triangle barycentric weights provide at most four bone influences.
Linear skinning follows the original Peasant garment; two fit modifiers conform
inner/outer shoulder surfaces to the evaluated original cloth. End rows are
excluded from conformation and retain their exact armor attachment weights.
Inner gap 5 mm, padding 6.5 mm. All fitting choices are proposed dimensions.

The original 88-vertex buckle frame is remapped through its verified source-to-
current affine transform. Original outer corner radius 7 mm becomes 15 mm;
inner radius 4 mm becomes 9 mm. Only 80 frame vertices change. Eight tongue/pin
vertices, placement, overall dimensions, topology, existing material and skin
weights are preserved. No new fasteners, shoulder straps, pose or gait changes.

Read-only source selection proof identifies 113 actual armor attachment faces /
211 vertices and the entire existing 86-face / 88-vertex buckle. Fresh audit
checks all other object/pose fingerprints exact, buckle scope, closed oriented
covers and normalized bone weights, source action hashes. It samples 65 poses:
all 16 run/walk and cyclic halfway samples, plus rest20 with keyed shield mount.
Armor endpoint distance stays at or below 5.001 mm on both sides. Fully fitted
middle cloth distances are 0.610-5.001 mm left, 0.117-5.001 mm right. Distance from
original triangle references includes sliding along cloth and is not clearance.
New shoulder versus helmet, shield board, shield band and rivet triangle pairs:
zero in these samples. Body/arm contacts remain (max pairs L 275/27; R 229/60),
including attachment/underlayer seams; these diagnostics are not an all-action or
continuous collision-free claim. Author inspection remains necessary.

Review: `../review/shoulder_cover_2026-10-01/`. Matched four-angle diagnostic
comparison/turnaround, enlarged buckle comparison, and fully equipped 16-phase
900 ms close/game runs. Cycles, atlas lighting, sleeve/helmet recipes and game team
tint; encoded GIF phases inspected. Original mesh and animation greenlights kept.
No full sprite atlas, game launch or install. Headless Blender 4.4, two threads,
BelowNormal: source with `build.py`, saved candidate with `audit.py`, `render.ps1`
modes selection/fit/run/game and `package.py`. Inputs and outputs are SHA recorded.

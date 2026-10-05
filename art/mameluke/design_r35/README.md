# R35 deep ruddy-red armor, gold and silver trim

Two additional design variants requested by the author. They inherit the
warm gold R33 and warm silver R34 assemblies, leaving all prior scenes intact.
Matching rider/horse plate armor, metal helmet and alternating crown steel,
shield plate and limb steel gain a deep russet/ruddy finish. Retained crown
ornaments and six eagle motifs keep their inherited gold or silver finish.
The saber blade, mail underlayer and stirrups stay their existing steel;
cloth, team colors and yellow/ivory embroidery remain unchanged.

Sequential reproduction: run `build.py`, `verify.py`, `render.py` using the
existing headless Blender wrapper, then bundled Python
`../design_r36/compose.py` for the combined six-variant package.
All large artifacts are on D:, with exact paths/SHA256s in the manifest
and verification/backup receipts. Builder/packager reject overwrites.

Rider and horse plate palette: linear RGB (.095,.023,.014) through
(.155,.04,.025). Helmet, shield and limb relief use (.12,.03,.019),
modulated by original luminance and wear. Existing roughness, metallic,
normal maps and metal highlights are retained. Limb tint selects original
metal map >.45, excluding original gold by brightness plus blue/red and
green/red classification; leather, studs and gilt bindings remain intact.

**Process hardening:** R34's gold-to-silver selector alone would also catch
new red plate metal, turning the intended red armor silver. Add green >.30*red
to that existing selection on copied torso/limb shaders. Existing gold has
more green than red steel; new red palette's green/red ratio is below .30.
This preserves silver ornaments while leaving the red plate finish visible.
No broad final-sprite color replacement or source bitmap edits are used.

Verification independently reopens both sources/candidates, protects all
115 mesh/UV/skin/normal fingerprints, rig/rest/pose/transforms/visibility,
73 packed images, exact crown/eagle/trouser FACE tags and all original
shader graphs. Copied shader edits are bounded to plate albedo and the
additional silver selection guard. Animation/sprites/game deployment are
outside this static design review. Actual Cycles24 matching review cameras
and production lighting are used for author inspection.

# Hoplite flower/border and crescent/star - 2026-10-01

Author approves the gold Chi-Rho round 2 with "Good work, this will do"
(`a67a16e`), then supplies two shield photographs partially hidden by a spatha.
Current candidates recreate the flower with its pale outlined border and the
upward-opening crescent with an eight-pointed star and dark navy border.
`flower_border/` and `crescent_star/` each contain their saved scene/manifest.
The approved Chi-Rho scene remains frozen. New appearance verdicts are pending.

References: user Downloads `10th-century-byzantine-galovo-spathion-and-shield-v0-9x3d98qfdohc1.webp`
and `5za306a5cri61.jpg`. Paths and exact SHA256 hashes are in `edit_contract.json`.
These are visual references only; photos are unchanged and not packed into the
model. The original publisher/license is not established here. Editable local
SVGs reconstruct visible forms, using symmetry for sword-obscured parts; this
does not claim an exact tracing of invisible details or historical authenticity.
No source photograph texture, sword, straps, fasteners or photographed lighting
is carried into the patterns.

`prepare.py` describes vectors in physical shield X/Z metres and converts them
to the verified inherited UV mapping, X=1.23u-.3075, Z=1.107v-.5535. It exports
SVG and a 1024px transparent paint image from the same polygons, using 4x
supersampling. Flower: four larger cardinal pointed petals and four shorter
diagonal petals, pale yellow paint with dark fine outlines. The crescent is two
intersecting circular arcs; its star alternates long cardinal/shorter diagonal
points. Motifs use equal physical X/Z scale. Borders follow the current oval
paint edge, with reference colors; the approved board's shape does not change.

Both scenes start independently from the approved plain model, `3b2dada`, SHA
`f17d6e84b4ca11e3836cd70d8b1ed469cd8e38ccb559bc8d7493b867cc3be132`.
Only slot 0 of `Byzantine_Left_Forearm_Shield` is replaced: 384 paint faces,
432 vertices. Existing boss remains over the flower center/crescent interior.
The exact original paint-face selection proof is reused with its source hash.
Fresh reopen audits verify unchanged geometry, UVs, weights, modifiers, mounts,
all other shield slots/material graphs, other objects, rig and finger channels.
Run/walk/rest hashes retained. Original unreferenced paint shader is omitted on
save; immutable plain source retains it. No new geometry or motion, so no new
collision test is warranted. Packed artwork bytes verified against source PNG.

Local rendering uses actual Cycles atlas helpers, current sleeve/helmet flags,
lights, rest phase 22 and team colors. Artwork alpha excludes both borders and
motifs from mask R; G shield/B spear assignments remain unchanged. Neutralization
uses the original field texture then restores paint colors. This local hook
must be used/promoted in eventual production rendering. No shared renderer,
production atlas, runtime, installation or game launch is changed here.

Review package: close red/blue, comparison with immutable plain/approved Chi-Rho,
full-figure front/quarter/side/back, native eight facings for both patterns and
native shield at 1x/4x nearest enlargement. Numerical interior nonteam-vs-team
pixel checks are in `pixel_check.json`; nonteam includes the boss/rim, so it is
not an isolated motif-only statistic. Visual review is recorded separately in
`inspection.json`; new patterns await author verdict. All previous motion and
look approvals remain valid.

Reproduce: bundled Python `prepare.py`, Blender 4.4 headless `build.py` then
`audit.py`, `render.ps1 -Pattern flower_border/crescent_star -Mode detail/turn/native`,
then bundled Python `package.py`. Blender uses two threads, Hidden/BelowNormal.
Receipt records candidate, artwork, vector, action, helper, frame and review
hashes. Before/plain and gold Chi-Rho review images are reused from the immutable
round 2 package at the exact same source pose/camera/lighting, hash verified.

Author approval: "excellent", 2026-10-01, source/review `e173da6`. Both flower/border
and crescent/star appearances accepted. Subsequent cross variants are separate.

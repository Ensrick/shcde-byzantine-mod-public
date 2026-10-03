# Missing four-disc cross, R24

The author noted the disk design was absent, 2026-10-03. The existing Hoplite
four-disc cross is added as another fixed-gold paint choice on both boss-free
kite shapes. R23's B-cross variants remain separate.

Source: exact `art/hoplite/shield_icon_candidate/patterns_round3/four_discs_cross.svg`,
SHA256 in `manifest.json`. It inherits the original Icon Bearer motif: four
28-sided discs, radius 58.8 mm. Disc shapes remain unchanged, translated only
to equal +/-118 mm square offsets around the raised cross centre. The 84 mm
cross width matches the Hoplite design; its arms reach the face perimeter.
The four discs' projected areas are checked against the complete original
polygons to reject cropping by the shield taper.

Preserve source board/boss mask, forearm mount, worn gold and team-field
materials, packed textures and all rider/horse geometry, pose and animation.
New paint uses barycentric donor UVs and corner-normal interpolation. Encoded
custom normals are checked within 0.25 degree of the interpolation; tiny clipped
fan triangles expose Blender's normal quantization, not a reason to alter the
approved board. Numbers are recorded in `saved_checks.json`.

Reproduce with headless Blender through `art/varangian/gear/run_blender.ps1`,
one job at a time: run R24 `build.py`, `render.py`, `finalize.py`. Compose actual
renders with Python/Pillow `compose.py`. R23 source scenes remain unchanged.

The finalizer adds two isolated `four_discs_gold` libraries, preserves the other
twelve entries and library bytes, and verifies all fourteen. Gold is non-team
paint; only the existing board materials receive team tint. This is static 3D
equipment verification, not complete animation, sprite export or game testing.

Review: `cross_bs_and_discs_r24.jpg` shows both designs on both shapes;
`four_discs_red_blue_r24.jpg` shows team colours. Author review pending.
Nothing installed; release/source credits remain in `../../shields/README.md`.

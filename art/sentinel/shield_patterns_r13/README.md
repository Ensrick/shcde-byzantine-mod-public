# Sentinel diamond ring R13

Request: "All look great except he diamonds ... about half that number of
diamonds, keep the pattern the same and make them bigger/fuller".
Record R12 crescent/white ring and both gold-bordered crosses approved; R12
24-diamond layout superseded. Current diamond revision alone awaits review.

Preserve the gold #e2cf74, ring-center radius .865 and starting angle +Y.
Reduce 24 to 12 equally spaced radial diamonds. Half lengths .100 radial and
.085 tangential replace .070/.046: 43% taller, 85% wider, 2.64x area per diamond.
The proportions are a local interpretation of "bigger/fuller", pending preview.
Use existing native polygon recipe; no raster/image regeneration.

Protected: all other accepted patterns, shield/rim/grip/cap/mount geometry,
original UVs, body/gear, pose/fingers, rig/actions and team face flags.
Base geometry is accepted R10 SHA256
78a6e4b95642d48ae519bd94e1667a0b503f2214ea8491e45a622698ab0d4044.
Appearance baseline is the exact R12 diamond candidate hash in layout.json.
The established 178-face, 122-vertex paint selection remains the only edit scope.

Rebuild: Python prepare.py; run.ps1 build.py -Extra diamond_ring; then review.py
and native.py with -Extra @('diamond_ring','red') and blue. run.ps1 audit.py
checks saved geometry/material/rig/pose preservation against R10. Each dressing
uses a fresh headless Blender process, 2 threads, BelowNormal, Cycles atlas path.
Python compose.py creates same-camera before/after and red/blue sheets, freezes
the seven-option registry and updates scoped approvals/current review.
Static paint review only; no animation, runtime/randomizer or sprite export.

Local lesson: keep the ring radius and orientation fixed while adjusting count
and individual rhombus diagonals separately; a wider tangential diagonal makes
the existing diamonds fuller without changing their radial arrangement.

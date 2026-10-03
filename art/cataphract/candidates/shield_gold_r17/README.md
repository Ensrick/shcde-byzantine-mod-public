# Cataphract golden-yellow stripe variants R17

Author request 2026-10-03: make versions of both approved striped patterns with
golden-yellow stripes. Interpretation: replace fixed white paint with fixed
golden-yellow paint; preserve team-colored background, wear, fittings and pattern
geometry. These are additional variants, not replacements for the white scenes.

Exact source hashes are asserted in build.py. R15 supplies the chevrons on the
current horse/rider assembly; R16 supplies continuous diagonal bands. The only
allowed edit is a private object-linked paint-material override. Its tint is
linear `(1.15, .78, .095, 1)`; it remains painted rather than metallic. Existing
texture nodes, roughness and normal/AO inputs are unchanged. Fixed yellow paint
has both object/material `team_colour=False`; the shield board remains True.

Run from the repository root, one headless Blender job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_gold_r17/build.py -Tag cat_r17_gold_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_gold_r17/verify.py -Tag cat_r17_gold_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_gold_r17/render.py -Tag cat_r17_gold_render
python art/cataphract/candidates/shield_gold_r17/compose.py
```

Saved-scenes are in `art/cataphract/review/shield_gold_r17/_work/` (ignored).
Reopening checks original mesh coordinates/topology, UVs, weights, rig pose/rest,
object states and original material nodes; the paint slot override is the sole
exception. New material graph is normalized back to white and compared exactly.
Matched shield renders use production Cycles hoplite-b lighting and the previous
shield camera. 60px proof is shield-only, not a completed unit sprite export.

Author review pending. This does not integrate runtime loadouts, export sprites,
certify full actions/cloth or change the installed unit. No downloaded assets added.

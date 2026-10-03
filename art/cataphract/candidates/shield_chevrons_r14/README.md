# Cataphract R14 — white chevrons on team-color shield

Author confirms `C:/Users/danjo/Downloads/arrow stripes.png` as the desired
pattern: **white chevrons over team color**. The existing tall tapered board
is retained; this is not approval of a new shield shape. Human image reference
SHA-256: `2af42a9a2a2dfe8e53e2d115d676a6ce4fdf3009eba2a09a3168b2f362c3f8d5`.
Reference image license/historical attribution is unknown; no image pixels
are incorporated into the asset. Chevrons are constructed in the 3D model.

Source is the visually approved R13 scene, SHA-256
`c2d1a91f4434cab17a59dfa7b37c84bfe45c278dd876e59842d86ca85d66cdf8`.
Only one new rigid child surface and private white-paint material are added.
Each white stripe is clipped against actual curved shield triangles, retaining
their interpolated UVs and the donor's worn AO/normal maps. No straight slab
bridges the curvature. Small paint-surface offset is 0.3 mm in board space.
The original shield texture, mounting matrix, rim, hardware and leather stay
exact. White has `team_colour=False`; the existing colored board stays marked
for team tint. Never classify this white child using the parent's object-wide
team tag. Future mask/export integration must preserve material-level distinction.

Saved checks preserve all 77 source meshes, 90 object states, 2 rigs and 66
material fingerprints. New white paint follows the board in eight rigid
facings, maximum board-local drift below 0.0003 mm. These are rigid attachment
and preservation checks, not complete action/cloth validation.

Production Cycles / `hoplite-b` render shows red/blue shields with existing
game tint convention, plus the mounted front view. This round intentionally
preserves the prior color response; deeper Hoplite-like team colors remain
another requested correction. Pattern visual review is pending; no export or
installation. Scene hash and all opened outputs are in review receipts.

## Reproduce

Headless Blender 4.4, one job at a time from the repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/tail_closure_r13/_work/cataphract_tail_closure_r13.blend -Script art/cataphract/candidates/shield_chevrons_r14/build.py -Tag cat_r14_shield_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/shield_chevrons_r14/_work/cataphract_shield_chevrons_r14.blend -Script art/cataphract/candidates/shield_chevrons_r14/verify.py -Tag cat_r14_shield_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/shield_chevrons_r14/_work/cataphract_shield_chevrons_r14.blend -Script art/cataphract/candidates/shield_chevrons_r14/render.py -Tag cat_r14_shield_render
python art/cataphract/candidates/shield_chevrons_r14/compose.py
```

Use bundled Python for composition if needed. `.blend` and individual render
frames are local derived outputs; recipe, receipts and review JPG are tracked.

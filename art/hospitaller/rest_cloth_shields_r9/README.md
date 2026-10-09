# Clothed Rest And Shields R9

X-ORDERS-03 remains OPEN. This is a static pose-specific garment/equipment
candidate, not a completed animation, simulation bake, sprite export or install.
The author's "Good" accepts the shown R8B wrist/sword/body rest only. The new
garment and alternate-shield appearance still need the author's verdict.

## Preserved Source

Exact R8B source: commit `5af721e97f`, scene SHA256
`2abc5d3d38818ac426a5468c1a38800726245a2eb4f4829230f9b0f5be32c950`.
No body pose, original fist/finger, sword size/orientation, rest rig, existing
action, source mesh, UV, material or packed image is changed. The original R6
mantle and cloak remain in the file. No arm faces are hidden or removed.

## Garment Fit

The standing-derived mantle was frozen at the torso but not fitted around the
new upper-arm positions. Actual selected right/left arm crossings were 267/254.
Moving only the coarse 377-point surface left contacts and was rejected.

The candidate uses a separate copy of the original smoothed surface, retaining
its interpolated UVs and material. Its 1425 surface vertices are fitted outward
to the actual posed skin; the original native thickness is retained. Local
feathered corrections include the collar/body rather than only the arms. The
maximum displacement is 0.447 review units; 480 surface points change. The final
mantle/body, mantle/helmet and both nonempty arm selections have no tested
surface intersections. This is a rest-only fit, with no new live physics.

The inherited back cloak is unchanged. Its old body-contact debt, the garment
layer seam, natural-motion drape and full action collisions remain separate
open work. Numerical separation alone does not approve the garment's shape.

## Four Shields

The exact R4 bank `bf0d5c47f5fc2f442f914c1386bbc735fe8784958689a1ed5e8e2e5abc22c4db`
supplies the two downloaded heaters, original Crusader kite and clean retained
Cataphract triangle. Boards use the existing R8 shield plane/front orientation;
the narrow kite shapes retain a ten-percent coverage lift. Local board stand-off
changes clear the fitted mantle without moving the palm or forearm strap.
Separate supports extend from those original mounts to the actual board back.
All source boards, original backs and paint maps remain preserved.

The shape selector accepts only these four identities and changes the complete
board/support visibility set. Invalid choices leave the selection unchanged.
Alternate donor-back strap comfort and motion contact coverage remain pending.
New heater licenses remain unresolved: private evaluation only, no release.

## Reproduction

Use Blender 5.2 headlessly with `--python-exit-code 1`. Every output folder is
fresh; no existing scene or Downloads output is overwritten.

1. `probe.py`: exact source inventory and arm failure reproduction.
2. `fit_mantle.py --surface-fit --body-fit --out .../mantle_c`: derived fit.
3. `shields.py --source .../mantle_c/rest_mantle_r9.blend --out .../shields_c`.
4. `audit.py --candidate .../shields_c/rest_cloth_shields_r9.blend --out .../audit_d`.
   `guard_check.py` separately compares all original constraint/IK settings.
5. `render.py --source .../shields_c/rest_cloth_shields_r9.blend --out .../views_c`.
6. `compose.py`: explicit views/before/palette/output/Downloads paths.
7. `test_record.py`, then `record.py --root ...`: receipt regressions/readback.

Native Cycles 32-sample lighting/cameras match R8. Paired coverage masks use the
extracted game's red RGB, not guessed colors. All four five-angle sheets and
matched right/rear before-after images are visually inspected. Downloads copies
are hash-verified. The saved candidate, exact checks, recipes and review hashes
are bound in `manifest.json`; no full-motion or in-game acceptance is inferred.

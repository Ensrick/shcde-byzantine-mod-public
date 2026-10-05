# Hoplite sleeve join R1 - 2026-10-05

State: **PROPOSED** (dig branch only). No author verdict yet, no sprites, nothing installed.

Author, 2026-10-05, on the R16 dig still: "He has a gap between the sleeves and the arms. The model
needs to be repaired."

## Cause (measured, not assumed)

Two separate garments cover the arm, with nothing between them:

| Piece | Mesh / material | Covers (rest, shoulder = 0, elbow = 1) |
|---|---|---|
| White tunic upper sleeve | `Male_Peasant_Body`, `Byzantine_Brown_Padded_Linen` | full ring to ~0.60, ragged hem to ~0.70 |
| Dark padded forearm sleeve | `Byzantine_Padded_Sleeve_L/R` (144 verts, solidify 3 mm, subsurf 1) | from ~0.81-0.85 down the forearm |

The band between (~2.4-2.9 cm along the arm, more where the hem is ragged) is bare arm skin in the
finished look (`buckle_metal_candidate`, no arm mask). The dig scenes mask covered arm skin (added in
R8), so there it is a see-through hole. Raised-arm poses expose it most. Tunic geometry and weights
are identical in both scenes (`diagnostics/fingerprint_arm_meshes.py`).

## Repair

`apply_sleeve_join.py` adds 4 loops above each padded sleeve's top boundary (16 verts per loop),
ending at 0.48 of the upper arm, under the tunic sleeve:

- Where the tunic exists in that direction the new surface sits 3.5 mm inside it (the tunic is the
  visible layer; on the right arm it dips inside the arm surface in places). Elsewhere it tapers from
  the old top radius toward the skin.
- Skin weights come from the 4 nearest tunic **sleeve** vertices (upperarm weight >= 0.6), so the
  two layers deform together. v2 took donors from any linen vertex, which pulled torso spine/clavicle
  weights into the sleeve and stretched it 13 cm toward the body in the R17 pose; v1 also hid tight
  spots inside the skin and opened again when the hem lifted. Both superseded (`out/superseded/`).
- UVs on the new faces continue each column's existing UV direction. Nothing else in the scene
  changes: the script asserts only the two sleeve meshes differ and the source file is untouched.

The R17 guard (`../actions/dig_r17/contact_guard_r17.py`) accepts these two meshes only if they match
`dig_branch_fingerprints.json` (sha256 `00e42c4d...e0ca`); every other skin must still match the
frozen R13 profile.

## Checks

`check_coverage.py` casts 456 rays per arm outward from the posed upper-arm axis (t = 0.50-0.95,
24 angles, 0.16 m) against the evaluated tunic linen + padded sleeve.

| Scene | Open rays L / R (through all equipment) | Sleeve outside tunic L / R |
|---|---|---|
| R16 original | 129 / 148 | 0 / 0 |
| R16 + join | 0 / 0 | 5 rays, max 5 mm / 0 |
| R17 pose + join | 0 / 0 | 1 ray, 1.8 mm / 4 rays, max 10 mm |

The R17 right-arm 10 mm spot faces down into the hands/forearm (inspected with
`diagnostics/render_ray_views.py`; occluded in the inspected views). Four standard views and arm-axis
close-ups were opened and inspected; the join reads as one continuous sleeve going under the tunic hem.

## Limits

- Applied to the **dig branch scene only** (`out/r16_sleeve_join.blend`, from R16). The finished look
  (`buckle_metal_candidate/hoplite_buckle_metal.blend`) and the installed sprites are unchanged. Its
  padded sleeves have different weights (no dig twist bone), so applying it there needs its own run
  and coverage check over the approved actions before any sprite export.
- Coverage is a ray test on one static pose per scene, not a full-motion or collision certificate.

## Files

- `apply_sleeve_join.py`: the repair. `blender -b IN.blend --python apply_sleeve_join.py -- OUT.blend REPORT.json`
- `check_coverage.py`: coverage / poke-through rays. `... --python check_coverage.py -- REPORT.json`
- `freeze_dig_prints.py`, `dig_branch_fingerprints.json`: frozen skin prints for the guard.
- `diagnostics/`: read-only inventory, radii, fingerprint, close-up and single-ray tools used to find the cause.

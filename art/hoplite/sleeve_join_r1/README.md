# Hoplite sleeve join R1 - model repair - 2026-10-05

State: **PROPOSED** model repair. No author verdict yet; no sprites rebuilt, nothing installed.

Author, 2026-10-05: "He has a gap between the sleeves and the arms. The model needs to be repaired", then
"The sleeve repair should be a model repair. I don't want a gap."

## Cause (measured)

Two separate garments cover the arm with nothing between them:

| Piece | Mesh / material | Covers (rest, shoulder = 0, elbow = 1) |
|---|---|---|
| White tunic upper sleeve | `Male_Peasant_Body`, `Byzantine_Brown_Padded_Linen` | full ring to ~0.60, ragged hem to ~0.70 |
| Dark padded forearm sleeve | `Byzantine_Padded_Sleeve_L/R` (144 verts, solidify 3 mm, subsurf 1) | from ~0.81-0.85 down the forearm |

The band between shows bare arm skin in the finished model and is see-through in the dig scenes (they
mask covered skin). It opens in every pose: the master model sweep below found open rays in all 626.

## Repair (`apply_sleeve_join.py`)

Adds 4 loops (16 verts each) above each padded sleeve's top edge, ending at 0.48 of the upper arm, under
the tunic sleeve. Where the tunic exists the new surface sits 3.5 mm inside it; elsewhere it tapers from
the old top radius toward the skin. Skin weights come from the 4 nearest tunic sleeve vertices (upperarm
weight >= 0.6), so both layers move together. UVs continue each column's existing direction. Only the two
sleeve meshes change (asserted); the source file is untouched. Output is deterministic: the same source
sleeve gives byte-identical sleeve data in every file.

## Where it is applied (`build_all.ps1`)

| File | Sleeve prints (L / R, sha256 prefix) |
|---|---|
| `model/hoplite_sleeve_join.blend` = master `buckle_metal_candidate/hoplite_buckle_metal.blend` + repair (in git) | 2437677a / 2f60c599 |
| The six installed shield-pattern scenes (`combat_game_ready_r6/inputs.json`), in `out/patterns/` (regenerable) | 2437677a / 2f60c599, identical |
| Dig branch `out/r16_sleeve_join.blend` (its sleeves carry the dig twist bone, so prints differ) | d70bb8a3 / d51186e5 |

The R5 smooth and R6 gold shield candidates and any later pattern scene need the same one-command
repair before export. Installed sprites are unchanged until a new export is approved.

## Checks

`check_model_sweep.py`: each arm aimed at 5 elevations x 5 headings x 3 twists x 3 elbow bends, plus every
2nd frame of every action stored in the master (walk, idle, spear thrust variants): 626 poses, 456 rays
per arm per pose against the evaluated tunic + sleeve.

| Master model | Open rays (no tunic or sleeve within 16 cm) | Poses with any opening |
|---|---|---|
| Before | 129,683 | 626 of 626 |
| After | 0 | 0 |

"Sleeve outside tunic" rays rose from 3,378 to 13,813, mostly with the arm hanging. Close-ups of the stored
walk and spear-thrust frames (`diagnostics/render_arm_poses.py`) show the sleeve running under the tunic
hem with no dark patches on the tunic; those rays meet the inside of the ragged hem. Dig branch (this
version): 0 open rays in the R16 pose and in all 12 R18 phases; the R18 'outside' rays (26-50 per arm,
up to 3 cm) are on the underside of the upper arm where the ragged hem stops short, inspected in close-ups.
R17's saved still used an earlier, superseded version of the join (also 0 open rays).

## Files

- `apply_sleeve_join.py`: the repair. `blender -b IN.blend --python apply_sleeve_join.py -- OUT.blend REPORT.json`
- `build_all.ps1`: rebuild all repaired files and print their sleeve prints (refuses to overwrite).
- `check_model_sweep.py`, `check_coverage.py`: model sweep; single-pose coverage / poke-through.
- `freeze_dig_prints.py`, `dig_branch_fingerprints.json`: frozen dig-branch prints for the dig guard.
- `diagnostics/`: read-only inventory, radii, fingerprint, close-up and single-ray tools.

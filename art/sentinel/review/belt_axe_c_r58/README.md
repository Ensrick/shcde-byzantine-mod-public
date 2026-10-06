# Sentinel R58 belt axe at position C: PROPOSED 2026-10-06

Author, 2026-10-06, choosing among the R52 positions A (48 deg), B (54 deg) and C (66 deg),
sent as `D:/CodexArtReviews/sentinel_belt_axe_r52/axe_positions_r52.jpg`: "Good, C".

## What it is

- **Carry:** R52's belt-held axe (head hooked over the belt, haft down the thigh, held by a
  cuirass triangle at the belt line so it moves with the belt) at 66 deg round the waist from
  front centre toward his right, beside the quiver, haft raked 12 deg; the 75% axe.
  `belt_axe_r52/sweep3_small.json`, key `66_12`; anchor in `anchor_c.json`.
- **Walk R48, right arm swings wider:** at C his free right arm hangs over the axe (sleeve and
  arm on the head and upper haft at every walk sample). The upper arm turns outward about the
  shoulder, 6-21 deg over the loop: the least clearing angle per sample (`abduct_scan.json`,
  4-18 deg) plus 2 deg, smoothed into a cyclic curve (`arm_curve.json`). Hand about 4-13 cm further
  out. Nothing else in the walk changes.
- **Hook swing:** where a stepping leg would pass through the haft, the axe swings on its belt
  hook the least that clears it (4-8 deg), eased over the neighbouring frames: the shots'
  step in and out only.
- Sprint keeps the belt axe hidden (author rule, `CURRENT_REVIEW.json` stowed_kit).

## Checks (`check.json`: 40 walk samples, 16 per other action; R27 shot in its own scene: `shot_inputs.json`)

| Action | Hard (arm, sleeve, cuirass, quiver, strap, shield) | Legs | Tunic | Walk arm/body |
|---|---|---|---|---|
| Walk R48 with the wider arm | 0 | 0 | 29-97 pairs per sample, the head's hook at the belt | 0 at all 40 samples |
| Alert idle R38, relaxed idle R39 | 0 | 0 | 0 | - |
| Level shot R27 | 0 | 0 after a 4-6 deg hook swing at 3 samples | haft on the skirt, 57-336 | - |
| Up shot R31 | 0 | 0 after 6 deg at 2 samples | haft on the skirt | - |
| Down shot R30 | 0 | 0 after 8 deg at 2 samples | haft on the skirt | - |

Tunic pairs are the haft lying on the skirt cloth, as with R52's first position (71-217).
Inspected: idle in five views, every walk sample in front, side and three-quarter, and the
level shot. Not done: baking the arm into the walk action, native save, sprites, install.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python r58.py -- measure
blender -b -t 2 --python-exit-code 1 --python r58.py -- abduct_scan
blender -b -t 2 --python-exit-code 1 --python r58.py -- curve
blender -b -t 2 --python-exit-code 1 --python r58.py -- check
blender -b -t 2 --python-exit-code 1 --python r58.py -- anchor
blender -b -t 2 --python-exit-code 1 --python r58.py -- render
blender -b -t 2 --python-exit-code 1 --python shot_c.py
py -3 compose.py
```
Media: `D:/CodexArtReviews/sentinel_belt_axe_c_r58/` (`media_audit.json`).

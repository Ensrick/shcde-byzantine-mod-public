# Sentinel R59 belt axe at C, 12 cm lower: PROPOSED 2026-10-06

Author, 2026-10-06, on R58: "Can we make the axe hanging lower on his belt in all animations?"

## What changed from R58

- **Lower:** the axe moves 12 cm down its own haft, so the head sits below the belt, hung
  from a short frog, instead of hooked over the top of it. Same place round the waist (C, 66
  deg, beside the quiver), same 12 deg rake, same cuirass anchor, same 75% axe.
  `compare.json` and `D:/CodexArtReviews/sentinel_belt_axe_low_r59/axe_height_r59.jpg` show
  the current, 6 cm and 12 cm heights; 6 cm barely showed, so 12 cm was used.
- **Walk arm swings out less:** with the head lower his right arm clears it with 0-8 deg
  (`abduct_scan.json`; R58 needed 4-18), so the walk's outward swing is now 2-11 deg
  (`arm_curve.json`; R58 6-21).
- **Hook swing** turns about the belt (the top of the frog), 2-8 deg where a stepping leg
  meets the haft (the shots only).
- **Celebration:** the approved R54 celebration now shows the belt axe too (it had none).

## Checks (`check.json`, `celebrate.json`, R27 shot in its own scene: `shot_inputs.json`)

| Action | Hard (arm, sleeve, cuirass, quiver, strap, shield) | Legs | Tunic |
|---|---|---|---|
| Walk R48 with the arm curve (40 samples) | 0, arm/body 0 | 0 | 0 |
| Alert idle R38, relaxed idle R39 | 0 | 0 | 0 |
| Level shot R27 (16 samples) | 0 | 0 after a 2-6 deg hook swing at 10 samples | haft on the skirt, up to 190 pairs |
| Up shot R31 / down shot R30 | 0 | 0 after 2-6 deg at 5 / 8 samples | up to 190 / 186 |
| Celebration R54 (12 phases) | 0 | 0 | 0 |

Inspected: idle before/after in three views, walk, level shot and celebration in front,
side and three-quarter views. Sprint, climb, dig and the deaths keep the belt axe hidden.
Not done: baking the arm into the walk action, native saves, sprites, install.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python r59.py -- compare
blender -b -t 2 --python-exit-code 1 --python r59.py -- abduct_scan
blender -b -t 2 --python-exit-code 1 --python r59.py -- curve
blender -b -t 2 --python-exit-code 1 --python r59.py -- check
blender -b -t 2 --python-exit-code 1 --python r59.py -- anchor
blender -b -t 2 --python-exit-code 1 --python r59.py -- render
blender -b -t 2 --python-exit-code 1 --python r59.py -- celebrate
blender -b -t 2 --python-exit-code 1 --python shot_low.py
py -3 compose.py
```
`r59.py` runs R58's commands (`belt_axe_c_r58/r58.py`) with the lowered holder and writes here.

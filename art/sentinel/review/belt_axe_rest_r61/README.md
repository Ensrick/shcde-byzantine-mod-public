# Sentinel R61 belt axe, head resting on the belt: 3D-APPROVED 2026-10-06

Author: "yes, that's good, next?" Receipt: [approval.json](approval.json).

Author, 2026-10-06, on R60: "There is now a large gap between the top of the axe and where it
should be resting on the belt".

## What changed from R60

- **Height:** R59 dropped the axe 12 cm below R58, which put the head under the belt band (the
  cuirass's lowest strap) with nothing holding it. The axe now sits 4 cm below R58, so the head
  rests at the belt band and the axe is still lower than the first C (R58), as asked on R58.
- **Closer to the belt:** moved 2 cm in toward the body (fixed in the belt anchor's frame), the
  most before the head meets the quiver strap and the armour edge (`belt_rest_scan.json`: at 3 cm
  and more the quiver strap and then the cuirass are hit; the haft stays 7-9 cm out from the tunic
  because the strap and the armour stand out that far at this spot).
- **Skirt lean kept (R60):** where the skirt or a leg would pass into the haft it leans outward,
  the least that clears it; it now turns about a point near the top of the axe (0.45 m up the
  haft, as in R60). A pivot lower in the head tipped the head's top into the quiver strap on the
  shot's step in and out.
- **Walk arm:** the head at belt height is nearer his swinging arm again: the walk's right arm
  swings out 6-14 deg (least clearing angle 2-12 deg plus 2, smoothed; R58 6-21, R59 2-11).
- A leather frog (loop round the haft and a strap to the belt) at R59's height was tried in a
  close-up and not used: the strap hides behind the head, so it still read as a gap.

## Checks (`check.json`, `celebrate.json`, R27 shot in its own scene: `shot_inputs.json`)

| Action | Hard (arm, sleeve, cuirass, quiver, strap, shield) | Legs and skirt | Lean |
|---|---|---|---|
| Walk R48 with the arm curve (40 samples) | 0, arm/body 0 | 0 | none |
| Alert idle R38, relaxed idle R39 | 0 | 0 | 1 deg (resting against the skirt) |
| Level shot R27 (16 samples; render 51 frames) | 0 | 0 | 8-17 deg (render 7-18) |
| Up shot R31 / superseded down shot R30 | 0 | 0 | 8-17 / 1-18 deg |
| Celebration R54 (12 phases) | 0 | 0 | 1 deg at phases 1-3 |
| Approved down shot R31 (16 samples, `check_down_r31.json`) | 0 | 0 | 1-17 deg |

Inspected: before/after close-ups at the belt (front, three-quarter), the level shot frame by
frame, walk and celebration. Not done: baking the walk arm into the action, native saves,
sprites, install.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python belt_rest_scan.py
blender -b -t 2 --python-exit-code 1 --python r61.py -- abduct_scan
blender -b -t 2 --python-exit-code 1 --python r61.py -- curve
blender -b -t 2 --python-exit-code 1 --python r61.py -- anchor
blender -b -t 2 --python-exit-code 1 --python r61.py -- check
blender -b -t 2 --python-exit-code 1 --python r61.py -- render
blender -b -t 2 --python-exit-code 1 --python r61.py -- celebrate
blender -b -t 2 --python-exit-code 1 --python shot_r61.py
blender -b -t 2 --python-exit-code 1 --python closeup.py
blender -b -t 2 --python-exit-code 1 --python check_down_r31.py
py -3 compose.py
```
`r61.py` runs R60's commands (`belt_axe_angle_r60/r60.py`) with the new height and shift.

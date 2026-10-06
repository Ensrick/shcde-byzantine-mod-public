# Sentinel R60 belt axe angled by the skirt: PROPOSED 2026-10-06

Author, 2026-10-06, on R59: "That's a good victory animation. The axe sometimes clips into the
skirt instead of resting on it. can you make the shaft at more of an angle".

## What it is

R59's hang (C, 12 cm lower, head below the belt), unchanged where nothing touches it. Where
the skirt or a leg would pass into the haft, the axe leans outward on its frog at the belt
(about the belt line), the least whole degree that clears them, smoothed over neighbouring
frames. It lies against the skirt at the angle the skirt gives it: 6-18 deg in the level shot,
and the same rule in the up and down shots. Walk, idles and celebration need no lean.

Tried first and rejected (`rest_scan.json`, `shift_scan.json`, `rejected_fixed_lean/`): a fixed
6 deg outward lean with the axe moved 5 cm in to sit on the skirt when standing. Moved in, the
head met the quiver strap through the walk (2,528-5,072 pairs); left out, the leaning haft met
the walking arm (6,568 pairs at 0 cm). A free-direction push (first R60 render) flicked forward
and back between frames, so the lean is outward only.

## Checks (`check.json`, `celebrate.json`, R27 shot in its own scene: `shot_inputs.json`)

| Action | Hard (arm, sleeve, cuirass, quiver, strap, shield) | Legs and skirt | Lean |
|---|---|---|---|
| Walk R48 (R59's arm swing, 2-11 deg) | 0, arm/body 0 | 0 | none |
| Alert idle R38, relaxed idle R39 | 0 | 0 | none |
| Level shot R27 (16 samples; render: 51 frames) | 0 | 0 | 6-17 deg (render 6-18) |
| Up shot R31 / down shot R30 | 0 | 0 | 6-17 / 1-18 deg |
| Celebration R54 (12 phases) | 0 | 0 | none |

Inspected: the level shot frame by frame in three views (the lean changes smoothly), before /
after on the frames where R59 went into the skirt, walk and celebration. Not done: baking the
walk arm into the action, native saves, sprites, install.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python r60.py -- tilt_scan
blender -b -t 2 --python-exit-code 1 --python r60.py -- rest_scan
blender -b -t 2 --python-exit-code 1 --python r60.py -- shift_scan
blender -b -t 2 --python-exit-code 1 --python r60.py -- abduct_scan
blender -b -t 2 --python-exit-code 1 --python r60.py -- curve
blender -b -t 2 --python-exit-code 1 --python r60.py -- anchor
blender -b -t 2 --python-exit-code 1 --python r60.py -- check
blender -b -t 2 --python-exit-code 1 --python r60.py -- render
blender -b -t 2 --python-exit-code 1 --python r60.py -- celebrate
blender -b -t 2 --python-exit-code 1 --python shot_r60.py
py -3 compose.py
```
`r60.py` runs R58/R59's commands with R59's hang and the skirt lean, writing here.

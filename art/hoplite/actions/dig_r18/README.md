# R18 dig stroke: shove in and lift the mud - 2026-10-05

State: **PROPOSED**. Game phases 2-13 of the 15-phase dig slot. Phase 1 (recover from the throw) and
14-15 (throw) are not authored yet. No author verdict, no sprites, nothing installed.

Author, 2026-10-05, on R17: "The setup is looking better but I need his feet arranged so that the right
foot is back, he must bend his knees and torso to dig", then "lean forward and bend knees, shove the
shovel in and lift up the mud". Built on the sleeve-repaired dig scene (`../../sleeve_join_r1/`).

## Ready pose (phase 2), `ready.json`

| Measure | R17 | R18 ready |
|---|---|---|
| Stance | feet side by side | right foot 52 cm behind the left, 20 cm apart |
| Knees (bend) | - | left 58 deg, right 71 deg |
| Torso lean | 46.6 deg | 52.5 deg |
| Right elbow vs shoulder | -2.4 cm | -4.5 cm |
| Left elbow vs shoulder line | +0.5 cm out | +2.9 cm out |

Blade on the ground 44 cm ahead of the left foot. Both grasps locked relative to the shovel exactly as
R14/R16/R17. Found by `fit_start.py` (seed 1832, 12000 iterations) from the valid R17 pose, with stance,
knee, lean and joint-margin terms (hips/spine 6 deg and pelvis travel inside their sealed bounds, so the
stroke has room).

## Stroke (`build_motion.py` -> `motion.json`, 45 samples at 40 fps, 4 per 100 ms game phase)

| Phase | What happens | Blade tip height | Lean | Knees L/R |
|---|---|---|---|---|
| 2 | ready | 0 | 52.5 | 58/71 |
| 3-4 | small wind-up | +3 / +6 cm | 50 | 50/67 |
| 5-8 | shove: body sinks along the shaft, back heel lifts to 14 deg | 0 -> -12.5 cm (in the soil) | 55 | 84/99 |
| 9 | pry: torso starts back | -2 cm | 49 | 75/94 |
| 10-13 | lift: torso rises, knees extend, mud on the blade from 10 | +8 -> +33 cm | 35 | 38/67 |

The blade enters at phase 6, where the game plays the dig sound. The shovel rides rigidly with the chest:
the accepted left grasp leaves the left forearm at its twist limit, so the arm has no slack for the shovel
to move relative to the chest (an arm re-solving version failed within 2-3 cm of shovel motion; kept as
`out/search/build_motion_arm_ik.py.bak.v1`). All torso pitch is about the shovel's horizontal axis: a
spine bend rolled the shovel on its shaft and the guard refused the left palm (its accepted support margin
is 1.3 mm). The back foot pivots on its toe tip because the ball bones are protected. Timing is linear
inside each phase and every sample is pre-checked against the guard's 120 deg/s joint-speed limit.

## Gates (all 45 samples pass in Blender, `apply_motion.py`)

Frozen profile and skins (padded sleeves = frozen sleeve join prints), native anatomy including joint
speed against the previous sample, Blender vs numerical FK (max 1.2e-6), actual palm/shaft contacts (left
palm facing 0.855, support -1.3 mm; right 0.986, -15.4 mm, constant), both grasps relative to the shovel
(max 2.1e-6). Sleeve coverage over all 12 phases: 0 open rays per arm. `motion_checks.json` has every sample.

Reviewed: `out/sheet_{side,front34,game}.png`, `out/dig_{side,front34,game}.gif` (10 fps), `out/key_side.png`.

## Limits

- Phases 1 and 14-15 missing; the stock loop also plays backwards for filling (not reviewed).
- Arms are fixed relative to the chest through the stroke; the lift is a body lift, not an arm lever.
- The mud is the R13 soil lump object, shown from phase 10; no clods or ground deformation.
- One review camera set; no sprite export. Builds on untracked R11/R13/R14/R16 inputs (see DIG_CURRENT.json).

## Reproduce (from `art/hoplite/actions/dig_r18`)

```powershell
$py = 'C:\Program Files\Blender Foundation\Blender 4.4\4.4\python\bin\python.exe'
& $py fit_start.py 1832 12000          # writes ready_seed1832.json / ready_fk_seed1832.json (= ready.json / ready_fk.json)
& $py build_motion.py ready.json motion.json
..\dig_r17\run_blender.ps1 -Script apply_motion.py -Blend ..\..\sleeve_join_r1\out\r16_sleeve_join.blend -Log out\apply_motion.log -ScriptArgs motion.json,out
```

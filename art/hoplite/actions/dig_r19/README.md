# R19 dig stroke: blade beside the left foot, inside the stance - 2026-10-05

State: **PROPOSED**. Game phases 2-13. Phases 1 and 14-15 not authored. No verdict, sprites or install.

Author, 2026-10-05, on R18: "The spot where he's digging is a bit odd, have him shoving the shovel into the
ground next to his left foot on the inside of his stance", then "You'll have to adjust the animation to fit".

## Result

| Measure | R18 | R19 |
|---|---|---|
| Blade entry vs left ankle | 44 cm ahead, 11 cm outside | 18 cm ahead (by the toes), 19.5 cm inside |
| Blade vs boots (sampled blade face vs leg/foot capsules) | not checked | >= 2 cm every sample (7 cm at ready) |
| Shaft angle at ready | ~55 deg | ~79 deg (near-vertical spade stance) |
| Stance | right foot 52 cm back | right foot 35 cm back, 34 cm apart; knees 45/64 deg |
| Shove depth | 12.5 cm | 10.2 cm |
| Mud lift at phase 13 | 33 cm above ground | 6 cm above ground |

Stroke: wind-up (3-4), shove 5-8 (hips bend 5 deg further, knees take the rest, back heel lifts 14 deg),
pry and lift 9-13 (legs rise, torso straightens 12 deg, hips/torso turn 7 deg and slide 5 cm toward the
middle of the stance so the blade does not swing into the left boot). 45 samples pass every Blender guard
(`motion_checks.json`), and `clearance.py` checks the blade against the legs in the fitter and builder.

## Why the lift is small (measured, not assumed)

- With the blade by the feet, straightening the torso swings the blade sideways (toward the left boot), not up.
- The arms cannot lift: with the accepted left underhand grasp the left forearm sits near its twist limit in
  every valid pose (-69 to -75 of 75 deg); the solver finds no left-arm solution for even 1 cm of shovel
  motion relative to the chest. A search requiring 4 cm of arm room found none.
- So the lift is legs only, capped by the guard's 120 deg/s joint speed over the 100 ms phases: knee speed
  binds at every lift amplitude above 0.6 of the authored keys (`out/search/` logs). Re-timing the shove to
  4-7 and lifting over 8-13 did not raise it.

Options for the author: let the lift continue through the throw (14-15); allow faster leg motion than the
guard's 120 deg/s (a conservative profile from R10, not anatomy); or loosen the left grasp so the arms help.

## Files

`fit_start.py` (ready search, start file arg, blade-spot and arm-room terms), `clearance.py` + `blade_points.json`
+ `dump_blade.py`, `build_motion.py` (scaled keys with heel, hip slide and turn; `fit` picks the largest stroke
that passes), `apply_motion.py`. Selected: ready seed 1924, scales wind 0.6 / shove 1.0 / lift 0.6.

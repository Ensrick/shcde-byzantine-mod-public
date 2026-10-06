# R20 dig: arms drive the shove (in progress) - 2026-10-05

State: **BLOCKED on an author decision** (anatomy limits). No candidate yet.

Author on R19: "His arm is in his chest. He's bending the wrong way. He needs to lean forward instead of
bending to the side." "He also needs to use his arms to shove the shovel in the ground with less body
movement than the arms. At the fully extended portion of the animation he should have his right elbow
pointed out and up in the air with his forearm and bicep at a very small angle. Left arm gripping from under
with his elbow close to his left side." "His arms just don't even really move."

## Findings

- **Arm in chest:** the R11 arm solver tested only the forearm against the torso. With the upper arm tested
  too (`arm_r20.py`), the left arm of EVERY earlier pose (R16, R17, R18, R19) is invalid: it passes into the chest.
- **Side bend:** R17-R19 "lean" was the torso's tilt from vertical in any direction. `fit_key.py` now measures
  forward lean and side bend separately in the hips' frame.
- **Arms frozen:** R18/R19 moved the shovel rigidly with the chest because no left-arm solution existed for
  even 1 cm of motion relative to the chest.
- **Root cause** (`scan_left_tuck.py`, `out/scan_left_tuck.json`): for 9 forward-leaning bodies x 18 grip
  placements x 52 shaft directions, the accepted left underhand grasp is valid in only 0-3 cases per body,
  never with the elbow within 14 cm of the tucked position, and always with forearm twist (-60 to -75 of 75)
  and wrist side-bend (11-15 of 15 deg) at their limits.

The frozen R13 profile limits vs AAOS normal ranges (https://goniometer.io/range-of-motion):

| Joint | R13 profile | AAOS normal |
|---|---|---|
| Elbow flexion | 125 deg | 150 deg |
| Wrist side bend (radial / ulnar) | 15 / 15 deg | 20 / 30 deg |
| Wrist flexion / extension | 45 / 45 deg | 80 / 70 deg |
| Forearm roll (supination) | 80 deg total | 80 deg |
| Joint speed | 120 deg/s | (not a range-of-motion limit) |

The tucked-elbow underhand hold needs ulnar deviation and elbow flexion beyond the profile. Changing the
profile is the author's call (it was frozen after his R9 wrist rejection).

## Files

`arm_r20.py` (author arm cost, right elbow may rise, upper-arm torso test), `fit_key.py` (posture metrics,
score), `fit_key_leftfirst.py` (left-arm-first construction), `scan_left_tuck.py` (feasibility scan).
CMU reference: `../dig_ref_cmu/`.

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

## Primed key v11 (2026-10-06), from p7

Author, after p8-p10: "Undo what you just did and go back and follow my instructions"; "I asked for the
shovel to be out front which requires a change in orientation too"; left hand photo: "you're bending the
wrist around the wrong way".

Findings (measured in `ik_key.py`, not proposals):
- The master rig's rest wrist is folded about 118 deg (wrist ring and hand bone head at the same point, the
  fist lying back along the forearm). "Wrist bend vs rest" in p1-p10 reports therefore said nothing about
  the real wrist posture.
- p1-p10 moved half the hand twist into the forearm the long way round whenever it exceeded 180 deg (p7
  left: 112 deg left in the wrist). Fixed for `wrist_solver` runs (shortest twist); old params unchanged.
- New anatomical wrist measure: fingers = wrist to middle knuckle, radial = pinky to index knuckle; forearm
  rotation from the elbow hinge (neutral palm perpendicular to the arm plane, supination toward the
  shoulder side); extension = fingers toward the back of the hand.
- With the elbow at his side, a palm-up left grip with the thumb toward the blade needs the shaft running
  about 45-50 deg left of his chest; the right elbow out to the side needs it nearly straight ahead. v11
  searches both arms together and settles near 40 deg.

v11 (`key_primed_v11.json`, `left_fk`): left arm posed first (upper arm 50 deg forward, forearm level,
supination 95, wrist extension 48, ulnar 25); the shovel line follows the left fist; right hand on that line
at his right chest (19 cm ahead of the shoulder), elbow 15 cm out at shoulder height, wrist sup 29 / ext 15 /
ulnar 30 (at the limit). Torso turned 18 deg (p7 35); shaft heading 23 deg left of straight ahead, pitch 40;
blade 16 cm left of centre, 39 cm up. Left arm vs cuirass: 194 crossing pairs, mostly at the shoulder
(p7 36): not yet inspected for visible penetration.

Tools: `plan_primed.py` (numeric reach plan), `sweep_primed.py` (scan-mode sweeps of `ik_key.py`).
State: PROPOSED primed key pose; no motion, sprites or install.

## Primed key v12 (2026-10-06)

Author on v11: "Is this really what you think those pictures display? Raise his right elbow more, have him
looking down at the head of the shovel." Reference: the worker photo (images2), right elbow raised up and
back, top hand by the head, head bent to the blade.

Findings (measured):
- Right elbow up needs the right hand close to the right shoulder (upper arm and forearm 24 cm each). A
  feasibility map (`right_scan`) found up-and-out elbows only for hands within 14 cm ahead of the shoulder.
- With the right elbow up, the left-first search found no shaft line: the left palm-up grip and the right
  raised elbow want different shaft headings. `joint_shaft` searches the shaft line (right hand position,
  heading, pitch, hand gap) against both arms at once; 3-58 lines pass depending on limits.

v12 (`key_primed_v12.json`): right hand 12 cm above and 10 cm ahead of the right shoulder joint, 6 cm out;
right elbow 10 cm up, 21 cm back, 10 cm out (shoulder shrugged 20 deg, back 8); right wrist rotation -22,
extension 16, ulnar 31. Left: forearm rotation 73 (palm up), wrist bent back 49 (capped at 52), ulnar 6.
Shaft 30 deg left of straight ahead, pitch 40; blade 15 cm left of centre, 37 cm up. Head and neck turned
down toward the blade (55 percent, max 32 deg; eyes do the rest). Hands touch only the shaft, except the
left hand pressing into its own sleeve cuff (411 overlapping face pairs); the shaft passes closer to his
chest than v11.
State: PROPOSED primed key pose; no motion, sprites or install.

## Primed key v13 (2026-10-06)

Author on v12: "The left arm looks funky. The position of the left hand should support the mid to lower
section of the shovel from an underhand position." v13 (`key_primed_v13.json`): same right arm and head as
v12; left grip moved from 0.42 to 0.78 m down the 1.3 m shovel (wood ends at 0.98), elbow hanging by his
side, forearm reaching forward and down under the shaft, palm up (rotation 93, wrist bent back 26, ulnar 26).
The left hand no longer presses into its sleeve (hand overlaps: shaft only). Left grips between 0.64 and
0.72 m found no valid arm pair in the searched lines.
State: PROPOSED primed key pose; no motion, sprites or install.

## Primed key v14 (2026-10-06)

Author on v13: right hand and the shovel top tucked too close to his head and body, so the right elbow
stretches back through the shield; lower the shovel a bit. Measured: v13 right sleeve and arm overlap the
back shield (254 / 206 face pairs). New in `ik_key.py`: the back shield is placed before the arm searches and
both right-arm searches reject arm points closer than 6 cm to it (`shield_clearance_m`); the shaft search
rejects right hands closer than 15 cm to the shoulder joint or 5 cm to the cuirass. Lowering the right hand
(0-9 cm above the shoulder joint) left only placements with the forearm turned palm-up 80 deg on a palm-down
grip, or with the hand sunk into the shoulder (v14 trial: hand overlaps sleeve, shoulder cover and body).
v14 (`key_primed_v14.json`) moves the right hand 9 cm further forward and 6 cm further out at about the v13
height instead: elbow 7 cm up, 20 cm out, 9 cm back; right wrist rotation -20, flexion 11, ulnar 34 (over the
30 deg typical range). Arm-shield overlaps: 0. Shaft 40 deg left of straight ahead, pitch 40; left grip 0.78 m
down, palm up.
State: PROPOSED primed key pose; no motion, sprites or install.

## Dig stroke v1 (2026-10-07), from the approved primed pose

Author: "We've got a great starting position, now you may need to bend him over some to have the shovel hit
the ground and dig soil ... make sure we can roll it back to this point." Rollback: git tag
`hoplite-dig-primed-v14` (commit 6e98a28b); `key_primed_v14.json` is unchanged and re-runs to the same elbow
positions with the current `ik_key.py` (checked, 0.1 mm).

Keys (all `ik_key.py`, joint shaft search, same planted feet):
- `key_contact_v1.json` (c1): torso bent ~45 deg, knees bent, blade tip fixed 5 cm into the ground; shaft
  pitch 60; right hand on top pushing down, elbow out; left hand slid up the shaft to 0.42 m; right hand kept
  22 cm from the head (`hand_head_clear`, new).
- `key_lift_v1.json` (l1): torso partly up, blade 32 cm up with soil, shaft pitch 20; right hand pressed down
  by his right hip, left hand under the shaft at 0.66 m lifting (palm up, rotation 93). Right wrist
  extension 53 / radial 20 (at the limit); right hand overlaps its sleeve cuff and grazes the shield edge.

`stroke.py` + `dump_key.py`, `stroke_v1.json`: 10 fps frames, primed 0, blade in 3, pry 4, lift 7, hold 8,
back to primed 11 (loop). Per frame: bone poses blended (smoothstep), blade tip on a straight line, legs
re-solved to the planted ankles, both hands re-pinned to the shaft (0.0 mm error every frame, no overreach).
Soil appears at the pry and vanishes on the way back (the throw is not authored).
State: PROPOSED first stroke; no sprites or install.

Author verdict on stroke v1, 2026-10-07: "We're not going to use this animation, it's not good." REJECTED. The primed pose v14 stays approved. Hand-off: ../../CODEX_HANDOFF_2026-10-07.md.

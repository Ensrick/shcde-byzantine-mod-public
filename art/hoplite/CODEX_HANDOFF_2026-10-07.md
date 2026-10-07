# Hoplite: hand-off to Codex, 2026-10-07

## Start here

The author is handing the Hoplite from Claude to Codex ("prepare a hand-off to ChatGPT Codex. It's usage
reset."). Claude worked on the Hoplite dig and the sleeve repair from 2026-10-05 to 2026-10-07 (R17-R20).

Work in the shared main checkout; other sessions keep uncommitted work in it. Stage and commit by pathspec
only, never `git add -A`; edit shared ledgers (WORK_LOG.md, APPROVALS.md, DESIGN.md, ISSUES.md) row by row
and commit them by the blob method when others have uncommitted changes there (CONVENTIONS.md section 1).
Headless Blender only; do not launch the game or control the desktop. The author directs in plain words and
wants results with images/GIFs and a 2-3 sentence status, no numbers or internals in chat, reported only
when a round is done.

Read root `AGENTS.md`, `art/AGENTS.md`, `art/ART_PROCESS.md`, then this file, `actions/dig_r20/README.md`
and `sleeve_join_r1/README.md`. `actions/DIG_CURRENT.json` points here.

## State at hand-off

| Item | State | Where |
|---|---|---|
| Installed dig/fill in game | B4, approved in game 2026-09-30 ("Last I checked moat filling/digging was good"); untouched by R17-R20 | APPROVALS.md, `actions/b4_dig/` |
| Sleeve/arm gap | Model repair done: master model, the six installed pattern scenes and the dig branch (`sleeve_join_r1/build_all.ps1`); 626 arm poses and stored actions swept, open rays 129,683 -> 0. Not re-exported or installed; no separate author verdict | `sleeve_join_r1/` |
| Dig PRIMED key pose (blade raised, before the shove) | **Author approved as the starting position**, 2026-10-07: "We've got a great starting position" | tag `hoplite-dig-primed-v14` (commit 6e98a28b); `actions/dig_r20/key_primed_v14.json`; evidence `review/dig_primed_r20_v14_2026-10-07/` |
| Dig stroke v1 (shove in, pry, lift soil, back) | **REJECTED. The animation does not work.** Author, 2026-10-07: "We're not going to use this animation, it's not good." | `actions/dig_r20/stroke_v1.json`, `key_contact_v1.json`, `key_lift_v1.json`, GIF `review/dig_primed_r20_v14_2026-10-07/REJECTED_stroke_v1_quad.gif` |
| R13-R19 dig candidates | Superseded; never approved | `actions/dig_r1x/` READMEs |

Nothing from R17-R20 was exported to sprites or installed. Do not build on stroke v1 or its contact/lift keys
as accepted motion. The primed pose is the only approved dig artefact from this period.

### The approved primed pose (v14)

He stands with feet wide, torso leaning about 24 deg and turned 20 deg to his right, head bent to look at the
shovel head. Right hand at the top of the shaft, 13 cm above and 19 cm ahead of the right shoulder joint and
12 cm out; right elbow up and out (7 cm up, 20 cm out, 9 cm back), right shoulder shrugged 20 deg and back
8 deg. Left hand underhand, palm up, on the lower shaft (0.78 m down the 1.3 m shovel; the wood ends at 0.98),
left elbow hanging by his side, forearm reaching forward and down, wrist bent back. Shaft about 40 deg left of
straight ahead, pitch 40; blade tip 20 cm left of centre, 38 cm above the ground, between his legs nearer
the left foot. Arms clear of the back shield (0 overlapping faces; v13 went through it).

Known compromise the author has not commented on: right wrist ulnar deviation 34 deg (typical range 30).

Reproduce (deterministic; re-run 2026-10-07 matched to 0.1 mm):

```
cd art/hoplite/actions/dig_r20
blender -b ../../sleeve_join_r1/model/hoplite_sleeve_join.blend --factory-startup -t 2 --python ik_key.py -- key_primed_v14.json out/key p14
blender -b out/key/p14.blend --factory-startup -t 2 --python prod_render.py -- out/key/prod p14 0.0 -0.35 0.8
```

`out/` is git-ignored; the first command writes the posed scene `out/key/p14.blend`, review views, hand
close-ups and `p14_report.json`; the second renders the production look (sleeves, team colour, helmet).

## Author direction on the dig, in order (verbatim, 2026-10-05 to 2026-10-07)

- "He also needs to use his arms to shove the shovel in the ground with less body movement than the arms. At
  the fully extended portion of the animation he should have his right elbow pointed out and up in the air
  with his forearm and bicep at a very small angle. Left arm gripping from under with his elbow close to his
  left side"
- "When a human being holds a shovel to dig they hold it below the torso at an angle with the ground, not
  vertical like an auger." "The thumb of both hands should be on the shovel side of the shaft, The left arm's
  forearm should be up." (Downloads references: `13HS-35-13_Bup1.jpg` line drawing, `images2.jpg` worker,
  the isometric digger without the foot on the blade, `stock-photo-boy-digging...jpg`.)
- "Let's start with the primed position before he touches the shovel to the ground where his right elbow is
  sticking out and up ... have him stand up a little more straight with his feet wide"
- "right shoulder back, elbow up bring the end in his right hand up and a bit further away from his body";
  "Keep the shovel inward move his hands closer to his right-side. Bring the left hand lower on the shaft";
  "The head of the shovel should be at about that angle but between his legs closer to his left foot"
- Left-hand photo (`hand-gripping-in-natural-gesture-...-3DH022H.jpg`): "this is the posture for the left
  hand, you're bending the wrist around the wrong way."
- "I asked for the shovel to be out front which requires a change in orientation too so that it fits a
  natural position."
- On v11: "Is this really what you think those pictures display? Raise his right elbow more, have him looking
  down at the head of the shovel."
- On v12: "Finally, we're getting somewhere. The left arm looks funky. The position of the left hand should
  support the mid to lower section of the shovel from an underhand position"
- On v13: "Wow! You actually did it! Only a small issue remains the top of the shovel and consequently his
  right hand and arm are tucked in too close to his head and body causing the elbow to stretch all the way
  back and through his shield. ... In reality his elbow probably would strike the shield if he wasn't careful"
- On v14: "We've got a great starting position, now you may need to bend him over some to have the shovel hit
  the ground and dig soil. Just give it a go ... make sure we can roll it back to this point"
- On stroke v1: "We're not going to use this animation, it's not good."

## Why stroke v1 does not work (observed in its renders)

- It is three posed keys (primed, blade in, soil lifted) blended frame to frame. There is no weight shift,
  anticipation or follow-through; the pry is a frozen hold; the throw and recovery are missing, so the soil
  simply disappears on the way back.
- The left hand slides 36 cm up the shaft during the shove (0.78 -> 0.42 m) to stay within reach.
- At contact the shaft is about 60 deg (the author dislikes a near-vertical shovel), the right hand sits by
  his face and the head is bent low.
- In the lift the right hand is pressed down by his right hip, mostly hidden behind the body, its wrist at its
  limit (extension 53, radial 20), overlapping its sleeve cuff and grazing the shield edge.
- These are the problems seen; the author's verdict covers the whole animation, not only these points.

## Measured findings (the rig, not proposals)

- The master rig's rest wrist is folded about 118 deg (the fist lies back along the forearm). Any wrist
  measure relative to the rest pose says nothing about the real wrist; `ik_key.py` now measures forearm
  rotation from the elbow hinge, wrist extension and deviation from the hand's own axes (wrist -> middle
  knuckle, pinky -> index knuckle).
- The R20 key poses p1-p10 moved half the hand twist into the forearm the long way round (p7 left: 112 deg
  left in the wrist). Fixed for `wrist_solver` runs.
- Upper arm and forearm are 24 cm each (shoulder to wrist 48 cm). The right elbow can only go up and out
  while the right hand stays within about 15-20 cm of the shoulder; a right hand further from the body forces
  the elbow down.
- A palm-up left underhand grip with the thumb toward the blade wants the shaft running 45-60 deg to the left
  of his chest; the raised right elbow wants it nearer straight ahead. The approved pose sits at the edge of
  what both arms allow (the search finds a handful of valid shaft lines).
- The calibrated fist channels differ: left 61 deg to the fingers (oblique power grip), right 80 deg (square).
  A more oblique right channel would relieve the right wrist; the fingers were not re-posed.
- The R13 frozen profile/guard (forearm twist 75, elbow 125, wrist ellipse, 120 deg/s) admits no pose with
  the author's tucked left elbow (`scan_left_tuck.py`); R20 works outside it on the plain master rig with
  AAOS-like limits. The author's direction took precedence; the R13 guard was not edited.

## Tools (actions/dig_r20)

- `ik_key.py`: key-pose builder on the repaired master model. Body by params; legs by two-bone IK to planted
  ankles; arms by `wrist_solver` (anatomical search), `left_fk` (left arm first, shovel follows the fist) or
  `joint_shaft` (searches the shaft line against both arms; `tips` mode fixes the blade tip). Options:
  `look_at_blade`, `clavicles`/`clavicle_protract`, back-shield clearance, hand-to-body and hand-to-head
  clearance, `scan_only`, `right_scan` (feasibility map). Writes `<tag>_report.json` and review renders.
- `prod_render.py`: production look of a posed scene. `plan_primed.py`, `sweep_primed.py`: planning sweeps.
- `stroke.py` + `dump_key.py`: the rejected v1 stroke builder (keys blended, legs re-solved, hands re-pinned
  each frame). Kept for the record.

## Open items

1. **Dig motion from the approved primed pose: needs a new approach.** Stroke v1 is rejected. Keep v14 as the
   start; follow the animation runbook (human-authored source first). The CMU references used so far
   (79_04, 80_05) mime digging without a shovel.
2. Right wrist ulnar 34 deg in v14 (no author comment yet).
3. Sleeve repair: re-export/installation not done; it rides with the next Hoplite sprite build.
4. `art/hoplite/APPROVALS.md` carries about 96 uncommitted lines (R4 rejected, R5 candidate, 2026-10-03/04)
   that were not written in this hand-off; leave them to their owner.

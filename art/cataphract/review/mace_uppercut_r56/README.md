# R56 Cataphract melee: overhand blow, then an uppercut

Status: **3D-APPROVED R56f** cape re-solve (author 2026-10-07, after the R56f clips: "Ok, when done let me know ... everything up to this point works!") on the **3D-APPROVED R56e** motion (author 2026-10-06: "Excellent! That should cover all melee attacks with the mace and should transpose nicely to the mameluk.", [author_approval.json](author_approval.json)); not installed. R56d REVISE (author: "You're not doing it correctly", revision e below); R56c REVISE (author: "Now his wrist isn't rotated correctly"). R55b (the two overhand
blows) stays the approved melee; R56 is an alternative.

Author (2026-10-05, approving R55b): "Excellent, how about an uppercut attack?"

## What it is

The Knight melee loop has two hits (frames 28 and 64 of 72, the carrier's hit-sound phases 8 and 17), so
the uppercut is the second hit of a combo:

- **Hit 1 (frames 10-31): the approved R55b overhand blow.** Its arm values are copied from
  `mace_swing_r55/keys.json`, not re-solved (a re-solve found a different arm solution), and a key at frame 34
  sampled from R55b's own curve (`r55b_frame34.json`) keeps its path through the impact. Frames 0-10 now rise
  out of the uppercut's high finish.
- **Hit 2 (frames 34-68): uppercut.** The arm swings back low beside the flank (mace trailing back-right at
  waist height, frame 52), sweeps forward, and the mace head rises through 1.76 m in front-right of the horse
  at frame 64, finishing high (2.85 m, frame 68), which flows into hit 1's cock.

Same scene, horse idle, guarded right-arm controls and attack clearance profile as R55 (see
`../mace_swing_r55/README.md`). Solver and scripts are copies of R55's with the work folder changed.

## Rounds

- Probe 1: the low key at plane 105 / upper arm -75 put the mace butt in the right thigh (3-44 triangle pairs)
  and the forearm by the chest; at contact a 20 deg plane put the forearm in the chest outline. Low key moved
  out to the side (plane 110, upper arm -60) with the mace pointing back-right; contact plane 28.
- Hit 1 drifted from the approved R55b when re-solved and when its neighbour key changed: fixed by copying
  R55b's arm values and the frame-34 key. An unreachable "drive" key (10 cm, 61 deg off) was dropped.
- Cape: a 35 mm margin left 8 rendered cape-lamellar triangle pairs at frame 65; 50 mm clears it.

## Results

- Cape (cape_r56_m50): seam 9.9 mm, hem 36-57 deg, worst edge 27 % over rest, at least 50 mm above the
  lamellar top. Plume (plume_r56, damping 0.10): seam 4 mm, trails back on every frame.
- All 72 frames (full_checks.json): arm guard passes; 0 mace, hand or cape intersections; plume resting on the
  dome as in the approved idle (up to 18 pairs beyond the root; idle 11).
- Not covered: lance variant, other loadouts, sprite/carrier export, in-game look. The agent inspected all 36
  timeline phases per view; it did not watch animated playback.

## Revision b (wrist-turned uppercut)

Author on R56 (9ccf0ad4): "Have the upswing turn the wrist more so it can follow an uppercut path You can turn the
elbow in a bit".

- Keeping the elbow by the side at the bottom puts the forearm inside the torso outline at the hip and the mace
  butt in the thigh (probes b1/b2, guard and 60-300 triangle pairs), so the low draw-back keeps R56's elbow-out
  position; the elbow comes in as the arm rises to contact (plane 28, upper arm -25: elbow in front).
- With this grip the mace sits 54-84 deg off the forearm, so it cannot point up while the forearm still points down
  (probe b3/b4 keys 15-21 cm off). The wrist turn happens as the forearm rises: forearm twist 50 -> 15 and wrist
  cocked -25 -> -13 between the low key and contact, so the head sweeps up faster than the arm.
- Path of the mace head: 1.59 m behind-right (frame 52), 1.82 m out right (56), 2.13 m forward-right (60), 2.40 m in
  front at contact (64), curling over to 2.71 m (66).
- Solver: Nelder-Mead now also starts from every solved key and the rest pose; from a single warm start the
  contact key landed 31 cm off. The frame-34 key pinning R55b's path had been dropped by an edit and was restored.
- Cloth (cape_r56b, margin 50 mm; plume_r56b): cape seam 16.7 mm, worst edge 29 % over rest, at least 50 mm above
  the lamellar; plume seam 0.02 mm, trails back.
- All 72 frames (full_b_checks.json): arm guard passes; 0 mace, hand or cape intersections; plume resting contact as
  in the approved idle (max 18).

## Revision c (underhand uppercut, anatomical forearm and wrist)

Author on R56b (19c3c88a): "Wait a sec? This is revised? It might even be worse. I guess like I did with the other
models, we have to explain how wrist and forearm's move. There are two bones in the forearm that allow you turn the
wrist up more, and you can tilt the wrist very far forward to allow a pointed weapon to almost be like an extension of
your arm for thrusts, and with an underhand swing like this his weapon will come up from under nearly vertically."

- **Cause:** the Cataphract's guarded arm (right_arm_guard_r1, a conservative rest profile) allowed forearm roll
  +/-50 and wrist +/-25 flexion, +/-15 side tilt, so the mace was held 54-84 deg off the forearm and could not hang
  from under. R56/R56b solved inside those bounds.
- **Author-directed attack profile** (in memory, R43 scene unchanged), at the AAOS normal ranges the repo already
  cites (`art/hoplite/actions/dig_r20/README.md`): forearm roll +/-80, wrist flexion/extension +/-70, side tilt
  radial 20 / ulnar 30. The native constraints are reset to the same bounds, so the guard validates and enforces
  them. Elbow and shoulder bounds unchanged.
- **Motion:** forearm roll -80 (fully turned) and ulnar tilt 30 at the bottom: the mace hangs head-down at ~1.0 m,
  out to the right of the horse (frames 44-52). Swinging forward and up, the forearm rolls back through -20 at
  contact to +22 at the finish (about 100 deg), and the head rises nearly vertically in front-right of the horse:
  1.08 m (56), 1.48 (60), 2.17 at contact (64), 2.88 (68).
- Probe c1: at plane 70 the hanging shaft passed through the right shin/knee; the low position moved out
  (plane 85, hand ~0.44 m right of centre).
- Forearm/wrist close-ups at frames 10, 28, 48, 56, 64, 68 (probe_hands): bracer plates and glove follow the turned
  forearm without collapse; not a substitute for the author's look.
- Cloth (cape_r56c margin 50 mm, plume_r56c): seams 8.8 / 2.9 mm. All 72 frames (full_c_checks.json): arm guard at
  the widened bounds passes; 0 mace, hand or cape intersections; plume resting contact as in the approved idle.

## Revision d (wrist rotation)

Author on R56c (174684b8), 2026-10-06: "Now his wrist isn't rotated correctly".

- **Cause (measured, `melee.py palm`):** R56c's solver rolled the forearm to -80 at the bottom (pronated: negative
  Twist turns the thumb side, and the mace, inward and back; the palm faced back) because that reached the hanging
  mace angle soonest.
- **Fix:** the uppercut keys keep forearm roll on the supinated side (0 to +80) with supinated solver starts. Solved:
  roll 0 at the bottom (thumb forward, palm toward the horse, wrist tilted fully forward, 30 ulnar, so the mace hangs
  forward from under), 11 at contact (thumb up, mace upright in front), 33 at the finish.
- Mace head path unchanged in shape: ~1.0 m hanging (44-52), 1.46 (60), 2.17 at contact (64), 2.88 (68).
- Hand close-ups (probe_d/sheet.jpg, frames 48-66, two angles + side). All 72 frames (full_d_checks.json): guard
  at the widened bounds passes; 0 mace, hand or cape intersections; plume resting contact as in the approved idle.

## Revision e (forearm turn, lean out of the saddle)

Author on R56d (65edcd2b), 2026-10-06: "The wrist has to be turned, in the forearm there are two bones that pass
around eachouther and the wrist can tilt far forward thus allowing a swing from below to rise almost vertically while
making the weapon come from the opposite direction. You're not doing it correctly. He can also lean to the right and
lower his right shoulder to allow his swing to follow the necessary trajectory for an uppercut."

- **What R56d did (renders):** forearm roll held at 0, so the mace head pointed forward like a lance through the low
  part (frames 56-62) and then tipped up; nothing came from behind or below.
- **Motion now:** the arm drops after hit 1 (frame 42), swings back, and the mace head trails down and back behind the
  fist (50: head 0.56 m behind the fist; 57: lowest point, 0.83 m off the ground, beside the horse's belly, outside the
  knee). Through the rise the forearm rolls from fully turned up (+80, supinated, with the upper arm turned out) back
  to +25 at contact while the wrist stays tilted fully forward (30 ulnar). The head swings under and comes up from
  below: 1.29 m (61), 1.71 (62), 2.18 (63), 2.43 m at contact (64). Over the last three frames it rises 1.14 m while
  moving less than 0.1 m forward or back.
- **Lean:** a pelvis roll in the saddle (new 5th torso value, up to 15 deg; the thighs are counter-rotated so the
  legs stay put), spine lean up to 32 deg and a lowered right collarbone (4th value, up to 18 deg). At the bottom
  the right shoulder is 12 cm further out and 20 cm lower than at contact. The low part of the swing runs in a plane
  tilted out 20-22 deg (`stroke()` now takes a plane `(yaw, roll)`), so the fist passes outside the knee (the boot
  and knee reach 0.47 m right of centre).
- **Grip targets** are now `(g, tau)`: the mace g deg off the forearm, with the thumb side turned tau deg from forward
  toward out (drop 45, backswing 160, under 165, rising 120). Solved: backswing and under at the forearm-roll and
  upper-arm-rotation limits, 3.3 and 7.9 deg short of the trailing target; the other keys are within 3 deg and 4 mm.
- **Probes:** e4 (pronated backswing from the reach map) passed the thumb inward at the bottom, putting the mace into
  the horse and barding at frames 42-52 and the forearm in the chest outline. e5 (thumb out at the bottom) had no
  contact, but the mace stuck out sideways instead of hanging under. e7 put the shaft on the right knee at frames
  40-43; the drop key was moved out.
- **Still visible:** while the forearm turns, the mace passes level out to the side for 2-3 frames (44-46 on the
  draw-back, 60 on the rise).
- **Cloth** (cape_r56e: margin 50 mm, friction 0.6, goal 0.003; plume_r56e: damping 0.10): cape seam 16.0 mm, hem
  36-61 deg, 95th-percentile edge 1.3 % over rest, worst 25 %, at least 50 mm above the lamellar top; plume seam
  under 0.01 mm, trailing back on every frame.
- **Checks:** all 72 frames (full_e_checks.json), plus 36 each from the right and rear-right runs: arm guard at the
  widened bounds passes; 0 mace, hand or cape intersections. The plume rests on the dome as in the approved idle
  (7-18 pairs). Forearm close-ups: probe_e8_hands (frames 46-64, two angles). The agent inspected the timelines;
  it did not watch animated playback.

## Revision f (cape stiff through the lean)

Author after approving R56e, 2026-10-06: "during the uppercut the capes motion is like it's rubbery or starched so
it's stuck in the shape it was resting on the back of the horse during the uppercut".

- **Cause (measured, cape_r56e):** the R55 recipe's weak goal (0.003 per substep, about 3 % per frame) pulled the cape
  toward the captured drape, which is the cape carried rigidly by the chest. With the 45 deg lean that copy tilts
  like a board, so the lower half of the cape rose 24 cm off the rump (1.38 to 1.62 m) and moved 0.39 m between frames
  34 and 52. Bending pairs (two vertices apart) at 20 iterations also held within 9-22 % of their rest length, so
  the cape could not fold. Rendered: the cape stood out from his back like a lifted sheet (cape_look_rear_right.png,
  top row, in the work folder).
- **Fix (cape_pbd.py options, defaults unchanged):** `goal_frame=0` pulls toward one fixed captured drape (the horse
  stands, so the cape's rest on the rump stays put) and `goal_rows=1` weights that pull from 0 at the neckline to
  full at the hem. `bend_compress=0.1` lets the bending pairs fold at a tenth of their stretch stiffness, and `bend=0.05`.
- **Result (cape_r56f3):** the lower half stays on the rump (5 cm height range over the loop, was 25), the top
  follows his shoulders and the cape folds across his back as he leans. Seam 0.7 mm, 95th-percentile edge 2.1 % over
  rest, worst 14 % (was 25 %), at least 50 mm above the lamellar top. The goal-only variant (f1) also stopped the lift
  but kept the stiff bending (worst edge 34 %).
- **Checks:** all 72 frames (full_f_checks.json) plus the right and rear-right runs: arm guard passes; 0 mace, hand
  or cape intersections; plume resting contact 7-18 pairs as before. Arm motion unchanged from R56e.
- **Same recipe in R55b:** its cape (cape_r55b_f6g3) lifts the same way (lower half 22 cm height range); not
  re-solved here.

Reproduce: `cape_pbd.py` with `tag=cape_r56f3,iters=20,wind_speed=1.5,flutter_period=12,cycles=14,friction=0.6,goal=0.003,margin=0.05,goal_frame=0,goal_rows=1,bend_compress=0.1,bend=0.05`,
combine with plume_r56e into `cloth_loop_f3.npz`, then `melee.py review,cloth=cloth_loop_f3.npz,views=front,out=full_f`.

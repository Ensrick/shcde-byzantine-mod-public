# R56 Cataphract melee: overhand blow, then an uppercut

Status: **PROPOSED R56b** (Claude, 2026-10-05). Author review pending; not installed. R55b (the two overhand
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

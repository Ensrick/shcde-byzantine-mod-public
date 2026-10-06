# Vanguard melee/forward death R98: Hoplite R4 knees-first fall (sword kit)

Hoplite precedent (author, 2026-10-02): "Reuse R4 for both non-arrow native death blocks,
including Maceman/siege causes; R2 fills the arrow block." The Vanguard arrow block now uses R2
via R95/R97; R98 adapts the approved Hoplite R4 knees-first melee death the same way, for the
backward-without-arrow (1944-2135) and forward (2172-2363) blocks. Current appearance from the
approved R90 walk scene. Source R4 `death_forward.json` is byte-identical to approval commit 271e450a.

## Motion

From frame 20, R4's guided Bullet trajectory on exactly matching rest bones (difference 0); not a new body
simulation (frames 0-20: see Kneel rebuilt). The R90 sword carry is held through the kneel and blends into the source fall over
frames 14-26. `verify.py`: every non-arm body bone (legs and pelvis from frame 20), and the arms after the blend, equal the R4
source rotations at 329 quarter-frame samples (0.0 deg). Keyed quaternions on some toe bones are
non-unit (also in R95); Blender normalizes them when posing, so the check compares rotation angles.

## Kneel rebuilt (frames 0-20)

Author, 2026-10-05: "Why does he tuck his feet under and pop up at the start?" R4's onset adapted a
one-knee clip (UAL1 Fixing_Kneeling): the right foot lifted 24 cm and swung back, the left slid back and
rose 15 cm, and R4's 11 cm floor correction lifted the hips 4 cm (frames 9-12) before the knees landed.
The approved Hoplite R4 has the same onset. Rebuilt here:

- 0-15: toe joints planted (drift 0.1 mm in build, 0.9 mm in the saved scene),
  heels rise onto tucked toes, knees go forward and down, hips only go down (0.84 m to 0.45 m;
  largest rise 0.5 mm per quarter frame, float noise), two-bone leg solve with R4's kneel twist.
- 15-20: knees and hips still; feet roll from tucked toes onto their tops into R4's own kneel (boots
  within 2.6 cm of the floor). From frame 20 (R4's support beat) R4 is unchanged.
- The tucked toe joint sits 4 cm up and the planted toes pitch 21 deg, both solved on the boot mesh
  (lowest boot vertex 3.1 mm); floor correction during the kneel 1.9 mm.
- The whole fall is shifted 0.43 m forward so the standing start sits where R4 starts.
- R4 upper-body rotations and the sword-carry arm blend are unchanged.

Rejected kneel passes: planting the toes at R4's instep-down kneel stood him on backward-pointing feet;
R4's standing toe angle on the steeper standing foot put the toe tips 5 cm under the floor.

## Softer topple (frames 20-46)

Author, 2026-10-05: "can we have the head fall slower so it doesn't hit the ground so fast as he's
falling. It makes for an awkward fall". R4's helmet dropped at up to 2.3 m/s, went 9 cm below its
resting height (source frame 43) and rebounded within 1.5 frames. In game phases 1-20 play source
frames 0-45 in real time and phases 21-24 compress 45-82 into 0.3 s, so the landing must finish near 45.

- R4's kneeling pause (source 20-24) plays in one frame; the topple starts at frame 21.
- The topple (source 24 to 38.5, when the helmet first reaches its resting height) is retimed so the
  helmet's lowest point drops no faster than 1.4 m/s, easing to 0.3 m/s over source 35.5-38.5.
- An eased 5-frame blend (output 41.0-46.0) then reaches the settled source pose (47): no dip, no rebound.
- Measured (saved scene): peak helmet drop 1.52 m/s, lowest 13.2 cm at frame 42.25,
  rebound 1.1 cm, rest 13.9 cm. Body fidelity is checked against this retimed R4.
- The sword is thrown out at 1.8 m/s: at 1.2 the earlier topple swept the right arm through it (phase 12).

Rejected retimes: a uniform Hermite slow-down (peak still 1.9 m/s, 5 cm rebound); a cap that ended the
landing at frame 50 put the torso's last drop into one compressed 75 ms step (phases 20-21).

## Equipment

- Shield: released as he sinks (frame 12), outward 1.4 m/s, guided +0.4 m outward over frames
  12-24 (as R95's shield), flat settle 24-44. It rocks once on its curved face (phases 14-16).
- Sword: released at R4's own prop release (frame 21), outward 1.8 m/s, flat settle 33-53.
- Bullet at 4x time resolution (every quarter-frame key simulated), sword and shield collide with
  each other and the floor. Scabbard: R95's belt-anchored floor fit. Blood: R96 pool and timing.

## Rejected passes

1. Both props released at frame 21: the arm blend pulled the strapped shield into the skirt
   (phases 10-11) and the falling arm then cut through the dropped shield (phases 16-19).
2. Shield released at 12 without a guide: it stood on its point beside him; hand through it, phase 10.
3. A 10 deg/frame release tip turned its top inward, through the arm and under the falling head.
4. Settle from 20 frames after release left the shield rolling onto its edge at phases 15-16.

## Checks (saved_checks.json, preservation.json)

Floor minimum 4.0 mm over 169 half-frame samples; fingers 0; corpse hold 6.0e-7. No surface
intersections of sword or shield with torso, helmet, legs, feet, arms or each other at any native
phase (grip inside the fist while held excepted). Scabbard contacts reported, not gated. Original
meshes/materials/images/hierarchy and native rest rig equal R90. Not a continuous-collision certificate.

## Reproduce

From the repository root with `../victory_dig_r70/run.ps1`: `build.py` on the R90 walk scene,
`verify.py` and `render.py` on the saved scene, then `py -3 compose.py`.
Output: `D:/Codex-art-work/shcde-byzantine-mod/vanguard-melee-death-r98/`.

State: PROPOSED, author review pending; javelin kit to follow after review; not exported or installed.

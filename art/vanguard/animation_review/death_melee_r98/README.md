# Vanguard melee/forward death R98: Hoplite R4 knees-first fall (sword kit)

Hoplite precedent (author, 2026-10-02): "Reuse R4 for both non-arrow native death blocks,
including Maceman/siege causes; R2 fills the arrow block." The Vanguard arrow block now uses R2
via R95/R97; R98 adapts the approved Hoplite R4 knees-first melee death the same way, for the
backward-without-arrow (1944-2135) and forward (2172-2363) blocks. Current appearance from the
approved R90 walk scene. Source R4 `death_forward.json` is byte-identical to approval commit 271e450a.

## Motion

R4's guided Bullet trajectory on exactly matching rest bones (difference 0); not a new body
simulation. The R90 sword carry is held through the kneel and blends into the source fall over
frames 14-26. `verify.py`: every non-arm body bone, and the arms after the blend, equal the R4
source rotations at 329 quarter-frame samples (0.0 deg). Keyed quaternions on some toe bones are
non-unit (also in R95); Blender normalizes them when posing, so the check compares rotation angles.

## Equipment

- Shield: released as he sinks (frame 12), outward 1.4 m/s, guided +0.4 m outward over frames
  12-24 (as R95's shield), flat settle 24-44. It rocks once on its curved face (phases 14-16).
- Sword: released at R4's own prop release (frame 21), outward 1.2 m/s, flat settle 33-53.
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

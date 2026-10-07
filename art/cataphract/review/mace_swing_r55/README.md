# R55 Cataphract melee: two mace blows from the saddle

Status: **3D-APPROVED** R55b shown clip (author 2026-10-05: "Excellent, how about an uppercut attack?", [author_approval.json](author_approval.json)); retained baseline, not installed. **REVISE R55c**, author feedback 2026-10-07: the cape looks as though its physics were removed. See [cape feedback and cache audit](R55C_CAPE_FEEDBACK_2026-10-07.md). Do not replace R55b with R55c.

Author direction (2026-10-05, after approving the R54 canter): "Ok, let's see a mace swing".

**Revision b (2026-10-05).** Author on the first proposal (2a47232d): "It may seem a bit unintuitive, but
in-game he will strike things directly in front of the horse, what you have is good, but we need the strike and
right arm swing to be closer in, instead of landing the hit out to his side." Impact planes went from 62-72 deg to
21 deg (blow 1) and 20 deg (blow 2), the whole arm swing from 45-65 to 25-40 deg, with more forward lean.
Impact: fist 0.26 m ahead of the shoulder line at 1.59 m; mace head 0.41-0.47 m right of the horse's head
centre and 0.24 m ahead of it, at 1.56-1.58 m. A 12 deg plane put the forearm into the chest outline (guard),
so 20-21 deg is as close in as the guarded arm goes with this grip. Cloth re-solved on the new motion.

## Game role

Knight carrier melee (state 106, also used for attacking a building, 107; `art/hoplite/CARRIER_KNIGHT.md`):
18 phases x 4 updates = 72 frames at 40 fps = 1.8 s per loop, hit sounds at phases 8 and 17. Two blows per
loop land at frames 28 and 64 (0.70 s and 1.60 s; `KEYS` in [melee.py](melee.py)).

## Source and what is protected

- Scene: the approved R43 appearance (`art/horse/kenchoo_coats/darker_black_r43/receipt.json`), the same one
  the approved R48 idle and R52 walk use: mace, small round white floral shield, Black horse, steel armour.
- Horse: its native `Idle`, on the approved idle's 1.8 s body clock (frames 0-30-0, cosine). Standing.
- Rider seat: rides the horse's Torso2 with R49's steadying, unchanged.
- Right arm: only the guarded native controls of `art/cataphract/candidates/right_arm_guard_r1` (shoulder,
  elbow hinge, forearm twist, wrist), within their unchanged bounds. Original fists, grip and mace socket kept.
- Left arm and shield: the approved R35 carry, riding the torso.

## Method

No mounted-combat clip is installed (`tools/animation.ps1 sources`; the combat guide lists only a paid Malbers
candidate), and the guide rules out a foot attack with frozen hips. The blow is keyed from the saddle:

- Measured arm (axes probe in melee.py): shoulder-elbow 0.227 m, elbow-grip 0.237 m; the fist holds the mace
  69 deg off the forearm on the thumb side, 54-84 deg with the wrist. Shoulder forward raise and side raise
  stop at 20 and 10 deg above horizontal, so the cock is a high guard beside the helmet, not fully overhead.
- Each key is a hammer stroke in a vertical plane through the shoulder, turned out to the right 45-90 deg:
  cock (mace straight back behind the right shoulder, wrist cocked), release (mace back and up), over the top,
  impact (arm whipped down, wrist snapped, mace level and moving down beside the horse's front-right at about a
  man's head height), follow-through out to the side, rebound. The second blow lands further out.
- Torso turn, side lean and pitch into the blow (distributed over spine_01-03); head looks at the target.
- Keys are solved to about 1 mm and 0.1 deg (`keys.json`), then interpolated (periodic Catmull-Rom on the
  control values).

Probe rounds (probe1-4 in the work folder): a 20-35 deg plane put the fist in front of the face mask and the
mace along the horse's neck; the in-plane cock swung the mace behind the rider's back to the left; a hanging
follow-through put the fist on the knee. All fixed before the full render.

## Checks (attack profile)

The right-arm guard's README requires a separate profile for an overhead attack. Every native rest-guard
check applies except "rest elbow too high"; added: mace vs rider torso, helmet, shield, horse and lamellar,
and the gloved hands vs the helmet, as triangle intersections at every checked frame.

Work files: `D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_swing_r55/`.

## Cape and plume

Solved with adapted copies of the R54 solvers ([cape_pbd.py](cape_pbd.py), [plume_chain.py](plume_chain.py);
the approved R54 recipe files are unchanged). Inputs come from `melee.py capture`: cape and plume carried by the
chest/head and every collider (horse, saddle, rider, helmet, front and rear lamellar) at all 72 frames. The horse
stands, so the air is a light 1.5 m/s breeze with the same gust/yaw/wobble clock, repeating every 72 frames.

- **Cape:** a standing cape drapes over the rump and hangs down its sides. Top-down height fields could not see
  those walls and yanked hem points up (edges stretched to 2.35x), so the R55 copy adds right, left and rear wall
  fields, pushes the top only for shallow penetration, adds contact friction on the barding top (0.6) and a weak
  pull toward the captured rest drape (0.003 per substep, far weaker than R52's 0.16 pin). Without friction the
  cape slid around the rump and never repeated (seam 112 mm); friction alone left 22 mm.
  Result (cape_r55_f6g3): hem 34-55 deg from vertical (rest 46), sideways -8 to +16 deg, 95th-percentile edge
  0.8 % over rest, worst 13 %; at least 35 mm above the lamellar top on every frame; seam 0.15 mm.
- **Plume:** the R54 chain with the breeze (plume_r55): trails back on every frame, 24 deg below horizontal on
  average, swings -54 to +16 deg sideways with the blows; seam 0.03 mm.
- **Plume on the helmet:** with no headwind the plume rests on the dome, as in the approved idle. On render
  geometry the approved rigid rest plume already has 11 plume-helmet triangle pairs beyond 4 cm of the root
  on every frame; the solved plume has 8-15. Same contact, not new clipping.

## Verification (full_checks*.json)

All 72 frames (front run) plus 36 each from the right and rear-right runs: native arm guard (attack profile)
passes; 0 mace intersections with rider, helmet, shield, horse or lamellar; 0 hand-helmet; 0 cape-lamellar.
Plume-helmet beyond the root: 8-18 pairs, the resting contact described above (approved idle: 11).
Not covered: lance variant, other loadouts and gold armour, sprite/carrier export, in-game look. The agent
inspected all 36 timeline phases per view; it did not watch animated playback.

Reproduce (repository root, `art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/mace_swing_r55/<script>`):
`melee.py solve`, `melee.py capture`, `plume_chain.py` with `tag=plume_r55,bend_root=0.001,bend_tip=0.0002,drag_rate=12,damp=0.05,wind_speed=1.5,flutter_period=12,cycles=12`,
`cape_pbd.py` with `tag=cape_r55_f6g3,iters=20,wind_speed=1.5,flutter_period=12,cycles=14,friction=0.6,goal=0.003`,
combine both into `cloth_loop.npz` (cape, plume; endpoint = frame 0), then `melee.py review,cloth=cloth_loop.npz,views=front,out=full`
(and `probe` runs for `right`, `rear_right`), `py -3 compose.py full cloth`.

## Revision b results (cloth_loop_b.npz, full_b_*.json)

- Plume (plume_r55b_d0.10): with the closer swing the chain locked into a two-loop pattern (seam 160 mm at
  both 12 and 30 settling cycles); internal damping 0.10 (was 0.05) gives a one-loop orbit, seam 0.00 mm,
  trailing back on every frame, sway -11 to +4 deg.
- Cape (cape_r55b_f6g3, same settings): seam 0.12 mm, hem 35-58 deg, 95th-percentile edge 0.7 % over rest,
  worst 10 %, at least 35 mm above the lamellar top.
- All 72 frames (full_b_checks.json): arm guard passes; 0 mace, hand or cape intersections; plume resting on
  the dome as in the approved idle (up to 18 pairs beyond the root; idle 11).
- Run in the foreground in chunks: on 2026-10-05 Claude Code's background-shell memory reaper stopped the
  first chained run while other sessions held five Blender jobs.

## Revision c (cape re-solve, 2026-10-07)

On the R56 uppercut the author found the cape "rubbery or starched" (R56f in `../mace_uppercut_r56/README.md`).
The cause is in this recipe too: the goal pulled the cape toward the drape carried rigidly by the chest, so the lower
half of R55b's cape lifted 22 cm off the rump as he turned and leaned (cape_r55b_f6g3). The author asked for R55b
to be re-solved the same way ("Ok, when done let me know").

- [cape_pbd.py](cape_pbd.py) gains the R56f options (`goal_frame`, `goal_rows`, `bend_compress`); defaults are
  unchanged, so the approved R55b recipe still reproduces.
- cape_r55c (`goal_frame=0,goal_rows=1,bend_compress=0.1,bend=0.05`, otherwise the R55b settings): lower half
  3.4 cm height range over the loop (was 22), lower rows move at most 8 cm (was 37), upper rows still follow his
  shoulders (16 cm). Seam under 0.01 mm, 95th-percentile edge 0.9 % over rest, at least 40 mm above the lamellar top.
  One neckline corner edge stretches up to 41 % over frames 64-68 (the second blow's follow-through). More solver
  iterations and lower contact friction did not change it, and it is not visible in the renders
  (cape_compare_*.png in the work folder: old cape top row, new bottom row).
- All 72 frames (full_c_checks.json), plus 36 each from the right and rear-right runs: arm guard passes; 0 mace,
  hand or cape intersections; plume resting contact 7-18 pairs, as approved. Arm, torso, plume and horse are R55b's.

Reproduce: `cape_pbd.py` with `tag=cape_r55c,iters=20,wind_speed=1.5,flutter_period=12,cycles=14,friction=0.6,goal=0.003,goal_frame=0,goal_rows=1,bend_compress=0.1,bend=0.05`;
`cloth_loop_c.npz` = cape_r55c + plume_r55b_d0.10; `melee.py review,cloth=cloth_loop_c.npz,views=front,out=full_c`
(and `probe` runs for `right`, `rear_right`); `py -3 compose.py full_c c`.

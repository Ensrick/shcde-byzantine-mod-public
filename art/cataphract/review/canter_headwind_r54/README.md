# R54 canter: real headwind on the cape and plume

Status: **3D-APPROVED** shown clip (author 2026-10-05: "That's good, I like it.", [author_approval.json](author_approval.json)); not installed. Supersedes R53's cape and plume; R53 gait, rider, horse and heavy barding are reused unchanged.

## Author correction (R53 review, 2026-10-05)

1. The plume points off diagonally; at a canter it should trail back in a headwind.
2. The cape barely moves; at speed it should be in a strong headwind.
3. The cape clips through the rear lamellar. The heavy horse lamellar itself is fine (kept exactly).

## Measured causes in R53

| Issue | Cause (local measurement) |
|---|---|
| Wind too weak (1, 2) | R53 wind strength 0.2-0.8 with cape weight 0.12 and plume weight 0.65. On a 1 m², 1 kg test sheet strength 0.5 tilts the hem 2.2°; 50 gives 41°, 100 gives 65° ([wind_calibration.json](wind_calibration.json)). |
| Plume forward (1) | Rest shape trails back (tip 26 cm behind and 18 cm below the root). The R53 plume flipped forward over the helmet during settling (tip 12.5 cm ahead, 8 cm up, every frame); the earlier R53 trials still trailed back. The cycle pick looked only at the loop seam. |
| Cape barely moves (2) | Besides the weak wind, 12 cyclic smoothing passes cut cape step motion from 26.8 to 6.4 mm RMS. |
| Cape clips rear armor (3) | The same smoothing moved the cape up to 193 mm away from the collided simulation path; no check measured the cape against the barding. |

Blender cloth wind pushes along face normals only: an edge-on test sheet does not move until it buckles (local measurement, same file).

Further local measurements (2026-10-05):

- **Soft pinning dominates the wind.** R52/R53 give every free cape vertex pin weight 0.16 (plume 0.04, pin stiffness 25). On the hanging test sheet at wind 100: weight 0 or 0.01 gives 65 deg, 0.02 gives 34 deg, 0.04 gives 1.7 deg, 0.16 gives 0.0 deg ([goal_curve_test.py](goal_curve_test.py)). The cape is held to its rest drape, whose right edge lies 4-8 cm under the top of the moving rear lamellar at several gait phases. Height of each cape vertex above the topmost lamellar surface beneath it: R53 raw bake, 6 vertices under the lamellar on 41 of 128 frames (deepest 150 mm); R53 final loop after its 12-pass smoothing, 50 vertices on 92 frames (deepest 203 mm) ([measure_clearance.py](measure_clearance.py), [clearance_comparison.json](clearance_comparison.json)). A nearest-point test was tried first and rejected: overlapping lamellar rows put downward-facing row undersides nearest to points 20 cm above the armor, so it reported false clipping.
- **Lying cloth needs upward airflow to lift.** A sheet lying on a box with level wind stays flat on top; tilting the wind up 20-30 deg lifts its free end 0.2-0.36 m ([wind_lift_test.py](wind_lift_test.py)). A cape over the rump behaves the same.
- **Cloth plume.** Helmet collision flips the cloth tube forward within 0.5 s, with or without soft pinning; without collision it trails back but folds on itself (32 cm spine measured 11-18 cm) at every tested pin weight, damping preset, wind tilt, internal-spring and pressure setting (grid logs cat_r54_plume_grid1/2). The plume is therefore solved as a damped spring chain ([plume_chain.py](plume_chain.py)).

## Plume: spring chain

Five nodes at the ring centres; ring 0 rides the helmet exactly (the plume targets and helmet are rigid together to under 0.001 mm). Gravity, linear drag on the relative air (canter 6 m/s headwind, slow 3.2 s gust and ±3 deg yaw, ±4 deg 2.5 Hz wobble), weak bending toward the rest curvature, internal damping (hair friction), inextensible segments, and collision against the actual helmet mesh with ring radius + 6 mm margin. Every ring moves rigidly, so mesh, UVs, materials and roots are unchanged. The forcing repeats every 128 frames, so after ten cycles the loop closes by itself (seam 0.0 mm, no smoothing).

| Setting (chosen) | Value | Effect measured |
|---|---|---|
| drag rate | 12 /s | trails 10 deg below horizontal on average (rest drape: 37 deg below) |
| internal damping | 0.05 | sway ±8 deg; without damping the tip whipped over 50+ cm and flipped |
| bending | 0.001 root to 0.0002 tip | stiffer (0.08) held it on the dome at rest angle |
| helmet contact | 2 of 128 frames | margin kept; checked again on render geometry |

## Cape: position-based cloth on its own grid

Blender cloth could not do this cape (cat_r54_* logs, per-trial metrics.json under the work folder):
- R52/R53 soft pin (0.16): wind at 100x the R53 strength moved the hem 2 deg (36 vs 34 rest).
- Soft pin 0-0.05, with or without a 30-40 deg wind-blown target: the cape folds into a bundle at the shoulders (extent 0.26-0.96 m of 1.11 m), 4-9 cm per-frame jumps, loop seams 17-65 cm.
- The same with collisions off, self-collision off, calm wind (20), or the normal wind replaced by a rearward gravity push.
- Its FORCE field is also applied along face normals only ([force_calibration.py](force_calibration.py)).

[cape_pbd.py](cape_pbd.py) solves the cape's own 15 x 19 grid (the original mesh, UVs, materials and the 15 sewn neckline vertices on their exact R53 targets):

- **Forces:** gravity, air drag toward the canter headwind (6 m/s, same gust/yaw/wobble clock as the plume), a smaller face-pressure term for billow, and neighbour velocity damping.
- **Cloth:** edge, diagonal and bending constraints at the approved drape's rest lengths, plus tethers so drag cannot stretch the cloth (95th-percentile edge 2.3 % over rest, worst 11 % at the neckline).
- **Collision:** height fields of the topmost lamellar/saddle/horse surface and of the rider's back, ray-cast from the actual meshes at all 32 gait phases.
- **Loop:** the settled last 128 frames repeat to under 0.01 mm.

| Measured (cape_pbd_t20) | Value |
|---|---|
| hem angle from vertical | 72 deg mean, 63-78 (approved R52/R53 rest drape: 42) |
| hem sideways | -3 to +4 deg |
| per-frame motion / jerk | 23 mm / 11 mm RMS (R53 raw: 27 / 36) |
| lowest point above the lamellar top | 144 mm; no vertex under it on any frame |


## What changes, what is protected

Changed: the cape and plume motion only. Both are now solved outside Blender cloth (sections below) on one wind clock: canter headwind 6 m/s, 15 % gust over 3.2 s, ±3 deg slow yaw, ±4-5 deg 2.5 Hz wobble. No smoothing, no phase rotation, no collision pushout.

Protected and reused unchanged: R53 setup scene, protected heavy barding loop, sewn roots and rider/horse colliders (`Native_Physics_Setup_R53.blend`, `native_physics_loop.npz`, `physics_input.npz`), the R53 armor assembly used for rendering (sha256 8fa2d897...), masses, stiffness, damping, goal weights, materials, UVs, gait, rider pose.

## Verification (reopened saved scene, render geometry, all 128 phases)

| Check | Result |
|---|---|
| cape vs front/rear lamellar and both leather edges, triangle intersections | 0 |
| cape points under the topmost unthickened lamellar surface | 0 |
| plume vs helmet triangle intersections beyond 4 cm of the root (the approved attachment sits inside the spike) | 0 |
| saved cape/plume samples vs the loop cache | under 1e-6 m at 129 samples |
| native rider guard | passes at 129 samples |
| other meshes, materials, UVs | unchanged (render.py assert) |

Not covered: other loadouts, coats, shields and gold armour; other actions; sprite/carrier timing (128-frame cloth vs 32-frame carrier); in-game look. The agent inspected all 64 timeline phases per view but did not watch animated playback.

## Reproduce

From the repository root, Blender 4.4 headless through `art/varangian/gear/run_blender.ps1` (comma-separated `-ScriptArgs` are split, so pass one view per run):

1. `plume_chain.py` with `tag=c4_d12_m0.05,bend_root=0.001,bend_tip=0.0002,drag_rate=12,damp=0.05`
2. `cape_pbd.py` with `tag=cape_pbd_t20,iters=20`
3. `py -3 assemble.py cape_pbd_t20 c4_d12_m0.05`
4. `render.py` with `views=side` (saves the scene), then `views=quarter,--nosave` and `views=rear,--nosave`
5. `close_plume.py`, `verify.py`, then `py -3 compose.py` and `py -3 receipt.py`

## Files

- [cape_pbd.py](cape_pbd.py), [plume_chain.py](plume_chain.py) the two solvers; [assemble.py](assemble.py) builds `cloth_loop.npz`, [loop_receipt.json](loop_receipt.json), [physics_settings.json](physics_settings.json).
- [render.py](render.py) side, quarter and rear cameras; [close_plume.py](close_plume.py) plume close-up; [compose.py](compose.py) GIFs and timelines; [verify.py](verify.py) the checks above, [reopen_check.json](reopen_check.json); [receipt.py](receipt.py), [review_receipt.json](review_receipt.json) media and scene hashes.
- Rejected Blender-cloth route, kept as evidence: [simulate.py](simulate.py) (trial bakes; per-trial `metrics.json` in the work folder), [close_loop.py](close_loop.py), [batch.py](batch.py), [measure_clearance.py](measure_clearance.py), calibrations [wind_calibration.py](wind_calibration.py), [goal_curve_test.py](goal_curve_test.py), [wind_lift_test.py](wind_lift_test.py), [force_calibration.py](force_calibration.py).

Work files: `D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54/`.

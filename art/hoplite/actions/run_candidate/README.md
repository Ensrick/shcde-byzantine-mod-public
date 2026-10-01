# Hoplite free Sprint_Loop run candidate

The author rejected jog round 1 on 2026-09-30: "it's a bit too jumpy" and asked
whether a run animation exists. This isolated candidate uses `Sprint_Loop`
from Quaternius's free CC0 `UAL1_Standard.glb`, rather than `Jog_Fwd_Loop`.
The approved walk and the old rejected jog remain unchanged.

The candidate retains the higher, forward-tipped spear carry and raised shield
arm. It keeps 75% of the donor's leg motion and 45% of its vertical pelvis
motion, uses the upright Hoplite posture, then aligns the lowest sole and
locks planted feet. The old jog's extra 9 cm pelvis raise is omitted. New
options in `b3_walk.build` are opt-in; existing walk/jog callers retain their
original path and parameters.

`run.json` holds 16 phases, 16 halfway poses, and the continuous source loop.
`checks.json` records 53.898 mm pelvis height range, a 1.34 m pose-space stride,
0 mm planted drift, minimum sole clearance 0.8 mm, wrist bend 7.41 degrees,
knuckle row 0 degrees and no tested spear/body or shield/leg mesh crossings.
The leading sole can still reach about 10 cm above ground during flight;
this is a run with a flight phase. The author conditionally accepted this gait:
"That will do if we slow it down" (2026-09-30), requesting a lower right arm
and spear angle. The immutable round 1 source remains here; the revision is in
`round2/`, with its own checks and 900 ms cycle. The author accepted that delivered
revision on 2026-09-30: "that'll do"; source/package `4e8cd0f`.

The review uses the donor's 20-frame cycle at 30 fps (0.667 s; GIF 0.670 s).
It is not a measured game movement cadence. No sprite atlas or game install.
Runtime travel speed and the switch back to walking with slower groups remain.

Build with Blender 4.4 headless, two threads, below-normal priority, opening
`art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`
and running this folder's `build.py`. Render using
`art/hoplite/review/tools/run_run_review.ps1`; package with `package_run.py`.
The resulting current-look review is `art/hoplite/review/run_round1_2026-09-30/`.

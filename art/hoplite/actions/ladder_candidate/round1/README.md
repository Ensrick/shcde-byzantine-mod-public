# Current-look ladder climb, round 1 - 2026-10-01

Author: "Ok, I think we're good, I like all the animations, let's move back to
doing a ladder climbing animation". Finished buckle/helmet appearance and current
animation work accepted; ladder climb is the active review. Preserve earlier
individual approvals. Missing ladder-destruction fall and runtime wiring remain
separate; this statement does not create an absent clip or approve rejected jog
and donor-outfit experiments.

Frozen model: `../../../buckle_metal_candidate/hoplite_buckle_metal.blend`,
commit `3b2dada`, SHA `f17d6e84b4ca11e3836cd70d8b1ed469cd8e38ccb559bc8d7493b867cc3be132`.
Existing motion: `art/shared_motions/data/ladder.json`, SHA
`87cb2d218f985c9e9903a469b110a5fe0f3e9fd5fae7daab56cb3ee7b223a8f1`.
`climb.json` copies `Shared_Ladder_Climb` exactly as
`Hoplite_Ladder_Climb_Phases`: all 12 rotations/locations unchanged. This resumes
the earlier Hoplite B4 climb rather than regenerating a new action. The shared
procedural motion is a preservation/contact checkpoint, not a human motion
quality benchmark. Its old Workbench and numerical results do not certify the
new outfit. Author motion/appearance judgment is pending for this climb.

Current saved finger poses remain unchanged in both hands; do not import the
shared file's mirrored finger keys or call its old left-power-grip modifier.
Original-size shield mounts on `spine_03`, center `(0, +0.33, 1.52)` in rig space,
painted face outward behind the climber. Spear hidden for this action. Geometry,
materials, skin weights and other actions remain exact. Everything happens in
memory; no saved model, shared source, atlas, gameplay or installation changes.

Review-only wooden ladder: rails at X +/-0.24 m, forward 0.20 m, rung spacing
0.30 m starting at Z0.25. The guide turns with the complete model. Camera follows
the source pelvis ascent, so the unit stays framed and the periodic rungs descend
through the view; the cycle ends into the next rung, rather than dropping the
unit back down. Guide ends extend outside the cropped clip. Game supplies the
ladder eventually; this guide is not an exported prop.

Timing: twelve 200 ms frames, 2.4 s/rung, from the existing Skirmisher/Archer
carrier reference (8 updates/phase at 40 Hz). Hoplite's Pikeman carrier lacks a
ladder route; current timing/permission/animation selection in game is not wired
or proven. Descent, top arrival, ladder destruction and fall are separate work.

Fresh audit covers 24 discrete poses: all 12 phases and halfway samples including
the loop seam one rung higher. No shield-board intersections with any equipped
body mesh or the guide in these samples. Fingers exact; deform bone lengths
within 1e-6 m of rest. Forearm-to-palm direction angle: left 6.71-8.28 degrees,
right 6.79-11.53 degrees, a direction diagnostic rather than anatomical wrist
certification. Original mirrored power-socket target error below 0.001 mm at
keyed phases; that inherited socket is not a skin contact certificate. Actual
skin/rung and boot/rung contact inspected visually. All twelve limb-chain bone
selections have nonzero weighted skin, including 374 vertices per hand. Fresh
disk reopen confirms accepted model and rig exact; input hashes remain frozen.
No claim of continuous or all-animation collision freedom.

Review: `../../../review/ladder_round1_2026-10-01/`. Four-angle phase-1 turnaround,
hands/feet detail and all phases from close quarter, true side and game cameras.
Atlas-path Cycles, current sleeve/helmet/buckle materials, saved beard and team
tint. Encoded GIFs and all packaged phase sheets inspected. Current climb verdict
pending; previous motion greenlights retained.

Reproduce with `prepare.py` (Python), `audit.py` (Blender with frozen model),
`render.ps1 -Mode probe/close/side/game`, then `package.py` (Python/Pillow).
Blender 4.4 runs headless with two threads at BelowNormal. Receipts record actual
model/source/action/helper/render-frame/output hashes. No game launch or install.

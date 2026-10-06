# Icon Bearer R92/R93: the approved thrust on the current outfit

Issue I-03. The stepping thrust (R61 motion, author 2026-10-02: "That's good, now a horizontal swing.") was
approved before the current cape (R85W) and banner physics (R84D) existed; its own cloak was never fitted.
R92 and R93 keep the R61 motion exactly and re-simulate today's cloth on it. Status: **3D review candidate,
author review pending.** No sprites or game files.

- Body: `tools/build_idle_r89.py` (spec by folder): lead-in 1-25 from the R82 frame-1 pose, a 2 s settle at the
  thrust's start pose, the 72-frame `IB_Sword_Stab_R61` keys copied exactly (frames 85-157), then a 4 s hold
  for the cloth (to 277). Review window 85-277. The builder names the copied action `..._Approved_R48_Alert`
  for every spec; for R92/R93 it holds the R61 thrust keys.
- Cloth: `tools/bake_walk_cloth_r86.py --settle-drag --settle-cape-only` (R85W cape, R84D banners unchanged;
  the cape's air drag ramps 1 to 12 over the action's phases 18-24, the banners keep their wind).

## R92 (rejected by the agent, not shown)

`D:/CodexArtReviews/icon_bearer_thrust_r92/`, LOCAL SHA-256 `78f9f093bf8a572fea80a9102dc9bae42b158e44517af4e516b92919d36914a3`.
The audit found the cape through the right (sword-arm) padded sleeve for the whole thrust, peaking at 623
triangle pairs at frame 133, plus the left sleeve (to 124, frames 93-101) and the scabbard (to 134, frames
85-91). The walk and idle had none: the padded sleeves are thicker than the arm collider and were not cape
colliders. The render was stopped.

## R93 (current candidate)

Same body (R93 prefix); the cloth stage adds `--cape-sleeve-colliders --cape-scabbard-collider` (copies of both
padded sleeves and the scabbard as cape colliders, 3/1 mm, friction .05).

Candidate `D:/CodexArtReviews/icon_bearer_thrust_r93/icon_bearer_thrust_r93_LOCAL.blend`, SHA-256
`cc0309f3e39f923a54b777028ebc546bbc61bf3b079e51fa3a1ca202ee798284` (keep its `blendcache_` folder). Body
SHA-256 `ba2e51f66fd84ef224f887e8b8ee85c01bfdb049269658f494181325217e319e`, replay error 4.5e-7.

| Check | Coverage | Result |
|---|---|---|
| Motion | every frame | R61 keys reproduced, max matrix error 4.5e-7 |
| Sewn edges | every frame | cape .0006 mm, banners .0008 mm |
| Cape vs body and gear | every 2nd frame 85-277, rendered thickness | 0 with every listed body/gear mesh (R92: up to 623) |
| Cape self-contact | same frames, raw | max 27 (R92: 55) |
| Banner vs helmet | same frames | 0 |

Media in the candidate folder: `thrust_review.gif` (real time, every second frame 85-277, four views),
`thrust_sheet_*.png` (all 97 decoded frames per view).

Visual review (agent): quarter, rear and game sheets opened. The cape swings out with the lunge and hangs
straight again in the hold, no sleeve or scabbard showing through; banners steady. Author review pending.

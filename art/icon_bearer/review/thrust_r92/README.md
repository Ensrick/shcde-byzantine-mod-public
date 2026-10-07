# Icon Bearer R92/R93: the approved thrust on the current outfit

Issue I-03. The stepping thrust (R61 motion, author 2026-10-02: "That's good, now a horizontal swing.") was
approved before the current cape (R85W) and banner physics (R84D) existed; its own cloak was never fitted.
R92 and R93 keep the R61 motion exactly and re-simulate today's cloth on it. Status: **3D review candidate,
author review pending.** No sprites or game files.

**R94 ACCEPTED by the author 2026-10-06: "Excellent! Much better."**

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

**R93 author verdict 2026-10-06:** "I thought we had a straighter thrust? The physics are good but the wrist
is not tilted forward far enough. The blade should be nearly parallel with the arm. The wrist can tilt pretty
far forward for a stab." Cause found: the R85W scene carries the older cut grip on `IB_Spathion`; R61 was
approved with its own grip, canted about 25 degrees toward the forearm inside the same finger pose (R58).
R93 copied R61's arm keys but not that grip, so its blade rose 25-27 degrees above level and stood 44 degrees
off the forearm at full extension (R61's own scene: about 20).

## R94 (wrist and grip correction)

Body `tools/build_idle_r89.py` spec `icon_bearer_thrust_r94`, same R61 keys plus:

1. R61's own sword grip (its `IB_Spathion` matrix on `hand_r`, copied into `SWORD_MOUNTS`); fingers unchanged.
2. Through the drive the wrist tilts further toward the little-finger side so the blade lies 7 degrees from the
   forearm; weight eases in over action frames 18-30, holds to 38, eases out by 56 (guard frames untouched).
3. With the same weight the sword arm lifts 6 degrees at the shoulder so the aligned blade keeps R61's aim
   height (tip about 1.0 m) instead of dropping toward the thigh.

Measured on the saved body (every action frame, `body_receipt.json` `wrist.rows`): blade 7.0 degrees from the
forearm at frames 30-38 (R93: 43-45), blade pitch -1 to -3 degrees there (level drive), wrist deviation toward
the little finger peaks at 36 degrees at frame 39 (R61: 28), flexion peaks 31 (R61: 25), relative to the guard
pose. The 36 degrees exceed the AAOS normal 30 for ulnar deviation and follow the author's direction that the
wrist tilts far forward for a stab; the cuff covers the wrist crease (Workbench close-ups `closeup/`).
Body SHA-256 `537de8c1f5581c2e19ffbd500c8bac4cb87b7c59c168ecd79c2d4c8605ac3a34`. Cloth: as R93.

R94 candidate `D:/CodexArtReviews/icon_bearer_thrust_r94/icon_bearer_thrust_r94_LOCAL.blend`, SHA-256
`8cfbf0e32351778d72e4ae1a85a76e1b3f7ec502fbba7d2f924d071d66bda560` (keep its `blendcache_` folder). Audit
(every 2nd frame 85-277): cape vs every listed body/gear mesh 0, banner vs helmet 0, cape raw self-contact max 62.
Media `thrust_review.gif`, `thrust_sheet_*.png`. Visual review (agent): side and quarter extension frames
opened; blade level and in line with the arm through the drive, cape swing as R93. Author review pending.

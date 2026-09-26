# Tunic skirt fix (candidate)

Isolated candidate, **not approved**. Nothing outside this folder was changed: the uniform-scale base,
`shared_humanoid.blend` and hoplite-actions' B1 files are only read.

`Byzantine_Spearman_SkirtFix_CANDIDATE.blend` is the uniform-scale spearman
(`candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`, sha256 `7da826f5...`) plus:

- 20 skirt helper bones (10 sections around the waist, 2 bones each), all children of `pelvis`;
- new weights on the 194 skirt vertices of `Male_Peasant_Body` (the tunic below the belt) and the 24
  vertices of `Byzantine_Mail_Front_Slit_Liner`;
- two Shrinkwrap safety nets on each of those meshes, after the Armature modifier, and a ground plane
  `Skirt_Ground_Collider` (hidden from renders) at the review ground, z -0.004;
- the skirt baked into all 9 actions of the file.

The 65 source bones and their rest matrices, every other vertex weight, the standing mesh (largest change
1.2e-7 m) and every body key are unchanged; `build_candidate.py` asserts all of this (`build_report.json`).

## Result in short

Better (before -> after, worst frame of each state unless said otherwise):

- The skirt never goes under the ground: lowest point -163 mm (backward death), -86 mm (forward death),
  -0.3 mm (sit) -> +1.5 mm in every frame of every state. The liner likewise (-88 -> +1.5 mm).
- The lying flap is gone: unsupported flat skirt ("sheet", see Measures) in backward-death phases 13-24
  was up to 1071 cm2, now at most 82 cm2.
- Crouch (backward-death phases 5-8): the front panels lie on the thighs instead of being pulled into a
  sheet between the knees. Sheet 376-528 -> 283-347 cm2, intersecting pairs 80-100 -> 22-45, depth
  16 -> 0 mm.
- Seated loop (sit phases 12-32): sheet 492 -> 87 cm2, pairs 128 -> 108, depth 40-70 -> 33 mm.
- Idle, walk, celebrate, melee: no new intersections except walk 14 -> 17 pairs (depth 1.3 -> 0 mm);
  stretch 0.55 / 1.53 -> 0.27 (idle / walk); sheet down (idle 106 -> 62, walk 125 -> 59 cm2). Loops close
  (idle seam 1.4 mm, walk 0.13 mm) and every solve repeats exactly (0.0 difference).

Not fixed, or worse (stated plainly):

1. **Landing and lying (backward-death phases 9-24): leg intersections.** Pairs per phase 0-106 ->
   36-110; the deepest skirt vertex is 36-80 mm inside a thigh, mostly the left one (before: 0-39 mm,
   because the skirt was under the ground instead). Diagnosed: 5-10 vertices, mostly on the front panel's
   hem blended between the `front_l` and `fside_l` sections (weights 0.58/0.42 and 0.84/0.16). The thigh
   pushes those two sections to different sides of it, blended vertices sit on the straight line between
   them, and the relax step then pulls both sections back into the thigh by 36-44 degrees. Mostly hidden
   inside the trousers in the renders, but real. Two quick fixes were tried and rejected (Trials).
2. **Crouch: the back panel still shows as a pale curtain (U) between the knees** (sheet 283-347 cm2, not 0).
3. **Sit-down transition (sit phases 6-7): a flat side flap**, sheet 239 -> 615 and 327 -> 431 cm2.
4. **Dig: more sheet while bent over.** B1 dig phases: pairs 95 -> 48 and depth 55 -> 40 mm are better,
   but sheet 144 -> 225 cm2 (phases 6-14) is worse. Raw full-frame dig: sheet 469 -> 652 cm2.
5. **Stretch ratio** of the worst edge is up to 4.5-7.0x in the backward death, sit and raw dig (was
   1.3-2.0x). These are short edges: from the absolute maxima they are at most 9-22 mm long at rest. The
   absolute worst stretch went down (backward death 102 -> 66 mm, raw dig 95 -> 63 mm) except sit
   (94 -> 100 mm).
6. **Pops**: largest frame-to-frame second difference of any skirt vertex, sit 17 -> 162 mm, backward-death
   phases 122 -> 477 mm, sit phases 74 -> 356 mm, melee phases 312 -> 445 mm. Phase lists jump between
   poses anyway, but the rise is real.
7. **Idle and walk look different, by design**: the skirt hangs from the pelvis instead of wrapping each
   thigh. Hem vertices move up to 100 mm (idle) / 199 mm (walk) from the base, mean 27 / 32 mm; at game
   size the hem reads about 2 px wider.
8. **B1 on the uniform base**: B1 was built on `shared_humanoid.blend`; world-matched onto the uniform base,
   parts of the cuirass, trousers and boots end up below the ground in the deaths, so `build_poses.py`
   lifts the pelvis by up to 71 mm (backward) and 17 mm (forward) before measuring. Worth a check by
   hoplite-actions.

## Method: skirt bones posed by a solver (option 1, rebuilt)

`skirt_rig.install(rig)` adds ten sections around the waist, five per side: front (22 deg from the
front), front-side (60), side of the front panel (100), side of the back panel (125) and back (158). The
tunic is two separate cloth panels (the side slits run up to the belt), so no section spans both. Each
section is two bones (z 0.925 below the belt to 0.765 m, then to the hem at 0.598 m, rest heights).
Below the belt (blend z 0.925 -> 0.835 m) the skirt and liner vertices move onto the skirt bones by
angle and height. The safety nets: "Skirt keeps off the legs" (Shrinkwrap PROJECT along the cloth normal
both ways, at most 40 mm, 3 mm offset, fading in below the belt) and "Skirt rests on the ground"
(nearest surface point, outside, 1.5 mm above the collider).

`skirt_rig.solve(rig)` poses the skirt bones for the current body pose, upper bones then lower bones:

1. follow: a section turns with its own thigh's swing only as far as the thigh swings into it
   (weight cos(a)^2), so crouching the front lies on the thighs while sides and back stay;
2. hang: as the pelvis tilts away from standing (ramp 6 -> 30 deg), the bones turn toward straight down;
3. push: a bone turns away from its thigh (and the rear ones from the buttocks) until the cloth it carries
   is 8 mm clear, or as close as at rest (thigh surface from a ray-cast radius table of the rest trousers);
4. relax: neighbouring sections of the same panel are pulled together where their tips would be more than
   25% further apart than at rest; then push and relax once more;
5. ground: a bone reaching below the ground turns up (at most 35 deg, 12 deg past horizontal), then
   shortens (down to 25%): the cloth piles up on the ground.

Every step is a continuous function of the pose (no history, no search that can jump), so loops close
and repeated solves are identical. `skirt_rig.bake(rig, action)` solves every frame, filters the result
over time (7-tap binomial, wrapping round for loops; on this file's actions it moves a bone tip at most
33 mm) and keys the skirt bones. Body keys are not touched.

## Options compared

| Option | What was built | Numbers (worst frame) | Verdict |
|---|---|---|---|
| 1 as briefed (`variants.py` thigh_follow) | each section follows its thigh at a fixed share (front 0.75 ... back 0.25), 75 deg limit, tips turned up to stay above the ground, same nets | pairs: idle 29 (base 0), backward death 226, sit 279, sit phases 298, raw dig 232, B1 dig 227; sheet: backward death 953, sit 1030 cm2; stretch 9.1x (sit phases) | rejected: one fixed share cannot both follow in a crouch and hang when lying; intersects even in idle |
| 1 rebuilt (`skirt_rig.py`) | see Method | see Validation | **chosen** |
| 2 corrective shape keys + ground clamp (`shapekey_evidence.py`) | tested against the chosen solver's shapes over 401 frames | 5 frame pairs with both thighs within 10 deg (relative to the pelvis) but pelvis tilt 30+ deg apart; their skirt shapes differ by up to 118.9 mm (backward death 11 vs 24), so any thigh-driven key is off by at least 59.5 mm in one of them; 59 frames touch the ground, which a key cannot know about | rejected |
| 3 baked cloth (`cloth_trial.py`, configs a / b) | skirt copy, band below the belt pinned, trousers, boots and ground collide, 30 fps | under the ground: -13 / -10 mm; backward death pairs 14 / 16 (fewer than the chosen fix), depth 78 / 61 mm, sheet 780 / 815 cm2; sit pairs 30, sheet 118 / 337; deterministic (0.0 mm) but jitter while the body holds still 21 / 36 mm per frame (1.3 / 2.2 px at 60 px/m); walk does not loop (seam 63 / 53 mm); billows over the chest at landing, strands when lying | rejected: ground, jitter at sprite size, needs a per-action bake with loop blending |

Trials after the build (not adopted, scripts in `trials/`):

- `third_push.py`, push once more after the final relax (the thigh wins over the cloth): backward-death
  pairs 151 -> 119 but depth only 79 -> 75 mm; sheet 390 -> 699 cm2, pops 146 -> 300 mm; forward-death
  phases depth 34 -> 75 mm; raw dig sheet 652 -> 953 cm2.
- `deep_net.py`, trousers net limit 40 -> 90 mm (65 mm gives the same depth): backward-death depth unchanged
  (79 mm), pairs 151 -> 168, stretch 4.7 -> 6.2x, raw dig stretch 7.0 -> 13.1x.

## Validation

Measures (`metrics.py`, identical code on before and after, evaluated meshes in world space):

- **low**: lowest skirt / liner point above the review ground (must be >= 0).
- **pairs**: intersecting triangle pairs between skirt and trousers; **depth**: deepest skirt vertex
  inside the trousers.
- **stretch**: worst skirt edge length against rest, as a ratio (x) and in mm.
- **sheet**: skirt faces within 37 deg of horizontal with nothing (leg, boot, body, cuirass, ground)
  within 60 mm straight below them, in cm2. Hanging cloth has almost none; the disc between the knees and
  the lying flap are exactly this.

The approved standing pose measures 0 pairs, 0 mm depth, no stretch and 21 cm2 sheet, identical on the
base and the candidate.
- **accel**: largest frame-to-frame second difference of any skirt vertex (pops).

States (495 poses): hoplite-actions' B1 frames (`art/hoplite/actions/b1/*.json`) world-matched onto the
base: idle (76 frames and 30 phases), walk (33 frames and 16 phases), melee (8 phases), backward and
forward death (46 / 41 frames and 24 phases each), sit (27 frames sit-down; 32 phases sit, rest, stand),
dig (15 phases), celebrate (8 phases). Also raw UAL2 donors retargeted as full-frame runs: dig
(Farm_Harvest f0-70) and celebrate (Yes f0-43), for the bake filter. Frame runs are measured as baked
(solved, then filtered); phase lists are solved pose by pose, as a builder gets them.

| State | skirt low mm | liner low mm | leg pairs | leg depth mm | stretch x | stretch mm | sheet cm2 | accel mm |
|---|---|---|---|---|---|---|---|---|
| idle | 551 -> 558 | 590 -> 611 | 0.0 -> 0.0 | 0.0 -> 0.0 | 0.55 -> 0.27 | 31 -> 22 | 106 -> 62 | 0 -> 1 |
| walk | 524 -> 559 | 566 -> 593 | 14 -> 17 | 1.3 -> 0.0 | 1.53 -> 0.27 | 39 -> 19 | 125 -> 59 | 59 -> 17 |
| celebrate (raw) | 558 -> 564 | 602 -> 619 | 0.0 -> 0.0 | 0.0 -> 0.0 | 0.67 -> 0.27 | 36 -> 22 | 90 -> 32 | 26 -> 6 |
| melee (phases) | 398 -> 382 | 527 -> 558 | 40 -> 17 | 16 -> 0.0 | 1.12 -> 0.97 | 60 -> 56 | 337 -> 244 | 312 -> 445 |
| death_back | -163 -> 1.5 | 193 -> 127 | 110 -> 151 | 39 -> 79 | 1.86 -> 4.68 | 102 -> 66 | 1104 -> 390 | 173 -> 146 |
| death_forward | -86 -> 1.5 | -88 -> 1.5 | 74 -> 89 | 39 -> 59 | 1.32 -> 0.82 | 72 -> 43 | 737 -> 433 | 141 -> 141 |
| sit | 4.3 -> 1.5 | 178 -> 385 | 128 -> 130 | 76 -> 63 | 1.29 -> 4.51 | 94 -> 100 | 492 -> 555 | 17 -> 162 |
| sit_loop (phases) | -0.3 -> 1.5 | 180 -> 370 | 128 -> 132 | 77 -> 65 | 1.29 -> 3.12 | 94 -> 81 | 492 -> 615 | 74 -> 356 |
| dig (raw) | 463 -> 357 | 342 -> 482 | 142 -> 150 | 69 -> 52 | 1.97 -> 7.04 | 95 -> 63 | 469 -> 652 | 24 -> 85 |
| death_back_phases | -145 -> 1.5 | 204 -> 115 | 106 -> 110 | 39 -> 80 | 1.82 -> 4.65 | 101 -> 54 | 1071 -> 385 | 122 -> 477 |
| death_forward_phases | -86 -> 1.5 | -88 -> 1.5 | 74 -> 74 | 40 -> 34 | 1.32 -> 0.82 | 72 -> 43 | 740 -> 317 | 75 -> 174 |
| walk_phases | 527 -> 562 | 567 -> 594 | 10 -> 9.0 | 0.0 -> 0.0 | 1.51 -> 0.29 | 39 -> 19 | 125 -> 62 | 85 -> 110 |
| idle_phases | 551 -> 558 | 590 -> 611 | 0.0 -> 0.0 | 0.0 -> 0.0 | 0.53 -> 0.27 | 31 -> 22 | 106 -> 62 | 0 -> 1 |
| dig_phases | 457 -> 351 | 333 -> 480 | 95 -> 48 | 55 -> 40 | 1.48 -> 1.60 | 70 -> 46 | 144 -> 225 | 178 -> 206 |
| celebrate_phases | 540 -> 545 | 590 -> 614 | 0.0 -> 0.0 | 0.0 -> 0.0 | 0.57 -> 0.31 | 35 -> 22 | 122 -> 62 | 36 -> 56 |

Maxima hide where the frames go. Mean pairs per frame / mean sheet: backward death 52 -> 45 / 404 -> 140
cm2, backward-death phases 48 -> 49 / 421 -> 117, forward death 36 -> 18 / 303 -> 185, sit 74 -> 46 /
242 -> 205, sit phases 109 -> 88 / 402 -> 140, B1 dig 73 -> 31 / 108 -> 125, melee 16 -> 3 / 186 -> 60.

Backward death, phase by phase (B1 24 phases): 1-4 buckle (pairs 0-101 -> 0-41); 5-8 crouch (above);
9-12 landing (low 186 / 105 / 17 / -67 -> 145 / 45 / 1.5 / 1.5 mm; depth 15-30 -> 41-78 mm); 13-24 lying
(low down to -145 -> 1.5 mm; sheet 275-1071 -> 0-82 cm2; pairs 0-85 -> 36-79; depth 0-39 -> 36-80 mm).

Loops: idle skirt seam 0.53 -> 1.4 mm (trousers 0.3), walk 0.13 -> 0.13 mm (trousers 0.13). Repeat solve:
0.0 in every state. All per-frame numbers: `validation.json` and `out/eval_*.json` (git-ignored).

## Review images (best first)

1. `review/death_back_before_after.png`: backward death, all 24 B1 phases (1-12 buckle and crouch, 13-24
   landing and lying). Each view is a before row over an after row: three-quarter (180 px/m), hips close-up
   (300 px/m), game camera facing 1 and facing 3 (60 px/m true size, enlarged 3x nearest-neighbour; the
   cross marks the pivot on the ground).
2. `review/sit_before_after.png`: sit down (phases 1-12) and the seated loop (15, 19, 23, 27, 31), same views.
3. `review/walk_before_after.png`: one B1 stride, 16 phases, same views.
4. `review/other_states_before_after.png`: forward death (every other phase), idle, melee, dig and
   celebrate (B1 phases), three-quarter and both game facings.

Spear and shield are hidden in every image and measurement.

## How to apply it to the base

The fix is scripted, not hand-made. On a base whose rest pose is the approved standing pose:

    blender --background -t 2 --factory-startup --python-exit-code 1 <base .blend> --python art/shared_humanoid/candidates/skirt_fix/build_candidate.py

records the base, runs `skirt_rig.install(rig)`, bakes every action of the rig with `skirt_rig.bake`,
checks that nothing else changed, and saves this folder's candidate (it never saves the base; about 60 s).
To promote it, either adopt the candidate file as the new base, or call `install` and `bake` from the
base's own build script (`install` refuses to run twice).

For the action builders (B1, B2, sprite renders):

- after posing a phase, call `skirt_rig.solve(rig)` (poses only the 20 skirt bones; no history, so any
  phase can be solved alone);
- for a full-frame action call `skirt_rig.bake(rig, action)`; re-running replaces only the skirt keys;
- the ground is `Skirt_Ground_Collider` at z -0.004 and `solve(rig, ground_z=...)`; move both if the
  ground differs;
- props do not collide with the skirt.

Limits: the constants in `skirt_rig.py` are calibrated to the uniform-scale base (rest = standing). They
do not fit `shared_humanoid.blend`, whose rest is the T-pose under a (1, 1, 0.9) parent. If the body mesh
or the tunic changes, install again on the new base: the tunic panels are found as the two largest
islands of `Male_Peasant_Body`.

## Reproduce

`run_all.ps1` rebuilds and re-validates everything headless at below-normal priority (about 8 minutes):
record the B1 poses (`record_b1_world.py`, on `shared_humanoid.blend`), put them on the base
(`build_poses.py`), build the candidate (`build_candidate.py`), evaluate before, after and option 1 as
briefed (`evaluate.py`), the cloth trials (`cloth_trial.py` a and b), the shape-key evidence, render
(`render_review.py`) and compose (`compose_review.py`) the sheets, and collect `validation.json`
(`summarize.py`). The trials in `trials/` run the same way (see their docstrings).

Inputs validated against: base sha256 `7da826f551e5...`; B1 json sha256 prefixes: celebrate
`e280120064c2`, death_back `216cd9d71ec3`, death_forward `ea91e07e313c`, dig `14730daf5f96`, idle
`cc20dd5ad371`, melee `3c575cafa861`, sit `3f999d2195fd`, walk `d422fb4e2ace`. Blender 4.4.0.

## Files

| File | What |
|---|---|
| `Byzantine_Spearman_SkirtFix_CANDIDATE.blend` | the candidate |
| `skirt_rig.py` | install, solve, bake (the fix) |
| `build_candidate.py`, `build_report.json` | builds and checks the candidate |
| `sf_lib.py` | paths, states, rig and pose helpers |
| `record_b1_world.py`, `build_poses.py` | B1 and raw donor poses on the base (`out/poses.npz`) |
| `metrics.py`, `evaluate.py`, `summarize.py`, `validation.json` | measures and results |
| `variants.py` | option 1 as briefed |
| `shapekey_evidence.py`, `cloth_trial.py` | options 2 and 3 |
| `trials/third_push.py`, `trials/deep_net.py` | rejected follow-up trials |
| `render_review.py`, `compose_review.py`, `review/*.png` | review images |
| `run_all.ps1` | reproduce everything |

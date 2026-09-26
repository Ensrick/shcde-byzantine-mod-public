# Tunic skirt fix (candidate, round 2)

Isolated candidate, **not approved**. Nothing outside this folder was changed: the uniform-scale base
and hoplite-actions' B2 files are only read. Round 1 (B1 poses, ten sections, the option comparison of
helper bones, shape keys and cloth) is commit `103b7df`.

`Byzantine_Spearman_SkirtFix_CANDIDATE.blend` is the uniform-scale spearman
(`candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`, sha256 `7da826f551e5...`) plus:

- a **centre-back slit** cut from the hem up to the belt: the skirt is now four panels (front-left,
  front-right, back-left, back-right; the front slit and the side slits were already there), so no
  panel spans both thighs. The cut adds 6 vertices to `Male_Peasant_Body`, each exactly on the vertex it
  was split from; UVs are per corner and unchanged, and the uncut mesh's corner normals are set back as
  custom normals, so the rest shape and shading do not change;
- 28 skirt bones: 14 sections around the waist (front half: slit edge, front, front-side, side; back
  half: side, back, slit edge), 2 bones each, all children of `pelvis`;
- new weights on the 200 skirt vertices and the 24 mail slit liner vertices (the base's weights are
  stored on the rig, property `skirt_base_weights`, for the fit);
- three Shrinkwrap safety nets on each of those meshes after the Armature modifier: off the trousers
  along the cloth normal (at most 40 mm), at the hip crease to the nearest trousers surface, above the
  ground; and a ground plane `Skirt_Ground_Collider` (hidden from renders) at z -0.004;
- the skirt baked into the file's 9 actions.

The 65 source bones and rest matrices, every other weight, the standing mesh (largest change 1.8e-7 m)
and every body key are unchanged; `build_candidate.py` asserts all of this (`build_report.json`).

## Targets (validated on the B2 builds, 298 poses)

| Target | Before | After | Met |
|---|---|---|---|
| Crouch sheet between the knees under 50 cm2 (backward death phases 5-8) | 263 / 381 / 467 / 457 | 39 / 25 / 15 / 15 | yes |
| No skirt vertex more than 10 mm inside a thigh, any frame | up to 77 mm | 0 mm in every frame of every state | yes |
| Sit phases 6-7 without the flap (sheet cm2) | 263 / 433 | 162 / 104 | **no**, smaller only |
| Dig sheet no worse than before | 132 cm2 | 104 cm2 | yes |
| Idle hem within about 30 mm of the base | | 12 mm (mean 3) | yes |
| Idle and walk no wider at game size (57.37 px/m) | | idle +0.5 px, walk +0.8 px at facing 1; at most +0.1 px at facing 3 | **no**, under a pixel |
| Jumps: no skirt vertex moves more than about 1.5x the nearest trousers vertex between poses (worst excess, mm) | melee 26, backward death 37, forward death 17, sit 8, dig 60, walk 26 | 65, 69, 91, 140, 57, 26 | **no** |

"Sheet": skirt faces within 37 deg of horizontal with nothing (leg, boot, body, cuirass, ground) within
60 mm straight below. "Inside a thigh": the deepest skirt vertex inside the trousers (any part).
"Jump": for consecutive poses (and last to first for loops), each skirt vertex's move minus 1.5 times
the move of the trousers vertex nearest to it; the worst over all vertices and pairs.

## Method

`skirt_rig.solve(rig)` poses the skirt bones for the current body pose, upper bones then lower bones:

1. **Fit.** Each bone runs through its section's belt, joint and hem points where the base's own
   skinning puts them (weights interpolated from the nearest vertices of the same panel), twisted like
   the cloth it carries (weighted least squares), and gathered or stretched like the base (bone scale).
   Near standing this is the whole answer, so idle and walk keep the approved wrap.
2. **Drape.** As the pelvis drops 0.10 -> 0.25 m or tilts 20 -> 45 deg from standing, the fit gives way
   to the drape: a bone's cloth rests on its own thigh where that side of the thigh faces up and the
   thigh leans from vertical (the tip pulled onto the thigh surface, 20 mm off it), and hangs straight
   down where it does not (beside a flexed thigh, behind it, off a lying body). The side is taken from
   the section's rest direction turned with the thigh, so it cannot flip with small pose changes.
3. **Push.** In the drape, a bone turns (at most 50 deg) away from its thigh until the cloth it carries
   clears both thighs and both calves (and, for the rear sections, the buttocks) by 8 mm.
4. **Relax.** In the drape, neighbouring sections of the same panel are pulled together where their
   tips would be more than 25 % further apart than at rest; then push and relax once more.
5. **Ground.** A bone that would reach below the ground turns up (at most 35 deg), then shortens: the
   cloth piles up where it touches the ground.

Every step is a continuous function of the pose with no history, so a pose solves the same every time
(repeat solve 0.0 in every state) and the idle and walk loops close (seams 0.6 mm and 0.0 mm).
`skirt_rig.bake(rig, action)` solves every frame, filters over time (1-2-1) and keys the bones; phase
lists are baked unfiltered (see Integration).

Tried in round 2 and not kept (numbers on the B2 poses, measured before the centre-back cut reached the
hem; the kept version was re-measured after):

- A rigid least-squares fit per bone instead of the belt/joint/hem points: idle hem 37 mm and walk 149 mm
  from the base (the base gathers the cloth at the hip crease, which a rigid bone cannot).
- A vertex-level cloth drape (skirt vertices falling under gravity, held by their edges and the limbs,
  then the bones fitted to it): the skirt rows are 7-10 cm apart, so the thighs passed between the
  vertices; pairs up to 389, depth up to 80 mm.
- A sequence limiter that blends neighbouring poses' skirt bones until the jump cap holds: pairs up to
  204, sheet up to 325 cm2, walk 117 mm off the base, and dig and melee still over the cap.
- The front panel always resting on its thigh: depth 0 everywhere but crouch sheet 54-66 cm2 and seated
  sheet 101 cm2. Smoothing directions across a panel instead of the relax: forward-death sheet 451-485
  cm2. No push for cloth resting on its thigh: depth 66-72 mm. Wider fit/drape ramps: no change.

## Validation (before -> after, worst frame)

| State | skirt low mm | leg pairs | leg depth mm | stretch x | stretch mm | sheet cm2 | jump excess mm |
|---|---|---|---|---|---|---|---|
| idle (76 frames) | 559 -> 558 | 0 -> 0 | 0 -> 0 | 0.50 -> 0.29 | 28 -> 16 | 104 -> 50 | 0 -> 0 |
| walk (33 frames) | 534 -> 537 | 0 -> 0 | 0 -> 0 | 1.43 -> 0.50 | 37 -> 27 | 124 -> 107 | 26 -> 26 |
| walk phases | 537 -> 537 | 0 -> 0 | 0 -> 0 | 1.41 -> 0.51 | 37 -> 28 | 122 -> 102 | 48 -> 51 |
| walk midpoints | 534 -> 534 | 0 -> 0 | 0 -> 0 | 1.43 -> 0.51 | 37 -> 28 | 124 -> 114 | 48 -> 54 |
| celebrate | 547 -> 546 | 0 -> 0 | 0 -> 0 | 0.48 -> 0.31 | 31 -> 17 | 102 -> 82 | 2 -> 0 |
| melee, level | 398 -> 386 | 43 -> 11 | 14 -> 0 | 1.03 -> 0.57 | 55 -> 46 | 199 -> 157 | 26 -> 65 |
| melee, up | 397 -> 384 | 48 -> 11 | 17 -> 0 | 1.03 -> 4.41 | 55 -> 46 | 199 -> 150 | 26 -> 67 |
| melee, down | 399 -> 388 | 36 -> 11 | 14 -> 0 | 1.03 -> 0.57 | 55 -> 47 | 199 -> 158 | 26 -> 64 |
| dig | 461 -> 386 | 95 -> 67 | 73 -> 0 | 1.35 -> 1.24 | 67 -> 67 | 132 -> 104 | 60 -> 57 |
| death, backward | -160 -> 1.5 | 113 -> 25 | 70 -> 0 | 2.02 -> 1.36 | 102 -> 70 | 926 -> 162 | 37 -> 69 |
| death, forward | -9.9 -> 1.5 | 72 -> 37 | 39 -> 0 | 1.33 -> 0.97 | 72 -> 46 | 704 -> 322 | 17 -> 91 |
| sit and rest | 15 -> 1.5 | 126 -> 65 | 77 -> 0 | 1.32 -> 7.09 | 96 -> 71 | 433 -> 191 | 8 -> 140 |

Means per frame (pairs / sheet): backward death 47 -> 10 / 371 -> 28 cm2; forward death 36 -> 13 / 307 ->
129; sit 105 -> 34 / 288 -> 52; dig 67 -> 32 / 112 -> 75; melee 11 -> 3 / 155 -> 99. Backward death lying
(phases 13-24): lowest point down to -160 mm -> +1.5 mm, sheet 238-926 -> 0-53 cm2. Seated loop (sit
12-32): sheet 322 -> 20-27 cm2, pairs 122 -> 36. Idle and walk against the base: hem at most 12 mm
(idle) and 29 mm (walk), means 3 and 5 mm. All per-frame numbers: `validation.json` and
`out/eval_*.json` (git-ignored).

## Failures, stated plainly

1. **Jumps are larger than the base's** in the melee (26 -> 65 mm), the deaths (37 -> 69, 17 -> 91) and
   the sit (8 -> 140, sit-down phases 4-9). The drape switches in as the pelvis drops, and the push and
   relax move whole sections between some phases. The cap is not met. Idle, walk and dig are at the
   base's level.
2. **Sit-down phases 6-10 keep a side flap**: sheet 162 / 104 / 191 / 145 / 180 cm2 in phases 6-10
   (before 263 / 433 / 359 / 267 / 169; phase 10 is worse). Smaller, not gone; the seated loop itself is
   clean (20-27 cm2).
3. **Crouch, close-up**: the back halves hang behind the thighs and still show as a pale curve between
   the knees in the hips close-up at phases 7-8. It is hanging cloth (the sheet measure counts 15 cm2),
   not the old disc, but it is visible.
4. **Forward death lying (phases 17-24)**: sheet 122-322 cm2 (before 267-704), mostly on the lower bones
   of the back halves (back and back-slit sections) lying over the backs of the thighs.
5. **Stretch on short edges**: sit phase 6 at 7.1x (38 mm) and melee-up phase 8 at 4.4x (46 mm).
6. **Idle and walk are up to 0.8 px wider** at facing 1 (walk 0.8, idle 0.5), within a pixel but not
   strictly no wider.

## Review images (best first)

1. `review/death_back_before_after.png`: backward death, all 24 B2 phases (1-12 buckle and crouch, 13-24
   landing and lying). Each view is a before row over an after row: three-quarter (180 px/m), hips
   close-up (300 px/m), game camera facing 1 and facing 3 (57.37 px/m true size, enlarged 3x
   nearest-neighbour; the cross marks the pivot).
2. `review/sit_before_after.png`: sit down (phases 1-12) and the seated loop (15, 19, 23, 27, 31).
3. `review/walk_before_after.png`: one B2 stride, 16 phases.
4. `review/other_states_before_after.png`: forward death (every other phase), idle, melee (level), dig,
   celebrate; three-quarter and both game facings.

Spear, shield and tools are hidden in every image and measurement.

## How to apply it to the base

    blender --background -t 2 --factory-startup --python-exit-code 1 <base .blend> --python art/shared_humanoid/candidates/skirt_fix/build_candidate.py

records the base, runs `skirt_rig.install(rig)` (the cut, bones, weights, nets), bakes every action of
the rig with `skirt_rig.bake`, checks that nothing else changed and saves this folder's candidate (the
base is never saved; about 220 s). To promote it, adopt the candidate as the new base, or call `install`
and `bake` from the base's own build script (`install` refuses to run twice). Pipelines that pose the
base themselves: see Integration.

Limits: the constants in `skirt_rig.py` are calibrated to the uniform-scale base (rest = standing). If
the tunic changes, install again on the new base. Props do not collide with the skirt.

## Integration

Two consumers, both on the uniform-scale base. Every number below was measured with
`check_integration.py` (results in `integration_check.json`; no file was saved).

**Install.** Put this folder and `art/tools` on `sys.path` (`bake` and `verify(rig, action)` import
`anim_cookbook`) and `import skirt_rig as sr`. Open the uniform-scale base
(`art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`, what
`b2_common.BASE` opens) or a file saved from it such as `Hoplite_B2_Actions.blend`, and call
`sr.install(bpy.data.objects["Shared_Humanoid_CC0_Rig"])` once, in memory:

- first, before `b1.Ctx()` or anything else that reads the body mesh: the centre-back cut adds 6
  vertices at the end of `Male_Peasant_Body` (existing indices unchanged), and `Ctx` sizes its
  per-vertex masks when it is created;
- it reads only rest data and leaves the rig's pose and action as they are (0.1 s); it raises
  `ValueError` if the skirt bones are there already, as in this folder's candidate;
- it adds 28 bones `skirt_<section>_<l|r>_<1|2>` (sections `slit`, `front`, `fside`, `sidef`, `sideb`,
  `back`, `bslit`; children of `pelvis`) and their weights on `Male_Peasant_Body` and
  `Byzantine_Mail_Front_Slit_Liner`; on both meshes, vertex groups `skirt_collide`, `skirt_crease`,
  `skirt_ground` and three Shrinkwrap modifiers after the Armature modifier ("Skirt keeps off the legs"
  and "Skirt clears the hip crease", target `Male_Peasant_Legs`; "Skirt rests on the ground", target
  `Skirt_Ground_Collider`); the plane `Skirt_Ground_Collider` (z -0.004, hidden from renders); the rig
  properties `skirt_base_weights` and `skirt_fix_version` (2).

**sprite-export: one pose at a time.** Once a frame's pose is complete (in `render_sprites.py`, at the
end of `pose(rec)`, after `b1.apply_pose` and the state's extras), call `sr.solve(rig)`, then render.
It updates the view layer, reads only body bones and poses only the 28 skirt bones (0.2 s). Keep no
action on the rig while rendering (`b1.apply_pose` removes it): the keys of an assigned action replace
pose values whenever the animation is evaluated. The skirt does not depend on the facing (identical at
all 8 turntable facings in the check), so solving once per phase and reusing `arr = sr.capture(rig)`
with `sr.apply(rig, arr)` for the other facings and passes gives the same frames. The default
`ground_z` (-0.004) is the B2 and sprite ground; if the ground moves, pass `sr.solve(rig, ground_z=...)`
and move `Skirt_Ground_Collider` with it.

**hoplite-actions: whole actions.** After `install`, bake each body action of the rig (not the
`<action>__<object>` prop actions):

- full-frame runs (`Hoplite_B2_Idle`, `Hoplite_B2_Walk`): `sr.bake(rig, action)`, solved at every integer
  frame of the action's range and filtered 1-2-1 over time (wrapping round when the run loops);
- phase lists (every `*_Phases` action and `Hoplite_B2_Walk_X`): `sr.bake(rig, action, filtered=False)`,
  each phase solved alone, the same skirt sprite-export renders for it.

`bake` keys location, rotation and scale of the 28 skirt bones, leaves the body keys alone, replaces its
own keys when run again (re-bake after any change to the body keys), records its frames and filter on
the action (property `skirt_bake`) and leaves the action assigned, so assign the file's opening action
afterwards. In `assemble_b2.py`: `install` as the first line of `main()`, one bake per entry of `bodies`
after the state loop, before the idle is played for the save. About 0.22 s per frame (the 76-frame idle:
17 s).

**Determinism.** `solve` is a pure function of the body pose (the pose matrices of the pelvis, spine,
thighs and calves), the rig's height above the ground, `ground_z` and the install. It never reads the
skirt bones or another frame, uses no random numbers and runs a fixed number of iterations, so the same
pose gives bit-identical skirt bones in any order, at any facing and in any session (Blender 4.4.0).
Repeat solves differ by 0.0 in every B2 state, and the candidate, a fresh install on the base and a fresh
install in `Hoplite_B2_Actions.blend` all reproduce the reference solves exactly. `bake` adds only a
fixed filter over the action's own frames: the same action always gets the same keys.

**Verify.** Tolerance `sr.TOLERANCE` = 1e-4 (location in m, quaternion component, scale; q and -q count
as equal). One call, after `install`, in the integration's own file:

    r = sr.verify(rig)            # sprite-export
    r = sr.verify(rig, action)    # hoplite-actions, once per baked action
    assert r["ok"], r

`verify(rig)` puts the 10 poses of `reference_solves.json` (B2 idle, walk, melee, melee up, dig, sit x2,
backward death x2, forward death, as solved on this folder's candidate) on the rig, solves them and
compares the skirt bones. With an action it also re-solves every baked frame (filtered as recorded) and
checks that all 280 skirt curves are keyed. It puts the rig's action, frame and pose back; about 2 s,
plus 0.23 s per action frame. Measured: reference 0.0 on the candidate, on the base and in
`Hoplite_B2_Actions.blend`; baked full-frame runs 6e-8 (keys are 32-bit floats), phase lists 0.0; the
10 reference phases posed by the sprite steps (install, `b1.Ctx`, `attach_spear_to_palm`, `b1.apply_pose`
from the B2 JSONs, `solve`; `--sprite-steps`) 0 to 2.1e-6 at facings 0, 3 and 6. An error over 1e-4
means a different base, install or `skirt_rig.py`, a rig moved up or down, or a solve that ran before
the pose was complete.

## Reproduce

`run_all.ps1` rebuilds and re-validates everything headless at below-normal priority (about 15
minutes): the B2 poses on the base (`build_poses.py`), the candidate (`build_candidate.py`), before and
after (`evaluate.py`), the review panels (`render_review.py`) and sheets (`compose_review.py`),
`validation.json` (`summarize.py`), `reference_solves.json` (`make_reference.py`) and the integration
checks on the base and the candidate (`check_integration.py`). The `Hoplite_B2_Actions.blend` entry of
`integration_check.json` came from `check_integration.py -- --tag hoplite_b2_actions --full
Hoplite_B2_Idle Hoplite_B2_Walk --phases Hoplite_B2_Sit_Phases Hoplite_B2_Death_Back_Phases
Hoplite_B2_Dig_Phases` on that file (never saved).

Validated against: base sha256 `7da826f551e5...`; B2 json sha256 prefixes celebrate `b7853f2f068a`,
death_back `1f083608d3d3`, death_forward `db4fd9bab879`, dig `22121a2a5a80`, idle `06257c80d11f`, melee
`5a621f67163d`, melee_down `293fea124cb6`, melee_up `33fbaa5c9f3f`, sit `10f198dc98eb`, walk `bf899b0ddab0`
(death_back_arrow has the same body keys as death_back and is left out). Blender 4.4.0.

## Files

| File | What |
|---|---|
| `Byzantine_Spearman_SkirtFix_CANDIDATE.blend` | the candidate |
| `skirt_rig.py` | install (cut, bones, weights, nets), solve, bake, verify |
| `reference_solves.json`, `make_reference.py` | the reference poses and solves `verify` checks against |
| `check_integration.py`, `integration_check.json` | the integration checks and their results |
| `build_candidate.py`, `build_report.json` | builds and checks the candidate |
| `sf_lib.py` | paths, the B2 states, pose helpers |
| `build_poses.py` | the B2 poses on the base (`out/poses.npz`) |
| `metrics.py`, `evaluate.py`, `summarize.py`, `validation.json` | measures and results |
| `render_review.py`, `compose_review.py`, `review/*.png` | review images |
| `run_all.ps1` | reproduce everything |

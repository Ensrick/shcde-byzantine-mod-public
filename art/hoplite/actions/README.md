# Hoplite actions

The Hoplite's animations, built in stages with the method in
[`ANIMATION_PLAYBOOK.md`](../../ANIMATION_PLAYBOOK.md), for the Pikeman carrier's slots in
[`../CARRIER_PIKEMAN.md`](../CARRIER_PIKEMAN.md).

- **Stage A, donors:** [`DONORS.md`](DONORS.md) chose a donor clip per action from the auditions in
  `audition/`.
- **Stage B1, body motion (this folder, 2026-09-25):** every Pikeman state on the plain shared body,
  fitted to its exact phase budget. Arms and props are placeholders.
- **Stage B2, equipped:** the uniform-scale base with helmet, cuirass, shield and spear; weapon-led
  spear lines and the shield layer, in every Pikeman state: idle, walk, melee (all three pitch
  blocks), the three deaths with prop release (and the arrow variant), dig, celebrate and sit. Still
  open: grip-wrap's final grip (a palm-socket swap and a rerun of the B2 builders).

## B2 states

Every B2 builder opens
`art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`,
writes `b2/<state>.json` (sources, keeps, spear and shield targets, checks) and renders into
`_work/b2/`; `py -3 art/hoplite/actions/b1_sheet.py <state> b2` composes `review/b2_<state>_sheet.png`.
Each sheet ends with an approved-vs-new strip at the game camera (facings 1 and 3, same scale).

| State | Builder | Arms | Review |
|---|---|---|---|
| Idle | `b2_idle.py` | approved carry pose plus a little breathing; spear butt kept 5 mm off the ground | `review/b2_idle_sheet.png`, `review/b2_idle_game_timing_40fps.mp4` |
| Walk | `b2_walk.py` | spear vertical at the carry grip, riding the chest plus 15 % of the donor's hand swing | `review/b2_walk_sheet.png`, `review/b2_walk_game_timing_40fps.mp4` |
| Melee, level (354-417) | `b2_melee.py` | underarm thrust 1-4 and overhead stab 5-8 on authored spear lines; shield guard | `review/b2_melee_sheet.png`, `review/b2_melee_game_timing_40fps.mp4` |
| Melee, up (290-353) | `b2_melee.py -- up` | the same lines turned 20 deg up, chest 4 deg back, gaze 12 deg up, shield face 10 deg up | `review/b2_melee_up_sheet.png`, `review/b2_melee_up_game_timing_40fps.mp4` |
| Melee, down (418-481) | `b2_melee.py -- down` | the same lines turned 20 deg down, chest 6 deg forward, gaze 15 deg down, grip 6 cm higher | `review/b2_melee_down_sheet.png`, `review/b2_melee_down_game_timing_40fps.mp4` |
| Death, backward (602-793) | `b2_death.py -- back` | Death01 as in B1; shield let go at phase 2 (lands face up at the left by 7), spear at 6 (flat at the right by 11) | `review/b2_death_back_sheet.png`, `review/b2_death_back_game_timing_40fps.mp4` |
| Death, backward with arrow (794-985) | `b2_death.py -- back_arrow` | the same, with an arrow in the right breast from phase 1 and a blood pool in phase 24 | `review/b2_death_back_arrow_sheet.png`, `review/b2_death_back_arrow_game_timing_40fps.mp4` |
| Death, forward (986-1177) | `b2_death.py -- forward` | kneel and fall face down as in B1; shield let go at 2, spear at 5; blood pool in 24 | `review/b2_death_forward_sheet.png`, `review/b2_death_forward_game_timing_40fps.mp4` |
| Sit and rest (222-253) | `b2_sit.py` | spear held upright in the right fist, sliding through it so the butt rests on the ground; shield set down face up at his left from phase 2 (the left hand goes to the ground) | `review/b2_sit_sheet.png`, `review/b2_sit_game_timing_40fps.mp4` |
| Celebrate (128-191) | `b2_celebrate.py` | 1-4 the spear held point up in the right fist, pumped from beside the helmet to overhead; 5-8 the shield raised on the left beside the head, pumped high, middle, low, middle; the other hand keeps the idle's carry | `review/b2_celebrate_sheet.png`, `review/b2_celebrate_game_timing_40fps.mp4` |
| Dig moat (482-601) | `b2_dig.py` | shovel in both hands (right hand at the top, left lower); shield on the back sling, spear strapped across it; soil on the blade 10-14, flung in 15 | `review/b2_dig_sheet.png`, `review/b2_dig_game_timing_40fps.mp4` |

B2 method (`b2_common.py`, on top of `b1_common.py`):

- **Scale:** one game scale for every state, 57.37 px/m: the approved guard idle's helmet top sits
  84.5 px above the pivot, like the native Pikeman's.
- **Upright layer:** `upright_full` gives spine, neck and head the approved guard idle's full
  orientation (tilt, side tilt and turn). The melee sets its chest pitch against the approved chest
  (`set_chest_pitch`), so the fighting crouch does not tip the chest forward; phase 1 matches the
  approved chest, neck, head and right clavicle to 0.0 deg.
- **Spear:** moved onto the manifests' palm socket (`attach_spear_to_palm`). A state authors the
  spear's grip point and shaft direction; the right arm is solved to it. Near the rest pose
  (idle, walk) `place_spear` re-aims the donor arm; far from it (melee) `place_spear_ik` solves the arm
  analytically: hinge elbow, forearm twist up to 100 deg, the shaft roll and elbow swivel searched for
  the least wrist bend, with a torso and head clearance cost. Swapping in grip-wrap's grip changes only
  the palm socket; the spear lines stay.
- **Shield:** `place_shield` puts the strap socket at an authored centre and facing, with the upper arm
  rolled so the elbow bends as a hinge.
- **Checks:** `prop_overlaps` counts triangle intersections of the spear and shield with the body, the
  other arm and each other (the spear's own grip hand is reported apart).
- **Dropped props (deaths):** held until their release phase, the spear sliding through the fist so
  its butt stays off the ground as the body sinks; then the spear tips over its butt and the shield
  moves off along its face and turns over, both accelerating, until they lie flat on the ground clear
  of the body. The per-phase prop transforms (armature space) are saved in `b2/death_*.json` for the
  assembly; `render_views(hook=...)` applies them in the renders. The arrow and the blood pool are
  built by the script.
- **Tools (dig):** the shovel (built by the script) is tool-led: each phase states an intent (blade
  tip, shaft elevation) and `shaft_line` searches around it for a line both hands reach with the
  shaft clear of the body, re-scoring the best lines with both arms solved. The left hand uses the
  right palm socket mirrored across the hand's local YZ plane (`palm_socket("l")`; the base's finger
  poses are exact mirror images in that convention). The shield rides the gear manifest's
  `upper_back_shield_sling`, moved 75 mm further off the back so it clears the deepest bend and twist.

## B1 states

| State | Carrier slots and phases | Builder | Sources | Review |
|---|---|---|---|---|
| Idle | 192-221; 30, front only, played back and forth | `build_idle.py` | UAL2 `Idle_Shield_Loop`, one half-breath (f44-f62) | `review/idle_sheet.png`, `review/idle_game_timing_40fps.mp4` |
| Walk | 0-127 + `x`; 16 per stride + 16 midpoints | `build_walk.py` | UAL1 `Walk_Loop`, 32 samples evenly in time | `review/walk_sheet.png`, `review/walk_game_timing_40fps.mp4` |
| Melee | 290-481; 8 (thrust 1-4, overhead 5-8) | `build_melee.py` | UAL1 `Punch_Cross` f0/f8; UAL2 `OverhandThrow` f0-f10 | `review/melee_sheet.png`, `review/melee_game_timing_40fps.mp4` |
| Death, backward (A and B) | 602-985; 24 | `build_death_back.py` | UAL1 `Death01` f0-f45 | `review/death_back_sheet.png` |
| Death, forward (C) | 986-1177; 24 | `build_death_forward.py` | UAL1 `Fixing_Kneeling` f0-f21, topple to UAL1 `Swim_Fwd_Loop` f16 | `review/death_forward_sheet.png` |
| Sit and rest | 222-253; 32, front only | `build_sit.py` | UAL2 `LayToIdle` f46-f20 backwards; `Idle_Shield_Loop` breath | `review/sit_sheet.png` |
| Dig moat | 482-601; 15, loop (fill plays it backwards) | `build_dig.py` | UAL2 `Farm_Harvest` f6-f48; authored load, fling and recover | `review/dig_sheet.png` |
| Celebrate | 128-191; 8 (pump 1-4, cheer 5-8) | `build_celebrate.py` | Pose targets on the idle | `review/celebrate_sheet.png` |

All donor clips are from the free Quaternius Universal Animation Library 1 and 2 Standard files,
which are CC0 (`../../shared_humanoid/assets/`). Each builder's `b1/<state>.json` records the exact
source frames, keep values, edits and check results. The game-timed movies play the carrier's own
tables at 40 updates per second.

## Method, shared by every builder (`b1_common.py`)

- **Retarget:** donors go through `anim_cookbook.retarget_action`.
- **Upright layer:** `layered_rotation` with per-region keep values (playbook 5.3). The posture gives
  each spine, neck and head bone the approved guard idle's forward tilt, which removes the UAL
  forward lean and bowed head.
- **Arms:** the approved carry pose where the arms hold gear still (idle, walk, sit).
- **Ground calibration:** one pelvis-height shift (+15.4 mm on this base) puts the canonical
  staggered stance's soles on the ground in every state.
- **Feet:** locked per playbook 5.5 step 4. The canonical stance is pinned at the start of idle,
  melee, deaths, sit and dig, and the walk's feet are locked to a moving ground.
- **Ground clearance:** the whole body is lifted only where a solid part would go below the ground.
  The tunic skirt is checked separately.
- **Phases:** spaced by motion (playbook 5.9), with some time mixed in for the falls. The walk is
  spaced evenly in time, because the carrier advances one phase per movement step.
- **Fingers:** never keyed (`anatomy_map.json` protection policy).

## Rebuild

```powershell
pwsh -File art/hoplite/actions/run_b1.ps1
```

This runs every builder in order (the idle first: sit and celebrate read `b1/idle.json`), writes the
sheets, and assembles `Hoplite_B1_Actions.blend`: the plain body with 14 named actions
(`Hoplite_B1_<State>` and `Hoplite_B1_<State>_Phases`, where frame n is carrier phase n).

To move the actions onto another base, open that base and run `retarget_b1.py` with an output path.
On the uniform-scale candidate every body joint retargets exactly: single-child joints 0.0°, worst
multi-child joint 1.48°. Rerunning the builders on the new base is still the better path for B2,
because it redoes the ground calibration and the foot locks for the new proportions.

## Open issues

- **Tunic skirt:** it is cloth skinned to the pelvis and thighs. It sinks up to 153 mm into the
  ground in the backward death, 81 mm in the forward death, and stretches into a disc between the
  knees when sitting. This needs a garment fix; animation can't solve it.
- **Walk stride:** the ground moves 1.31 m per 16-phase cycle. The carrier covers two tiles per
  cycle, and the tile size at our render scale is not measured yet.
- **References on a new base:** resolved for B2. `references()` reads the guard idle migrated into the
  open base, and the skirt split uses the base's belt buckle height.
- **B2 spear wrist (placeholder grip):** with the manifests' palm socket the shaft crosses the fist at
  a hammer-grip angle, so the level block's underarm guard and thrust need 37-72 deg of wrist bend and
  its overhead 45-60 deg (the cocked pose 1 deg); the thrust frame reaches 68 deg (up) and 86 deg
  (down). Grip-wrap's solved grip should lower this; the arm solve reruns
  unchanged.
- **B2 melee regrip:** phase 8 (overhand) leads straight into phase 3 (underarm) in the carrier's
  fourth variant, so the grip change happens between two frames.
- **B2 dig, spear on the back:** the 2.86 m spear strapped along the back stands about 1.8 m above the
  shoulder and swings forward over the head as he bends, so it dominates the digging silhouette. The
  alternative is to plant it in the ground beside him; the author's call.

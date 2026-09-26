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
  blocks), the three deaths with prop release (and the arrow variant), dig, celebrate and sit. The
  right hand holds the spear in grip-wrap's power grip
  (`../../shared_humanoid/candidates/grip_wrap_solver/uniform_neutral_cup/power_grip_hand_local.json`)
  in every state.
- **Stage B3, the author's review of B2 (2026-09-26, night shift):** the nine revisions in
  `../../NIGHT_SHIFT.md` ("Hoplite"), one at a time, next to B2 (B2's files are kept).

## B3 states

Every B3 builder imports `b3_common.py` after `b2_common.py`: it writes `b3/<state>.json` and renders
into `_work/b3/`; `py -3 art/hoplite/actions/b1_sheet.py <state> b3` composes
`review/b3_<state>_sheet.png`. The right hand takes its digits from
`grip/power_grip_hand_local_b3.json` (below); the palm socket, knuckle row and straight-wrist channel
are grip-wrap's, so B2's grip checks apply unchanged.

| Item | Builder | What changed | Checks | Review |
|---|---|---|---|---|
| 1. Pinky | `b3_grip_pinky.py`, `b3_idle.py` | The pinky was nearly straight (knuckle 9.7 deg from straight, middle phalanx 21.5 mm off the shaft). Now curled 32 / 80 / 60 deg from straight (knuckle, middle, end), the knuckle turned 15 deg so it wraps round the shaft's side; every other digit unchanged. `grip/power_grip_hand_local_b3.json` is grip-wrap's file with the pinky replaced; the idle is B2's motion with it (body keys identical) | enclosure gate PASS: pinky overlap 1.84 mm (limit 2), middle pad 7.4 mm (ring 8.2), sweep 94 -> 135 deg; idle wrist 4.5, knuckle row 0.0 | `review/b3_pinky_hands.png`, `review/b3_idle_sheet.png`, `review/b3_idle_game_timing_40fps.mp4` |
| 2. Walk elbow | `b3_walk.py` (`b3_common.smooth_spear_arm`, `elbow_path`) | Cause: b2_walk solved the spear arm afresh on every sample, and with the spear vertical a nearly flat valley of arms holds it with an equally straight wrist (the hand's roll round the shaft trades against the elbow swivel); neighbouring samples picked different arms, so the elbow jumped and came back while the fist moved 3 mm. The donor was not involved (the right arm is fully re-solved). Now the first pass's rolls and swivels are fitted by a smooth loop (mean plus two harmonics over the 32 samples) and every sample is solved again at exactly those values | right elbow in the chest's frame, largest step between samples 32.1 mm (samples 20-21) -> 4.1 mm, largest kink 33.1 -> 0.9 mm, forearm turn per sample 5.3 -> 1.0 deg; wrist 7.0 (limit 8), knuckle row 0.0; shield arm unchanged (3.3 mm) | `review/b3_walk_sheet.png`, `review/b3_walk_game_timing_40fps.mp4` |
| 3. Melee, all three heights | `b3_melee.py` (one process builds level, up and down) | B2's 2 and 3 were two nearly identical draw poses, so the whole thrust happened in one table entry (3-4). Now 1 guard, 2 wind-up (weight back, hips and chest turned back, lead foot lifting, spear drawn back), 3 drive (the thrust's in-between: foot down, halfway round and forward), 4 thrust; 6 raise (halfway to the cock), 7 cocked, 8 strike with a lower fist, the lead foot in one place in 3, 4, 7 and 8, so variant 3's 8-to-3 step is smaller. Less chest and hip turn than B2, so the left shoulder and the shield stay forward; the shield holds its place and advances with the head (B2's guard is already at the upper arm's reach). Up and down: spear lines, chest and gaze 14, 10 and 8-10 deg (B2 20, 15, 12-15) | largest move in any table step (joints / tip, game px), level: 1-2 10/12, 2-3 21/21, 3-4 18/18, 5-6 14/9, 6-7 17/7, 7-8 26/26, 8-3 36/12 (B2: 3-4 36/36, 8-3 50/30); face to shield, closest per height: level 196, up 172, down 169 mm (B2: 135, 107, 100; per phase in `checks.face_to_shield`); wrist 7.3 (limit 8), knuckle row 0.0; no prop overlaps besides the grip | `review/b3_melee_sheet.png`, `review/b3_melee_game_timing_40fps.mp4` |
| 4. Dig and fill moat | `b3_dig.py` | No spear (hidden); the shield slung across his back (the gear file's back sling, turned a quarter so bent over he does not carry it over his head). A 1.30 m shovel: left hand over the shaft at its top on his hip, right hand under it lower down, both thumbs toward the blade; the shaft slopes from the hip to the blade instead of standing upright with the hands stacked (the auger). The shovel follows keyed places through a smooth closed loop (each key searched a little for a line both hands reach, clear of the body), the body keyed lean, chest turn, knee bend and weight; each arm's hand turn and elbow swivel chosen for the whole loop at once (dynamic programming with costs on turning between phases), then smoothed. 1 ready, 2-3 lower, 4 blade in, 5-6 push (sound at 6), 7-8 lever, 9 break out, 10 lift, 11 swing, 12 throw to his right, 13 follow, 14-15 back; fill plays it backwards | shovel turn per phase in the dig 2-3 deg (B2 alternated 0-13); tip kink median 6 px, largest 24 (B2 15 / 131); grips on the shaft (0 mm); wrists: right up to 10 deg in the dig and 43 at the throw, left up to 24; no overlaps | `review/b3_dig_sheet.png`, `review/b3_dig_game_timing_40fps.mp4` (dig twice, then fill twice) |
| 5. Alert idle (slots 192-221; replaces `b3/idle.json` there) | `b3_alert.py` | On guard. Phases 1-12 straight ahead (the guard's own 11 deg head turn taken out); 13-30 glance to his left (35 deg), hold, across to his right (35 deg), hold, back to the front, eased, the neck and a little of the chest turning with the head. The carrier's idle tables play the phases forwards and backwards (1-15 twice as often as 16-30; table B holds phase 1), so he mostly looks ahead and the glance reads both ways. Breathing kept at 35 % of B2's. The spear arm solved once and held at that hand turn and elbow swivel | wrist 6.4, knuckle row 0.0; spear elbow steps at most 2.3 mm; chest breathing travel 4 mm (B2 12); shield touches the tunic (13 triangle pairs, the same in B2's idle: the skirt, left for the skirt fix) | `review/b3_alert_sheet.png`, `review/b3_alert_game_timing_40fps.mp4` (tables A then B, twice) |
| 6. Rest (slots 222-253, the old sit slots) | `b3_rest.py` | Phase 1 is the alert idle's phase 1. 1-12 (eased): the shoulders relax (collarbones down 6 deg, chest 3 deg forward, head 6 deg down); the spear goes from the carry to planted, its butt on the ground beside his right foot, the shaft leaning 4 deg out and 3 deg forward, in the power grip; the shield leaves the forearm and is lowered onto its bottom edge in front of his left leg, the left hand moving from the strap to the top of the rim. 12-32 a slow breath at 40 % of B2's, out and back, so 32 is 12. The spear arm solved per phase to 12, its hand turn and elbow swivel smoothed. B2's sit is kept as a spare: `b3/sit_spare.json` (actions `Hoplite_B3_Sit_Spare*`) | spear butt 0 mm from the ground from 12 on; shield's lowest point 1 mm; wrist 2.6, knuckle row 0.0; spear elbow steps at most 28 mm (median 1); phase 32 = 12 (0.0 deg); no overlaps after phase 1 | `review/b3_rest_sheet.png`, `review/b3_rest_game_timing_40fps.mp4` (sit down, rest A, stand up) |
| 7. Cheer (celebrate, slots 128-191) | `b3_celebrate.py` | Both tables now lift both arms together (B2: the spear in 1-4, the shield in 5-8). 1-4 (played 1-4-1): the spear and the shield rise together, the spear's fist moving out from 0.34 to 0.42 m right of the chest as it goes up (the shaft leaning out with it), 4 cm above the helmet at the top; the shield's top from 1.84 to 2.08 m. 5-8 (looping): both pumped together, high / middle / low / middle, the knees giving on the low beat. On the alert idle's phase 1 | wrist 7.4, knuckle row 0.0; largest joint move between neighbouring phases 9 px; no overlaps besides the grip | `review/b3_celebrate_sheet.png`, `review/b3_celebrate_game_timing_40fps.mp4` |
| 8. Deaths (all three kept) | `b3_death.py -- back / back_arrow / forward` | Backward fall: b2_death's, unchanged (B3's grip). Arrow: 44 mm thick, 1.0 m long (0.88 m showing), broad white fletching (B2: 14 mm, 0.7 m, about 1 px wide at the game scale). Forward fall: down onto the knee as B2, then a gravity topple (the torso a rod pivoting on the knees, theta'' = 3 g sin(theta) / 2 L: slow to start, fast into the ground, 0.68 s), the arms trailing the torso and landing bent in beside the head and chest (B2 took the whole prone pose, arms and all, from a swimming stroke), one bounce on impact; not a rigid-body ragdoll simulation | forward: hands end 0.9 m from the pelvis at most, arms bent on the ground; props released and dropped as in B2; wrist while held within 8, knuckle row 0.0 | `review/b3_death_back_sheet.png`, `review/b3_death_back_arrow_sheet.png`, `review/b3_death_forward_sheet.png` and their `..._game_timing_40fps.mp4` |
| 9. Jog (new; the Pikeman has no run slots; revised once) | `b3_jog.py` (on `b3_walk.build`) | Authored like the walk: 16 phases + 16 x frames per stride, 8 facings, feet locked, the same smooth spear arm. Revision (the lead: the first version leaned and crouched like a charging run): UAL1 Jog_Fwd_Loop with its legs at 45 %, the hips' bob at 30 %, the chest and neck at 25 and 20 % (the back straight), the hips 9 cm higher than the clip's crouch, the torso leaning 6.5 deg. The spear rides the chest 8 cm higher and 5 cm further forward than the walk's carry, its shaft tipped 15 deg forward; the shield's upper arm raised 14 deg so the knees clear it | stride 1.70 m per cycle (first version 2.51, walk 1.17); torso lean 6.5 deg (first version 3.5-8.5, hunched); hips 0.77-0.99 m (first 0.68-0.90, walk 0.82-0.88); planted knee straight at mid-stance (15 deg), the swing leg's knee still lifts to 122 deg as in the clip; wrist 5.9, knuckle row 0.0; feet drift 0 mm; no overlaps | `review/b3_jog_sheet.png`, `review/b3_jog_game_timing_40fps.mp4` (first version kept locally as `.bak.v1`) |

## B2 states

Every B2 builder opens
`art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`,
writes `b2/<state>.json` (sources, keeps, spear and shield targets, checks) and renders into
`_work/b2/`; `py -3 art/hoplite/actions/b1_sheet.py <state> b2` composes `review/b2_<state>_sheet.png`.
Each sheet ends with an approved-vs-new strip at the game camera (facings 1 and 3, same scale; the
approved poses keep the approved placeholder fist and spear placement). Idle, walk and the three melee
blocks also write close-ups of the right fist on the shaft: `py -3 art/hoplite/actions/b1_sheet.py
<state> b2 hands` composes `review/b2_<state>_hands.png`.

The author's grip checks, worst frame per state (`checks.grip` in each `b2/<state>.json`): wrist bend from
grip-wrap's straight wrist in flexion and deviation (limit 8 deg) and the knuckle row's angle to the shaft
(limit 5 deg).

| State | Builder | Arms | Worst wrist / knuckle row (deg) | Review |
|---|---|---|---|---|
| Idle | `b2_idle.py` | grip-wrap's neutral carry (`CARRY`: elbow 92 deg, forearm 13 deg above level, fist 20.7 cm above the placeholder carry) riding the chest through the breath; spear vertical, butt kept 5 mm off the ground | 4.5 / 0.0 | `review/b2_idle_sheet.png`, `review/b2_idle_hands.png`, `review/b2_idle_game_timing_40fps.mp4` |
| Walk | `b2_walk.py` | the same carry riding the chest plus 15 % of the donor's hand swing; spear vertical, gripped 1.125 m above the butt so it clears the ground by 10 mm | 7.0 / 0.0 | `review/b2_walk_sheet.png`, `review/b2_walk_hands.png`, `review/b2_walk_game_timing_40fps.mp4` |
| Melee, level (354-417) | `b2_melee.py` | underarm thrust 1-4 (fist hanging at the hip, driven to the arm's reach; the tip travels 0.54 m from the guard) and overhead stab 5-8 (fist over the shoulder; the strike's tip 1.32 m high); shield guard | 7.2 / 0.0 | `review/b2_melee_sheet.png`, `review/b2_melee_hands.png`, `review/b2_melee_game_timing_40fps.mp4` |
| Melee, up (290-353) | `b2_melee.py -- up` | the level lines turned 20 deg up about the shoulder, chest 15 deg back, gaze 12 deg up, shield face 10 deg up | 6.7 / 0.0 | `review/b2_melee_up_sheet.png`, `review/b2_melee_up_hands.png`, `review/b2_melee_up_game_timing_40fps.mp4` |
| Melee, down (418-481) | `b2_melee.py -- down` | the level lines turned 20 deg down about the shoulder, chest 15 deg forward, gaze 15 deg down | 7.2 / 0.0 | `review/b2_melee_down_sheet.png`, `review/b2_melee_down_hands.png`, `review/b2_melee_down_game_timing_40fps.mp4` |
| Death, backward (602-793) | `b2_death.py -- back` | Death01 as in B1, the right arm on the idle's carry posture; shield let go at phase 2 (lands face up at the left by 7), spear at 6 (flat at the right by 11) | 6.8 / 0.0 (phases 1-6) | `review/b2_death_back_sheet.png`, `review/b2_death_back_game_timing_40fps.mp4` |
| Death, backward with arrow (794-985) | `b2_death.py -- back_arrow` | the same, with an arrow in the right breast from phase 1 and a blood pool in phase 24 | 6.8 / 0.0 (phases 1-6) | `review/b2_death_back_arrow_sheet.png`, `review/b2_death_back_arrow_game_timing_40fps.mp4` |
| Death, forward (986-1177) | `b2_death.py -- forward` | kneel and fall face down as in B1; shield let go at 2, spear at 5; blood pool in 24 | 6.8 / 0.0 (phases 1-5) | `review/b2_death_forward_sheet.png`, `review/b2_death_forward_game_timing_40fps.mp4` |
| Sit and rest (222-253) | `b2_sit.py` | the fist keeps the idle's carry offset from the right shoulder as he lowers himself, eased 5 cm forward and 10 cm out by the seated loop (clear of the legs); the shaft leans up to 7 deg and slides through the fist so the butt rests on the ground; shield set down face up at his left from phase 2 (the left hand goes to the ground) | 3.8 / 0.0 | `review/b2_sit_sheet.png`, `review/b2_sit_game_timing_40fps.mp4` |
| Celebrate (128-191) | `b2_celebrate.py` | 1-4 the spear held point up, pumped from shoulder height to overhead (the fist 5 cm above the helmet at the top, the right shoulder rising with the arm); the shaft leans back as the forearm tips up, 5 / 12 / 19 / 25 deg; 5-8 the shield raised on the left beside the head, pumped high, middle, low, middle; the other hand keeps the idle's carry | 7.5 / 0.0 | `review/b2_celebrate_sheet.png`, `review/b2_celebrate_game_timing_40fps.mp4` |
| Dig moat (482-601) | `b2_dig.py` | shovel in both hands, the right hand at the top in the power grip, the left lower in the base's fist; spear planted 0.5 m to his right and 0.2 m behind, 60 mm in the ground, leaning 6 deg, point up; shield set down against its lower shaft, face out (turned 45 deg from his right toward his back), rim on the ground, static through the loop; soil on the blade 10-14, flung in 15. The sheet adds facing 5 | 7.1 / 0.0 (on the shovel) | `review/b2_dig_sheet.png`, `review/b2_dig_game_timing_40fps.mp4` |

Rebuild all of B2, its sheets, the assembled file and its check with
`pwsh -File art/hoplite/actions/run_b2.ps1`. `assemble_b2.py` writes `Hoplite_B2_Actions.blend`: the
uniform base with every B2 body action (`Hoplite_B2_<State>_Phases`, frame n = carrier phase n, plus
the full idle and walk and the walk's x frames). Each body action keys the right hand's 15 finger and
thumb rotations unchanged on every frame (the grip file's `digit_pose`). Each body action also has an
object action per prop and per state-only object (`<body action>__<object>`; exact names in each
action's `hoplite_b2_body_action` and `hoplite_b2_object` properties): the spear in the fist at the
state's grip height or where the builder saved it, the shield on the forearm or where the builder saved
it, and the arrow, blood pools, shovel and soil keyed visible in their own state and hidden everywhere
else, so switching actions never leaves a prop behind. `validate_b2_assembly.py` plays every action
back against `b2/*.json` (bones and digits within 0.05 deg, props within 0.5 mm, visibility exact, every
object keyed in every action) and repeats the grip checks on the assembled poses.

B2 method (`b2_common.py`, on top of `b1_common.py`):

- **Scale:** one game scale for every state, 57.37 px/m: the approved guard idle's helmet top sits
  84.5 px above the pivot, like the native Pikeman's.
- **Upright layer:** `upright_full` gives spine, neck and head the approved guard idle's full
  orientation (tilt, side tilt and turn). The melee sets its chest pitch against the approved chest
  (`set_chest_pitch`), so the fighting crouch does not tip the chest forward; phase 1 matches the
  approved chest, neck, head and right clavicle to 0.0 deg.
- **Right hand, power grip:** `attach_spear_to_palm` loads grip-wrap's `power_grip_hand_local.json`
  (`attachment_sockets.load_manifest`): the 15 right finger and thumb rotations are held static in every
  frame (`DIGITS`), the spear sits in the hand-local socket `right_palm_power_grip` (+Z along the shaft,
  parallel to the knuckle row), and the grip may slide along the shaft (one grip height per state; the
  deaths and the sit slide it per phase). The knuckle row is therefore parallel to the shaft by
  construction (`knuckle_angle` measures it: 0.0 deg). The wrist is measured from grip-wrap's straight
  channel (`wrist_bend`, swing about the hand's own axis). With a straight wrist the shaft sits 69 deg
  off the forearm, so an upright spear needs the forearm 13-29 deg above level and a level one a
  forearm hanging nearly straight down or standing nearly straight up.
- **Spear arm:** a state authors the shaft line (grip point and direction);
  `place_spear_line` searches the fist's turn around the shaft, the elbow swivel and the forearm
  twist (`arm_candidates`: analytic hinge elbow, vectorised over every candidate) for the straightest
  wrist, penalising more than 7.5 deg steeply. Where the authored line needs a bent wrist it may tip the
  shaft within a cone or a pitch and yaw window (per state). `arm_led` sets the arm by its segment
  directions instead; the standing carry (`CARRY`, grip-wrap's neutral arm) is built that way on the
  approved guard idle and carried by the chest (`carry_reference`, `carry_target`).
- **Shield:** `place_shield` puts the strap socket at an authored centre and facing, with the upper arm
  rolled so the elbow bends as a hinge.
- **Checks:** `prop_overlaps` counts triangle intersections of the spear and shield with the body, the
  other arm and each other (the spear's own grip hand is reported apart). `grip_checks` reports the
  wrist and knuckle checks per pose.
- **Dropped props (deaths):** held until their release phase, the spear sliding through the fist so
  its butt stays off the ground as the body sinks; then the spear tips over its butt and the shield
  moves off along its face and turns over, both accelerating, until they lie flat on the ground clear
  of the body. The per-phase prop transforms (armature space) are saved in `b2/death_*.json` for the
  assembly; `render_views(hook=...)` applies them in the renders. The arrow and the blood pool are
  built by the script.
- **Tools (dig):** the shovel (built by the script) is tool-led: each phase states an intent (blade
  tip, shaft elevation) and `shaft_line` searches around it for a line both hands reach with the
  shaft clear of the body and of the planted spear, re-scoring the best lines with both arms solved.
  The right hand holds the top grip in the power grip; the left hand keeps the base's fist and uses the
  manifest's placeholder palm socket mirrored across the hand's local YZ plane (`palm_socket("l")`; the
  base's finger poses are exact mirror images in that convention). The shield is set down against the
  planted spear (`grounded_shield`): tipped back 18 deg, its back 8 mm off the shaft about 1 m up, its
  lower rim on the ground. (On the back sling it read as a flat disc over his shoulders at the game
  camera while he bent.)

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
- **B2 melee regrip:** phase 8 (overhand) leads straight into phase 3 (underarm) in the carrier's
  fourth variant, so the grip change happens between two frames.
- **B2 shield contact in the standing carry:** the approved carry's shield touches the tunic body (13
  triangle pairs) wherever the shield arm keeps that carry (every idle phase, celebrate 1-4, death and
  sit phase 1); it is the base's own standing pose.
- **B2 forearm twist:** the power grip's straight wrist puts the turn of the fist in the forearm. The
  celebrate pump needs 90-93 deg of it at phases 2-3 (78-80 elsewhere), near the end of the range; the
  close-ups show no visible twisting of the sleeve, but the author should look at it.

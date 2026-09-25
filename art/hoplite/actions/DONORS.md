# Hoplite action donors (Stage A)

> **Status, 2026-09-25:** donor choices from headless auditions on the plain shared body. No action is
> built yet. Stage B builds each one with the [playbook](../../ANIMATION_PLAYBOOK.md) method on the
> uniform-scale base.
>
> The Pikeman slot table, [`../CARRIER_PIKEMAN.md`](../CARRIER_PIKEMAN.md), landed during this stage
> and changes the list:
> - **Not needed:** run and hit. The Pikeman has neither.
> - **Needed but not in the Stage A brief:** an overhead blow (melee phases 5-8), a forward-fall
>   death, celebrate, and sit and rest. Their donors were auditioned too and are marked "beyond the
>   brief".

## How the auditions were made

- **Body:** `art/shared_humanoid/shared_humanoid.blend` with no gear. The scripts open it and never
  save it. It still has the Z-only 0.9 height parent ([GEAR_AND_OUTFITS](../../GEAR_AND_OUTFITS.md)
  issue 1); the choices below do not depend on it.
- **Retarget:** each UAL1 or UAL2 Standard clip (CC0) goes through `anim_cookbook.retarget_action`.
  Every clip measured 0.000° on single-child joints and 6.216° at worst (thumbs and spine_03 to the
  clavicles, as in playbook 5.2). The approved guard idle and Sol's V2 walk play directly: their
  rigs' rest pose equals the plain rig's (largest matrix difference 0.0).
- **Rate:** clips are imported at 30 fps, where every UAL key lands on a whole frame. At the scene's
  24 fps, `Death01` ends at frame 57.6. **All frame numbers below are 30 fps donor frames.**
- **Views:** gear_kit cameras, Workbench studio light, 8x anti-aliasing.
  - Top row: the three-quarter camera at 180 px/m, about 300 px tall, with the unit facing -Y.
  - Bottom row: the game camera (orthographic, 30° from -Y) at 60 px/m, about 90 px tall, enlarged
    3x nearest-neighbour. The unit is turned to native facing 1 (right) so forward motion crosses
    the screen.
  - A dark cross behind each frame marks the pivot, the unit's origin on the ground.
  - Every clip on one sheet shares one camera and scale.
- **Numbers:** `audition/manifest.json` holds per-clip ranges: pelvis, head, hand and foot travel,
  twist, lean, sole height and retarget error. `audition/phases.json` holds per-frame values for the
  clips named below. Conventions in both:
  - *fwd* is the unit's forward; heights are world Z above the review ground.
  - *Lean* is neck_01 against the pelvis, measured from vertical.
  - A positive chest or hip twist brings the right shoulder or hip forward.

Reproduce from the repository root. Run Blender at low priority, as in playbook appendix A:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/audition/render_auditions.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/audition/render_details.py
py -3 art/hoplite/actions/audition/compose_sheets.py   # needs Pillow; writes the sheets
```

## Choices at a glance

| Hoplite action (carrier slots) | Donor | Donor frames (30 fps) |
|---|---|---|
| Idle (192-221: front only, 30 phases, ping-pong) | UAL2 `Idle_Shield_Loop` | one half-breath, f7 to f25 |
| Walk (0-127 plus `x`: 16 phases per stride) | UAL1 `Walk_Loop` | f0-f40, the whole cycle |
| Melee thrust (phases 1-4, three pitches) | UAL1 `Punch_Cross` for the body; the lead-foot step from UAL2 `OverhandThrow` | Punch_Cross f0 (guard) and f8 (full extension); OverhandThrow f3-f6 (step) |
| Melee overhead (phases 5-8), beyond the brief | UAL2 `OverhandThrow` | f0-f10 only |
| Death A and B, backward fall (602-985) | UAL1 `Death01` | f0-f44 for phases 1-23; f45 as the corpse |
| Death C, forward fall (986-1177), beyond the brief | No Standard clip; pose targets from `Death01` f0-f14 | f0-f14, then authored |
| Dig moat (482-601: shovel, 15 phases) | UAL2 `Farm_Harvest`, plus an authored throw | f0-f44 |
| Celebrate (128-191), beyond the brief | No clip cheers; the arm-raise timing from UAL2 `Yes`, plus pose targets | `Yes` f11-f43 |
| Sit and rest (222-253: front only), beyond the brief | UAL2 `LayToIdle` | f46 to f20 reversed sits down; f20 to f46 stands up |
| Run (none in the carrier) | UAL1 `Jog_Fwd_Loop`, only if a later carrier needs it | f0-f28 |
| Hit (none in the carrier) | UAL1 `Hit_Chest`, only if a later carrier needs it | f0-f10 |

Sheets are in `audition/`: `sheet_<action>.png` compares all candidates, and
`detail_<action>_<clip>.png` shows every frame of a chosen clip. The per-frame renders and
per-clip strips are in the ignored `audition/_work/`.

## Stance: one decision for the author

Four chosen donors stand on the same feet, within 7 mm: `Idle_Shield_Loop`, `Punch_Cross`,
`Hit_Chest` and `Death01`. The stance is shield side forward, 0.42 m deep:
- left foot 0.10 m forward and 0.22 m left of the origin;
- right foot 0.32 m back and 0.16 m right.

The clips also meet at their ends:
- `Hit_Chest` ends in, and `Death01` starts from, the idle's exact pelvis position (within 3 mm).
- Two more clips, `OverhandThrow` and `Farm_Harvest`, start within 8 mm of `Death01`'s standing pose
  (pelvis, chest, head and hand heights).

The approved `Byzantine_Spear_Guard_Idle` stands square instead: both feet 0.09 m behind the origin,
0.21 m apart. Between it and every combat donor, each foot moves about 0.2 m, up to 14 px at sprite
scale.

**Recommendation:** use the staggered stance for the rebuilt idle, so idle, attack and death change
state without the feet jumping. If the author keeps the square stance:
- the thrust's step becomes the step into the stance;
- each death needs 2-3 frames to shift the feet.

## Idle: UAL2 `Idle_Shield_Loop`

**Why:**
- **It keeps the approved breathing.** Its legs, pelvis and spine_01 match UAL1 `Idle_Loop`, the
  approved guard idle's source, to 0.00° on every frame.
- **Its upper body is a shield guard.** Spine_03 differs from `Idle_Loop` by up to 14.7°, the neck
  and head by 9.9°, and the arms by up to 77°. The left hand stays 0.37-0.38 m in front of the
  chest, so its small arm motion fits a strapped shield.
- **The motion is small enough.** The pelvis moves at most 1 cm, the head 2 cm, the hands 3 cm, and
  the lean sways 3.4° (9.2-12.6°). That is 1-2 px at sprite size, which suits the carrier's subtle
  30-phase idle.

**Rejected:**
- `Idle_Loop`: the same body, but the hands hang; there is no shield guard.
- `Sword_Idle`: a crouched fighting stance, with the pelvis at 0.672 m instead of 0.816 m and the
  arms spread. Too aggressive for line infantry at rest. It loops (first and last pose identical)
  despite its name.
- The approved guard idle: upright (lean 2.3-3.9°) and quieter (head ±1 cm), but square-footed (see
  Stance). It was built with the local-rotation copy (playbook 5.2). It stays the author's reference
  until a rebuilt idle is approved side by side.

**Stage B edits:**
- **Keep values:** pelvis and legs 1.0; spine 0.7; neck and head 0.5; spear arm 0.2, then grip IK;
  shield arm 0.5, since its donor motion is already a guard.
- **Posture:** the guard (spear grounded upright, shield on the forearm), re-solved on the
  uniform-scale base with the new grip.
  - Use the donor's mean pose as `q_ref`, so only its sway survives.
  - The donor's own lean (9.2-12.6°, with the head bowed at sprite size) must not come through.
- **Ping-pong:** the carrier plays 1-15, 15-1, 1-30, 30-15 and so on.
  - Make the 30 phases one monotonic half-breath: the lean runs from its minimum at f7 to its
    maximum at f25 (`phases.json`).
  - Space the phases by pose change, so playing backwards reads as breathing out.
  - Front facing only.
- **Ground:** the retargeted soles sit 19 mm below the review ground. Calibrate the pelvis height;
  the walk pilot used 10 mm.

## Walk: UAL1 `Walk_Loop`

**Why:**
- The approved walk, the walk pilot and Sol's V2 all use these legs, so the author's earlier reviews
  carry over.
- With `retarget_action`, the chest turns through 20° per cycle and the arms swing ±0.33 m; layering
  keeps part of both.
- One 40-frame cycle is one full stride (both feet step), which matches the carrier's 16 phases per
  stride.

**Compared:**
- **Sol's V2 mixed walk: the look to match, not the donor.** It reads best at sprite size: upright
  (lean 3.0-5.2°), a 4 cm pelvis bob, 6.3° of chest sway, soles 3 mm below the ground. But it was
  built on the local-rotation copy (11-20° off, playbook 5.2) and inherits the carry pose's
  wrist-penetrating grip.
- **`Walk_Formal_Loop`: the alternative if the author wants less sway.** It is stiffer: a 3 cm
  pelvis bob (5 cm in `Walk_Loop`), 0.11 m arm swing (0.33 m) and 14° of chest turn (19°). But its
  legs differ (calf up to 10.3° from `Walk_Loop`) and its loop seam is 1.20°.
- **`Walk_Carry_Loop` (UAL2): rejected.** It leans back (-12.1° to -4.5°), crouches (pelvis
  0.733 m), bobs 10 cm and sinks the soles 50 mm. The backward lean that the earlier UAL2 study
  rejected is in the donor itself, not only in the old retarget.

**Stage B edits:**
- **Keep values:** pelvis and legs 1.0; spine 0.7; neck and head 0.5 with a level gaze; spear arm
  0.25, then grip IK; shield arm 0.35.
- **Posture:** the carry pose held upright. The donor leans 15.3-17.4° and bows its head.
- **Contacts:**
  - calibrate the ground (the soles reach -31 mm);
  - then apply V2's heel lift and toe pitch;
  - then fix the loop's foot-velocity seam (playbook section 2 and the walk pilot).
- **Sampling:** 16 phases 2.5 frames apart, plus 16 `x` frames halfway between them. The carrier's
  `x` frames sit at 0.5 of the pose change.
- **Stride:** the carrier advances one phase per step, about 3 updates, and one cycle covers two tile
  moves. Match the stride to that distance so the feet don't slide. The cadence is still unconfirmed
  (carrier "Not resolved" item 1).
- **Review:** render beside V2 and the approved walk for the author.

## Melee thrust (phases 1-4): UAL1 `Punch_Cross`

**Why:**
- **The layout matches.** It is a right-hand strike from a left-foot-forward stance: shield on the
  left, spear on the right (Strat. XII.B.16).
- **The drive is whole-body and ordered** (`phases.json`):
  - at the strike, the hips turn +19°, the chest +57°, and the lean goes from 4.5° to 14°;
  - the rear heel lifts and turns out: the right ankle rises 77 mm and moves 0.13 m sideways;
  - the fist travels 0.52 m in 3 frames (f5-f8, peak 8.3 m/s at f6), holds f8-f14, and returns
    exactly to its f0 pose at f30;
  - at sprite size the extension crosses about 31 px.
- **Phases:** ready f0-f4 (the hand draws back 18 mm), strike f5-f8, hold f8-f14, recover f15-f30.

**Rejected:**
- `Punch_Jab`: the same guard (frame 0 identical to `Punch_Cross`), but it jabs with the left hand
  (+0.45 m, chest -43°). Mirroring it puts the right foot forward, against the shield-side stance.
- `Sword_Regular_A`, `B` and `C`: one acrobatic spin combo. A leaps and spins (hips 135°) and ends
  facing away; B and C start 12.6° and 13.7° from the previous clip's end pose. None returns to a
  guard. A's own recovery is `Sword_Regular_A_Rec`, which starts 0.15° from A's end.
- `Sword_Dash`: a 0.50 m right-foot lunge with the body nearly horizontal (lean up to 63°, pelvis
  down 0.38 m) and a trailing sweep.
- `Shield_Dash`: it starts mid-lunge (pelvis at 0.44 m) and only recovers; it ends 92° away from its
  start pose.
- `Shield_OneShot`: a left-arm block and push (left hand +0.38 m) with no body drive. It remains the
  block donor noted in [ANIMATION_NOTES](../shared_spearman/ANIMATION_NOTES.md), but the carrier has
  no block state.

**No auditioned thrust has a lead-foot step.** `OverhandThrow` has one: during its wind-up (f3-f6)
the left foot steps 0.225 m forward, and the pelvis follows 0.08 m forward and 7 cm down.

**Carrier fit:**
- **Poses:** 1 guard, 2-3 draw back, 4 thrust at full extension. The hit sound plays on phase 4.
- **Play order:** 2,3,4,4,3,2,1, or 1,2,3,4,4,4,4,3,3,2,2,1,1,1,1. The recovery replays the draw
  back in reverse, so four poses are enough.

**Stage B edits:**
- **Phase 1 (guard):** the `Punch_Cross` f0 body in the guard posture: spear level at the hip,
  shield forward.
- **Phases 2-3 (draw back):**
  - the step, from `OverhandThrow` f3-f6 legs and pelvis at keep 1.0;
  - the spear drawn back about 0.15-0.2 m along its shaft;
  - the chest counter-turned about -20°.

  `Punch_Cross`'s own 18 mm draw-back is too small to read across two phases.
- **Phase 4 (thrust):** the `Punch_Cross` f8 upper body on the stepped legs: hips +19°, chest +57°
  at keep about 0.65 (about 37°), lean 14°, rear heel up.
- **Weapon-led path (playbook 5.4):**
  - The donor's fist travels at 1.19-1.26 m, between the chest joint (1.09 m) and the head joint
    (1.33 m): a punch at face height.
  - Author the underarm thrust as a straight line along the shaft from the hip-level guard, with
    the tip rising slightly.
  - The right hand follows by IK, with arm keep 0.2-0.3.
  - Keep about 0.5 m of travel, well over the 6 px check.
- **Shield:** arm keep 0.3, with the shield held facing forward in world space while the chest
  turns ("shield stays in front" on the brief card).
- **Head:** neck and head keep 0.5, eyes on the target. The donor tucks its chin in a boxing guard.
- **Pitches:** the up, level and down blocks differ only in aim. Tilt the thrust line's IK target;
  the body stays the same.

## Melee overhead blow (phases 5-8), beyond the brief: UAL2 `OverhandThrow` f0-f10

**Why:** it is an overhand strike with a cocked arm and a lead-foot step.
- By f6 the left foot has stepped 0.225 m forward.
- The chest turns -49° to -59°, bringing the right shoulder back, while the right hand draws back
  0.42 m and rises to 1.24-1.33 m (f6-f8).
- The strike whips the hand to 0.59 m forward at a height of 1.42 m by f10 (19.8 m/s at f9).
- This matches the carrier's 6 raise, 7 cocked high and 8 strike. It also matches the Strategikon's
  fourth rank holding spears "like javelins", overhand (Strat. XII.A.7).

**Only f0-f10:** from f11 it follows through like a throw (the hand drops to 0.33 m and the lean
reaches 53-61°), and it recovers over f24-f40.

**Rejected:** `Sword_Attack`, a spinning slash from a crouch (chest up to 153°, feet moving
0.87 m).

**Stage B edits:**
- **Poses:** 5 equals 1 (the carrier's frames are identical); 6 is about f4-f5; 7 is about f7-f8;
  8 is about f10, stopped at the stab's extension with the spear point forward and down.
- **Lean:** cap it at 15-20° at the strike with spine keep about 0.6. The donor leans 29° at f10.
- **8 to 3:** variant 3 jumps from 8 straight to the thrust's phase 3, so phases 2-3 and 6-8 must
  share the step and the pelvis. The shared `OverhandThrow` step makes this hold.
- **Design call:** this answers the playbook 6.1 "underarm or overhand" question with "both". The
  decision stays with the author (carrier doc).

## Death, backward fall (A and the arrow variant B): UAL1 `Death01`

**Why:** it is a backward collapse, like the carrier's: "pike dropped around phases 6-10, lying on
the back by 20". Its phases (`phases.json`):

| Frames | What happens |
|---|---|
| f0-f14 | The knees buckle: the pelvis drops from 0.82 to 0.63 m and the chest slumps forward to +22° |
| f15-f27 | The body topples backward; the pelvis travels 0.51 m back |
| f28 | The pelvis reaches the ground |
| f33 | The back reaches the ground |
| f35-f36 | The head reaches the ground |
| f37 | The arms reach the ground |
| f38-f45 | The legs settle |
| f45 onward | Still |

At 2 frames per phase, f0-f44 fills phases 1-23, and f45 is phase 24, the corpse. The arrow variant
reuses the same fall.

**Rejected:** `LayToIdle` played in reverse reads as a controlled sit-and-lie-down, not a fall (but
see Sit). `Hit_Knockback` (knocked flat, pelvis below 0.35 m by f7) remains available if the author
wants a violent blow-back look.

**Stage B edits:**
- **Props (playbook 5.4):**
  - Release the spear with `attach_child_of` and `release_prop` somewhere from f12 to f26. f12
    matches the carrier's phase 6-10 drop; f24-f26 is 2-4 frames before the pelvis lands at f28.
  - The spear settles with at most one small bounce.
  - The shield stays on the forearm and lands flat at the left side, never through the torso.
- **Arms:**
  - The donor flings both arms overhead: the hands end 1.37-1.41 m behind their start and land at
    f37.
  - Give the shield arm a death-specific pose, keep about 0.2 from f24, so the shield lands flat.
  - The empty right arm can keep its fling (0.6-1.0).
- **Ground:** the soles reach 67 mm below the review ground; clamp them.
- **Corpse:** pose 24 must equal the last motion frame. The carrier holds it for 60 entries, then
  fades it.

## Death, forward fall (C), beyond the brief: pose targets

No Standard clip falls forward:
- `Roll` dives, rolls onto its back and stands up.
- `Swim_Fwd_Loop` is a face-down swim with the pelvis 0.10 m below the ground.

**Plan:**
1. Start with `Death01` f0-f14. Its slump already leans the chest forward to +22°.
2. Continue with 3-5 pose targets (playbook 5.6): knees to the ground, the torso falling forward, a
   face-down impact, a settle.
3. Model the landing on `Swim_Fwd_Loop` f10-f20, lifted onto the ground.

**Alternatives:** the author's phone video (rung 3), or a purchased clip. UAL1 Pro has `Death02`;
its direction is [unverified].

**Props:** as for death A; the spear falls ahead of the body.

## Dig moat: UAL2 `Farm_Harvest`, plus an authored throw

**What the carrier needs:** a shovel dig. Phase 1 recovers from the throw, 2-10 dig in, 11-13 lift
the load, and 14-15 throw it. The same frames play backwards to fill a moat.

**Why `Farm_Harvest`:** it digs in and then lifts, with the feet planted (under 4 cm) and the first
and last pose identical.

| Frames | What happens |
|---|---|
| f2-f20 | Bends forward and reaches both hands toward the ground in front: the lean goes from 12° to 92°, and the right hand reaches 0.31 m high, 0.40 m forward |
| f20-f36 | Works low |
| f38-f44 | A sharp lift: the right hand rises to 0.51 m at 1.95 m/s |
| f46-f70 | Stands up |

**Compared:**
- `TreeChopping_Loop` (a 0.97 s loop): a readable two-handed diagonal chop from 1.47 m down to
  0.97 m, but at trunk height. Keep it if the author prefers a pick or mattock to the carrier's
  shovel.
- `Farm_PlantSeed` and `Fixing_Kneeling`: kneeling clips (pelvis down to 0.34-0.35 m) that read as
  planting or mending.

**Stage B edits:**
- **Phases 1-13:** f0-f44 (the carrier takes 60 updates per pass). Use spine keep about 0.6 so the
  bend stops near 55°: a long-handled shovel, not hands on the ground. Both hands grip the shovel
  (`shaft_2h` class) by IK.
- **Phases 14-15 (the throw):** no Standard donor. Use two pose targets (the loaded shovel at the
  hip, then flung forward-left), or take `TreeChopping_Loop` f2-f6's downswing as the arm path.
- **Loop:** the step from 15 back to 1 must be small.
- **Gear:** stow the spear and shield; the shield goes on `upper_back_shield_sling`. The carrier's
  frames show no pike.

## Celebrate, beyond the brief: pose targets on the idle body

**What the carrier needs:** phases 1-4 pump the grounded spear as a ping-pong; phases 5-8 raise and
shake the free arm, looping from 8 back to 5.

**No Standard clip cheers overhead:**
- `Yes` (UAL2) raises the left arm to shoulder height (+0.51 m) with a thumbs-up over f11-f43, on a
  quiet idle body.
- `Idle_Rail_Call` leans on a rail (lean 51-53°).
- `Idle_Torch_Loop` and `Idle_Lantern_Loop` hold a raised forearm still.

**Plan:**
- the body from `Idle_Shield_Loop` (the same stance);
- the raise timing from `Yes` f11-f43;
- pose targets that take the hand overhead (phases 5-8) and pump the grounded spear (phases 1-4).

Which arm is raised, and what it holds (spear, shield or fist), is the author's call (carrier doc).

## Sit and rest, beyond the brief: UAL2 `LayToIdle`

**What the carrier needs:** phases 1-12 go from standing to seated on the ground with the pike
upright, and play back from 12 to 1 to stand up. Phases 13-15 settle, and 12-32 are a seated loop
in which 32 returns to 12. Front facing only.

**Why `LayToIdle`:** it passes through a ground sit.
- At f20-f22 the pelvis is 0.22-0.27 m up, leaning back 15-21°, with the left hand on the ground.
- From f22 to f46 it rises to standing.
- Played from f46 back to f20 it sits down; played forward from f20 it stands up. That matches the
  carrier's reversible phases 1-12.

**Rejected:** UAL1 `Sitting_Enter`, `Sitting_Idle_Loop` and `Sitting_Exit` sit on a chair. The
pelvis stays 0.49 m up, so the unit would hover.

**Stage B edits:**
- **Seated loop:** hold the f20 pose and add a breathing layer, from `Sitting_Idle_Loop`'s upper
  body or from the idle.
- **Rise:** while rising (f22-f40) the chest turns up to +62° and the right foot travels 0.43 m.
  Reduce the turn so the front-facing sit reads.
- **Spear:** the right arm holds it upright throughout.
- **Phase 1** must match the idle pose (carrier doc).

## Run and hit: not in the carrier

Recorded in case a later carrier needs them:
- **Run:** `Jog_Fwd_Loop` (lean 29-36°) over `Sprint_Loop` (43-49°). Both are bounding runs; the
  jog's pelvis rises and falls over 23 cm. UAL2 Source's `Sprint_Shield` (paid, CC0) would suit a
  shield better.
- **Hit:** `Hit_Chest`. Frame 0 is the impact: the lean is -8.8° and the head is 0.22 m back. By f10
  it recovers into the library stance, with the pelvis and feet equal to `Idle_Shield_Loop` f0.
  - `Hit_Head` moves at most 7 cm (4 px) and does not read.
  - `Hit_Knockback` is a full knockdown.

## Concerns

1. **The thrust's arm path is new work.** The donor punches at face height; the underarm line must
   be authored (weapon-led), and the donor supplies only the body.
2. **Ground calibration.** Retargeted soles sit below the review ground in every standing clip:
   idle -19 mm, walk -31 mm, thrust -34 mm, death -67 mm. Set the pelvis height once per base, after
   the uniform-scale fix.
3. **Scale.** These renders use the Z-only 0.9 height parent. Stage B must use scale-fix's uniform
   base and re-check the retarget numbers on it.
4. **Three pieces have no Standard donor.** The forward death, the celebrate cheer and the shovel
   throw need pose targets, the author's video, or a purchase.
5. **Every UAL clip bows its head and leans 9-17° forward at sprite size.** The posture layers must
   supply an upright torso and a level gaze in every action.
6. **Audition limits.** These are Workbench renders from one game facing (1). The other seven
   facings and the export lighting were not auditioned.
7. **Carrier assumptions.** The carrier's walk cadence and death causes come from static analysis;
   one live trace confirms them (carrier doc).

## Files

- `audition/render_auditions.py`: retargets and measures every candidate, renders both views, and
  writes `manifest.json`.
- `audition/render_details.py`: per-frame strips and `phases.json` for the chosen clips.
- `audition/compose_sheets.py`: labelled sheets (system Python with Pillow).
- `audition/sheet_*.png`: one per Hoplite action.
- `audition/detail_*.png`: every frame of a chosen clip.
- `audition/_work/`: ignored per-frame renders and per-clip strips.

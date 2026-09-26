# Sol night shift log — 2026-09-26

## 1. Placeholder wearables and lineup — complete

- Asset commit: `38812629f701472650583a7ebf10031aa3cd4be5`.
- Made eight editable uniform-scale outfit files in `art/outfits/`: Hoplite and Sentinel keep the Hoplite wearables; Vanguard has bright steel lamellar; Fire Siphoner has brass lamellar and enlarged deep-brown hands; Varangian has steel lamellar and the source helmet's mail skirt; Border Rider wears light cloth with no armour or shield. Cataphract has dark steel lamellar and Icon Bearer simple cloth and a cap.
- Review: `art/outfits/review/lineup_sheet.png` and `art/outfits/review/lineup_idle_game_timing_40fps.mp4`. The sheet shows game camera facings 1 and 3 at 57.37 px/m, enlarged 3×, and a three-quarter lineup. The MP4 is 84 frames at 40 fps.
- Motion source: CC0 Quaternius UAL2 `Idle_Shield_Loop`, world-space retargeted with `anim_cookbook.retarget_action` and layered over the upright rest pose. Validation: 8/8 rigs at uniform scale, 15 moving body bones per unit, 0.299° maximum per-frame joint step, 0.177° loop seam. The four lamellar coats initially had 60 plates each; they were revised in item 2 to 90 plates on fitted, longer shells. Both versions have at most 4 weight influences per vertex; revised maximum weight-sum error `1.40e-7`.
- Choices to review: Cataphract and Icon Bearer had no specific outfit brief tonight, so these are conservative placeholders. The Border Rider file is clothing only; the cavalry agent owns the horse and weapon setup. The Varangian reuses the existing helmet's textured mail skirt for now. No team colour or sprites were made.

## 2. Vanguard and lamellar revision — complete

- Asset commit: `8b35de5a626b4b8a8bad93ba9d7e5a2b6a7a0d05`.
- Made a teardrop kite shield, three shield-hand javelins, a sword, and Skirmisher-timed throw, sword thrust, and sword swing actions in `art/vanguard/Vanguard_Actions.blend`. A javelin leaves the right hand at throw phase 20. The throw uses UAL2 `OverhandThrow`, thrust uses UAL1 `Punch_Cross`, and swing combines the UAL2 `Melee_Hook` chest with the planted UAL1 step; all clips were retargeted in world space. The sword reuses the Hoplite B3 grip, with its corrected pinky.
- Review: `art/vanguard/review/throw_sheet.png` and `throw_game_timing_40fps.mp4`; `sword_thrust_sheet.png` and `sword_thrust_game_timing_40fps.mp4`; `sword_swing_sheet.png` and `sword_swing_game_timing_40fps.mp4` in the same folder. Each sheet has key phases from game facings 1 and 3 and a three-quarter view. The videos run at 40 fps, 3 updates/throw phase or 4 updates/melee phase, with two passes for review.
- Addressed Claude's coat review in the same commit: Vanguard, Cataphract, Varangian, and Fire Siphoner now wear fitted chest-to-hip lamellar with 90 plates in nine visible rows and metal shoulder guards. Rerendered `art/outfits/review/lineup_sheet.png` and `lineup_idle_game_timing_40fps.mp4`. The Fire Siphoner's enlarged hands remain deep brown. Outfit validation: 8/8 uniform rigs, 15 moving body bones in idle, 0.299° maximum step, 0.177° seam; four coats at most four influences and `1.40e-7` weight-sum error.
- Vanguard validation: throw/thrust/swing move 20/17/15 body bones; maximum phase rotation 25.03°/35.98°/27.73°, each with a 0° loop seam. Final sword action samples have 0° wrist bend and 0° knuckle-to-blade-axis angle. The throw is 32 phases over slots 1496–1751; the two 16-phase melee variants fill slots 512–767. No game was launched.
- Choice to review: the handoff of one javelin from the shield-hand bundle is staged across the Skirmisher draw phases; the exact transfer path is an authored placeholder. The sword thrust is diagonal and point first at the game side view. No team colour or sprites were made.

## 3. Fire Siphoner — complete

- Asset commit: `0487a3a9c6f68fb73104f6cb474976d268c4b0ca`.
- Made a brass hand siphon with rear chamber, long tube, flared nozzle, pump crossbar, and side support rail in `art/fire_siphoner/Fire_Siphoner_Actions.blend`. The right glove uses the corrected B3 shaft grip and the left holds the side rail. The prop and the two hands use named attachment sockets local to this item.
- Actions: `Fire_Siphoner_Rest` covers Fire Thrower standing rest phases 16–40, with whole-body UAL2 `Idle_Lantern_Loop`; `Fire_Siphoner_Aim` covers ranged phases 1–32, with planted whole-body UAL1 `Idle_Loop` and an eased two-hand lift. Both sources were retargeted in world space with `anim_cookbook.retarget_action`. The aim pose is held at the carrier's phase-19 release beat.
- Review: `art/fire_siphoner/review/rest_sheet.png` and `rest_game_timing_40fps.mp4`; `aim_sheet.png` and `aim_game_timing_40fps.mp4` in the same folder. Both sheets show game facings 1 and 3 plus three-quarter views. The MP4s are 40 fps and play two timed cycles; the aim cycle is 143 updates including the long final hold. `hand_grip_sheet.png` checks the new two-hand grip.
- Validation: rest/aim move 11/16 body bones, with maximum phase steps 0.69°/18.64° and loop seams 0.10°/1.91°. Per-phase right wrist bend is 0°, left wrist bend at most 7.98°, knuckle-to-shaft angle 0°, and left support grip gap 0 mm. The revised outfit remains brass with visibly oversized deep-brown gloves.
- Choice to review: this is a schematic portable siphon prop, not a reconstruction of the original mechanism. Stock Fire Thrower logic launches one projectile at phase 19; a sustained flame spray would need separate runtime work. No game was launched and no team colour or sprites were made.

## 4. Sentinel — complete

- Asset commit: `d031905b8a919a3055a5160c4042a72caf426ea8`.
- Kept the Hoplite placeholder appearance and added a bow, keyed bowstring, thick review arrow, hip quiver, small round shield in back and forearm placements, and a beaked hand axe in `art/sentinel/Sentinel_Actions.blend`. The bow and axe grips use named local sockets and the corrected B3 fingers.
- Actions: the level shot fills Archer draw phases 1–8, aim phase 1, and release phases 1–8; the arrow leaves on release phase 6. The melee action fills phases 1–12, with a point-first axe stab at primary phase 5 and a swing at alternate phase 11. UAL2 `Idle_Shield_Loop`, UAL1 `Punch_Cross`, and UAL2 `Melee_Hook` were retargeted in world space with `anim_cookbook.retarget_action` for whole-body motion.
- Review: `art/sentinel/review/shoot_sheet.png` and `shoot_game_timing_40fps.mp4`; `melee_stab_sheet.png` and `melee_stab_game_timing_40fps.mp4`; `melee_swing_sheet.png` and `melee_swing_game_timing_40fps.mp4` in the same folder. Each sheet shows game facings 1 and 3 plus three-quarter key phases. `hand_grip_sheet.png` checks the new grip. Videos replay the carrier tables twice at 40 fps: 258, 96, and 48 frames.
- Validation: shot/melee actions move 17/18 body bones. Maximum carrier-requested joint steps are 34.03°/40.89°; right wrist bend and knuckle-to-shaft angle are 0° throughout, left wrist bend at most 0.67°/3.43°. No face clipping into the shield was seen in the contact sheets.
- Choices to review: only the Archer's level shot is authored; up/down pitch variants remain for later. The carrier has no gear-change transition, so the back-to-forearm shield and bow-to-axe swap is instantaneous at state change. The review arrow disappears when the stock projectile takes over. No game was launched and no team colour or sprites were made.

## 5. Varangian — complete

- Asset commit: `8fe3ed9017fed9adb8e4c6edd474a0a57cebff53`.
- Made three stable loadouts in `art/varangian/Varangian_Actions.blend`: two-handed Danish axe with large round shield on the back; sword and held round shield; one-handed axe and held round shield. The Varangian outfit retains the helmet's mail skirt. A named local off-hand frame keeps the left glove 12 cm above the right glove on the Danish haft, with zero grip miss in all 12 phases.
- Actions: `Varangian_Danish_Axe_Chop`, `Varangian_Sword_Shield_Thrust`, and `Varangian_One_Hand_Axe_Swing`. The whole body uses world-space retargeted CC0 UAL2 `TreeChopping_Loop`/`OverhandThrow`, UAL1 `Punch_Cross`, and UAL2 `Melee_Hook`, with eased weapon work. Each action puts contact at the Swordsman carrier's phase 7 and returns to guard at phase 12.
- Review: `art/varangian/review/danish_axe_sheet.png` and `danish_axe_game_timing_40fps.mp4`; `sword_shield_sheet.png` and `sword_shield_game_timing_40fps.mp4`; `one_hand_axe_sheet.png` and `one_hand_axe_game_timing_40fps.mp4` in the same folder. Each sheet has game facings 1 and 3 and a three-quarter view. Each MP4 plays both Swordsman melee tables twice at 40 fps, 174 frames. `hand_grip_sheet.png` checks the new two-handed grip.
- Validation: Danish/sword/one-handed axe move 18/17/18 body bones; maximum requested phase steps 33.45°/32.97°/33.31°; all loop seams 0°. Right wrist bend and right knuckle-to-shaft angle are 0° in all phases. The Danish left hand stays on the haft with at most 12.2° relative wrist rotation at the strike.
- Choices to review: the Danish contact is a forward, near-level axe blow to keep both hands on the haft; its shield remains on the back. The stock Swordsman alternates only two melee blocks, so one loadout action is intended to fill both blocks for each permanent loadout; choosing among the three loadouts needs separate atlas or runtime selection. No game was launched and no team colour or sprites were made.

## Fire Siphoner aim correction — complete

- Asset commit: `17e13424d77a1163baab8240e292ecec7350ec53`.
- Lowered and stabilized the hand siphon through the Fire Thrower phase-19 release beat, opening the feet and shifting the pelvis slightly forward and down. Rebuilt `art/fire_siphoner/Fire_Siphoner_Actions.blend` from the outfit source. The rest action is unchanged.
- Review: `art/fire_siphoner/review/aim_sheet.png` and `art/fire_siphoner/review/aim_game_timing_40fps.mp4`, with the updated `hand_grip_sheet.png`. The sheet shows game facings 1 and 3 plus a three-quarter view; the MP4 plays two carrier-timed cycles at 40 fps, 286 frames.
- Validation: release nozzle elevation +4.48 degrees, nozzle tip height 1.125 m, foot spread 0.212 m to 0.397 m. The aim action moves 16 body bones, with a maximum phase step of 14.45 degrees and a 1.91-degree loop seam. Phases 17–21 hold the nozzle near level; right wrist and knuckle-to-shaft angle stay at 0 degrees, left wrist bend peaks at 7.98 degrees, and left support grip miss is 0 mm.
- Choice to review: the nozzle remains a few degrees above horizontal at release. The hand siphon is schematic and the game timing has only been checked in an offline render; no game was launched. No team colour or sprites were made.

## Second list, 1. Vanguard walk — complete

- Asset commit: `40f48b304ee02e0ad7166af23c3155c8bbbd01d4`.
- Added Skirmisher walk actions for the right-hand javelin with two shield-hand spares and for the drawn sword without javelins. Each has 16 primary phases, 16 halfway `x` poses and eight facing mappings; the older throw, thrust and swing remain intact in `art/vanguard/Vanguard_Actions.blend`.
- Review: `art/vanguard/review/walk_sheet.png` and `art/vanguard/review/walk_game_timing_40fps.mp4` (192 frames at 40 fps, two cycles of each kit). The sheet shows game camera facings 1 and 3 plus three-quarter keys.
- Validation: 15 active body bones per kit; both soles at least 1 mm above ground, planted foot drift 0 mm, right elbow step at most 1.1 mm with a 0.2 mm kink, wrist bend 0°, knuckle-to-shaft angle effectively 0°. Carrier speed uses the measured walk cadence of 2 updates per phase, with an extra review update for each `x` in-between.
- Unsure: the carrier's actual on-screen duration of `x` alternates still needs a live trace. The existing throw begins with the javelin in the shield-hand bundle, so switching from the new right-hand ready walk into its first throw phase changes the weapon position; the user asked to keep that earlier throw as it is. No game was launched.

## Second list, 2. Vanguard run — complete

- Asset commit: `2bb343374f78ce4babb5dbd15cac75b3b6e3959a`.
- Added the Skirmisher's ordinary-move run in both kits: javelin ready at the shoulder with two shield-hand spares, and sword drawn after the javelins are gone. Each action has 16 primary phases and 16 `x` poses for eight facings. The grounded walk motion was lengthened, leaned forward and timed faster to keep the large kite shield close; the unmodified UAL1 jog donor had rolled the shield and crouched the body too far.
- Review: `art/vanguard/review/run_sheet.png` and `art/vanguard/review/run_game_timing_40fps.mp4` (128 frames at 40 fps, two cycles of each kit). The sheet shows game camera facings 1 and 3 plus three-quarter keys.
- Validation: 15 active body bones; left and right planted intervals each 13 samples, 0 mm planted drift, minimum sole height 0.7 mm, maximum arm elbow step 1.1 mm, wrist bend 0° and knuckle-to-shaft angle effectively 0° in both kits.
- Unsure: the native run cadence and `x` frame duration cannot be settled from the offline carrier analysis; the review uses one update per primary and per halfway pose. No game was launched.

## Second list, 3. Vanguard idle — complete

- Asset commit: `673d2b1597d895c3b3a959333e70286e10c1b069`.
- Added two independent 16-phase Skirmisher idle loops in each kit: A alert/on guard (also reused for celebration) and B a subtly shifted relaxed guard. The javelin remains in the right hand with two spares at the shield, or the sword stays drawn without javelins. All four loops have slight whole-body breathing without a large fidget.
- Review: `art/vanguard/review/idle_sheet.png` and `art/vanguard/review/idle_game_timing_40fps.mp4` (320 frames at 40 fps, A and B once per kit). Game camera facings 1 and 3 plus three-quarter keys are on the sheet.
- Validation: both feet planted throughout with 0 mm drift and 1 mm minimum sole height; A and B loop seams at most 0.25°; maximum per-phase turn 0.35°; arm elbow step at most 0.8 mm; wrist bend 0° and knuckle-to-shaft angle effectively 0°. The carrier holds each phase five updates, two seconds per loop.
- Unsure: the two loops intentionally look nearly identical at sprite size because the author asked for only very subtle breathing. No game was launched.

## Second list, 4. Vanguard deaths — complete

- Asset commit: `9f69b48ef783f6f9db1d21c2319542acb6f2ae78`.
- Added all three Skirmisher death blocks: arrow backward collapse in slots 1752–1943 with the javelin kit; backward collapse without arrow in 1944–2135 with the sword; forward collapse in 2172–2363 with the sword. Each has 24 phases in eight facings. The body adapts the approved Hoplite B3 falls; the released arms settle closer to the body. The kite shield, right-hand weapon and shield-hand spares where present leave the hands and land as separate props. A 1 m, 44 mm thick chest arrow stays with the body in the arrow block, and blood appears late.
- Review: `art/vanguard/review/deaths_sheet.png` and `art/vanguard/review/deaths_game_timing_40fps.mp4` (243 frames at 40 fps, one pass of all three 81-update blocks). The sheet shows key phases from game camera facings 1 and 3 plus three-quarter views.
- Validation: 21 active body bones in each fall; maximum phase turn 39.64° for the backward falls and 33.97° forward. The lowest solid body point is 1 mm above ground after fitting the Vanguard lamellar; all dropped props settle at least 6 mm above ground. Right wrist bend and knuckle-to-weapon angle are 0° through the held phases checked. Shield releases at phase 2, spares at 3 and right-hand weapon at 6, with five-phase landings.
- Unsure: the carrier has one death block per cause rather than a block for each kit, so a kill in a mismatched kit can change visible equipment at the state boundary. The cause mapping is inferred from the static carrier analysis, not a live trace. No game was launched; no team colour or sprites were made.

## Third list, 1. Fire Siphoner walk — complete

- Added `Fire_Siphoner_Walk` to the existing actions blend: a heavy, steady two-hand carry with 16 primary phases, 16 halfway `x` poses, and eight Fire Thrower facings. The already retargeted upright walk drives the whole body; both soles lock through planted intervals and the support glove follows the side rail without elbow jitter. Rest and corrected aim remain as authored.
- Review: `art/fire_siphoner/review/walk_sheet.png` and `walk_game_timing_40fps.mp4` (96 frames at 40 fps, two cycles). The sheet shows game facings 1 and 3 at 57.37 px/m plus three-quarter keys.
- Validation: 16 moving body bones, 0 mm planted drift, 1.0 mm minimum sole clearance, 24.82° largest 32-sample joint step, right/left elbow steps 0.0/0.4 mm, right wrist and knuckle error 0°, left wrist 7.88°, support-grip miss 0 mm. The stride is 1.284 m per 1.2-second native cycle.
- Choice: the stock walk and `x` display cadence has only been inferred offline. The review holds each primary pose for two updates and each `x` for one to approximate three updates per phase. No game was launched; no team colour or sprites were made.

## Third list, 2. Fire Siphoner alert idle — complete

- Added `Fire_Siphoner_Alert` for Fire Thrower idle phases 1–16: a guarded two-hand siphon hold, tiny breath, and eased left/right head glances. Both phase 1 and phase 16 are exactly the existing relaxed rest's phase 16, so either carrier loop can join it.
- Review: `art/fire_siphoner/review/alert_sheet.png` and `alert_game_timing_40fps.mp4` (412 frames at 40 fps). The sheet has game facings 1 and 3 and three-quarter keys. The movie follows the carrier's even and odd parity tables, 288 and 124 updates respectively, including their holds and backward steps.
- Validation: 14 moving body bones, 0 mm planted foot drift and support-grip miss, 1.1 mm minimum sole clearance, 4.52° maximum phase step, 0° alert loop seam and rest join, 0° right wrist/knuckle error, 7.79° maximum left wrist bend.
- Choice: the glances are 6° left and 7° right, intentionally small at sprite size to follow the author's subtle-idle direction. Native table timing comes from offline analysis; no game was launched or sprites made.

## Third list, 3. Fire Siphoner melee — complete

- Added `Fire_Siphoner_Melee`, a 32-phase, eight-facing two-handed clubbing sweep with the long siphon tube. A torso windup turns into a braced side blow at the carrier's phase-5 hit sound, then the body and weapon recover to the phase-1 guard. The UAL2 `Melee_Hook` body source was world-space retargeted under keyed weight transfer; both gloves stay on the siphon.
- Review: `art/fire_siphoner/review/melee_sheet.png` and `melee_game_timing_40fps.mp4` (192 frames at 40 fps, two 96-update melee passes). The sheet shows game facings 1 and 3 and a three-quarter view.
- Validation: 19 moving body bones, 14.97° maximum phase step, 0° loop seam, 0 mm foot drift and support-grip miss, 1.0 mm minimum sole clearance, 0° right wrist/knuckle error, 8.01° maximum left wrist bend. The tip is 27.47° above level at the sideways contact; the striking part is the tube body.
- Choice: the building-attack state reuses this same block at four updates per phase; the MP4 shows the melee state's three-update timing. No game was launched; no sprites or team colour were made.

## Third list, 4. Fire Siphoner deaths — complete

- Added all three Fire Thrower death blocks to the actions blend: arrow/backward collapse (slots 680–871), plain backward collapse (872–1063), and a forward fall (1064–1255), each 24 phases in eight facings. The B3 body falls are adapted to the Fire Siphoner's standing grip and armour. The siphon releases at phase 4, lands as a separate prop by phase 12, and settles with a small bounce; the arms end close to the body. The arrow block carries a 1 m, 44 mm thick chest arrow; blood spreads late in each fall.
- Review: `art/fire_siphoner/review/deaths_sheet.png` and `deaths_game_timing_40fps.mp4` (747 frames at 40 fps). The sheet shows game facings 1 and 3 plus three-quarter keys for all three blocks. The MP4 follows the carrier's 249-update sequence for each: phases 1–23 at three updates and phase 24 held for 180 updates.
- Validation: 22 moving body bones per fall; maximum phase rotation 40.78° for arrow/back and 39.10° forward after easing the released support arm. The solid body finishes at least 1 mm above ground, and the siphon settles at least 6 mm above it. Through held phases, right wrist and knuckle error are 0°, left wrist at most 7.95°, and support-grip miss 0 mm.
- Choice: the approved B3 falls supply the basic gravity motion; the backward tunic skirt remains nonrigid and can clip below the ground in the diagnostic, as in the earlier placeholder bodies. Cause mapping is based on the static carrier table, not a live game trace. No game was launched; no sprites or team colour were made.

## Fourth list, 1. Sentinel walk — complete

- Added `Sentinel_Walk` beside the preserved Sentinel melee actions: 16 Archer walk phases, 16 halfway `x` poses and eight facings. The whole body uses the uniform rig's world-space-retargeted walk; the bow rides in the left B3-wrapped grip, quiver at the right hip, and small shield on the back. A separate carry bow keeps the earlier shot prop intact.
- Review: `art/sentinel/review/walk_sheet.png` and `walk_game_timing_40fps.mp4` (64 frames at 40 fps, two cycles). The sheet shows game facings 1 and 3 plus three-quarter keys.
- Validation: 13 moving body bones, 0 mm planted drift, 1 mm sole clearance, 0 mm elbow step relative to the chest, 24.87° maximum 32-sample joint step, 1.296 m stride. The B3 draw-1 pose was sampled from the cavalry agent's read-only builder for the core bow attachment.
- Choice: the two updates per Archer walk phase and use of each `x` as its halfway update are inferred from offline carrier analysis. No game was launched; no sprites or team colour were made.

## Fourth list, 2. Sentinel run — complete

- Added `Sentinel_Run` for Archer slots 128–255 plus their 128 halfway `x` slots, with 16 phases, 16 in-betweens and eight facings. It adapts the approved Hoplite B3 jog's world-space-retargeted body motion on the identical uniform rig, retaining its locked feet while carrying the bow low in the left hand. The earlier Sentinel melee actions remain in the blend.
- Review: `art/sentinel/review/run_sheet.png` and `run_game_timing_40fps.mp4` (96 frames at 40 fps, two cycles). The sheet shows game facings 1 and 3 and three-quarter keys.
- Validation: 16 moving body bones, 0 mm drift in both source planted intervals, 1 mm minimum sole clearance, 0.3/1.0 mm maximum left/right elbow step relative to the chest, and 32.37° maximum 32-sample joint step.
- Choice: a trial at the carrier's inferred two-substep travel produced an overextended airborne split; the final B3 jog body keeps its grounded 1.704 m source stride. Game run movement may be faster, so foot matching needs live preview. The offline review holds primary phases for two updates and `x` poses for one. No game was launched; no sprites or team colour were made.

## Fourth list, 3. Sentinel alert and rest idles — complete

- Added `Sentinel_Idle_Shared` for the Archer's alert and rest states. Both states address the same front-facing slots 688–703, so one 16-phase side-on guard pose sequence serves their different timing tables. The bow remains low in the left hand, the right hand rests at the hip quiver, and the back shield stays strapped on. Breath and a small head glance involve the torso, neck, head and arms.
- Review: `art/sentinel/review/idle_sheet.png` and `idle_game_timing_40fps.mp4` (754 frames at 40 fps): a 34-entry even alert table at six updates per entry, then a representative 110-entry rest table at five updates per entry including its long phase-1 hold. The sheet shows game facings 1 and 3 and three-quarter keys; the carrier itself requests only the front-facing art.
- Validation: planted feet drift 0 mm, 1 mm sole clearance, 0° loop seam, 0.99° maximum phase step, and 0.8/1.0 mm maximum left/right elbow step. Both endpoint body poses match the B3 shot's draw phase 1 exactly; the carried bow's handoff is within 0.0002 mm and 0°.
- Choice: the exact one-of-eight rest playback variant is not settled offline, so the MP4 uses its measured 110-entry length, phase-1 hold and 1–16–1 gesture. No game was launched; no sprites or team colour were made.

## Fourth list, 4. Sentinel deaths and ladder fall — complete

- Added all three Archer deaths to `Sentinel_Actions.blend`: arrow/backward (1176–1367), forward (1368–1559), and plain backward (1560–1751), each 24 phases in eight facings. Added the eight-phase, eight-facing ladder fall (984–1047), shown with the carrier's opposite-facing lookup. The body falls adapt the approved Hoplite B3 motion from a side-on bow guard; arms settle close rather than fling outward. The bow and its string release together and fall as one prop. Shield and quiver remain strapped to the body; axe stays hidden in ranged deaths.
- The arrow death has a 1 m, 44 mm thick pale-fletched chest arrow. Blood appears late in the three ordinary falls; the ladder fall has no blood. The ladder action adds no extra height travel because the carrier lowers the unit at runtime.
- Review: `art/sentinel/review/deaths_sheet.png` and `deaths_game_timing_40fps.mp4` (499 frames at 40 fps). The sheet shows key phases at game facings 1 and 3 and three-quarter views for all four blocks. The movie plays each 24-phase death at three updates per entry, then the ladder fall at two updates per entry with its six-second final hold.
- Validation: 22 moving body bones per ordinary death, 20 in the ladder fall; maximum joint steps 37.39° arrow, 38.04° forward, 36.86° back, 48.16° ladder. Every dropped bow settles at least 6 mm above ground. Body floor correction peaks at 73.2 mm for the compressed ladder fall. The tunic skirt can still dip below ground in the backward placeholders, as with the B3 source.
- Choice: death cause mapping and ladder-height playback are based on the static carrier table, not a live game trace. No game was launched; no sprites or team colour were made.

## Fifth list, 1. Sentinel low bow carry — complete

- Rebuilt the Archer walk and run with a straight-wrist left grip at hip height. A separate bow and string pair hangs upright beside the leg and swings lightly with the arm, leaving the shooting and other core-state props intact. Both actions keep 16 primary phases, 16 halfway poses, eight facings and the earlier locked feet.
- Review: `art/sentinel/review/walk_sheet.png`, `walk_game_timing_40fps.mp4`, `run_sheet.png`, `run_game_timing_40fps.mp4`. The sheets show game facings 1 and 3 plus a three-quarter view; the movies run two carrier-timed cycles at 40 fps (64 walk frames, 96 run frames).
- Validation: bow centre stays 0.945–1.031 m high in the walk and 0.918–1.190 m in the run; its long axis stays within 14.93° and 13.71° of vertical. The lower tip clears the floor by at least 0.476 m and 0.446 m. Grip miss and planted-foot drift are 0 mm; the left elbow moves at most 3.5 mm and 5.9 mm per sample, with 0.7 mm and 1.2 mm maximum kinks.
- Choice: the bow's low carry is action-specific; the standing idle and deaths retain their earlier carry. The Archer cadence is inferred from the offline carrier table; no game was launched or sprites made.

## Fifth list, 2a. Varangian walk — complete

- Added three Swordsman walk actions in `art/varangian/Varangian_Core.blend` and `data/walk.json`: Danish axe with back shield, sword with held shield, and one-handed axe with held shield. Each has 16 phases, 16 halfway `x` poses, eight facings, and the B3 attack's exact prop meshes and guard attachments. The Danish haft is 1.38 m, with its fists 0.23 m apart; shields are 0.86 m across on the back and 0.80 m held.
- Review: `art/varangian/review/walk_danish_axe_sheet.png` and `walk_danish_axe_game_timing_40fps.mp4`; likewise `walk_sword_shield_*` and `walk_one_hand_axe_*`. Each sheet has game-camera facings 1 and 3 plus a three-quarter view. Each movie plays two 80-update cycles at 40 fps.
- Validation: all three use 32 gait samples with 0 mm planted drift. Danish right/left grip miss is 0 mm and wrist bend 5.7°/0.46°; the other two right grips miss by 0 mm with wrist bend below 1°. The one-handed axe elbow moves at most 6.4 mm per sample with a 2.3 mm kink.
- Choice: the Swordsman's roughly two-second walk cadence is inferred from its speed table without a live trace. Each loadout needs its own preview atlas or selection; no game was launched, and no sprites or team colour were made.

## Fifth list, 2b. Varangian idle — complete

- Added three 24-phase Swordsman idle actions to `art/varangian/Varangian_Core.blend` and `data/idle.json`, one per B3 loadout. Each begins and ends at its attack guard, retains the same weapon and shield props, and adds a 3 mm pelvis lift with less than 1° of thorax breathing.
- Review: `art/varangian/review/idle_danish_axe_sheet.png` and `idle_danish_axe_game_timing_40fps.mp4`; likewise `idle_sword_shield_*` and `idle_one_hand_axe_*`. The sheets show game facings 1 and 3 plus a three-quarter view. Each movie plays the full native table-0 idle at 40 fps: 192 entries × 3 updates = 576 frames (14.4 s).
- Validation: planted ankle drift is at most 0.002 mm, both Danish grip misses and the other two right-hand grip misses are 0 mm; maximum right wrist bends are 5.7°, 0.86°, and 0.4°.
- Choice: the near-still motion follows the author's subtle-breathing note. Table 0 is one of four carrier idle schedules, chosen by unit index; the pose set covers all 24 phases and four facing pairs. No game was launched or sprites made.

## Fifth list, 2c. Varangian celebrate — complete

- Added a 16-phase whole-body cheer for each B3 loadout to `Varangian_Core.blend` and `data/celebrate.json`. The Danish axe rises in two hands from its B3 guard; the sword and one-handed axe rise with the shield forward. The poses hold briefly overhead, then return to guard. Slots 448–511 use four facing pairs in phase-major order.
- Review: `art/varangian/review/celebrate_danish_axe_sheet.png` and `celebrate_danish_axe_game_timing_40fps.mp4`; likewise `celebrate_sword_shield_*` and `celebrate_one_hand_axe_*`. Each sheet shows game facings 1 and 3 plus a three-quarter view. Each movie plays two 80-update native cycles at 40 fps. The three earlier idle review pairs were rerendered after detaching active prop actions so the visible gear follows their stored guard poses.
- Validation: right-hand grip miss is 0 mm in all three; both Danish hand grips miss by 0 mm. Danish planted ankle drift peaks at 1.89 mm and the other two remain fixed. Held shields clear face and helmet by at least 141.3 and 138.9 mm. The Danish right/left wrist bends peak at 5.7°/8.28°; the two one-hand loadouts peak at 6.3° on the right.
- Choice: the stock cheer slot formula is used as `448 + 4 * (phase - 1) + facing_pair`; the 5-update cadence is from static carrier analysis. No game was launched, and no sprites or team colour were made.

## Fifth list, 2d. Varangian deaths — complete

- Added all three Swordsman death blocks for each B3 loadout to `Varangian_Core.blend` and `data/deaths.json`: A 512–703, C 704–895, and arrow B 896–1087, each 24 phases × eight facings. A/B fall backward; C topples forward with restrained arms. Each exact B3 weapon and shield releases as a separate rigid prop, including the Danish shield from the back. Arrow B carries a 1 m, 44 mm thick chest arrow; blood appears late.
- Review: `art/varangian/review/deaths_danish_axe_sheet.png` and `deaths_danish_axe_game_timing_40fps.mp4`; likewise `deaths_sword_shield_*` and `deaths_one_hand_axe_*`. Each sheet combines key phases for A/C/B in game facings 1 and 3 plus three-quarter views. Each movie is 747 frames at 40 fps: three 249-update death blocks, with phases 1–23 at three updates and phase 24 held for 180.
- Validation: held weapon grip miss is 0 mm in all nine blocks, including both Danish fists. Solid body stays at least 1 mm above ground; released gear settles 6 mm above it. Danish axe releases at phase 5 and back shield at 8, landing by 11 and 14; sword and hand axe release at 5, held shields at 3. Largest body joint step is 34.3° in Danish C and 32.39° in the other C loadouts; A/B stay at 30.77°. The largest noncyclic elbow move is 100.1 mm in Danish C's topple between phases 10 and 11.
- Choice: B3 backward and forward falls provide distinct silhouettes while keeping the arms near the torso. The thick arrow can overlap the held weapon from some phase-1 facings but remains visible after release. Cause mapping and timing are from offline carrier analysis; no game was launched, and no sprites or team colour were made.

## Sixth list, 1. Vanguard sword melee — complete

- Rebuilt the Skirmisher's two 16-phase sword blocks from the reviewed Varangian B3 sword poses: a lunging thrust at phase 12 and an overhead cut at phase 28. Both have a turned chest, weight transfer and 0.262 m lead-foot step, then follow-through and recovery. The kite shield follows the B3 forward-board path; the right hand retains the B3 grip. The javelin throw and its reviews were left as they were.
- Review: `art/vanguard/review/sword_thrust_sheet.png` and `sword_thrust_game_timing_40fps.mp4`; likewise `sword_swing_*`. Each sheet shows game-camera facings 1 and 3 and three-quarter keys. Each movie plays two 64-update blocks at 40 fps.
- Validation: 17/18 moving body bones, 0.262 m lead-foot travel, 0° guard seam, shield face at most 58.5° off target-forward (never edge-on), and at least 106.9/49.9 mm head-to-board clearance for thrust/swing. The greatest local joint step is 66.5°/65.3°, on the striking upper arm or recovering left calf; no pose cut is visible in the contact sheets.
- Choice: the B3 cut's planted lower body was replaced with its lunging lower-body step to meet the author's stepping-foot direction. The original shield remains for the other states; `Vanguard_Kite_Shield_Melee` carries the new board path in melee renders. Timing is from offline carrier analysis. No game was launched, and no sprites or team colour were made.

## Sixth list, 2. Sentinel hand-axe melee — complete

- Rebuilt the Archer's 12-phase melee slots with two distinct blows: a point-first beaked-axe stab at phase 5 and a compact diagonal cut at phase 11. Both use B3 whole-body weight transfer and a 0.262 m lead-foot step. The small round shield stays on the forearm and forward; the ranged bow and back-shield actions remain available.
- Review: `art/sentinel/review/melee_stab_sheet.png` and `melee_stab_game_timing_40fps.mp4`; likewise `melee_swing_*`. Each sheet shows facings 1 and 3 plus three-quarter keys. The movies repeat the carrier's 12-entry primary and 6-entry alternate tables twice at four updates per entry (96 and 48 frames, 40 fps).
- Validation: 17 moving body bones, maximum displayed pose step 75.26° for the stab and 74.17° for the swing. The shield face remains at most 66.5° off target-forward, with at least 141.4 mm head-to-board clearance. Right wrist bend stays under 4.4° and the knuckle row is 0° from the axe haft.
- Choice: the Archer's alternate has only three moving poses, so its wind-up is a compact B3-derived cut from a turned chest rather than a full overhead raise. The axe beak leads the stab. Carrier timing comes from offline analysis. No game was launched, and no sprites or team colour were made.

## Sixth list, 3. Sentinel celebrate — complete

- Added `Sentinel_Celebrate`, a 12-phase, four-facing-pair Archer cheer. The bow rises in the left hand while the right fist, chest, head, pelvis and legs join the motion; the left foot takes a 0.12 m step and the right foot stays planted. The bow and string have a dedicated attached path; phase 1 matches the B3 shooting/idle guard.
- Review: `art/sentinel/review/celebrate_sheet.png` and `celebrate_game_timing_40fps.mp4`. The sheet shows game-camera facings 1 and 3 plus three-quarter keys. The 465-frame, 40 fps movie uses the exact 155-entry carrier phase table, read offline from the installed CrusaderDE.dll at RVA 0x32DF00, with three updates per entry.
- Validation: 17 moving body bones, 22.72° largest phase step, 0° guard body join, 0 mm bow guard-position error, at most 0.08 mm palm-to-bow surface gap, 0 mm bowstring relative drift and apex bow top 0.222 m above the helmet. The solved high left wrist bends 6.0° and has 0 mm target miss.
- Choice: bow elevation is a victory raise with a small stepping weight shift; it uses the existing B3 bow grip. The Archer's documented +3 request offset means its code asks for slots 643–690 against the 640–687 celebrate art, overlapping idle slots 688–690. The action and four-facing review are complete; a state-aware runtime slot correction or live trace is needed before those last requested slots can coexist with idle. No game was launched, and no sprites or team colour were made.

## Sixth list, 4. Sentinel standing rest — complete

- Added `Sentinel_Standing_Rest` for the Archer's former sit/rest slots 704–718, replacing the seated action with a standing 15-phase sequence. Phases 1–11 ease from the B3 guard into relaxed shoulders, a 35 mm one-leg weight shift and a low left-hand bow hold; phases 12–15 breathe subtly. The carrier's stand-up pass uses phases 11–1 in reverse. The bow and string have a dedicated attached path.
- Review: `art/sentinel/review/standing_rest_sheet.png` and `standing_rest_game_timing_40fps.mp4`. The sheet shows game-camera facings 1 and 3 plus three-quarter keys. The 753-frame, 40 fps movie plays the exact 16-entry sit-down, 32-entry rest A, 192-entry rest B and 11-entry stand-up tables read offline from the installed CrusaderDE.dll, with three updates per entry.
- Validation: 16 moving body bones; 26.62° largest phase step during the bow lowering; 0 mm planted-ankle drift; 0° guard, settle-to-rest and rest-loop pose joins. The bow remains 6.65° from upright with its lower tip 0.548 m above ground in the rest pose; palm-to-bow surface gap stays at most 0.08 mm and the string has 0 mm relative drift.
- Choice: this is a held low bow at hip-hand height, with the long bow upright and the back shield still strapped on. The Archer art has only one front-facing sit/rest block; the extra review facings are diagnostic rotations. Timing comes from the native tables without a live game trace. No game was launched; no sprites or team colour were made.

# The Lord: animation checklist (Varangian base, 2026-10-06; hand-off to Codex 2026-10-07)

The game's Lord asks for these eight animations and nothing else. Source: the native slot survey
in `../ANIMATION_REQUIREMENTS_2026-10-02.md`, from the installed game's Lord handler.
Author 2026-10-06: "Make sure you have a proper list of all needed lord animations".

| # | Animation | When the game plays it | Source for the Lord | State |
|---|---|---|---|---|
| 1 | Calm walk | Peaceful walks: visiting troops and buildings, patrol, returning to the keep | Reuse the approved R38 tucked two-handed carry unchanged via [CURRENT_WALK](remaining_actions_r39/CURRENT_WALK.json); a distinct calm gait must preserve both grips | V5 one-hand hold AUTHOR-REJECTED2026-10-14; original paired reference restored, distinct gait deferred |
| 2 | Armed walk | Alert movement. One of its poses doubles as his standing guard at the keep door | Varangian walk R3 with the mace | 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good"); current appearance/continuous headwind cape [R19 proposed review](walk_cloak_r19/PROPOSED_REVIEW.json)2026-10-10, author cloak verdict pending; original body approval retained. Native wrap and measured helmet/self contacts disclosed; no sprites/install; R19 appearance failed author upper-arm review. [R20 upper-arm restoration](upper_arm_r20/PROPOSED_REVIEW.json) proposed, original body/grip/cape retained; author model verdict pending; R20 rejected elbow gap, [R21 continuous original elbow coverage](elbow_join_r21/PROPOSED_REVIEW.json) PROPOSED, author verdict pending; [R22 compact carry](compact_carry_r22/PROPOSED_REVIEW.json) static pose/sleeve candidate for author review only, full walk/cloth integration pending; R22 static first-glance positive feedback, [R23 complete compact carry walk](compact_walk_r23/PROPOSED_REVIEW.json) PROPOSED, author motion review pending; R23 left shoulder rejected, [R24 stable sleeve correction](shoulder_r24/PROPOSED_REVIEW.json) PROPOSED complete walking review, author verdict pending; residual R24 shoulder/arm and leg colors rejected, [R25 continuous arm/default legs/new native cape](shoulder_legs_r25/PROPOSED_REVIEW.json) PROPOSED complete two-angle walk with fixed-color transport. Helmet seam remains disclosed; author verdict pending; R25 arms/wrist rejected, [R26 original Quaternius arms reset](arm_reset_r26/PROPOSED_REVIEW.json) PROPOSED model and binding only, neutral wrists/native bounds/source skin protected. Old body walk retained; new arm motion/cape solve and author review pending; R26 carry/waist rejected, [R27 corrected static carry and waist](carry_waist_r27/PROPOSED_REVIEW.json) PROPOSED, author model verdict pending. Original source arms/native bounds preserved; no new arm motion or cape solve; R27 moving carry/skirt rejected. [R28 original-mount tucked carry and skirt](carry_skirt_r28/PROPOSED_REVIEW.json) PROPOSED complete quarter/side walk review; native source hands/limits preserved, equipped cloth and author verdict pending; R28 skirt rejected. [R29 full skirt restoration and original leg motion](skirt_restore_r29/PROPOSED_REVIEW.json) PROPOSED three-angle full walk; upper attachment only, protected-source regression checks and [correction protocol](skirt_restore_r29/LORD_CHANGE_PROTOCOL.md); author verdict/equipped cloth pending; [R30 real donor arms and coherent waist](donor_arms_r30/PROPOSED_REVIEW.json) PROPOSED complete three-angle carry-walk review; whole R29 skirt/source hands/actions held, independent guards and failure regressions; author fit verdict and equipped cape pending |
| 3 | Greeting troops | When he visits and addresses his troops | Directed unarmed R42 body retained; cape shoulder correction R43 | OPEN full motion; opening-pose shoulder fit3D-APPROVED by author2026-10-16 That's good. Exact R42 body retained. [Scoped approval](remaining_actions_r39/greeting_cape_r43/approved_shoulder_fit/AUTHOR_APPROVAL.json). Two interrupted full bakes preserved; quiet-capacity queue expired without launch, complete preview awaits memory. [R43 review](remaining_actions_r39/greeting_cape_r43/REVIEW.json). Full movie/author/native timing/eight facings/sprites/export/install remain OPEN; prior approvals retained. |
| 4 | Inspecting buildings, and his long at-rest stance | Visiting buildings; its first pose is held for long stretches as his rest idle | Rest stance: the two-handed stance (Varangian alert idle R1 with the mace), hands centred on the handle (author 2026-10-06: "I want him holding it like he does in the top row. I don't need the Varangian-style rest animation at all"). The separate slow inspection candidate is ready in [CURRENT_INSPECTION](remaining_actions_r39/CURRENT_INSPECTION.json), preserving the paired hold | rest stance: 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good"); inspection: V6shake AUTHOR-REJECTED; slower motion positively reviewed. Complete R40 caped three-view inspection and arm gold 3D-APPROVED2026-10-14; [author verdict](remaining_actions_r39/inspection/R40_AUTHOR_APPROVAL.json). Native timing/export remain open |
| 5 | Attack 1, overhead chop | First swing of the attack cycle (1, 2, 3, 2) | Varangian overhead R9 with the mace, sliding grip | 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |
| 6 | Attack 2, sweeping swing | Second and fourth swing | Varangian side swing R21 with the mace | 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |
| 7 | Attack 3, diagonal chop | Third swing | To build (no Varangian source) | not started |
| 8 | Death | Every death: melee, arrow, fire | Varangian melee death R4 with the mace | 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |

Also filled from these: two spare attack poses the game never shows (a guard pose goes there).
Attacks on buildings reuse attacks 1 to 3.

Not used by the game's Lord (made with the Varangian set, kept only as spares): run, cheer,
separate arrow death, relaxed idle (the alert idle is his rest stance).

Every animation must work in all eight facings. Sprites are rendered larger than the Varangian's
to make him bigger in game (author 2026-10-06); no 3D scale-up.

## Model items

| Item | State |
|---|---|
| Mace in the right hand, both hands on the shaft | Hands centred on the handle at rest, same placement at the start of every action (author: "his hands should be positioned closer to the center of the shaft at rest, but not by moving his arms or hands, just the mace's position in them"); 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |
| Lord outfit: helmet, cuirass, belt, purple trousers, gold bracers and greaves | 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |
| Armoured skirt from the previous Lord (author 2026-10-06: "We'll also need the armored skirt") | Added in place of the Varangian's padded skirt; 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |
| Cloak: full length, free cloth per action (author 2026-10-06: "A full cloak", "The cloak does need cloth physics though") | **Not working** (author 2026-10-07: "the cloak physics are not working"); handed to Codex, see `../CODEX_HANDOFF_2026-10-07.md` |
| Team colours: brightness matched to the stock Crusader Lord, all eight player colours (author 2026-10-06) | 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |
| Posture: straighter legs, head up; darker purple trousers (author 2026-10-06) | 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |
| Feet turned out 12 degrees in every action (author: toes "inward too much") | 3D-APPROVED 2026-10-07 ("the aniamtions are good, and the model is good") |
## R31 waist fit review (2026-10-11)

- [x] Preserve R30 source and independently diagnose uniform belt weights plus lower front kick.
- [x] Save weight-only spatial attachment and bounded 15% front response; whole geometry/materials/arms/grip/actions retained.
- [x] Actual paired 241-half-phase saved audit and three complete 60-frame native walk views; all 180 frames inspected.
- [x] Retain stronger failed front35 trial; scope, knee-clearance and preservation regressions documented.
- [x] Native Downloads zip CRC and all-member SHA256 readback verified.
- [ ] Author fit approval; source rear trim irregularities and narrow shoulder strip remain disclosed.
- [ ] Fresh equipped cape bake and remaining action checks after accepted fit; sprites/install pending.

Authority: [R31 proposal](waist_connection_r31/PROPOSED_REVIEW.json), [visual review](waist_connection_r31/VISUAL_REVIEW.json), [method](waist_connection_r31/README.md).
## R32 elbow connection review (2026-10-11)

- [x] Preserve R31 Better waist response and every existing surface/rig/action/material/grip.
- [x] Reproduce open sleeve contours; retain rejected DQS, recentered shell and unfitted source-cloth natives.
- [x] Add two source-subset underlayers with exact prescribed radial fit; source UV/topology/skin/binding retained.
- [x] Fresh saved241-phase source/waist/hand/grip checks and independent native adjoining-surface diagnostics.
- [x] Inspect all180 complete native carry-walk frames, three stills and six elbow closeups; timing unchanged.
- [x] Verify Downloads ZIP CRC and every member SHA256 readback.
- [ ] Author elbow fit verdict; source rear shoulder opening/trim remain disclosed.
- [ ] Fresh equipped cape bake and other action reviews before sprite export/install.

Authority: [R32 proposal](elbow_fit_r32/PROPOSED_REVIEW.json), [visual review](elbow_fit_r32/VISUAL_REVIEW.json), [method and failed-trial prevention](elbow_fit_r32/README.md).
## R32 accepted fitting / R33 purple cloth (2026-10-11)

- [x] Author accepts R32 fitted elbow connection; previous pending R32 row is superseded only for this fit.
- [x] R33 five cloth material slots only; shared pants mesh DATA and all original materials preserved.
- [x] Reopened native all241-phase surface/normals/rig/grip match; negative damage probes reject changes.
- [x] Independent exact cloned shader/PBR/alpha/team/slot audit.
- [x] Three complete60-frame MP4 views, all180 decoded frames inspected, high-resolution stills.
- [x] One compressed candidate; existing approved ZIP reused; verified own frame intermediates reclaimed.
- [ ] Author R33 purple palette approval; no game/export acceptance inferred.
- [ ] Equipped cape and other action checks before export/install.

Evidence: [R33 source/material/motion/video review](purple_r33/PROPOSED_REVIEW.json), [reproducible procedure](purple_r33/README.md).
## R34 boot splint gold (2026-10-11)

- [x] Actual boot slot and nonempty source UV metal region identified; upper fittings/leather preserved.
- [x] One private native shader/OBJECT slot, exact existing forearm gold tint.
- [x] Saved model and full241-phase carry geometry/normals/rig/grip equal R33.
- [x] Independent exact shader and still review; complete180-frame three-angle MP4 self-review.
- [x] Matched boot close-ups and rear; one native, no duplicated ZIP, verified own PNG cache cleanup.
- [ ] Author gold/purple palette verdict; equipped cape/other actions/export/install remain open.

Evidence: [R34 proposal](boot_gold_r34/PROPOSED_REVIEW.json), [repeatable material method](boot_gold_r34/README.md).
## R35 equipped cloak walk review (2026-10-11)

- [x] Author accepts current purple/gold R34 as the protected equipped source.
- [x] One new native-physics cape; exact recorded simulation replay, original wool shader and scoped team tint.
- [x] Four complete walk MP4s, all240 decoded frames reviewed; single four-angle video and blue cloak still.
- [x] Failed input fits/interrupted solve retained; actual attachment regression rejected by new gate.
- [ ] Correct upper attachment strip and283mm cycle reset; R35 is a prototype, not a seamless export.
- [ ] Author full-walk cloak verdict, remaining action cloth, final sprites and installation.

Evidence: [R35 review](walk_cloak_r35/PROPOSED_REVIEW.json), [next correction](walk_cloak_r35/NEXT_CLOAK_FIX.md).
## R36 equipped cape review checkpoint (2026-10-12)

- [x] Exact author-approved R34 actor, fists, carry walk, purple cloth, gold and all original assets protected.
- [x] New continuous fitted native cape; fixed oriented triangles across input, every native step and saved replay.
- [x] 799 actual native samples retained; full600..720 cloth window replays at actor240..360 without invented closure.
- [x] Saved121 complete actor phases and241 integer/half replay samples match; full captured original static inventory matches.
- [x] Actual2mm shell against all34 equipped surfaces has zero crossing pairs at121 integer walking phases; no region exemptions.
- [x] Four complete60-frame MP4 views, all240 component frames and five stills inspected; four-angle video delivered, frozen transport verified.
- [x] Failed diagonal/contact/render evidence retained; actual regression refusals and narrower check limits documented.
- [ ] Author neck/shoulder drape verdict; broad shoulder shelf and front clasp lip remain visible.
- [ ] Cloth temporal reset:169.464mm maximum/32.075mm RMS. No seamless/export-ready claim.
- [ ] Self/subframe/continuous clearance, other-action cloth and final sprites/install remain open.

Evidence: [R36 proposal](walk_cloak_r36/PROPOSED_REVIEW.json), [finished native and visual checks](walk_cloak_r36/FIXED_NATIVE_RESULTS.md), [remaining correction](walk_cloak_r36/NEXT_CLOAK_FIX.md).
## R37 cape weight review checkpoint (2026-10-13)

- [x] Recorded author rejection of R36 bounce/weight; two worse native damping trials rejected with retained evidence.
- [x] Same fitted original1554 points/UV/eight sewn targets; balanced3256 physical sampling and reference nominal drag documented.
- [x] Complete961 actual native samples, selected840..960; original carry actor240..360 unchanged.
- [x] Saved121 actor phases/full captured static,241 replay samples and fixed native connectivity pass.
- [x] Actual2mm shell against34 equipped surfaces: zero crossing pairs at121 integer walk phases; narrower limits retained.
- [x] Four full60-frame MP4 views, five stills and same-speed R36/R37 comparison; root/independent frame-sheet inspection.
- [ ] Author weight/natural drape acceptance. Shape-relative flutter improves; world bob/hem gathering and shoulder lip persist.
- [ ] Native loop48.218/8.442mm maximum/RMS fails12/4mm limits; no forced closure.
- [ ] Self/continuous/half-frame body contacts, other action cloth, sprites/export/install/game.

Evidence: [R37 proposal](walk_cloak_r37/PROPOSED_REVIEW.json), [review and reproducible correction method](walk_cloak_r37/WEIGHT_REVIEW.md).
## R38 arm fit and partial cape correction (2026-10-13)

- [x] R37 stiffness/arm-clipping rejection recorded; all original sources and failed trials retained.
- [x] Exact239 support-cloth coordinates fitted beneath scales;658 complement vertices, coverage, rig/fists/materials/weights and armor retained.
- [x] Full captured-static and241-phase actor/motion checks; inherited rear shadow opening separately verified.
- [x] Three complete arm-fit views and two complete cape views at unchanged carry speed, all300 decoded component frames independently inspected.
- [x] Selected genuine481-sample cape; full121 integer2mm-shell walk scan,4719 observations against39 nonempty surfaces, no measured crossing pairs.
- [x] Five sampled self-contact phases clear; empty donor IDs and untested temporal/contact limits explicitly documented.
- [x] Independent original captured-static digests exact after four declared support-cloth coordinate exceptions and validated additive cape IDs.
- [ ] Author arm-fit verdict; prior model/action approvals remain valid.
- [ ] Natural cape: raised front collar/wing and angular upper/waist folds remain visible.
- [ ] Loop visual/velocity continuity; measured endpoint gap11.140mm maximum/1.706mm RMS within positional ceiling, not forced closed.
- [ ] Full self/subframe/continuous clearance, other-action cloth, sprites/export/install/game.

Evidence: [R38 exact sources/results/media/limits](cape_arms_r38/PROPOSED_REVIEW.json), [reproducible correction and failure prevention](cape_arms_r38/README.md).
## R38 author acceptance of shown walk (2026-10-13)

- [x] Author: "Great! It looks good! What remains to be done?"
- [x] Shown arm fitting and current cape/outfit carry-walk appearance accepted in3D; preserve exact R38 checkpoint. Earlier R38 pending visual verdict is superseded for this shown walk only.
- [x] Rest, overhead, sweep, death and right-diagonal body-motion approvals retained. The diagonal is not an unmade body animation.
- [ ] Create calm walk, greeting/talking, and building inspection gesture/held first pose.
- [ ] Apply/check current outfit and native cape across all required actions, including stationary guard/rest, three attacks and death. Earlier cloth bakes do not certify the revised equipped model.
- [ ] Production walk-loop/reset/transition/native timing checks and all eight facings.
- [ ] Final larger Lord sprites, team colors, portrait and native routing.
- [ ] Current ninth Lord choice, AI/player identity, save/load, stock-choice regression and whole-Lord in-game author acceptance.

Authority: [scoped R38 author approval](cape_arms_r38/AUTHOR_APPROVAL.json). The historical top table and earlier WIP observations remain evidence; this latest scoped approval supersedes their pending status for the shown walk only.

# Mameluke tracker

Status column is truth. Detail lives in each round's README and `DESIGN_BRIEF.md`.

| Item | Status | Round |
|---|---|---|
| Armour finishes (5 x gold/silver trim), team colour on cloth only | Approved | R41, R43-R44 |
| Rare fire-gilded armour | Approved | R45 |
| Shield finishes (10) | Shown, author checked | shield_review_2026_10_05 |
| Lance + sheathed sabre, 50/50 melee loadout | Sheath approved; lance shown | R42 |
| Lance pennons (swallow-tail, streamer) with cloth physics | Approved | R46-R47 |
| Lance tassel, fanned strands | Awaiting review | R48 |
| Bow: Border Rider forward shot on the Mameluke | Shown, good | R49 |
| Shield and conditional lance on the back while shooting | R61 rejected. R62 author-approved in native 3D on 2026-10-08 ("Ok good what's next?"): 45-degree diagonal under shield close to armor, lance loadouts only; 208 finite checks, 160 native motion frames, 91 source hashes unchanged. Saved R61 RED, R62 GREEN; actual geometry guard rejects deliberate drift. Horse/armor contacts recorded, no continuous clearance claim. Border Rider unchanged; no deployment | R50–R62 |
| Gallop barding: Cataphract cloth physics, horse-following top, hanging curtains | Restored working baseline by author direction after R55 review; natural haunch movement accepted. Source 89.9 mm seam still open; no deployment | R51j + R52 trim |
| Rump crown: flatten or suppress natural haunch rise | Closed: author accepts the horse's natural movement and restores the original. R53-R55 alterations shelved | R55 review |
| Fresh hanging rear panels after rigid-top reset | Cancelled by restoration request. Keep the existing R51j cloth bake; do not continue R55 rebuild trials | R51j |
| Tail-opening gold trim: detached fragment and horse contact | R52 native candidate ready for author review; 64 sampled checks clear, not deployed | R52 |
| Rear armor coverage between rump and saddle | Approved in native 3D review. R57 live fit reproduces all 32 approved native stride samples within 0.000060 mm; original motion/cloth retained. No deployment | R56–R57 |
| Cataphract barding: poll armour clip / other fitting | Deferred; natural horse motion must remain. Do not port R53-R55 flattening or horse-weight experiments | main repo |
| Lance ornaments re-simulated with the lance on the back | Back-carry physics not requested; R59 hidden lance superseded by approved R62 rigid diagonal carry. Held-lance actions remain separate | R59 direction |
| Eight bow aims, standing and riding | R58 motion 3D-approved; R59 blanket hide superseded by approved R62 diagonal under-shield carry. Approved full-body bow motion preserved. No sprites or deployment | R57–R62 |
| Bow case closer to horse flank | R60 author-approved: "Also the bow sheath distance is looking pretty good". Case/lip 60 mm inward, suspension endpoints refitted; angle/shape/materials/motion retained. Preserve this placement in R62 and later rounds. No export or deployment | R60 |
| Melee (sabre, lance), idle, deaths, walk | Open | - |
| Sabre melee using complete approved Cataphract mace actions | R63b upswing author-approved on 2026-10-08 and preserved. R64 descending candidate is historical, superseded by provisionally approved R65. Historical R64 checks: lower descending finish; 72 clearance/grip/preservation checks pass, 30 upswing PNGs pixel-identical, actual approved scene and all 73 save/reopen samples verified. Protects approved frames 42–71 and original grip/fingers/gear. Previous R63/R63b receipts and backup retained. No export/deployment | R63/R63b → R64 |
| Single continuous downward saber cut | R65 provisionally author-approved in native 3D on 2026-10-08: one descending cut continues into the low upswing setup, then tucked recovery. 103 native samples clear, preserved fists/grip/mesh hashes and approved upswing scene. First extrapolated bridge rejected (16 failed samples); corrected complete-pose bridge passes 21 local samples. Exact quote/hashes in design_r65/AUTHOR_APPROVAL_2026-10-08.json. In-game translation/acceptance deferred; no deployment | R65 |
| Medium mounted lance thrust | Native candidate ready for author review: complete 2.5-second thrust/recovery from sealed Cataphract R66; original fists/left shield controls and gear preserved. 201 procedural checks clear; 201 saved/reopened matrices and 201 saved geometry samples verified. Four views/200 native frames inspected, source-relative fixed grip and attachment RED/GREEN retained. Original saber actions unchanged. No export/deployment | R66 |
| Lance leather sleeve aligned with fixed palm | R67 native candidate ready: only32 sleeve vertices move683.333mm to existing1.333333m grip; all other lance vertices and original materials intact. Both complete actions pass201 procedural and201 reopened matrix/geometry phases each;150 frames/three views inspected per action. R66 historical source preserved. Author verdict pending; no export/deployment | R67 medium/downward |
| Downward mounted lance thrust | R67 native candidate ready: sealed approved CataphractR67 complete2.5s action on original guarded75-bone recipient; original fists/shield controls/gear protected. Source approval does not approve this adaptation. Actual saved/reopened action verified; native three-view complete loop inspected. No export/deployment | R67 downward |
| Independent complete saber upswing | R68 native candidate ready:600ms bounded whole-pose preparation into unchanged original source44–72 upswing/return;1.30s complete loop. First half-phase contact rejected and retained; corrected105 full-action and69 local samples clear,56 exact original strike samples. Actual105 saved/reopened matrix and geometry phases verified;52 native frames/two views inspected. Original R63b and provisional R65 files unchanged. New preparation pending author review; no export/deployment | R68 |
| Shorter downward ending / upward preparation and shared saber hesitation | R69 author-approved in shown native 3D on2026-10-08: "Ok, I think that's good, what's next?" Original files and historical approvals preserved. Synchronized whole-action clocks; downward1.80→1.50s, upward1.30→1.00s. Both shared low setups shortened without skipping source poses. Down145/up97 procedural checks and121/81 actual saved/reopened matrix and geometry phases pass;18 source-equivalent probes;100 native saved-scene render frames/two views inspected. Exact source/media hashes in AUTHOR_APPROVAL_2026-10-08.json. No in-game acceptance/export/deployment; next ordinary mounted death then arrow death | R69 |
| Mounted ordinary and arrow deaths | R70 ordinary saber/Seljuk-shield candidate READY FOR AUTHOR 3D REVIEW: full fall, independent prop release/settle and1s corpse hold. Actual approved R72 donor and current R69 appearance frozen;70 common rest bones, original fists/native guards/material bindings preserved. Current body385 reopened samples; equipped465 floor/contact/hold phases and render-only bow465 phases pass. All291 native fall frames/three views inspected;117-frame timed GIF5.85s. Failed physical launches, lost bindings and nine dense equipped failures retained and corrected. Whole-rider kit clearance peaks348mm around40 and remains an author-review motion concern; numerical pass does not establish naturalness. Source approvals unchanged; lance and arrow coverage separate, palettes/game acceptance pending. D: full; new scenes/renders only C: owned art folder. No export/deployment | R70 |
| Sprites, runtime, recruitment, in-game test | Not started | - |

## Latest native review (2026-10-09)

The author approves the shown R70 ordinary saber/Seljuk-shield death:
"Excellent! Next arrow!" Exact scene and GIF hashes are bound in
`design_r70/AUTHOR_APPROVAL_2026-10-09.json`. The earlier pending R70 row is
historical; this verdict approves the shown native action, not other loadouts,
palettes or game acceptance. R71 arrow death is now being prepared separately,
adding the existing native-sized Border Rider horse arrow to the protected
ordinary fall. Source/action/material/cloth/equipment preservation and actual
arrow attachment/contact checks precede full native review. No deployment.

R71 arrow candidate is **READY FOR AUTHOR NATIVE REVIEW**: same approved R70 fall with native-sized donor arrow embedded in horse front barding. 465 protected actual source/candidate phases; 929 quarter-phase arrow contact/attachment/floor/hold checks; 465 actual render-only bow checks;97 native phases across each of3 views. Exact scene/media hashes, failed-fitting/classification evidence and causal reins RED/GREEN retained in design_r71. Shown palette/loadout only; no author arrow verdict, ordinary lance death coverage, sprites or installation inferred.

R71 shown native arrow saber/shield death is AUTHOR APPROVED2026-10-09: "Excellent! Next"; exact source47c5089f/scene/GIF hashes in design_r71/AUTHOR_APPROVAL_2026-10-09.json. Historical pending receipts remain. R72 ordinary plain-lance death is now READY FOR AUTHOR NATIVE REVIEW: protected approved R70 body/horse/shield/cloth/blood, corrected sleeve and original trim-matched stowed saber, independent release8 and stable corpse hold. Actual dense native gates and complete3-view GIF in design_r72/case.json; bounded intact hip-kit support3degrees/29.944mm plus measured50mm maximum planar path45..73, original shape/materials/relative mount unchanged. Failures and negative evidence retained; other variants/arrow-lance/export/runtime/install/game acceptance remain open.

R72 shown ordinary lance death is AUTHOR NATIVE APPROVED2026-10-09: "Excellent! What's next?"; exact scene/GIF approval in design_r72/AUTHOR_APPROVAL_2026-10-09.json. R73 lance-arrow death READY FOR AUTHOR NATIVE REVIEW: append exact approved R71 horse-front-flank arrow to unchanged approved R72 equipped fall. Current saved verification/complete three-view media and limitations in design_r73/case.json. No new simulation, body/gear/material/cloth/blood/timing edits; remaining variants/idles/movement/cheer/export/runtime/install/game acceptance stay separate and open.


## R74 relaxed mounted idle native review (2026-10-09)

R73 shown lance-arrow death is AUTHOR NATIVE APPROVED: "Grand! Next?", exact scene/GIF hashes in design_r73/AUTHOR_APPROVAL_2026-10-09.json. R74 separate saber and lance relaxed mounted loops are READY FOR AUTHOR NATIVE REVIEW: 3.6s each, original fist/limb bases and native guards preserved; existing CC0 horse Idle with inherited rider spine/head adaptation and actual horse-following seat. Original current meshes/materials/source actions preserved, except accepted32-vertex lance sleeve and derived live-fit saddle patch. Original R42 palm station.65 and corrected sleeve station1.333333 mismatch caught by unchanged grip gate; intact pole translated to same original palm/axis, no finger posing. Each saved/reopened scene passes289 pose/visible-patch comparisons,73 equipped geometry/guard/floor phases and73 actual licensed render-only bow phases. Complete72 native phases per3 views; actual sheets/GIF frames reviewed by authoring agent. Native human verdict pending; no export/runtime/install. See design_r74/case.json and verified Downloads Mameluke_R74_Relaxed_Mounted_Idles_Review.zip. Next after verdict: alert idle; other appearances/actions and game acceptance remain separate. No game/Steam/desktop control.


## R75 full-speed forward lance carry native review (2026-10-09)

R74 shown saber/lance relaxed idles are AUTHOR NATIVE APPROVED by exact scene/GIF hashes in design_r74/AUTHOR_APPROVAL_2026-10-09.json. User requests forward-pointing lance at full speed. R75 separate complete0.8s native carriage uses current R74 appearance, original fists/guarded ready arm and matched original32-phase CC0 Horse_Gallop; exact accepted R51j/R52 native horse/barding/tack surfaces displayed through derived native shape keys, original raw sources/materials/actions preserved. Complete65 saved/reopened pose/equipped/surface checks plus33 detailed render-only bow phases and96 native PNG checks; see design_r75/case.json. Primary-only gait-clock failure retained and reproduced RED/GREEN before correction. Known source rear cloth wrap seam preserved. Native author verdict pending; no export/runtime/game/desktop. Next after verdict: attentive/alert mounted idle; remaining appearances/cheer/banks and native delivery still open.


## R76 coordinated riding balance (2026-10-09)

R75 FAILED native author review: rigid rider/head rocking with the horse (exact quote and native hashes in design_r76/intake.json). R76 separate additive lower-back/chest/neck counter-pitch on the complete original stride; exact original saddle/hip/leg/finger poses, arm guards, native meshes/materials/source actions retained. Actual saved65 half-phase checks and motion regression; see design_r76/case.json for measured reduction. No horse/barding simulation or appearance changes. Complete3-view native loop and exact source/candidate comparison ready; author verdict pending. R74 relaxed approval remains. No sprites/runtime/install/game. Alert idle/other appearances/banks remain open.


R76 shown coordinated full-speed lance gallop AUTHOR NATIVE APPROVED2026-10-09: "Great! What's next?" Exact scene/GIF hashes and source commit in design_r76/AUTHOR_APPROVAL_2026-10-09.json. Historical pending receipts remain unchanged; R75 rejected rider remains retained. Next native review: attentive/alert mounted idle, starting with lance loadout then saber. Cheer, remaining appearance/loadout banks, export/runtime/game delivery still open.


R77 attentive mounted lance idle READY FOR AUTHOR NATIVE REVIEW: separate approved R74 whole3.6s loop with upright head/torso correction, original guarded whole elbow-chain lifts for readier shield/lance. Original seated hips/legs, native horse/cloth/tack, meshes/shaders/source actions,40 original fingers and constraints preserved.289 saved half-phase comparisons,73 saved equipped audits,146 actual shield/chest/horse samples and73 render-only detailed bow checks;216 production native PNGs in game/side/front plus unobstructed arm views and complete relaxed/alert comparison. Exact evidence design_r77/case.json; native author verdict pending. R74 relaxed and R76 gallop approval intact. Saber attentive idle, cheer, other palettes/loadouts, sprites/runtime/game remain open; no installation or desktop/game actions.


R77 attentive mounted lance idle AUTHOR NATIVE APPROVED2026-10-10: "Excelent, next!" Exact native/GIF hashes and source commit7a65fa9387 in design_r77/AUTHOR_APPROVAL_2026-10-10.json. Scope is the shown representative native lance idle. R74 relaxed/R76 gallop intact. Next R78 attentive saber idle; cheer, remaining appearance/loadout banks, sprites/runtime/game delivery remain open.

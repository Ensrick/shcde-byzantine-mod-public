# Byzantine mod issue ledger

<!-- project-delivery:start -->
## Project delivery work items

Reviewed 2026-10-07. Confirmed unit, system and companion scope organized as parent deliverables and reviewable child work items. This reconciliation credits existing approvals without pretending all older status prose is current.

GitHub mirror: [scope/completion index](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/5). [Publication guide](tools/GITHUB_WORK_ITEMS.md) and [verified issue mapping](PROJECT_GITHUB_PUBLICATION.json). The mirror records a dated snapshot; these owned local items remain the current source record.

**Completion:** A unit is complete only when every required child is accepted or explicitly moot and the author accepts the current in-game version. Source approval, export, installation and failed live review remain separate. Later/separate scope remains visible without becoming part of the current eight-unit roster.

The table below separates a whole deliverable from the completed parts inside it. Existing approvals remain valid; review changed parts only. `open` on a parent does not erase its accepted children. The evidence column records what is known; acceptance describes what still closes that work item.

| ID | Deliverable | Scope | Whole deliverable | Completed/current parts | Remaining work |
|---|---|---|---|---|---|
| U-HOP | Hoplite | core | open | Installed melee accepted; prior look/rest/run approvals retained; new dig primed pose approved. | New dig/fill motion, sleeve export, current shield selection, ladder-state QA, speed/size/balance and complete delivery. |
| U-SEN | Sentinel | core | open | R76 approved level chain exported/integrated in R77/0.1.57: all three heights, seven shields/eight facings, calm directional idle and approved R72 accelerated melee installed for author review. Exact-version acceptance pending. | R77 inter-shot normal-stance flash FAILED author review; R78 investigation and new20-gold/bow/leather/modest HP/melee requirements open, plus shared dig/fill and whole-unit acceptance. |
| U-VAN | Vanguard | core | open | Sword gait/climb, several melee/death sources, R105 spare grip/relaxed idle and R108 lower attentive idle approved in 3D. | Equipped action/grip/count coverage, dig/cheer, ammo/Depot/hold fire and native export. |
| U-BOR | Border Rider | core | open | Most mounted/standing bow aims, cape locomotion/idles/cheer/deaths and several lance sources approved. | Current draw/lance corrections, unresolved branches/fits, full export, variants and gameplay. |
| U-CAT | Cataphract | core | open | Shown rest/walk/canter and mace sources approved; R58/R63/R64 refinements, R66 medium and R67 downward lance 3D-approved. Recorded source approvals and fractional flags retained. R68 current-kit ordinary death PROPOSED with complete multi-angle preview; arrow death/cheer, variants and export remain; no install. | Lance/current deaths/cheer, other loadouts, cloth transfers, native export and combat QA. |
| U-VAR | Varangian - three loadouts | core | open | Danish motion/death parts and static feet approved; sword overhead approved; voice/install baselines retained. | Finish each loadout, shield spacing/horizontal cut, axe climb/stance transfers, variants and full export. |
| U-ICO | Icon Bearer | core | open | Current two attacks/gait/idle/deaths approved in 3D; art/aura have installation evidence. | Author review of corrected native enemy attack orders, continuous joins and 95% size; missing melee audio, aura/pace/role and other required current-unit acceptance. Active attack speed accepted on 0.1.3. Author in-game review of approved R11 victory/developer Cheer (I-11). |
| U-FIR | Fire Siphoner | core | open | Current ByzantineUnits0.1.57 and SE2.14 bind after Claude ABI repair (23 assemblies,5 shared-site warnings). Fresh actual session858 still rejects SE-owned planner196280; core stream subscriptions/tick driver never register. Exact global24809 gets custom body/cosmetic flame while native grenades remain. Current failure reproduced from installed887916911C; two independent reviews agree. Gameplay correction unimplemented. | F-07 remains open: implement named typed SE planner adapter with Int64 return and verified hook/forwarding contract, then complete production-startup/registered-interception/direct-contact tests. Retain exclusive-site guards; no blanket collision waiver. Only then deploy a scoped candidate under install lock/ABI gates and verify F-04/F-05/F-06 in game. See docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md. |
| U-LORD | Custom Byzantine Lord | core | open | Current model/armed walk/rest/overhead/sweep/death approved in 3D. | Cloak physics, calm walk/greeting/inspection/diagonal attack, export and Lord-choice/save QA. |
| S-GARRISON | Imperial Garrison and eight-slot recruitment | core | open | Native recruitment/building integration exists; 0.5.4 receipted, 0.5.5 UI candidate prepared. | Six UI defects, candidate installation, placement/resources/elevation/flatten/crash/save regression acceptance. |
| S-ARMOR | Medium armor goods/production/recruitment | core | open | Scoped economy/worker/UI/reservation implementations exist; current receipt needs reconciliation. | Production/storage/trade/native UI, recruitment bills, carry art/AI and live acceptance. |
| S-DEPOT | Munitions Depot and Vanguard supply | core | open | Ammo ledger/probes exist; full building/supply behavior remains open. | Castle-area building, refill/post roundtrip, hold fire and AI arming. |
| S-AI | Four Byzantine AI lords and castles | core | open | Four draft profiles/castle briefs and pure planner offline-checked. | Actual native packages/AIVs, portraits/voices/custom Lord, economy/army/difficulty acceptance. |
| S-EDITOR | Native editor and troop GUI | core | open | Troop catalog exists; three open GitHub reports plus E-03 remain. | Icon states, real-unit ghosts, no editor recruit speech and catalog/HUD coexistence. |
| S-BALANCE | Roster balance/equipment economy acceptance | core | open | Roster 0.1.3 installed; reviewed low HP/target matrices implemented. | Matchup/cost/profile/compatibility/wound tests and author acceptance. |
| S-AUDIO | Complete voices and controlled combat audio | core | open | Recordings deployed in parts; semantic slot audit and swap-only combat implementation exist. | Actual slot gaps/replacements, current inventory and pain/material listening acceptance. |
| S-RELEASE | Compatibility and reproducible tester release | core | open | Identity/package gates exist; older installed/source summaries remain inconsistent. | Reproducible pinned package, complete current suite acceptance, credits and install/rollback documentation. |
| C-LAND | Landscape companion | companion | open | 0.4.2 INSTALLED from6bf5088; native tree-slot identity corrected. Author partly confirms prior0.4.1 ground; corrected tree/persistence acceptance pending. | Corrected new-tree/mixed/save/rotation/game acceptance and earlier L-20..L-24 release gaps; L-18/L-25 remain open. |
| C-NAVAL | Naval companion and coastal economy | companion | open | Sea sailing author-accepted; Wharf 0.2.1 installed with native delivery/save evidence. | Wharf/Fish presentation/food, docks/boarding, fighting/AI and final art. |
| C-MOATS | Moats companion | companion | later | Separate paused companion per OWNERS. | Maintain own remaining scope; no resume implied. |
| C-FOG | Fog-of-war companion | companion | later | Separate paused companion per OWNERS. | Maintain own remaining scope; no resume implied. |
| X-CALTROPS | Caltrops defensive building | later | later | Confirmed scope intentionally later, X-01. | Building/art/cost/placement/damage/slow/save acceptance. |
| X-COAST | Seaside scenery and coastal Greek fire | later | later | Seaside objects confirmed; harbor/dromon/emplacement ideas explicitly later. | Separate scenery from functional buildings; deliver scheduled objects. |
| X-MULTIPLAYER | Multiplayer compatibility gate | later | later | Current runtime singleplayer scope; no multiplayer acceptance claimed. | Separate determinism/replication gate before enabling multiplayer. |
| X-ORDERS | Hospitaller/military-orders workstream | separate | open | Active separate art/action work; not one of eight Garrison recruits. | Own cloth/actions/mount/dismount/export/runtime scope. |
| X-MAMELUKE | Mameluke mounted archer | separate | open | Active separate art worktree; Arabian addition outside Byzantine eight. | Own barding/weapons/archery/actions and later costs/native delivery. |
| X-EXPANSION | Earlier Crusader Expansion/Knight voices | separate | open | Separate Expansion backlog; 25 interpreted Knight takes, provisional mapping. | Keep separate units/buildings/AI/siege scope; settle Knight actual slots/routing. |

### U-HOP - Hoplite

Authority: [APPROVALS.md](art/hoplite/APPROVALS.md), [CODEX_HANDOFF_2026-10-07.md](art/hoplite/CODEX_HANDOFF_2026-10-07.md), [DIG_CURRENT.json](art/hoplite/actions/DIG_CURRENT.json). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-HOP-01 - Preserve accepted installed melee | accepted | October 3 live verdict approves R3 double pokes/R6 overhead. | Keep accepted melee unchanged while completing other parts. |
| U-HOP-02 - Dig/fill complete motion | open | B4 installed; historical p14 preserved. R33 proposed ONE INITIAL hold places working haft2.54cm from outfit (29cm within5cm), bent elbows86/92degrees, original full grips/fingers and fixed LHmidpoint. Independent source/original-caps/assets/feet/shield/contacts and scoped arm/shaft geometry/nearbody/style checks PASS; five native images reviewed. Author initial verdict and finish/connecting/full dig/fill/shared bank remain open. No export/install. See art/hoplite/review/dig_initial_pose_r33/manifest.json. | Approve complete shove/pry/lift/recovery and reverse fill; preserve approved p14 source poses, palm orientations/fingers, documented authorized axial slide and back shield. A starting pose or entry chunk is not complete motion. |
| U-HOP-03 - Sleeve/body repair | staged | Handoff records repaired scenes, not a new export/install or separate verdict. | Review changed sleeve/body parts across affected actions and export the accepted repair. |
| U-HOP-04 - Shield paints and beard selection | staged | Pattern/beard approvals exist; later R4-R6 paint/smooth-face edits require reconciliation. | Ship only intended approved patterns with team color and saved optional beard; reconcile changed paint and excluded plain spawns. |
| U-HOP-05 - Ladder permission/ascent and current mode | QA | Private source/routes/diagnostics exist; older disabled notes and later installs disagree. | Reconcile current mode/receipt and accept actual climbing, three-limb motion and ladder-sized art; preserve stock Pikemen. |
| U-HOP-06 - Walk/run/rest speed and size | QA | Source motions approved; October 3 live-Spearman/99% non-ladder sizing update awaits its own verdict. | Accept cadence, formations, current scaling and preserved ladder scale without reworking accepted source motions. |
| U-HOP-07 - Complete current sprites and native routing | open | Older installations do not certify every current source action. | Freeze approved inputs, export all required facings/team masks/actions and retain complete motion with correct native timing. |
| U-HOP-08 - Correct complete voice bank | QA | Recordings/drafts exist; the October 7 slot audit identifies invalid-order replacements. | Verify actual required selection/move/failed-move/attack/recruit/refusal/disband slots for this unit; preserve accepted unaffected recordings. |
| U-HOP-09 - Combat, speed and equipment cost | QA | Exact-ID roster/movement implementations exist; live acceptance is component-specific. | Accept the agreed role/matchups, speed and paid gold/equipment; stock carrier stats remain native. |
| U-HOP-10 - Recruit/editor/save and stock isolation | QA | Exact identity systems exist; shared Garrison/editor defects remain. | Recruit/editor-place the unit and preserve variant, wounds and commands across save/load while stock units stay unchanged. |
| U-HOP-11 - Whole-unit acceptance | open | No complete current-unit acceptance covering every required part was established in this reconciliation. | Author accepts the current in-game unit after required child work is accepted. Source approval, export and install are separate facts. Depends on: U-HOP-01, U-HOP-02, U-HOP-03, U-HOP-04, U-HOP-05, U-HOP-06, U-HOP-07, U-HOP-08, U-HOP-09, U-HOP-10. |

### U-SEN - Sentinel

Authority: [ANIMATION_CHECKLIST.json](art/sentinel/ANIMATION_CHECKLIST.json), [APPROVALS.md](art/sentinel/APPROVALS.md), [README.md](art/sentinel/game_ready_r68/README.md), [README.md](art/sentinel/game_ready_r70/README.md), [README.md](art/sentinel/review/axe_acceleration_r71/README.md), [approval.json](art/sentinel/review/axe_acceleration_r71/approval.json), [README.md](art/sentinel/game_ready_r72/README.md), [staging_receipt.json](art/sentinel/game_ready_r72/staging_receipt.json), [INCIDENT.md](art/sentinel/review/shooting_recovery_r73/INCIDENT.md), [README.md](art/sentinel/review/planted_recovery_r74/README.md), [README.md](art/sentinel/review/hip_foot_recovery_r75/README.md), [README.md](art/sentinel/review/chained_shots_r76/README.md), [approval.json](art/sentinel/review/chained_shots_r76/approval.json), [README.md](art/sentinel/game_ready_r77/README.md), [install_receipt.json](art/sentinel/game_ready_r77/install_receipt.json), [source_regression.json](art/sentinel/game_ready_r77/source_regression.json), [INCIDENT.md](art/sentinel/game_ready_r78/INCIDENT.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-SEN-01 - Approved current-look source set | staged | Checklist records current source approvals, including both deaths and climb up. | Freeze approved source hashes/current outfit; retain approvals and omit ladder down, which the author did not require. |
| U-SEN-02 - Native axe playback | QA | Approved R72 accelerated horizontal and unchanged approved Varangian R4 overhead installed in 0.1.57/R77; both 64 poses/1.6 seconds, full guards retained. Exact-version author melee acceptance pending. | Review full native attacks and guard transitions, then obtain exact-version live acceptance; preserve approved source motions. |
| U-SEN-03 - Current-look dig/fill | open | Checklist records drafts/stationary placeholder; corrected Hoplite source is a dependency. | Transfer an approved corrected Hoplite dig, review equipped Sentinel dig/reverse fill and export required banks. Depends on: U-HOP-02. |
| U-SEN-04 - Current equipment/seven shields | staged | Belt axe position C and current paint/team fields approved. | Carry current axe/quiver/bow/shield fittings and selected appearances through every applicable action. |
| U-SEN-05 - Complete current sprites and native routing | QA | 0.1.57/R77 installed from committed scoped delta over actual 0.1.56 predecessor snapshot, all 62,832 Sentinel entries verified. 28,504 chained-shot/idle entries plus staged R72 melee; every R70 legacy row/page preserved, production staged/installed checks pass. Actual predecessor is recorded in build plan. Dig/fill remains authorized placeholder; live acceptance pending. | Freeze approved inputs, export all required facings/team masks/actions and retain complete motion with correct native timing. |
| U-SEN-06 - Correct complete voice bank | QA | Recordings/drafts exist; the October 7 slot audit identifies invalid-order replacements. | Verify actual required selection/move/failed-move/attack/recruit/refusal/disband slots for this unit; preserve accepted unaffected recordings. |
| U-SEN-07 - Combat, speed and equipment cost | open | Author2026-10-08 requests20 gold, bow+leather, slight HP/melee increase. R78 proposes17000 HP and16/14 light/heavy melee over15000 and14/12. WALK at Crossbowman speed retained; author live acceptance open. | Accept the agreed role/matchups, speed and paid gold/equipment; stock carrier stats remain native. |
| U-SEN-08 - Recruit/editor/save and stock isolation | QA | Exact identity systems exist; shared Garrison/editor defects remain. | Recruit/editor-place the unit and preserve variant, wounds and commands across save/load while stock units stay unchanged. |
| U-SEN-09 - Whole-unit acceptance | open | No complete current-unit acceptance covering every required part was established in this reconciliation. | Author accepts the current in-game unit after required child work is accepted. Source approval, export and install are separate facts. Depends on: U-SEN-01, U-SEN-02, U-SEN-03, U-SEN-04, U-SEN-05, U-SEN-06, U-SEN-07, U-SEN-08, U-SEN-10. |
| U-SEN-10 - Shooting stance recovery and directional idle | open | Author approved R76 level chain on 2026-10-08: "Ok good, let's get it in-game". R77/0.1.57 installed with all shot heights/seven patterns/eight facings, native target-gated ready retention and original eight-second directional idle. All 378 shot poses and 130,536 compiled selector calls pass; 407 full installed production checks. These are sampled/offline checks, not Unity execution or author acceptance. Exact-version live review pending. Author rejects R77 post-shot flash on2026-10-08; incident and actual native retained-image regression now required. Previous source approvals retained. | Chain native-timed level/up/down shots from existing archery stance without per-shot stepping or relaxed-idle reset; retain correct facing, natural retrieval/draw/release, seven shields/eight directions, combat-entry/exit lifecycle fallbacks and exact-version author in-game acceptance. Relaxed/alert idle remain separate non-shooting actions. |

### U-VAN - Vanguard

Authority: [APPROVALS.md](art/vanguard/APPROVALS.md), [GAME_STATE_CHECKLIST.md](art/vanguard/animation_review/GAME_STATE_CHECKLIST.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-VAN-01 - Sword/shield action set | staged | R122 approved R49/R53/R69 melee INSTALLED0.1.56 from06a96a26; all8 facings/masks/shadows, native A/B/B routing and continuous thrust timing. R121 attentive idle and R90/R92/R94/deaths remain3D-approved with current exports pending. Author in-game melee acceptance pending. | Map selected approved attacks and complete current sword kit; no new ladder-loss animation required by author. |
| U-VAN-02 - Equipped javelin states and throw | open | R105/R114 relaxed,R108/R115 attentive,R106 full-count gait,R116/R117 reduced gait and R111/R112/R113 throws3D-approved. Author waives further count-only previews; offline count/contact/export checks still required. R107 combat-only; rejected R109/R110 preserved. Native export/game acceptance remain open. | Review current alert/rest/throw/carry with accepted grasps and corrected spare translations. |
| U-VAN-03 - Dig/fill and requested cheer | open | R119/R120 approved celebration INSTALLED in R122/0.1.56: separate28-pose eight-facing Cheer/native celebrate bank,3.5seconds, team masks/shadows.407 staged+installed checks pass; return-to-idle/live acceptance pending. Corrected complete digging remains blocked; author explicitly authorized proceeding without it. | Use corrected approved dig source; separately complete requested cheer/source routing. Depends on: U-HOP-02. |
| U-VAN-04 - Limited ammo and visible kits | open | Count ledger exists; complete native guard/reduced-count art not delivered. | Start empty, cap at three, charge confirmed throws only, show correct remaining kit and sword in melee. |
| U-VAN-05 - Depot/refill/post return/hold fire | open | V-02/V-05/P-10 track unfinished supply/command system. | Refill three at Depot, return stationed troops to saved post, honor hold fire and support AI arming. Depends on: S-DEPOT. |
| U-VAN-06 - Pitch and moat commands | QA | Pitch scoop installed; old no-moat rule superseded by author direction to dig. | Verify current scoop/dig behavior and speech; preserve stock Skirmisher/Demolisher behavior. |
| U-VAN-07 - Complete current sprites and native routing | open | Partial R122 export INSTALLED0.1.56:608 approved attack/cheer frames; frozen inputs unchanged, model-derived0.94 masks and geometric shadows.3288 old rows/pivots/scale and120 dig frames preserved. Remaining current-model gait/idle/climb/throw/death exports and author game QA remain open. | Freeze approved inputs, export all required facings/team masks/actions and retain complete motion with correct native timing. |
| U-VAN-08 - Correct complete voice bank | QA | Recordings/drafts exist; the October 7 slot audit identifies invalid-order replacements. | Verify actual required selection/move/failed-move/attack/recruit/refusal/disband slots for this unit; preserve accepted unaffected recordings. |
| U-VAN-09 - Combat, speed and equipment cost | QA | Exact-ID roster/movement implementations exist; live acceptance is component-specific. | Accept the agreed role/matchups, speed and paid gold/equipment; stock carrier stats remain native. |
| U-VAN-10 - Recruit/editor/save and stock isolation | QA | Exact identity systems exist; shared Garrison/editor defects remain. | Recruit/editor-place the unit and preserve variant, wounds and commands across save/load while stock units stay unchanged. |
| U-VAN-11 - Whole-unit acceptance | open | No complete current-unit acceptance covering every required part was established in this reconciliation. | Author accepts the current in-game unit after required child work is accepted. Source approval, export and install are separate facts. Depends on: U-VAN-01, U-VAN-02, U-VAN-03, U-VAN-04, U-VAN-05, U-VAN-06, U-VAN-07, U-VAN-08, U-VAN-09, U-VAN-10. |

### U-BOR - Border Rider

Authority: [ANIMATION_CHECKLIST.md](art/border_rider/ANIMATION_CHECKLIST.md), [CURRENT_ART.json](art/border_rider/CURRENT_ART.json). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-BOR-01 - All mounted/standing bow aims | open | Eight relative-aim families and cape-equipped reviews exist; later bow-case/rear-draw corrections remain. R131 adds the approved case empty to the unchanged forward stationary shot, with complete equipment-state review and 241-phase visibility/surface audit: art/border_rider/review/empty_case_r131/README.md. Author accepted the shown R131 equipment states: That's good I think, next? Exact verdict/scenes/media: art/border_rider/review/empty_case_r131/approval.json. Actual draw/stow animation, other action/facing coverage, export and installation remain open. R132 now provides an unapproved full stationary bow-to-spear motion draft with explicit remaining recovery/cloth/clearance defects: art/border_rider/review/transition_r132/README.md. Complete native preview and 169 reopened scoped checks exist; no export/install or smoothness acceptance. Author 2026-10-08 removes ranged/melee swap-animation requirement: instant equipment changes, no draw/stow/catch animation gate. R132 remains unapproved history; retain R130/R131 approvals. See docs/design/MOUNTED_HYBRID_COMBAT.md. This decision does not certify remaining action/facing coverage, export, native routing or in-game behavior. | Resolve every required current aim and seamless shot transition; preserve unaffected approvals. |
| U-BOR-02 - Lance target heights and recovery | open | Author accepted the shown complete R130 low/medium/high one-second target-facing attacks: Good! Next? Exact scenes/videos are bound in art/border_rider/review/head_target_r130/approval.json. Original body/grip/assets retained; gaze/native/visible-geometry audits pass. Source 3D approval credited; final weapon transitions, melee pairing/native timing, other facings/variants, sprite export, installation and live acceptance remain pending. U-BOR-02 stays open. Author 2026-10-08 removes ranged/melee swap-animation requirement: instant equipment changes, no draw/stow/catch animation gate. R132 remains unapproved history; retain R130/R131 approvals. See docs/design/MOUNTED_HYBRID_COMBAT.md. This decision does not certify remaining action/facing coverage, export, native routing or in-game behavior. R134 lance-length review (2026-10-08): R133 riding motion 3D-APPROVED: The animation looks good; exact source/media bound in art/border_rider/review/lance_riding_r133/approval.json. Separate PROPOSED +15-percent lance (2.40 to2.76m), 36cm tipward, original head/butt/grip retained in fifteen current source copies. Complete saved motion/other surfaces preserved and sampled new cape contacts zero; native material comparison and full riding/medium-attack clips reviewed. art/border_rider/review/lance_length_r134/README.md and review_manifest.json. Length verdict, full directional/variant export and game acceptance pending. No install. | Complete current low/level/high melee with correct hand/shaft alignment, cloth/shield fit and recovery. |
| U-BOR-03 - Approved locomotion/idles/deaths | staged | Cape gallop/stance/idle/cheer and two deaths have source approvals. R133 spear-and-shield riding source preview (2026-10-08): complete approved-source gallop with level lance-ready grip, forearm shield, saddle-cased bow and fresh cape. Reopened original model/fingers/native limits and 25 source horse surfaces preserved; 49 native attachment samples, exact cloth seam and sampled cape/equipment contacts clear. Native Cycles full-horse media in art/border_rider/review/lance_riding_r133/README.md; remaining work in its TODO.md. PROPOSED only: author verdict, slower playback, other equipment poses, final facings/layers/variants, export and game acceptance pending. No install. R134 lance-length review (2026-10-08): R133 riding motion 3D-APPROVED: The animation looks good; exact source/media bound in art/border_rider/review/lance_riding_r133/approval.json. Separate PROPOSED +15-percent lance (2.40 to2.76m), 36cm tipward, original head/butt/grip retained in fifteen current source copies. Complete saved motion/other surfaces preserved and sampled new cape contacts zero; native material comparison and full riding/medium-attack clips reviewed. art/border_rider/review/lance_length_r134/README.md and review_manifest.json. Length verdict, full directional/variant export and game acceptance pending. No install. | Freeze approved current assembly and export complete cadence/transitions; review only changed fittings. |
| U-BOR-04 - Horse/gear selection and persistence | open | Shared coats/shield sources approved; current checklist says export/install not started. | Export and persist the required coat/gear pools on every required action. |
| U-BOR-05 - Bow/lance/stealth and horse supplies | open | Mixed combat role retained; Rouncey/cheaper horse rule unsettled. Author 2026-10-07 requests shared mounted hybrid behavior with Mameluk: explicit reachable attacks and nearby automatic acquisition prefer melee; inaccessible targets and ordinary travel use bows. Contract, proposed reachability/stance/order safeguards and prototype acceptance matrix: docs/design/MOUNTED_HYBRID_COMBAT.md. Transition art paused; native integration unverified. Shared executable controller source: runtime/mounted-hybrid/README.md and runtime/mounted-hybrid/verification.json; 41 headless checks and warning-free build. Exact Border Rider adapter implemented; full native path/order/presentation review pending. Prototype uninstalled/default off; no live acceptance. Author 2026-10-08 removes ranged/melee swap-animation requirement: instant equipment changes, no draw/stow/catch animation gate. R132 remains unapproved history; retain R130/R131 approvals. See docs/design/MOUNTED_HYBRID_COMBAT.md. This decision does not certify remaining action/facing coverage, export, native routing or in-game behavior. R133 spear-and-shield riding source preview (2026-10-08): complete approved-source gallop with level lance-ready grip, forearm shield, saddle-cased bow and fresh cape. Reopened original model/fingers/native limits and 25 source horse surfaces preserved; 49 native attachment samples, exact cloth seam and sampled cape/equipment contacts clear. Native Cycles full-horse media in art/border_rider/review/lance_riding_r133/README.md; remaining work in its TODO.md. PROPOSED only: author verdict, slower playback, other equipment poses, final facings/layers/variants, export and game acceptance pending. No install. | Accept bow cadence, durable melee/speed/stealth; record chosen supplies without implementing an undecided Stable. |
| U-BOR-06 - Complete current sprites and native routing | open | Older installations do not certify every current source action. R133 spear-and-shield riding source preview (2026-10-08): complete approved-source gallop with level lance-ready grip, forearm shield, saddle-cased bow and fresh cape. Reopened original model/fingers/native limits and 25 source horse surfaces preserved; 49 native attachment samples, exact cloth seam and sampled cape/equipment contacts clear. Native Cycles full-horse media in art/border_rider/review/lance_riding_r133/README.md; remaining work in its TODO.md. PROPOSED only: author verdict, slower playback, other equipment poses, final facings/layers/variants, export and game acceptance pending. No install. R134 lance-length review (2026-10-08): R133 riding motion 3D-APPROVED: The animation looks good; exact source/media bound in art/border_rider/review/lance_riding_r133/approval.json. Separate PROPOSED +15-percent lance (2.40 to2.76m), 36cm tipward, original head/butt/grip retained in fifteen current source copies. Complete saved motion/other surfaces preserved and sampled new cape contacts zero; native material comparison and full riding/medium-attack clips reviewed. art/border_rider/review/lance_length_r134/README.md and review_manifest.json. Length verdict, full directional/variant export and game acceptance pending. No install. | Freeze approved inputs, export all required facings/team masks/actions and retain complete motion with correct native timing. |
| U-BOR-07 - Correct complete voice bank | QA | Recordings/drafts exist; the October 7 slot audit identifies invalid-order replacements. | Verify actual required selection/move/failed-move/attack/recruit/refusal/disband slots for this unit; preserve accepted unaffected recordings. |
| U-BOR-08 - Combat, speed and equipment cost | QA | Exact-ID roster/movement implementations exist; live acceptance is component-specific. | Accept the agreed role/matchups, speed and paid gold/equipment; stock carrier stats remain native. |
| U-BOR-09 - Recruit/editor/save and stock isolation | QA | Exact identity systems exist; shared Garrison/editor defects remain. | Recruit/editor-place the unit and preserve variant, wounds and commands across save/load while stock units stay unchanged. |
| U-BOR-10 - Whole-unit acceptance | open | No complete current-unit acceptance covering every required part was established in this reconciliation. | Author accepts the current in-game unit after required child work is accepted. Source approval, export and install are separate facts. Depends on: U-BOR-01, U-BOR-02, U-BOR-03, U-BOR-04, U-BOR-05, U-BOR-06, U-BOR-07, U-BOR-08, U-BOR-09. |

### U-CAT - Cataphract

Authority: [APPROVALS.md](art/cataphract/APPROVALS.md), [CODEX_HANDOFF_2026-10-07.md](art/cataphract/CODEX_HANDOFF_2026-10-07.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-CAT-01 - Approved mace sources and current cloth | staged | R48/R52/R54/R55b/R56f/R58 approved; R63 shown walk and R64 original-sample canter approved: art/cataphract/review/canter_armor_review_r64/author_approval.json. Native fractional rear contacts and fit flags retained; no sprite export/install. | Select intended approved attacks, preserve full motion and validate changed cloth/barding per affected action. |
| U-CAT-02 - Lance and current-kit deaths/cheer | open | R65 REVISE preserved; R66 medium thrust 3D-APPROVED: art/cataphract/review/border_lance_r66/author_approval.json. R67 complete downward thrust 3D-APPROVED 2026-10-08, author: Good, next?, candidate 37563d96: art/cataphract/review/downward_lance_r67/author_approval.json. Original palm station/fists/native bounds, 150 renders / 201 reopened samples; inherited plume flags/recovery fitting retained. Other loadouts, carrier timing and current-kit deaths/cheer remain open. R68 ordinary death PROPOSED: art/cataphract/review/border_death_r68/README.md;291 full review frames/18 close phases and385 reopened samples checked; explicit cloth display fitting/floor constraints and pole hold retained. Author verdict pending; no export/install. | Approve correct lance motions, deaths/drops and cheer with current equipment/native timing. |
| U-CAT-03 - Shield/coat/gold/weapon combinations | open | Selected patterns/coats/fittings approved in shown assemblies only. | Export required combinations through all actions and preserve selection; one assembly cannot certify other loadouts. |
| U-CAT-04 - Armored counters and horse cost | QA | Reviewed roster direction: Knight pace, armor bonuses, mace/medium/native horse. | Accept agreed target-specific durability/damage and exact horse/equipment payments. |
| U-CAT-05 - Complete current sprites and native routing | open | Older installations do not certify every current source action. | Freeze approved inputs, export all required facings/team masks/actions and retain complete motion with correct native timing. |
| U-CAT-06 - Correct complete voice bank | QA | Recordings/drafts exist; the October 7 slot audit identifies invalid-order replacements. | Verify actual required selection/move/failed-move/attack/recruit/refusal/disband slots for this unit; preserve accepted unaffected recordings. |
| U-CAT-07 - Combat, speed and equipment cost | QA | Exact-ID roster/movement implementations exist; live acceptance is component-specific. | Accept the agreed role/matchups, speed and paid gold/equipment; stock carrier stats remain native. |
| U-CAT-08 - Recruit/editor/save and stock isolation | QA | Exact identity systems exist; shared Garrison/editor defects remain. | Recruit/editor-place the unit and preserve variant, wounds and commands across save/load while stock units stay unchanged. |
| U-CAT-09 - Whole-unit acceptance | open | No complete current-unit acceptance covering every required part was established in this reconciliation. | Author accepts the current in-game unit after required child work is accepted. Source approval, export and install are separate facts. Depends on: U-CAT-01, U-CAT-02, U-CAT-03, U-CAT-04, U-CAT-05, U-CAT-06, U-CAT-07, U-CAT-08. |

### U-VAR - Varangian - three loadouts

Authority: [APPROVALS.md](art/varangian/APPROVALS.md), [CHECKLIST_SWORD_SHIELD.md](art/varangian/CHECKLIST_SWORD_SHIELD.md), [CHECKLIST_ONE_HAND_AXE.md](art/varangian/CHECKLIST_ONE_HAND_AXE.md), [CHECKLIST_DANISH_AXE.md](art/varangian/CHECKLIST_DANISH_AXE.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-VAR-01 - Sword/shield complete action set | open | Overhead R4 and horizontal R7 are 3D-approved. R7 proposal d61722fe received "Excellent! Next?" for the complete step/shoulder cut (art/varangian/review_tools/sword_body_drive_r7/README.md). Shield/rest/walk corrections, celebration, deaths and climbing remain pending; no export or installation is claimed. | Close every current sword checklist row while preserving approved overhead motion. |
| U-VAR-02 - One-handed axe/shield action set | open | Shared one-handed gait has shield corrections; distinct axe checklist incomplete. | Close its grip/attacks/idle/cheer/deaths/climb and shared gait fit; sword approval does not approve axe equipment. |
| U-VAR-03 - Danish axe complete action set | open | Motion/deaths approved in parts; feet static correction approved; held-axe climb needs changes. | Apply accepted stance to required movements, finish current held-axe climb and remaining garment/death/blood reviews. |
| U-VAR-04 - Gear provenance and face/beard variants | open | Sword release gate R-03 and GitHub bare-face/blonde issue #1 remain. | Resolve distributable sword source and selected appearance share; export/persist actual required variants. |
| U-VAR-05 - Recruit voice and loadout cues | open | APPROVALS explicitly leaves Recruit1 missing despite deployed voices. | Complete actual recruit/invalid-move gaps and correct loadout order/SFX routing without per-damage impacts. |
| U-VAR-06 - Complete current sprites and native routing | open | Older installations do not certify every current source action. | Freeze approved inputs, export all required facings/team masks/actions and retain complete motion with correct native timing. |
| U-VAR-07 - Correct complete voice bank | QA | Recordings/drafts exist; the October 7 slot audit identifies invalid-order replacements. | Verify actual required selection/move/failed-move/attack/recruit/refusal/disband slots for this unit; preserve accepted unaffected recordings. |
| U-VAR-08 - Combat, speed and equipment cost | QA | Exact-ID roster/movement implementations exist; live acceptance is component-specific. | Accept the agreed role/matchups, speed and paid gold/equipment; stock carrier stats remain native. |
| U-VAR-09 - Recruit/editor/save and stock isolation | QA | Exact identity systems exist; shared Garrison/editor defects remain. | Recruit/editor-place the unit and preserve variant, wounds and commands across save/load while stock units stay unchanged. |
| U-VAR-10 - Whole-unit acceptance | open | No complete current-unit acceptance covering every required part was established in this reconciliation. | Author accepts the current in-game unit after required child work is accepted. Source approval, export and install are separate facts. Depends on: U-VAR-01, U-VAR-02, U-VAR-03, U-VAR-04, U-VAR-05, U-VAR-06, U-VAR-07, U-VAR-08, U-VAR-09. |

### U-ICO - Icon Bearer

Authority: [ANIMATION_CHECKLIST.json](art/icon_bearer/ANIMATION_CHECKLIST.json), [APPROVALS.md](art/icon_bearer/APPROVALS.md), [README.md](runtime/icon-bearer/README.md), [INCIDENT_2026-10-07.md](runtime/icon-bearer/INCIDENT_2026-10-07.md), [TUNING_2026-10-07.md](runtime/icon-bearer/TUNING_2026-10-07.md), [CHAINING_REVIEW_2026-10-07.md](runtime/icon-bearer/CHAINING_REVIEW_2026-10-07.md), [VICTORY_TODO.md](runtime/icon-bearer/VICTORY_TODO.md), [CURRENT.json](art/icon_bearer/review/victory_r1/CURRENT.json), [CURRENT.json](art/icon_bearer/review/victory_r6/CURRENT.json), [CURRENT.json](art/icon_bearer/review/victory_r8/CURRENT.json), [CHEER_RELEASE_2026-10-08.md](runtime/icon-bearer/CHEER_RELEASE_2026-10-08.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-ICO-01 - Current art/banner/cape assembly | QA | Current source checklist approved; I-04 art installed; no third attack or direct healing required. | Accept current required native actions/team colors/deaths; retain approved sources and omit unwanted healing. |
| U-ICO-02 - Activate melee and default walking | QA | Earlier activation failures retained; 0.1.2/0.1.3 activate and WALK_ROUTE_OBSERVED. 0.1.3 native enemy attack orders FAILED live; 0.1.4 INSTALLED 2026-10-07 19:56 from 470c62bc. Actual pinned enemy cursor/right-click AttackUnit construction passes offline baseline RED/candidate GREEN via exact selected local living unit query. Default walking unchanged. Actual execution/stock-Healer author review remains pending. | Resolve earliest activation failure; demonstrate attacking without healing and Crossbowman-speed default walk, then live acceptance. |
| U-ICO-03 - Aura and selection radius | QA | 30% arrow/fire reduction within 11 tiles/ring installed historically; live verdict pending. | Accept actual scoped damage reduction, membership/radius display and no stock-Healer changes/double buffs. |
| U-ICO-04 - Complete current sprites and native routing | QA | Current 3D approvals and atlas pixels retained. Author accepts 0.1.3 attack playback speed, revises size to 95% original and rejects standing gaps. 0.1.4 INSTALLED 2026-10-07 19:56 from 470c62bc uses .95 geometry and same 1.35x active playback; complete cut 0-47/thrust 0-55 phases chain without baked settled tail. I-07/I-10 corrected live review pending. Read-only installed-sprite comparison generated at current .95 and original 1.00; author has not chosen a new size. No installed scale changed. | Freeze approved inputs, export all required facings/team masks/actions and retain complete motion with correct native timing. |
| U-ICO-05 - Correct complete voice bank | QA | Recordings/drafts exist; the October 7 slot audit identifies invalid-order replacements. | Verify actual required selection/move/failed-move/attack/recruit/refusal/disband slots for this unit; preserve accepted unaffected recordings. |
| U-ICO-06 - Combat, speed and equipment cost | QA | Exact-ID roster/movement implementations exist; live acceptance is component-specific. | Accept the agreed role/matchups, speed and paid gold/equipment; stock carrier stats remain native. |
| U-ICO-07 - Recruit/editor/save and stock isolation | QA | Exact identity systems exist; shared Garrison/editor defects remain. | Recruit/editor-place the unit and preserve variant, wounds and commands across save/load while stock units stay unchanged. |
| U-ICO-08 - Whole-unit acceptance | open | No complete current-unit acceptance covering every required part was established in this reconciliation. | Author accepts the current in-game unit after required child work is accepted. Source approval, export and install are separate facts. Depends on: U-ICO-01, U-ICO-02, U-ICO-03, U-ICO-04, U-ICO-05, U-ICO-06, U-ICO-07, U-ICO-09, U-ICO-10, U-ICO-11. |
| U-ICO-09 - Proper melee sound effects | open | Author reports missing proper melee sounds in-game on 2026-10-07. I-09 OPEN; no audio implementation added by the size/timing patch. | Exact Icon Bearer plays appropriate sword impact/clash and melee-kill effects at native audible cadence without sound spam or stock-unit changes. Author accepts in-game audio. |
| U-ICO-10 - Continuous complete attack cycles | QA | I-10: 0.1.3 FAILED live gaps; 0.1.4 INSTALLED 2026-10-07 19:56 from 470c62bc. Real native fighter FSM/end routine runs 700 sustained beats with exact alternating active-cycle boundaries and no unrelated idle; shared timer arithmetic simulated. All eight facing endpoints visually inspected; live target/cloth joins need author review. | While a valid enemy remains, complete windup/contact/recovery chains directly into the next action at approved active playback speed without unrelated standing gaps. Stop/target loss remain native. Author accepts corrected joins in game. |
| U-ICO-11 - Victory motion and developer Cheer route | QA | Author approved exact R11 on2026-10-08: "Fine good enough, get it installed". INSTALLED 0.1.5: 136 phases at30fps x eight facings, source team masks R96 .374/full strength and native cloth throughf220. Private companion playback reads the existing developer Cheer clock and exact living Icon Bearer identity; no Healer state7 or new native hook. Actual0.1.4 Paint RED/candidate GREEN,2190 production managed loader/paint checks in desktop and installed game Mono, protected compiled native/combat/pace/size38 methods unchanged; complete atlas and dependency gates. Native-menu BroadCheer enabled at installation. Existing attacks, movement, deaths, aura, voices and other units preserved. Author in-game verdict remains pending. See runtime/icon-bearer/CHEER_RELEASE_2026-10-08.md and art/icon_bearer/review/victory_r8/CURRENT.json. Post-install whole-install ABI/native-site audit PASS; see CHEER_INSTALL_VERIFICATION_2026-10-08.json. Live feature acceptance remains pending. | Approve a complete current-outfit victory animation with cloth and all facings/team masks, export/install and play it only on exact Icon Bearers through developer Cheer without changing Healer AI/healing, attacks or other units. Author accepts in-game playback. |

### U-FIR - Fire Siphoner

Authority: [APPROVALS.md](art/fire_siphoner/APPROVALS.md), [IN_GAME_QA.md](art/fire_siphoner/game_r1/IN_GAME_QA.md), [FIRE_SIPHONER_FLAME_TEST.md](runtime/units/FIRE_SIPHONER_FLAME_TEST.md), [FIRE_SIPHONER_ATTACK_AUDIO_ISSUE.md](runtime/units/FIRE_SIPHONER_ATTACK_AUDIO_ISSUE.md), [FIRE_STREAM_INCIDENT_2026-10-07.md](runtime/units/FIRE_STREAM_INCIDENT_2026-10-07.md), [FIRE_STREAM_FAN_2026-10-07.md](runtime/units/FIRE_STREAM_FAN_2026-10-07.md), [FIRE_FIXED_FACING_2026-10-07.md](runtime/units/FIRE_FIXED_FACING_2026-10-07.md), [FIRE_PULSE_BALANCE_2026-10-07.md](runtime/units/FIRE_PULSE_BALANCE_2026-10-07.md), [FIRE_ATTACK_REACH_2026-10-08.md](runtime/units/FIRE_ATTACK_REACH_2026-10-08.md), [2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md](docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md), [FIRE_RELEASE_QA.md](runtime/units/FIRE_RELEASE_QA.md), [DEPENDENCY_MAINTENANCE.md](DEPENDENCY_MAINTENANCE.md), [install.json](runtime/dependencies/review-evidence/se-2.14.0-20261008/install.json). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-FIR-01 - Current action assembly/aim joins | QA | Approved walks/idles/aims/bashes/cheer/deaths installed; some source joins remain outside first routing. | Accept complete native transitions/current fit; extend only author-required unfulfilled joins. |
| U-FIR-02 - Flame/range/pitch/resistance | open | CURRENT0.1.57 FAILED startup after ABI repair: log858–862 rejects expected SE planner hook196280; ABI guard798 confirms all23 assemblies link. Installed887916911C matches receipt/frozen source; art/config/identity succeed, but projectile/tick subscriptions never register and native grenade releases2165/2170 remain. Five actual guard fixture cases reproduce cause; current session gate correctly FAILS. Prior F-07 was left unfixed; no gameplay change/deployment in this audit. Named public SE planner wrapper identified; complete activation/forwarding/suppression tests and implementation still required. docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md | Accept line-of-sight/height/range/cost/contact damage/fire resistance and proper cancellation in live comparisons. |
| U-FIR-03 - Beard shuffle and trousers | open | Clean/bearded shuffle unwired follow-up; newer team-trouser candidate awaiting review. | Approve/export changed trousers and persist required appearance policy. |
| U-FIR-04 - Retain withdrawn attack-SFX removal | QA | F-03 records spam failure/removal; no replacement authorized. | Confirm extra attack producer absent and native cues/Greek speech preserved; no substitute cooldown/random gate. |
| U-FIR-05 - Optional new attack sound design | later | Author withdrew feature; explicit reopening required. | No implementation until author reopens this issue. |
| U-FIR-06 - Complete current sprites and native routing | open | Older installations do not certify every current source action. | Freeze approved inputs, export all required facings/team masks/actions and retain complete motion with correct native timing. |
| U-FIR-07 - Correct complete voice bank | QA | Recordings/drafts exist; the October 7 slot audit identifies invalid-order replacements. | Verify actual required selection/move/failed-move/attack/recruit/refusal/disband slots for this unit; preserve accepted unaffected recordings. |
| U-FIR-08 - Combat, speed and equipment cost | QA | Exact-ID roster/movement implementations exist; live acceptance is component-specific. | Accept the agreed role/matchups, speed and paid gold/equipment; stock carrier stats remain native. |
| U-FIR-09 - Recruit/editor/save and stock isolation | QA | Exact identity systems exist; shared Garrison/editor defects remain. | Recruit/editor-place the unit and preserve variant, wounds and commands across save/load while stock units stay unchanged. |
| U-FIR-10 - Whole-unit acceptance | open | No complete current-unit acceptance covering every required part was established in this reconciliation. | Author accepts the current in-game unit after required child work is accepted. Source approval, export and install are separate facts. Depends on: U-FIR-01, U-FIR-02, U-FIR-03, U-FIR-04, U-FIR-06, U-FIR-07, U-FIR-08, U-FIR-09. |

### U-LORD - Custom Byzantine Lord

Authority: [CHECKLIST.md](art/lord/varangian_base/CHECKLIST.md), [CODEX_HANDOFF_2026-10-07.md](art/lord/CODEX_HANDOFF_2026-10-07.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| U-LORD-01 - Current model and approved sources | staged | Current gear, mace grip, posture, colors and five motions approved October 7. | Freeze current model/accepted motions; do not revive older superseded Lord rebuilds. |
| U-LORD-02 - Missing Lord actions | open | Calm walk/greeting/inspection not started; diagonal attack rejected/withdrawn. | Complete missing current checklist families and retain accepted actions. |
| U-LORD-03 - Working cloak on all required actions | open | Author: cloak physics not working; failed handoff preserved. | Demonstrate full current cloak motion/fit per action before rendering, with failure evidence/rollback preserved. |
| U-LORD-04 - Final sprites/native Lord routing | open | Earlier installed Lord art does not certify new approved Varangian-based Lord. | Export and route complete current Lord actions, scale/team colors and portrait at native timings. |
| U-LORD-05 - Ninth Lord choice and save/AI identity | QA | Earlier choice/identity implementation exists; current complete model pending. | Accept current player/AI Lord choices, portrait and save/load; stock Lord choices unchanged. No troop recruitment or troop voice bank is required. |
| U-LORD-06 - Whole-Lord acceptance | open | No final current-model live verdict covering missing motion/cloth found. | Author accepts current Lord after all required parts are accepted. Depends on: U-LORD-01, U-LORD-02, U-LORD-03, U-LORD-04, U-LORD-05. |

### S-GARRISON - Imperial Garrison and eight-slot recruitment

Authority: [GARRISON_NATIVE_UI_2026-10-04.md](../stronghold-static-preview/review/GARRISON_NATIVE_UI_2026-10-04.md), [native-integration-installed.json](../stronghold-static-preview/native-integration-installed.json). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| S-GARRISON-01 - Placement/resources/elevation/flatten | QA | Author reported stone bypass, terrain sinking and flatten disagreement; older fixes exist. | Accept actual cost rejection/payment, high-ground position, previews and synchronized flatten states in editor/Skirmish. |
| S-GARRISON-02 - Eight recruit slots and exact purchase | QA | Native purchase integration exists; empty Skirmish panel/crashes reported historically. | All eight supported-map choices recruit/pay once, reject missing goods and coexist with native Barracks/Bedouin controls. |
| S-GARRISON-03 - Menu fade and placement artwork | staged | 0.5.5 handles independent fade, Barracks cursor and first-frame flash. | Accept native shared fade and Garrison art from cursor through first placed frame. |
| S-GARRISON-04 - Recruit tick and rally controls | staged | 0.5.5 adds success tick and eight saved flags. | Successful purchase ticks once; rejection does not; destinations work and persist. |
| S-GARRISON-05 - Equipment row/native hover text | staged | 0.5.5 adds stock/equipment icons and removes persistent names/prices. | Match native hover positions, actual stock/required goods and unavailable states. |
| S-GARRISON-06 - Lifecycle/crash/save acceptance | open | SDK/native pair checks do not establish complete live lifecycle. | Accept startup/menu/place/select/recruit/destroy/save/load with stock systems unchanged; author owns disruptive live tests. |

### S-ARMOR - Medium armor goods/production/recruitment

Authority: [MEDIUM_ARMOR_SCOPE.md](runtime/economy/MEDIUM_ARMOR_SCOPE.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| S-ARMOR-01 - Native worker production/conversion | QA | Dedicated goods and worker/deposit route documented. | Accept agreed iron/output/cycle through actual workers with no duplicated heavy armor/resources. |
| S-ARMOR-02 - Storage/trade/economy UI/save | QA | Stock/trade/UI implementations or candidates exist. | Correct native stock/icon/hover, buy/sell and saved stock behavior. |
| S-ARMOR-03 - Recruitment bills/reservations | QA | Applicable roster/Garrison requirements and reservation ledger exist. | Consume selected medium armor/gold/weapons/horse once, reject shortages and avoid cancellation duplication. |
| S-ARMOR-04 - Worker carrying and AI supply | open | Historical scope separately requires carry art/AI. | Correct current carried-good visuals; intended AI can produce/purchase/recruit with medium armor. |

### S-DEPOT - Munitions Depot and Vanguard supply

Authority: [DESIGN.md](DESIGN.md), [ISSUES.md](ISSUES.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| S-DEPOT-01 - Depot building/placement | open | DESIGN: castle-area only, unlimited javelin refill supply. | Accepted art/cost/placement/selection/editor/save inside castle building area. |
| S-DEPOT-02 - Refill and return to wall/tower post | open | V-02/P-10 specify refill three and return to saved post. | Empty troops acquire all three only at Depot, return to station and handle blocked/deleted depots safely. |
| S-DEPOT-03 - Hold fire and AI arming | open | Command/UI and AI supply unfinished. | Working hold fire; AI builds/uses Depot and arms troops before attacks. |

### S-AI - Four Byzantine AI lords and castles

Authority: [AI_LORDS_CASTLES_RESEARCH.md](runtime/AI_LORDS_CASTLES_RESEARCH.md), [README.md](runtime/ai/README.md), [DESIGN.md](DESIGN.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| S-AI-01 - Isaac II Angelos - easy | open | Confirmed personality is a draft, not an installed native package. | Deliver distinct castle/AIV/presentation and easy native economy/army using at least four Byzantine troop types and custom Lord. Depends on: U-LORD, S-GARRISON, S-ARMOR, S-DEPOT. |
| S-AI-02 - The Logothete - medium | open | Economy-first defensive draft exists. | Distinct castle/AIV/portrait/voices, sustained supplies/recruitment and accepted medium behavior using the required Byzantine roster. Depends on: U-LORD, S-GARRISON, S-ARMOR, S-DEPOT. |
| S-AI-03 - The Strategos - hard | open | Early-raiding cavalry draft exists. | Distinct castle/AIV/presentation, cavalry supplies/recruitment and hard behavior using required Byzantine roster. Depends on: U-LORD, S-GARRISON, S-ARMOR, S-DEPOT. |
| S-AI-04 - Alexios I Komnenos - very hard | open | Confirmed fourth Lord; Basil II superseded. | Distinct native package/castle/presentation and accepted very-hard behavior; do not treat a reused Lord as final delivery. Depends on: U-LORD, S-GARRISON, S-ARMOR, S-DEPOT. |

### S-EDITOR - Native editor and troop GUI

Authority: [ISSUES.md](ISSUES.md), [TRACKING.md](TRACKING.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| S-EDITOR-01 - Spear outline and selected red dot | open | E-03, author October 7; connector write denied (403), authenticated CLI issue publication verified through PUB-01 (GitHub #4). | Native matching outline/color/thickness and selected appearance without stray red dot. |
| S-EDITOR-02 - Actual troop placement ghosts | open | GitHub issue #2: donor walk image. | Correct current idle/facing for every exact Byzantine placement preview. |
| S-EDITOR-03 - Editor placement speech | open | GitHub issue #3: recruitment voice on editor placement. | No recruitment bark from editor placement; keep actual paid recruitment voices. |
| S-EDITOR-04 - Catalog/portraits/hover/stock tabs | QA | E-01/custom HUD route exists; whole live acceptance pending. | Agreed order/three Varangian choices, current selected/recruit images and native states; preserve stock controls. |

### S-BALANCE - Roster balance/equipment economy acceptance

Authority: [README.md](runtime/roster-balance/README.md), [installed.json](runtime/roster-balance/installed.json), [DESIGN.md](DESIGN.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| S-BALANCE-01 - Roles and complete target matrices | QA | Reviewed exact-ID incoming/outgoing profiles exist. | Accept each agreed unit role vs native comparisons; HP alone or one duel cannot certify entire matrix. |
| S-BALANCE-02 - Gold/equipment/horse equivalence | QA | Native weapon buy values/horse comparison discussed; current bills with recruitment owner. | Align selected supplies, medium armor, actual horse entitlements and gold with agreed cost comparisons. |
| S-BALANCE-03 - Active profiles/settings/wounded saves | QA | Multiple movement/roster/economy owners have isolation evidence. | Exactly intended profile active, compatible settings compose once and wounds retain fraction without stock changes. |

### S-AUDIO - Complete voices and controlled combat audio

Authority: [VOICE_SLOT_AUDIT_2026-10-07.md](art/voices/VOICE_SLOT_AUDIT_2026-10-07.md), [CONTACT_SOUND_ISSUE.md](runtime/combat-audio/CONTACT_SOUND_ISSUE.md), [README.md](runtime/combat-audio/README.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| S-AUDIO-01 - Invalid-move/target recordings | open | October 7 audit flags eight M4s and Sentinel ATKNT; text alone replaces no WAV. | Record/map confirmed required replacements and verify actual failed-order branch; retain accepted unaffected takes. |
| S-AUDIO-02 - Per-unit complete native inventory | open | Old script-only rows disagree with deployments; missing Varangian recruit explicit. | Reconcile actual required recorded/mastered files, semantics and exact-unit routing. |
| S-AUDIO-03 - Pain frequency and material feedback | QA | 0.2.0 swap-only; inspected config has pain playback at 100% after reset. | Author accepts chosen nonfatal vocal rate/material mix in duels/crowds; preserve deaths and avoid doubled/per-damage audio. |
| S-AUDIO-04 - Variant cues and sound ownership | QA | Spear/bow/sword/shield/equipment cues have separate producers. | One appropriate native-request cue, correct weapon/loadout routing and stock behavior; withdrawn Fire Siphoner attack SFX stay absent. |

### S-RELEASE - Compatibility and reproducible tester release

Authority: [README.md](tools/release/README.md), [TRACKING.md](TRACKING.md), [ENGINEERING_REVIEW.md](ENGINEERING_REVIEW.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| S-RELEASE-01 - Reproducible inputs/versions/rollback | open | D-01/D-03 retain uncommitted-input/reused-version defects. | Pin actual shipped inputs to sources/hashes, unique versions and tested reproducible rollback. |
| S-RELEASE-02 - Whole roster coexistence/save/load | QA | D-02 isolated exact-ID evidence exists. | Accept assembled eight-unit/building/variant suite across mixed groups/saves/native counterparts with intended dependencies/settings. |
| S-RELEASE-03 - Credits and redistributable inputs | open | Existing CREDITS/TRACKING contain unresolved source/license decisions. | Record allowed shipped inputs/author decisions and pass existing provenance/credit gates. |
| S-RELEASE-04 - Accepted tester package/documentation | open | Earlier dev releases do not certify complete current scope. | Package only accepted required scope with current installation/rollback/limits/issue links; actual publication follows author go. |

### C-LAND - Landscape companion

Authority: [ISSUES.md](../shcde-landscape-themes/ISSUES.md), [README.md](../shcde-landscape-themes/README.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| C-LAND-01 - Unified placement/art-load incident | open | Companion docs/engineering/L18_TREE_041_FAILURE_REVIEW.md and runtime/out/tree-repair-r5-installed.json: R4 tree RED11/10, R5 GREEN21/0,14 committed-export suites/native22,2812 art/data unchanged. Corrected game QA pending. | Resolve actual production path and obtain live acceptance; installation cannot close failure. |
| C-LAND-02 - Mixed palettes and persistence | QA | L-00/L-18/L-19 offline mapping/preservation evidence exists. | Accept independent future terrain/object/building placements, rotations, existing-map preservation and saved mixed styles. |

### C-NAVAL - Naval companion and coastal economy

Authority: [BRIEF.md](../shcde-naval-mod/BRIEF.md), [ISSUES.md](../shcde-naval-mod/ISSUES.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| C-NAVAL-01 - Accepted sea sailing baseline | accepted | BRIEF records 0.1.6 movement acceptance. | Preserve accepted sailing; it does not certify transport/combat/traffic. |
| C-NAVAL-02 - Fishing Wharf and Fish economy | QA | Wharf installed; Hunter Hut art/nonconsumable Fish remain provisional. | Accept shoreline workers/boats/nets and distinct Fish food/granary/rations/UI/trade/save behavior. |
| C-NAVAL-03 - Docks and boarding/transport | open | Coast docks/boarding any ship requested; transport unverified/disabled. | Valid sea berths/reachable entrances, boarding capacity, saved dock-to-dock embark/disembark. |
| C-NAVAL-04 - Naval fighting/AI/final art | open | Future milestones; sailing acceptance does not implement them. | Deliver each requested fighting/AI/presentation milestone with separate acceptance. |

### C-MOATS - Moats companion

Authority: [README.md](../crusader-de-moats/README.md), [STATUS.md](../crusader-de-moats/docs/STATUS.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| C-MOATS-01 - Paused companion delivery | later | Owner records paused work. | Existing companion authority remains; resume only on author direction. |

### C-FOG - Fog-of-war companion

Authority: [README.md](../crusader-de-fog-of-war/README.md), [STATUS.md](../crusader-de-fog-of-war/docs/STATUS.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| C-FOG-01 - Paused companion delivery | later | Owner records paused work. | Existing companion authority remains; resume only on author direction. |

### X-CALTROPS - Caltrops defensive building

Authority: [DESIGN.md](DESIGN.md), [ISSUES.md](ISSUES.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| X-CALTROPS-01 - Caltrops delivery | later | DESIGN: roughly one-tile defensive building, light damage/slow. | When scheduled, implement/accept actual native placement/cost/damage/slow/save/art/GUI. |

### X-COAST - Seaside scenery and coastal Greek fire

Authority: [DESIGN.md](DESIGN.md), [ISSUES.md](ISSUES.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| X-COAST-01 - Seaside scenery/moored dromons | later | X-02/DESIGN preserve confirmed scenic scope. | When scheduled, accept placement/palettes/facing/scale and saved scenery. |
| X-COAST-02 - Coastal Greek-fire emplacement | later | Design idea retained without claiming functional mechanic. | Record selected cost/range/ammunition/art/placement contract before functional delivery. |

### X-MULTIPLAYER - Multiplayer compatibility gate

Authority: [AGENTS.md](AGENTS.md), [README.md](runtime/README.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| X-MULTIPLAYER-01 - Future multiplayer acceptance | later | Current prototypes guard multiplayer or leave it unsupported. | When authorized, prove deterministic stats/variants/economy/save/network behavior before enabling support. |

### X-ORDERS - Hospitaller/military-orders workstream

Authority: [APPROVALS.md](art/hospitaller/APPROVALS.md), [README.md](../shcde-military-orders/README.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| X-ORDERS-01 - Hospitaller art/actions/mounting | open | R29 mounting cloth 3D-REJECTED by author; failed scene/raw/review preserved. R30 F cape-only PROPOSED: 1271 free lower points, original material/collision/headwind settings; all-frame four-angle review and body/equipment preservation checked. Folds/contact cleanup and author verdict pending. R28 resting shield fit and R26 sword angle remain scoped approvals. See art/hospitaller/mount_cloth_r30/manifest.json and FAILURE_REVIEW.md, APPROVALS.md. No dismount/export/install promotion. | Close current mounted/dismounted actions/transitions/deaths before export/runtime claims. |
| X-ORDERS-02 - Military-order presentation/runtime | open | Separate companion study/directions exist. | Deliver selected owner/map/art/UI/recruit/save/mounted-state rules in owning workstream; do not expand Byzantine roster silently. |

### X-MAMELUKE - Mameluke mounted archer

Authority: [mameluke](../shcde-mameluke-design/art/mameluke), [OWNERS.md](OWNERS.md), [DESIGN.md](DESIGN.md). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| X-MAMELUKE-01 - Current Mameluke art/actions | open | Owner/handoff identify barding/sabre/lance/shared-horse dependencies. | Approve current outfit/riding/bow/melee/cloth/actions/variants in its owning worktree. |
| X-MAMELUKE-02 - Runtime/economy delivery | open | DESIGN leaves its costs/stats outside current Byzantine roster. Author 2026-10-07 explicitly requests the same melee-priority automatic hybrid controller as Border Rider, with independent heavier-melee balance. See docs/design/MOUNTED_HYBRID_COMBAT.md. Native integration, installation and live acceptance remain open. Shared executable API/controller source: runtime/mounted-hybrid/README.md; headless Mameluk provider routing tested. Mameluk saved identity/recruitment owner still missing; not installed. Full native path/order integration, balance and live acceptance remain open. Author 2026-10-08 removes ranged/melee swap-animation requirement: instant equipment changes, no draw/stow/catch animation gate. R132 remains unapproved history; retain R130/R131 approvals. See docs/design/MOUNTED_HYBRID_COMBAT.md. This decision does not certify remaining action/facing coverage, export, native routing or in-game behavior. | Record selected role/cost/horse rules and deliver native recruit/attack/save/live acceptance when scheduled. |

### X-EXPANSION - Earlier Crusader Expansion/Knight voices

Authority: [EXPANSION_ROADMAP.md](../ranger-sprite-prototype/EXPANSION_ROADMAP.md), [ISSUES.md](../ranger-sprite-prototype/ISSUES.md), [InterpretedClipIndex.csv](../ranger-sprite-prototype/output/knight-voice-review-20261005/InterpretedClipIndex.csv). Owner: See OWNERS.md; draft assignments remain provisional.

| Work item | State | Evidence/current result | Acceptance / remaining deliverable |
|---|---|---|---|
| X-EXPANSION-01 - Separate Expansion delivery scope | open | Its own roadmap owns Ranger/Hobilar/Men-at-Arms/Champion/Mameluk and buildings. | Use its own remaining-work/acceptance records, not Byzantine roster/cost assumptions. |
| X-EXPANSION-02 - Knight mounted/foot voice coverage | open | 25 takes indexed; likely mounted-move/foot-attack gaps provisional after rewrites. | Confirm actual semantic coverage/repetition and route required mounted/dismounted alternatives; preserve source recordings. |

Maintain these work-item states when the owning session records a changed source approval, installation, rejection or live verdict. Rejected deployment reopens its delivery item while retaining unchanged source approvals. Parent completion is calculated from the children, never assigned from a version number. Detailed animation rows remain in the linked unit checklists. The existing lettered rows below retain the defect history.

<!-- project-delivery:end -->

Last reconciled 2026-09-27 after the 18:57 ByzantinePreview art install. This is the full Byzantine backlog; [CURRENT_STATUS.md](CURRENT_STATUS.md) records exact installed versions, receipts, and the immediate live-QA queue. An issue is not complete until the author accepts it in game. `QA` means installed but not accepted; `staged` means built outside the game; `open` means implementation remains; `later` means intentionally deferred. The earlier Crusader Expansion mod is a separate project.

The 18:34 Preview reinstall installed a provisional new Border Rider horse but restored earlier, brighter Hoplite pages. A selective 18:51 install restored the author's approved darker color and added rest/dig; the 18:57 update added longer spear reach. The full installer now refuses accidental Hoplite art replacement. Some installed Lord and Border Rider pixels are from uncommitted outputs, so the receipt's `sourceCommit` alone cannot reproduce the package.

## Deployment, editor, and recruitment

| ID | Issue | State and acceptance |
| --- | --- | --- |
| D-01 | Make every install receipt accurately identify all inputs, and prevent full Preview reinstalls from overwriting a separately approved Hoplite art correction. | **Partly fixed.** The darker art is restored and the full installer now refuses silent Hoplite art changes. Installed Lord/Border Rider output reproducibility remains. |
| D-02 | Prove all eight Byzantine identities coexist with stock units without changing their carrier art, voices, stats, or placement. | **QA.** Exact-ID paths are present; test mixed groups, stock carriers, and save/load. |
| D-03 | Package a reproducible tester release after approved art and code are committed. | **Open.** Current Preview receipt lists uncommitted atlas inputs; version 0.1.8 was reused. |
| D-04 | Give every troop helmet a readable polished-metal sheen at sprite scale, while keeping brass helmets brass. | **Review/QA.** Several current art passes have it; newer gear still needs consistent final renders and in-game comparison. |
| D-ABI-01 | Script Extender 2.14 binary compatibility (incident 2026-10-08, [record](docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md)): after the official SE 2.14.0 swap seven installed plugins no longer linked; units placed in the editor stayed stock, custom voices, the Garrison and naval features stopped. | **Installed 2026-10-08 07:28/07:46/08:44: every installed plugin assembly links against SE 2.14 (23/23); live acceptance pending.** ByzantinePreview 0.1.8.1, ArmorerUI 0.2.4.1, HospitallerTest 0.1.3.1, Vanguard probe 0.1.0.1, ByzantineSdk 1.0.0 with Garrison 0.5.4.1 and Naval 0.2.1.1 (receipts runtime/abi/receipts/); ByzantineUnits 0.1.57 source-ported by the Sentinel chat (d270e0d7, verified offline). SE updates pass tools/abi/check_candidate_se.py, BepInEx updates tools/abi/check_candidate_bepinex.py. Remaining: the author confirms tagged units, art, voices, Garrison purchase/rally and naval placement; owners port the migrated plugins' sources to the SE 2.14 field types (and ByzantineSdk for the Garrison and Naval). |
| E-01 | Native-style Byzantine editor tab with the spear-shield icon, hover/selection states, page sound, ten full-body choices for eight troop types, correct order, and Byzantine placement preview. | **QA.** Confirm every button, preview, and stock-tab restoration. |
| E-02 | Cheer button for comparing our troops with all stock troops. | **Partly fixed.** The small button covers troops with known victory art; a native-menu callback fix is committed but not installed. Unmapped stock victory frames remain open. |
| E-03 | Byzantine spear icon in the troop placement menu lacks a matching outline and gains a red dot when selected. | **open (author report, 2026-10-07).** Match neighboring native menu icons' outline style, color and thickness in normal/hover/selected states; use the native selected appearance without a stray red dot. Cause not established; no fix or installation claimed. Related: E-01. Published via authenticated CLI: [GitHub #6](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/6). |
| G-01 | Imperial Garrison as a separate native building with eight recruits in the agreed order, Bedouin panel placeholder, equipment/gold payments, native Barracks coexistence, and save/load. | **QA of experimental 0.4.5.** Place on a disposable map and test each slot, resources, footprint, selection, and persistence. Prices are provisional. |
| G-02 | Bespoke Byzantine recruitment panel. | **Later.** Native Bedouin panel remains the approved placeholder. |

## Hoplite

| ID | Issue | State and acceptance |
| --- | --- | --- |
| H-01 | Verify 0.90 size, smaller chest arrow, all-facing alert, Greek voice, spear impact, shield/team color and current idle timing against stock Pikeman and Archer. | **Installed; author said this baseline looked good at last check.** Recheck only for regression. |
| H-02 | Darker, Archer-like team color for both main and alert art. | **Author approved; restored 18:51.** Confirm after next launch. |
| H-03 | Relaxed idle: clear shield/hand clipping and render every facing. | **Revised art packed, not installed.** The author rejected the installed 19:48 pose. The B5 C candidate has 256 checked frames across eight facings, a subtly narrower planted stance, and the shield beside the left boot. A quick inherited elbow reposition at phases 7–8 remains for later polish. The selective 256→256 rest-only installer passed dry-run and rollback tests; install after Sentinel jog QA. |
| H-04 | Dig/fill: correct hand position, dirt throughout the shovel carry, and shield alignment on the back. | **Digging accepted by author in-game.** Complete 120-frame atlas was installed 18:51; reverse-played filling and ordinary Pikeman isolation still need live observation. |
| H-05 | Medium jog between Archer and Crossbowman speed, with walking when grouped with slower troops. | **Speed trial installed/enabled 2026-10-01; live QA pending.** Separate Hoplite balance plugin shortens alternate native ordinary-walk waits for a nominal 3/2 cadence (20% faster than Pikeman/Crossbowman flat-ground walk), preserving terrain, native pause/slower base, and all ladder/action states. Current preview art/gait is untouched. Verify actual solo travel, slower mixed formations, slopes/blocked paths and save/load; static scheduling checks do not establish visible gait or formation behavior. |
| H-06 | Hoplites can climb walls via ladders, with an ascent animation and shield on the back; ordinary Pikemen remain unchanged. | **Staged, disabled.** Ninety-six-frame private climb atlas and exact-ID route exist, but mode defaults Off and requires live permission/state QA. Ladder destruction also needs a separate 192-frame fall treatment; current install does not enable climbing. |
| H-07 | Smoother, longer, less jerky spear thrusts and metal helmet sheen. | **Reach installed; sheen dry-run-ready, not installed.** Twenty-four attack frames extend reach about 54 mm; author reports directional attacks work. A coherent polished-steel helmet art set now covers main 1,270, alert 240, revised B5 C rest 256 and dig 120 frames; cross-track audit and selective installer dry-run pass with body pixels, masks and the Archer shield finish preserved. Install after Sentinel jog QA. Attack timing/smoothing remain open. |
| H-08 | Victory/cheer trigger and final action timing. | **Partly fixed in source.** Native-menu Cheer now calls the broader audition, but this DLL is not installed; unmapped stock victory frames and live timing remain. |

## Border Rider

| ID | Issue | State and acceptance |
| --- | --- | --- |
| B-01 | Provisional naminoff horse, ground shadow, and Bay/Black/Iron Grey/Chestnut coat deck: one of each per four spawns, saved across reload. | **QA.** New horse and coats installed at 18:34, not seen in game yet. Check scale, silhouette, shadow and cycling. |
| B-02 | Warrior outfit with team-colored tunic/sleeves, black beard, riding slit, Chi-Rho small shield, and fitted shorter/wider recurve bow. | **Staged/review.** The current installed rider still uses the shared humanoid source; the Warrior look is not packed as its own final atlas. |
| B-03 | Horse/rider animation completeness: 32-frame ride continuity, phase seams, 135°–180° turns, bow-to-spear transition, shot/melee timing, and slower ride. | **Open.** See [animation audit](art/border_rider/ANIMATION_COMPLETION_AUDIT.md). |
| B-04 | Death finish: blood pool, dropped spear, no crossing/layer-occlusion faults. | **Open** art QA. |
| B-05 | Final speed, durability, bow/lance damage, and Ranger-like stealth. | **Open** exact-ID gameplay; current combat stats follow the Horse Archer carrier. |

## Vanguard and Sentinel

| ID | Issue | State and acceptance |
| --- | --- | --- |
| V-01 | Vanguard look 2: pointed steel helmet, belt-length lamellar, team-color padded shoulder/skirt, brown sleeves/trousers/boots, sheath, team-color kite shield, Magpie sword, and properly gripped sulitsa javelins. | **Full look-2 art packed and dry-run passed; not installed.** 3,544 frames cover all carrier actions and three special relaxed-idle clips with zero clipping. Native-size eight-facing review is at `art/vanguard/review/vanguard_look2_identity_*_8f_1x.png`. Install separately after Sentinel jog QA, then judge equipment and animation in-game. |
| V-02 | Complete javelin system: start empty, three-round capacity, 3/2/1/0 visible kit, sword in melee, anti-cavalry damage, and Munitions Depot refill/auto-return to wall post. | **Open.** Partial art exists; count logic and depot are not active. |
| V-03 | Aimed throw and relaxed idles: javelin spin, sword glance, practice swing, with correct cadence. | **Staged/open.** Scheduler exists but installed atlas lacks the three special clips. |
| V-04 | Vanguards refuse moat digging/filling without affecting Skirmishers; Greek refusal voice. | **Source only.** Rule committed in ByzantineUnits 0.1.24, live install is 0.1.23. Voice lines are text, not recordings. |
| V-05 | Hold-fire command and cancel-javelin icon. | **Open** research/implementation. |
| S-01 | Sentinel look 2: Faolan nasal helmet and leather skirt, chosen distinct shield, hip quiver, recurve bow, hand axe, steel sheen, and complete animation render. | **Staged/review**, not in installed atlas. |
| S-02 | Sentinel ranged/melee projectile and action remaps, team color, combat stats, and voice. | **Open** gameplay and live QA. |
| S-03 | Sentinel jog should read as a run, not repeated hops. | **Double-cadence grounded jog installed 2026-09-27 20:56, awaiting author QA.** It makes two foot-contact strides per native run cycle to match the carrier's longer travel. Of 256 run slots, 248 differ from the prior test pass and eight opening poses are intentionally identical; all 1,623 non-run slots, stock Archer art, and travel speed remain unchanged. Judge foot sliding and cadence against actual movement speed in-game. The newer Sentinel outfit remains separate. |

## Cataphract and Varangian

| ID | Issue | State and acceptance |
| --- | --- | --- |
| C-01 | Cataphract four horse coats, mace/lance split, rare gold lamellar (8 of 56, balanced by coat and weapon), team plume/pennon, armor sound. | **QA.** Logic/art installed; verify distribution, save/load, scale, and sound. |
| C-02 | Team-color cloak with semi-rigid motion, long teardrop shield, and approved barding/helmet polish on the final horse. | **Staged/review**, not accepted in game. |
| C-03 | Lance riders need a lance-specific death and later shield/iconography variants. | **Open.** Current shared death shows a mace. |
| R-01 | Three Varangian loadouts, one-of-each recruitment cycle, Greek/Norse-accented voice set, and replacement armor rustle/clank on all order types. | **QA.** Voice and corrected audio code installed; the author still heard stock Swordsman clank before the latest repair. Test solo and mixed-group orders. |
| R-02 | Nordwar armor, author's chosen helmet with visible face, Danish axe grip, and historically suitable shield emblem; render all three loadouts. | **Staged/review**, not installed. |
| R-03 | Confirm license/attribution for the downloaded Viking sword before any tester build includes its rendered art. | **Open release gate.** |

## Support units, Lord, sound, and balance

| ID | Issue | State and acceptance |
| --- | --- | --- |
| I-01 | Icon Bearer final gold/brass gear, icon motif/team-color decision, and animations. | **3D-approved (2026-10-06): idle, walk, run, cut, arrow and melee deaths on the current outfit**; see art/icon_bearer/ANIMATION_CHECKLIST.md. Installed atlas is still the 2026-09-27 brass build; no new sprites yet. |
| I-03 | Icon Bearer thrust (attack 1, R61): re-simulate the current cape (R85W) and banner (R84D) recipes on the approved motion. | **Closed 2026-10-06:** R94 3D-approved ("Excellent! Much better."): R61 grip restored, wrist tilted so the blade lines up with the arm, sleeves and scabbard as cape colliders. [Review](art/icon_bearer/review/thrust_r92/README.md). |
| I-04 | Icon Bearer one frozen sprite export (FINAL) of every 3D-approved action, including the disease death (slot 113) as the melee death without blood. | **QA: installed 2026-10-07 01:47** (art only, game closed; backup runtime/units/backups/20261007-014726-unit-art; rollback runtime/units/rollback_unit_art.ps1). 1600-frame atlas: walk, run, idle, heal slots as the idle, three deaths; team cloth darkened to the stock troops' range, mask 1.0 (author: "Yeah, I think that's good"). Awaiting the author's in-game check. [R96 colours](art/icon_bearer/review/team_colours_r96/README.md), [export](art/icon_bearer/review/sprites_r95/README.md). installed.json left to its owner (it carries other sessions' uncommitted install records). |
| I-05 | Icon Bearer must accept native enemy attack orders and attack without healing despite Healer carrier, while preserving stock Healers. | **OPEN / QA.** 0.1.3 FAILED live attack-order review; earlier activation failures retained. 0.1.4 INSTALLED 2026-10-07 19:56 from 470c62bc. Exact selected/local/alive/controllable identity exempts the native Healer-only query; actual native cursor/right-click AttackUnit command construction passes offline RED/GREEN regression. Author must verify actual order execution and stock Healers. [Review](runtime/icon-bearer/CHAINING_REVIEW_2026-10-07.md), [receipt](runtime/icon-bearer/installed.json). |
| I-06 | Icon Bearer normal movement must walk at Crossbowman speed; reserve the approved run for a faster edited speed. Faster-speed stride/travel alignment remains to be tested. | **OPEN / QA.** Earlier 0.1.0/0.1.1 live failures retained. 0.1.2 actual log audit: WALK_ROUTE_OBSERVED; author: "Better". 0.1.3 INSTALLED 2026-10-07 19:10 from 2d8f1332 preserves the working speed/gait rule; new size/timing tracked separately in I-07/I-08. Default pace and edited-speed visual verdicts remain required. [QA](runtime/icon-bearer/README.md), [receipt](runtime/icon-bearer/installed.json). |
| I-02 | Icon Bearer nearby armor/support aura, costs, and exact-ID stats. | **Open** gameplay. |
| I-07 | Icon Bearer size: 5% smaller than original pre-shrink 0.1.2 (supersedes 15% reduction). | **QA: 0.1.4 INSTALLED 2026-10-07 19:56 from 470c62bc.** Author: 85% too small; now .95 world geometry across idle/travel/attacks/death/cheer, without cumulative shrinking or altered pixels/pivots/team materials. Author corrected-size review required. [Review](runtime/icon-bearer/CHAINING_REVIEW_2026-10-07.md). |
| I-08 | Icon Bearer active attack playback: 35% faster than original 0.1.2. | **ACCEPTED (rate only): author, 2026-10-07, on 0.1.3: "The attack animation speed is good."** 0.1.4 INSTALLED 2026-10-07 19:56 from 470c62bc retains that 1.35x active playback rate; complete active phases chain in 108/64 beats after removing settled tails, separately tracked in I-10. This partial approval does not accept the whole unit or corrected joins. [Review](runtime/icon-bearer/CHAINING_REVIEW_2026-10-07.md). |
| I-09 | Icon Bearer lacks proper melee sound effects. | **OPEN (author, 2026-10-07).** Size/timing patch does not implement audio. Audit exact-unit sword impact/steel-clash and melee-kill bank/event routing; preserve native audible cadence and stock units. Never emit sounds per rapid HP-loss callback. Linked required delivery item U-ICO-09; [audio policy](runtime/combat-audio/README.md), [tuning review](runtime/icon-bearer/TUNING_2026-10-07.md). |
| I-10 | Icon Bearer continuous melee: complete windup/contact/recovery must chain directly into the next attack while a valid enemy remains; no added standing gap. | **OPEN / QA.** 0.1.3 FAILED live review: standing delays. 0.1.4 INSTALLED 2026-10-07 19:56 from 470c62bc. All-facing endpoint inspection identifies settled tails; active cut phases 0-47 / thrust 0-55 retain approved playback. Actual native FSM/end routine alternates over 700 beats without unrelated idle (shared timer arithmetic simulated). Live target retention and visual joins remain author checks; stop/target loss may end combat. [Review](runtime/icon-bearer/CHAINING_REVIEW_2026-10-07.md). |
| I-11 | Icon Bearer victory motion and developer Cheer. | **QA / INSTALLED 0.1.5 (2026-10-08).** Exact R11 author approved; complete1088-frame bank and native-cloth recovery. Actual prior missing playback RED/new production loader/paint GREEN in desktop and installed Mono; native state/healing/combat/size preserved. Author in-game verdict pending. [Release](runtime/icon-bearer/CHEER_RELEASE_2026-10-08.md), [current](art/icon_bearer/review/victory_r8/CURRENT.json). |
| F-01 | Fire Siphoner helmet/armor sheen, gloves, fire projectile, and complete art/team color. | **QA/open.** Current atlas is installed; projectile remap and final polish remain. |
| F-02 | Fire Siphoner spray, clear line of sight, pitch/resource cost, damage, and risk. | **Open** gameplay. |
| F-03 | Fire Siphoner attack sounds spam at every rapid melee damage interval, saturating the mix. | **Open / deferred; producer withdrawn in 0.1.49.** Remove all custom Siphoner attack sounds, with no replacement sound fix. Visual bash cadence is separate from melee DPS. [Failure, evidence, removal and process correction](runtime/units/FIRE_SIPHONER_ATTACK_AUDIO_ISSUE.md); install receipt controls deployment. |
| F-04 | Fire Siphoner fixed-direction flame can miss targets between eight facings; prior target steering failure retained. | **Open /current0.1.57 FAILED startup / behavior QA blocked.** Geometry correction remains installed, but F-07 disables stream combat. Re-verify contact/gun alignment only after corrected backend activates. [Current review](docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md). |
| F-05 | Fire Siphoner direct contact balance: damage every0.1s, enough to kill a Spearman in about1.2s. | **Open /current0.1.57 FAILED startup / behavior QA blocked.** 834HP/four-tick code retained but not active in captured session. Fix F-07 before lethality comparisons; experimental tuning remains revisable. [Current review](docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md). |
| F-06 | Explicit attack order stops outside effective flame reach instead of approaching; acquisition/ready radius disagrees with contact range. | **Open /current0.1.57 FAILED startup / behavior QA blocked.** Newly added planner-entry guard conflicts with required SE hook and prevents activation. Pursuit/map traversal remains unaccepted. [Current review](docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md). |
| F-07 | Fire Siphoner still fires carrier grenades after Claude ABI repair. | **Open / current0.1.57 startup FAILED / correction unimplemented.** Log858 rejects expected SE-owned196280; complete stream controller/subscriptions never activate. Actual installed guard reproduces failure; ABI23/23 with existing shared-site warning is not feature activation. Typed public SE planner route identified and still needs reviewed implementation/tests. [Current audit](docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md). |
| L-01 | Lord atlas, gilded helmet/portrait, newer masked helmet, animation polish, and correct native-size scale. | **QA/staged.** One-page gilded atlas is installed; masked-helmet variant remains under development. |
| L-02 | Ninth pregame Lord choice, Byzantine/Cathedral style, save/load persistence, and native choices unaffected. | **QA.** Config requires selecting the ninth tile; player and stock-lord trials remain. |
| L-03 | Four Byzantine AI lords with appearance keys, distinct castles, personalities, troop choices, and difficulty. | **Open.** Art/selection framework exists, AI packages and AIVs do not. |
| A-01 | Record and wire approved Greek voice sets for the remaining troops and Lords; preserve special order/refusal lines. | **Open.** Hoplite and Varangian packs are installed; other sheets are scripts, not audio. |
| A-02 | Spear/thud, bow, sword, armor, and horse audio routing without changing stock carriers. | **QA/open.** Spear pack and Varangian order pack are installed; verify actual event playback and add missing unit families. |
| A-03 | Reduce repetitive melee hurt vocals across units and add varied weapon/material contact feedback, including blade-on-polearm-haft and shield/armor hits. | **Open; pain-frequency trial installed.** Author confirmed the 25% filter works in-game on 2026-10-01 but is still too frequent; next trial is 10%. Keep death reactions and existing spear impacts, avoid doubled contact cues, and use author-created ElevenLabs effects for future matchup feedback. Full scope, acceptance checks and trial history: [combat sound issue](runtime/combat-audio/CONTACT_SOUND_ISSUE.md). |
| P-01 | Final per-unit health, armor, speed, melee/ranged damage, gold and equipment costs, exact-ID application, and Garrison prices. | **Open.** [Balance candidate](runtime/BYZANTINE_BALANCE_CANDIDATE.md) is not active; most troops still use carrier combat values. |
| P-02 | Missing/remapped Vanguard javelin, Sentinel/Border Rider arrow, and Fire Siphoner fire projectile art. | **Open** shared art/runtime work. |
| P-03 | Hoplite first-test HP, Spearman's full target-specific melee column, arrow/bolt resistance, and medium jog; a healthy stock Pikeman should beat a healthy Hoplite 1v1. | **Installed/enabled for first playtest 2026-10-01.** [Separate Hoplite balance plugin](runtime/hoplite-balance/README.md) applies 20,000 HP at stock baseline, full live Spearman melee column, 1,100/1,450 arrow/bolt damage taken and an ordinary-walk 3/2 cadence trial. Only saved exact Hoplite tags resolve; shared Preview, ladder work, stock Pikemen and other Byzantine profiles are unchanged. Build, actual-runtime simulated-engine checks (wounds, critical HP, save/load, identity/reuse, melee/projectiles, multiplayer and movement) and all 80 matrix rows pass. Startup activation and new editor/Garrison units, existing wounded units, healing, save/load, repeated duels and solo/group travel remain in-game QA. Tweaker stays disabled. |
| P-04 | Varangian sword/shield, axe/shield and Danish-axe combat profiles. | **Source-only.** 32,000 HP, Crossbowman foot speed, shield-first ranged durability and distinct live Swordsman-column multipliers compile and pass per-hit checks. Verify Swordsman duel margins and all three loadouts in-game before activation. |
| P-05 | Sentinel anti-ranged profile, selected bow-damage bonuses, slower shooting and Spearman melee duel. | **Source-only.** 18,000 HP, 1,500/4,500 arrow/bolt, 22 melee versus Spearman and five target-specific arrow values are documented. Exact projectile ownership and selected bow multipliers compile and pass offline checks; a compatible per-unit Archer firing-rate hook and live QA remain. |
| P-06 | Border Rider harass profile, slower bow, camel bonuses, Maceman duel, mounted speed and no walls. | **Candidate only.** 12,000 HP, 750/7,000 arrow/bolt and target-specific lance values are documented. Bow timing and duel margins need exact-ID implementation and live QA; total production cost remains under review. |
| P-07 | Cataphract 80%-Knight combat profile and spear/mace-specific combat and kill sounds. | **Candidate only.** 16,000 HP, 80% live Knight damage plus armor-target exceptions are documented. The two saved weapon variants must share stats but have distinct exact-ID audio; live Knight/Swordsman/Varangian duels remain. |
| P-08 | Byzantine fire resistance without changing vanilla carrier units. | **Hook design only.** The carrier-wide fire CSV is unsuitable. [Exact-ID Script Extender event route](runtime/stats/FIRE_RESISTANCE_ROUTE.md) is documented; fire-source coverage and in-game resistance remain unverified. |
| P-09 | Vanguard sword and limited-javelin combat profile. | **Combat stats installed for first test; ammunition not active.** Separate `ByzantineVanguardBalance` 0.1.0 targets exact tagged Vanguards: 19,200 HP, intended Varangian/Crossbowman tier-2 speed, 90% live Arabian Swordsman melee row except 100 vs that swordsman, and 350/8,500 arrow/bolt targets. Windowless startup confirms the plugin and save hook load, but no unit/combat QA has run. A separate read-only Vanguard trace is installed and enabled to capture the next manual throw test. The exact-ID saved ammo ledger starts at zero, caps at three and charges confirmed projectile spawns; exact-source cavalry damage requires its accepted receipt. A live cooldown/throw guard, Depot, sprite-kit switching and in-game duels remain. Stock Skirmishers are untouched. |
| P-10 | Munitions Depot, wall/tower refill, hold-fire button, and AI Vanguard supply. | **Open.** Depot refills all three shots; stationed units travel there and return to post, while hold fire preserves ammo. AI needs depot construction, arming before attacks, and cavalry target priority. The native Skirmisher has only a cooldown, so all of this needs exact-ID state and native targeting checks. |
| P-11 | Lamellar as a separate armoury good. | **Source-only ledger and icon; no live good.** Armorer mode should use the heavy-armour iron cost and cycle time to yield two Lamellar (optionally one at each half-cycle); add trade buy/sell, AI purchases, Vanguard recruitment cost and carried worker art in every facing. The virtual stock, exact-worker conversion receipt, trade and recruitment reservation ledger passes offline checks. A 100-pixel normal/hover icon candidate is ready at `art/lamellar/candidate/`. Static audit found the native Heavy Armour addition occurs before the extender's worker-aware drop-off observation, so a new exact-worker cancellable deposit hook is required. Native `eGoods` and stockpile arrays remain fixed. |

## Later Byzantine scope

| ID | Issue | State |
| --- | --- | --- |
| X-01 | Caltrops defensive building. | **Later.** |
| X-02 | Byzantine seaside objects, fishing wharf/harbour, moored dromons, coastal Greek-fire emplacement. | **Later.** |
| X-03 | Arabian Mamluk mounted archer and any wider cross-faction economy/production mod. | **Later, separate scope.** |

Sources for this ledger: [current installed status](CURRENT_STATUS.md), [design](DESIGN.md), [animation coverage](art/ANIMATION_TRACKER.md), [Border Rider audit](art/border_rider/ANIMATION_COMPLETION_AUDIT.md), and [night work tracker](art/NIGHT_2026-09-27.md). The older handoff and animation tables include stale install claims; the live receipts control deployment status.

## Landscape companion

| ID | Issue | State and acceptance |
| --- | --- | --- |
| L-00 | Landscape companion: Mediterranean terrain and mixed placement palettes | **open —0.4.2 INSTALLED for tree correction2026-10-07, not accepted.** Source6bf5088; companion receipt runtime/out/tree-repair-r5-installed.json. Author partly confirms0.4.1 ground, tree placement FAILED; that evidence frozen. Native-slot mismatch corrected in create/delete/growth; tree production RED11/10 vs GREEN21/0, native3, SE12,14 committed-export suites plus22 native ground cases pass. All2814 installed hashes verified,2812 art/data exact, other plugins unchanged; prior0.4.1 backed up. No game launch. New-tree/mixed/save/growth/deletion/rotation verification and L-18/L-20..L-25 remain open. ../shcde-landscape-themes/docs/engineering/L18_TREE_041_FAILURE_REVIEW.md |

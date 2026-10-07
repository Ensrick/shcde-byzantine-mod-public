# Animation tracker

> **Historical snapshot (last reconciled 2026-10-01).** Rows are not authoritative; per-unit verdicts live in art/<unit>/APPROVALS.md and the backlog in ISSUES.md.

> **Hoplite approvals:** [authoritative ledger](hoplite/APPROVALS.md). Prior motion greenlights survive appearance refreshes.

> **Sentinel approvals and required queue (2026-10-05):** [current checklist](sentinel/ANIMATION_CHECKLIST.md). Seven current animation groups approved; next review is the axe swing. Author excludes stab and ladder fall; two unit-specific deaths, melee and arrow, with fire shared. R49 hit withdrawn because the Archer has no hit/flinch state. Historical Sentinel cells below are superseded by this checklist.

> **Icon Bearer approvals (2026-10-06):** [current checklist](icon_bearer/ANIMATION_CHECKLIST.md). Idle, walk, run, thrust, horizontal cut, arrow and melee deaths approved in 3D on the current outfit (the disease death is the melee death without blood); the frozen sprite export is next. Two attacks only, no blessing (author). Historical Icon Bearer cells below are superseded by this checklist.

> **Animation production snapshot.** Some `In-game preview` cells below predate later installs. See [CURRENT_STATUS.md](../CURRENT_STATUS.md) for the receipt-checked deployed status and live QA queue.

One place to see which animations every Byzantine unit needs, which exist, and which are missing.
Each unit must fill the animation slots of the stock unit it runs on (its "carrier", DESIGN.md
"Behaviour bases"). Measured carrier tables live next to the Hoplite's (`hoplite/CARRIER_*.md`).

**Current work split (author, 2026-09-26):** this Codex chat owns completion of the
Hoplite, Border Rider, and custom Lord drafts only. Claude is taking the
Vanguard, Sentinel, Cataphract, Icon Bearer/Standard Bearer, Varangian, and Fire
Siphoner. The full roster remains in this tracker for handoff and coverage;
status entries do not mean one chat should edit another's unit assets.

**Status:** `REVIEW` built, waiting for the author's review · `DONE` approved by the author ·
`PART` started or needs rework · `TODO` needed, not built · `N/A` the carrier has no such state.
Update this file in the same commit as the animation work. The commit after each entry is where
the review sheet and MP4 were made; tonight's list and notes are in `NIGHT_SHIFT.md`.

## 1. Shared motions (build once, recycle for every unit)

Legs, hips and torso come from one shared clip; each unit adds its own upper-body layer for what
it holds (section 3). Frame counts come from the carriers and can differ per unit.

| Shared motion | Source | Status | Notes |
|---|---|---|---|
| Walk (16 phases + 16 in-betweens) | UAL1 `Walk_Loop` | REVIEW | Hoplite B3 (smooth elbow loop) is the reference; every foot unit has one |
| Run / jog | UAL1 `Jog_Fwd_Loop` | REVIEW | Hoplite jog (the Pikeman has no run slots, so our code must add a run gait); Vanguard and Sentinel runs |
| Idle (alert, subtle breathing) | UAL2 `Idle_Shield_Loop` | REVIEW | Hoplite alert glance; Pikeman plays its idle at full speed, so the glance is fast (author's call) |
| Standing rest (no sitting) | Hand-keyed | REVIEW | Hoplite rest in the old sit slots; the old sit is kept as `b3/sit_spare.json` |
| Celebrate / cheer | Hand-keyed | REVIEW | Weapon and shield raised together |
| Dig and fill moat | Hoplite B3 dig | REVIEW | `shared_motions/`: reused for the Vanguard (same timing), retimed for the Sentinel (16 phases) |
| Climb ladder up / down + fall off | Hand-keyed | REVIEW | `shared_motions/data/ladder.json`, rendered for the Vanguard and the Sentinel |
| Deaths (backward, arrow, forward) | UAL1 `Death01` + gravity topple | PART | Hoplite B3 arrow is too large (author, 2026-09-26); compare B2's smaller arrow and keep the rest of the fall |
| Horse gaits (walk, canter, gallop, idle) | Quaternius CC0 horse | REVIEW | `horse/`; the canter is derived from the gallop (no free source had one) |

## 2. Per unit

| Animation | Hoplite | Vanguard | Sentinel | Cataphract | Border Rider | Icon Bearer | Varangian | Fire Siphoner | Lord |
|---|---|---|---|---|---|---|---|---|---|
| Carrier | Pikeman | Skirmisher | Archer | Knight | Horse Archer | Bedouin healer | Swordsman | Fire Thrower | Lord |
| Carrier measured | yes | yes | yes | yes (doc untracked) | yes | yes | yes | yes | yes |
| Placeholder outfit | sleeves, optional black beard/random variety, convex crown and front bib removal APPROVED; guard R2 REJECTED; donor shoulders/straps removed; overall R4 donor torso fit REJECTED; original torso restoration APPROVED; assembled shoulder covers / waist correction APPROVED (efb1599, "Perfect"); buckle helmet-steel material APPROVED (3b2dada, 2026-10-01); original skirt/shorter mail retained; gait and current carry wrist approved; variety integration open | REVIEW (steel lamellar) | REVIEW (Hoplite look) | REVIEW (dark steel lamellar) | Shared Cataphract horse / Warrior padded outfit; [R29 torso + blanket team dye REVIEW](border_rider/candidates/shared_mount/TEAM_CLOTH_R29.md); R30 harness liked; R31 rear joins retained; [R32 thicker/clear reins APPROVED for rest idle](border_rider/candidates/shared_mount/REINS_CLEAR_R32.md); rein hand contact optional; shield fit pending; not installed | REVIEW (brass lamellar and helmet, own hands) | REVIEW (steel lamellar, mail-skirt helmet) | REVIEW (brass lamellar, big brown gloves) | TODO |
| Walk | DONE, B3/current look (042b40a; author 2026-09-30) | REVIEW, 2 kits (40f48b3) | REVIEW (59bd678, bow low 153a561) | REVIEW, mace + lance (15a875a) | [R35 full-horse riding REVIEW](border_rider/candidates/shared_mount/MOVEMENT_R35.md), current arm/grip + harness; not installed | REVIEW, brass (df66a72) | REVIEW, 3 loadouts (e7e2dc0) | REVIEW (e3b3254) | TODO |
| Run | DONE, Sprint_Loop round 2 slower/lower carry (4e8cd0f; author 2026-09-30); B3 jog REJECTED; not installed | REVIEW, 2 kits (2bb3433) | REVIEW (d6f8afe, 153a561) | REVIEW, gallop, mace + lance (15a875a) | N/A (the ride moves at run speed) | REVIEW, brass (3beee42) | N/A | N/A | N/A |
| Idle | DONE, B4 alert (86eaf7d); current look accepted 2026-10-01 | REVIEW, 2 kits (673d2b1) | REVIEW, alert + rest (023fcea) | REVIEW, mace + lance (200d258) | Relaxed rest/fidget APPROVED R28 (e07c610), R32 reins reviewed; [R34 upright selected stance REVIEW](border_rider/candidates/shared_mount/UPRIGHT_SELECTED_R34.md); selection route TODO; not installed | REVIEW, brass (02aff87) | REVIEW, 3 loadouts (6d32283) | REVIEW, alert (d66d2ba) + rest (0487a3a) | N/A |
| Sit / rest | DONE, D3 (229513c); current look accepted 2026-10-01 | N/A | REVIEW, standing rest (18cc8da) | N/A | N/A | N/A | N/A | N/A | N/A |
| Celebrate | APPROVED current version (dd74eec), author 2026-10-01: "I like all the animations" | N/A (replays idle) | REVIEW (d0d004b; the carrier's cheer reads 3 idle slots, needs a runtime mapping) | REVIEW, mace + lance (a1a295c) | N/A | N/A | REVIEW, 3 loadouts (d31b680) | N/A | N/A |
| Main attack | DONE, all 3 heights in game (author reaffirmed 2026-09-30); B5 smoothing separate | REVIEW, javelin throw (8b35de5) | REVIEW, shot level/up/down (369ca61) | REVIEW, 2 mace blows + 2 lance thrusts (d603fb7) | [R38 attached 64 standing + 64 riding combinations REVIEW](border_rider/candidates/shared_mount/SHOOT_ANCHOR_R38.md); R37 rejected for detachment; runtime seat-offset route, arrow/string contacts, rear anatomy and shield pending; not exported | N/A | REVIEW, 3 loadouts (9ad1050, e36c8cd, 14a0e7b) | REVIEW, aim (0487a3a, levelled 17e1342) | TODO |
| Second attack / melee | (in main) | REVIEW, sword thrust + swing, whole-body rebuild (e4f62b8) | REVIEW, axe stab + swing, whole-body rebuild (67e997b) | (in main) | REVIEW, spear (2c2eb5d, b18963a) | N/A | (in main: second block) | REVIEW, siphon club (bcd47b6) | (in main) |
| Special | (building attack uses melee) | N/A | | TODO | REVIEW, shot while riding (2c2eb5d) | REVIEW, blessing, brass (5203f6d) | | N/A (spray is our code) | TODO (greet, inspect) |
| Dig / fill moat | DONE motions in game; shovel/dirt brightness polish open (2026-09-30) | REVIEW (3880c73) | REVIEW (16c6a8f) | N/A | N/A | N/A | N/A | N/A | N/A |
| Climb ladder | R2 motion APPROVED (73e0111, author 2026-10-01); upright spear/three-limb climb; angled game-ladder fit/runtime deferred | REVIEW + fall (0ef8c4a) | REVIEW + fall (566754d) | N/A | N/A | N/A | N/A | N/A | N/A |
| Deaths | APPROVED current 3 motions, author 2026-10-01: "I like all the animations"; smaller arrow retained | REVIEW, 3 (9f69b48) | REVIEW, 3 + fall (1f416f0) | REVIEW, 2, shared by both families (4f4eda0) | REVIEW, 2 (40f6de1) | REVIEW, 3, brass (3378421) | REVIEW, 3 per loadout (4147946) | REVIEW, 3 (b99b3ee) | TODO |
| Horse | | | | REVIEW, gaits (7d59b2d) | REVIEW, gaits (7d59b2d); rider and horse split into layers at sprite time | | | | |
| Projectile art | | TODO (javelin) | TODO (arrow, needs a remap) | | TODO (arrow) | | | TODO (fire, needs a remap) | |
| In-game preview | exact-identity ByzantinePreview 0.1.5 installed (09f3794, Sol) | ready, all blocks: ByzantineUnits 0.1.9 (d1bf14a), not installed | ready, all blocks: 0.1.9, not installed | ready, all blocks: 0.1.9, not installed | TODO | ready, all blocks: 0.1.9, not installed | ready, all blocks, 3 loadouts: 0.1.9, not installed | ready, all blocks: 0.1.9, not installed | TODO |

In-game preview: the carrier-wide 0.1.3 preview was rolled back (635d616) because it redrew every
stock unit of the carrier type. Sol's ByzantinePreview 0.1.5 places exact-tagged Hoplites
(`runtime/preview/HOPLITE_SEPARATION_ROUTE.md`). Claude's separate ByzantineUnits plugin
(`runtime/units/`) places exact-tagged Vanguards, Sentinels, Fire Siphoners, Varangians (3
loadouts), Cataphracts and Icon Bearers from one Byzantine Map Editor troop tab (Sol's 0.1.7,
9e446de), where ByzantinePreview adds the Hoplite and Border Rider tiles. ByzantineUnits 0.1.9
(d1bf14a) draws our art for every state of those six units; it installs only on the author's go.

Open for the author: the Vanguard's javelin count sprites (3 / 2 / 1 / 0) are a render-time
variant and need our code (the Skirmisher only has "javelin ready" and "reloading"); the Hoplite's
run gait needs our code; the alert glance's speed; the jog's heel kick; the Hoplite chest arrow's
size (B3 enlarged it; author preferred the earlier arrow); the Knight carrier doc's arrow-death error.

## 3. Upper-body variants (what changes per unit on the shared motions)

| Unit | Holds (DESIGN.md) | Carry and grip classes |
|---|---|---|
| Hoplite | Spear + large shield | `shaft_1h` spear in the B3 power grip (pinky curled), shield strap |
| Vanguard | 3 javelins in the shield hand + sword + teardrop kite shield, steel lamellar (2026-09-26) | javelin ready in the throwing hand, spares in the shield hand; sword in hand at 0. Every javelin-holding state is rendered **4 times (3 / 2 / 1 / 0 javelins)**; melee always with the sword (author) |
| Sentinel | Bow + hand axe + small round shield (on his back in ranged combat), quiver at the hip | `bow` draw to the jaw (side-on stance), `shaft_1h` axe |
| Cataphract | Mace + heavy armour, no bow (lance variant open) | rider: mace, lance |
| Border Rider | Bow + spear (lance) with a strap, no shield, no armour | bow and reins in the left fist (one grip riding and shooting), spear slung over the shoulder with pendulum physics |
| Icon Bearer | Sword + icon | icon held (left), sword (right) |
| Varangian | Three loadouts: Danish axe (two hands) + round shield on the back; sword + round shield; one-handed axe + round shield | two-hand haft grip 0.23 m apart; `shaft_1h` sword and axe |
| Fire Siphoner | Brass hand siphon, big gloves | right hand on the shaft, left on the side rail |
| Lord | Custom Lord model (open) | ? |

### Hoplite ladder R2 update — 2026-10-01

R1 conditionally liked; author asks to lower the unnatural left elbow and try
right-hand spear carry with three remaining climbing limbs. Preview ladder is
allowed for situational awareness. R2 keeps current approved look/fingers and
ascent, lowers the elbow around preserved grip targets, carries the spear upright,
and moves the right foot after the left hand lands. Stowed shield is 40mm farther
back for sleeve clearance. 48 sampled equipped contacts and fresh preservation
checks; full close/left-side/game review package at
`art/hoplite/review/ladder_round2_2026-10-01/`. R2 author verdict pending. Earlier
approvals remain; native ladder route, arrival/descent and missing fall separate.

### Current acceptance / shield variety — 2026-10-01

Author accepts R2 three-limb spear climbing with "Good", review commit `73e0111`, and says
current animations are complete. Angled game ladder is approximately 30 degrees;
its exact projection/reference axis and sprite alignment still need a later fit
test. Freeze approved motion; no further animation review requested now.
Current active review is the Chi-Rho shield paint variant:
`art/hoplite/shield_icon_candidate/round2/hoplite_chi_rho.blend`,
`art/hoplite/review/shield_chi_rho_round2_2026-10-01/`. Author supplies a downloaded
sign: gold, original proportions, surrounding shield field team-colored.
Original PNG packed unchanged at uniform physical scale. Round 2 appearance
verdict pending; ivory round 1 is superseded.
All geometry/rig/UV/mounts and current motions preserved. Author will supply other
shield designs for variety. Stable random assignment and final atlas/runtime fit
remain separate; this does not create missing ladder-fall/top-arrival clips.


### Gold Chi-Rho accepted / two reference patterns - 2026-10-01

Author: "Good work, this will do." Gold Chi-Rho round 2 (`a67a16e`) approved;
preserve its original proportions, gold paint and team field. New user references
show a flower with a pale outlined border and a crescent/eight-point star with
a navy border, partially obscured by spatha/straps. Active material-only review:
`art/hoplite/shield_icon_candidate/patterns_round1/`,
`art/hoplite/review/shield_reference_patterns_2026-10-01/`.
Reconstruct motifs from symmetry; retain current shield shape and team field.
New patterns pending appearance verdict. Existing look/motion approvals retained.


### Flower/crescent accepted / two cross patterns - 2026-10-01

Author approves both preceding patterns with "excellent" (`e173da6`). Gold
Chi-Rho, flower/border and crescent/star scenes remain frozen and approved.
Requests tetragrammatic cross from Downloads/images4.jpg plus cross with four
disks from Icon Bearer's current standard. Active material-only review:
`art/hoplite/shield_icon_candidate/patterns_round2/`,
`art/hoplite/review/shield_cross_patterns_2026-10-01/`.
Use original reference orientations and exact existing banner emblem proportions;
gold paint over team field. New appearances pending, motions remain approved.


### Upright team-colored star shield - 2026-10-01

Author supplies `Screenshot 2026-10-01 174839.png` and asks for a team-colored
version of the tilted design. Additional material-only variant:
`art/hoplite/shield_icon_candidate/star_pattern_round1/`, review at
`art/hoplite/review/shield_star_team_2026-10-01/`.
Upright symmetric dark eight-point star with gold scallops/outer stripe;
field and darker border band both follow team color. This color split is the
candidate interpretation and awaits appearance verdict. Original screenshot,
shield geometry/UV/rig, all other materials and motion files unchanged.
Red/blue close comparison, four full-body angles and all eight native facings
inspected; fixed-color pixels differ by at most one RGB level across teams.
Prior three motif approvals and look/motion approvals retained; both preceding
cross variants remain pending until the author's ambiguous approval is clarified.
Stable random selection and production sprite/runtime work remain separate.


### Star readability correction - 2026-10-01

Author: "Excellent, can you make the star pattern a bit lighter and clearer
against the team color?" Round-one star pattern (`1e261e3`) accepted subject
to this requested color correction. Current material review:
`art/hoplite/shield_icon_candidate/star_pattern_round2/`,
`art/hoplite/review/shield_star_lighter_r2_2026-10-01/`.
Only two star tones become lighter blue-gray; physical shape, facets, gold,
artwork alpha, band shade, team mask, all shader graphs, geometry and motions
remain exact. Frozen round-one scene retained. Matched before/after red and
blue, four body angles and all eight native facings inspected. New tone verdict
pending; preceding motion/look and other emblem verdicts remain in force.


### Final art acceptance / game-ready export - 2026-10-01

Author: "excellent, I think that's all the patterned variants and that covers
every animation, the next step is to get it all game-ready". All six patterned
shields are APPROVED, including both crosses and lighter star round 2 (203a225).
Current walk, run, alert/rest, dig/fill, melee heights, celebrate/deaths and ladder
climb are accepted; preserve their existing source motions and completed look.
Author now authorizes final export and game integration. Both beard choices and
stable per-soldier shield variety are included. Plain shield remains an option.
Export work is isolated in shcde-byzantine-mod-hoplite-game-ready, under
art/hoplite/game_ready_r1/. Native ladder fit/descent/destruction behavior still
needs game validation; a missing dedicated fall action is not claimed to exist.
Existing spear audio remains. The earlier shovel/dirt brightness correction is
included as a bounded material export change, with dig/fill motion untouched.

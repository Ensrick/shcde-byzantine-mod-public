# Skirmisher carrier: animation slot table for the Vanguard

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

The Vanguard runs on the Bedouin Skirmisher's game logic (DESIGN.md, "Behaviour bases"), so it must
fill the Skirmisher's sprite slots exactly. This file measures those slots the same way
[CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md) does for the Hoplite.

**Status (2026-09-26):** static analysis of the installed game code plus a read-only survey of the
installed sprites. No game was launched and no live trace was run. What needs a live observation is
listed in [Not resolved offline](#not-resolved-offline-and-the-one-trace-that-settles-it).

**No Firefly data here.** Numbers, addresses and descriptions only. The contact sheets used for the
visual checks contain Firefly pixels and stayed in a local scratch folder.

## Sources and confidence

The keys DLL, RVA, DEC, LOOP, D195, D196, D199, AC, SEU and ASSET, the confidence labels **M**
(measured), **I** (inferred) and **G** (guessed), and the unit-field offsets are defined in
[CARRIER_PIKEMAN.md, "Sources and confidence"](CARRIER_PIKEMAN.md#sources-and-confidence). Additions:

| Key | Source |
|---|---|
| Handler | **SkirmisherUpdate** is entry 82 (`CHIMP_TYPE_BEDOUIN_SKIRMISHER`) of the unit-update table at RVA `0x321CB0`: RVA `0x178350`-`0x17A586` (0x2236 bytes, SHA-256 `444E03D05172FEE00BCEB2D5A6E857604B09AECE689EAA69E5DBEF33C4A32E33`). Its state switch uses selector bytes at `0x17A508` and targets at `0x17A4AC`. |
| DEC | Same file as the Pikeman doc; SkirmisherUpdate is `FUN_180178350`, lines 212485-213538. |
| Sprites | `body_skirmisher` (GM 212) and the projectile `body_javelin` (GM 220) in the ASSET file. |
| SPD | `RSP\vendor\runtime-research\Serpens66\BugfixesAndQoL\_inspect\SpeedTestResults.md` (community notes on walk and run). |

Two unit fields matter here beyond the Pikeman's list:

| Offset | Role | Evidence |
|---|---|---|
| +0x44C | **Javelin cooldown.** Set to 400 when a javelin is thrown; minus 1 per update, except in melee (106) and building attack (107). 0 means a javelin is in hand. | DEC:212529-212532, 212878; RVA `0x1783DB`-`0x1783EC`, `0x179BDB` |
| +0x37C | Melee variant counter (0, 1, 2) | DEC:213218-213240; RVA `0x17A3B5`-`0x17A3CA` |

## How a slot is chosen

Everything in the Pikeman doc's "How a slot is chosen" applies unchanged: slot = native image - 1
for both files (AC `SpriteMapping.cs:447` for GM 212 and `:452` for GM 220, both returning
`image - 1` at `:465`); mode 16 builds walk images in the loop; each table entry lasts delay + 1
updates at 40 per second; the facing order is 0 right-back, 1 right, 2 right-front, 3 front,
4 left-front, 5 left, 6 left-back, 7 back (I: checked by eye on this unit's walk and idle frames).

- **Slots.** Registered 0-2427 (AC `spriteLoader.cs:378`). The asset holds **2,392 primary sprites
  (0-2135 and 2172-2427) and 512 `x` alternates (0x-511x)**, 2,904 in all. Slots **2136-2171 do
  not exist** and no formula below requests them. M.
- **`x` alternates exist only for the four movement blocks (0-511).** 511 of 512 lie between walk
  phase p and p + 1 of the same facing, at a median 0.49-0.50 of the pose change per block
  (10th-90th percentile 0.44-0.53). M (pixel comparison, pivot-aligned).
- **The javelin cooldown doubles most blocks.** Movement uses a different sprite base and the idle
  block adds 256 when +0x44C is not 0, so walk, run and idle each exist "with javelin" and "without
  javelin". Melee, throw, dig, climb and the deaths have one version. M.

## Summary

| State and trigger | Slots | Phases | Facings | Delay (updates per entry) | Play order | Loop | Hit or release | Conf. |
|---|---|---|---|---|---|---|---|---|
| **Walk, javelin in hand** (101/2/123, 105, 122, 108) | 0-127 + 0x-127x | 16 (+16 `x`) | 8 | none; 1 phase per movement step | 0 to 15 | loop | - | M; I cadence |
| **Walk, no javelin** | 128-255 + 128x-255x | 16 (+16 `x`) | 8 | as above | 0 to 15 | loop | - | M |
| **Run, javelin in hand** (the default gait, 101/2/123) | 256-383 + 256x-383x | 16 (+16 `x`) | 8 | as above | 0 to 15 | loop | - | M; I cadence |
| **Run, no javelin** | 384-511 + 384x-511x | 16 (+16 `x`) | 8 | as above | 0 to 15 | loop | - | M |
| **Melee** (106) | 512-767 | 32 (two attacks of 16) | 8 | 3 (4) | variant A 1-16, then B 17-32 twice, repeating | loop | hit sound at counter 11 | M |
| **Attack a building** (107) | 512-639 (melee A) | 16 | 8 | 1 (2) | 1-16 | loop | sound at counter 7; damage at the end of each pass | M |
| **Dig moat** (124, alias 12) | 768-887 | 15 | 8 | 3 (4) | 1 to 15 | loop | sound at counter 5 | M |
| **Fill moat** (125, alias 13) | 768-887 | 15 | 8 | 3 (4) | 15 to 1 | loop | sound at counter 5 | M; I name |
| **Climb a ladder** (104) | 888-983 | 12 | 8 | 8 updates per phase | up 1 to 12, down 12 to 1, once per rung | loop | - | M |
| **Idle, javelin in hand** (8, 11) | 984-1239 | 32 (two loops of 16) | 8 | 4 (5) | loop A 1-16 or loop B 17-32 | loop | - | M |
| **Idle, no javelin** (8, 11) | 1240-1495 | 32 | 8 | 4 (5) | as above | loop | - | M |
| **Celebrate** (7) | idle loop A (984-1111 or 1240-1367) | 16 | 8 | 4 (5) | 1 to 16 | loop | - | M; I trigger |
| **Javelin throw** (4, 5, 6) | 1496-1751 | 32 | 8 | 2 (3) | 4: phase 1; 5: 2-12; 6: 13-32 | one-shot | **release at phase 20** | M |
| **Death, backward collapse with an arrow** (111) | 1752-1943 | 24 | 8 | 2 (3) | 1-23 once, 24 held 4 entries | one-shot | - | M; I causes |
| **Death, same collapse, no arrow** (114, 115, 116) | 1944-2135 | 24 | 8 | 2 (3) | as above | one-shot | - | M; I causes |
| **Death, forward collapse** (113) | 2172-2363 | 24 | 8 | 2 (3) | as above | one-shot | - | M |
| **Fall from a ladder** (112) | 2364-2427 | 8 | 8, **order 4,5,6,7,0,1,2,3** | 1 (2) | 1-7 once, 8 held 121 entries | one-shot | - | M |
| **Corpse fade** (110) | keeps the last frame | - | - | per update | fade to 32 | one-shot | - | M |

The switch handles states 0, 2, 4-8, 11-13, 101, 104-116, 122-125 (Handler selector `0x17A508`;
every other value returns without drawing). There is **no sit or rest state and no dedicated
celebrate art**. M.

## State details

### Movement: walk and run, with and without a javelin

- **Formula:** slot = base - 1 + 8 x phase + facing, phase 0-15 (LOOP:1167-1173). M.
- **Base per case** (DEC:212674-212706; RVA `0x178AD7`-`0x178B12`), M:

  | Case | Javelin in hand (+0x44C = 0) | No javelin (+0x44C > 0) | Speed bonus |
  |---|---|---|---|
  | Patrolling tribe (tribe field +0x582), or unit field +0x2B8 or byte +0x408 set, or field +0x28A set | base 1: **walk, 0-127** | base 0x81: **walk, 128-255** | 0 |
  | Every other move | base 0x101: **run, 256-383** | base 0x181: **run, 384-511** | 1 |

  So a plain move order runs; the walk is used when patrolling and in the other flagged cases. I
  for the gameplay reading of the flags (SPD:123 records the bonus as 0 for walking and 1 for
  running, and SPD:499-502 names the tribe field PatrolMode).
- **What it shows** (I, by eye at facing 1): walk with the javelin carried over the shoulder; walk
  with empty hands; run with the javelin couched horizontally; run with a short blade drawn. The
  melee blade and small round shield are the "no javelin" kit.
- **Cadence:** the walk phase advances once per movement step, `speed + speedBonus + [+0xF0] + 1`
  updates (LOOP:794-803). The Skirmisher's default speed is **1** (speed table RVA `0x3230C0`,
  entry 82): walking gives **2 updates per phase, 32 updates (0.8 s) per 16-phase stride**. The run
  bonus also changes how many sub-steps a step covers (SPD:216-218), so the run cadence is not
  settled statically. M speed value; I cadence.
- **Other movement states** use the walk bases only (1 or 0x81 by javelin): 105
  (DEC:213183-213208), 122 (DEC:213502-213532) and 108, which sets the base but draws nothing
  (DEC:213350-213358). The approach part of dig and fill uses base 1 (DEC:213045-213047,
  213113-213115). M.
- **Throwing while moving:** in 101, every 100 updates without arrival, a unit with a javelin and an
  enemy within 432 stops, turns and throws (state 4) (DEC:212708-212724). State 105 checks every 40
  updates (DEC:213192-213201). M code; I reading.

### Javelin throw (states 4, 5, 6)

- **Formula:** slot = 8 x phase + 1488 + facing, phases 1-32, so **1496-1751**. M (RVA `0x17973D`,
  `0x179850`, `0x17997C`: `phase*8 + 0x5D1`).
- **Delay 2**, 3 updates per entry, in all three states. M (RVA `0x1796E1`, `0x179755`, `0x179940`).
- **Sequence** (M, tables):

  | State | Table | Phases | What it shows (I, by eye) |
  |---|---|---|---|
  | 4 start | `0x321048` | 1 | Javelin held ready |
  | 5 aim | `0x321060` | 2-12 | Turns to the target and brings the javelin back |
  | 6 throw | `0x321080` | 13-32 | 13-19 cocked back, **20 the javelin has left the hand**, 21-24 follow-through, 25-32 recover to the empty-handed stance |

- **Release: phase 20.** On the update the counter advances to the phase-20 entry (or when the
  pending flag at byte +0x40A is set), the unit creates the javelin (RVA `0x1799A7`-`0x1799CA`):
  projectile type **0x26** at a unit target after a range check, or **0x27** at a ground position
  (RVA `0x179AF6`, `0x179BAE`; call `0x1883B0`, height +30). It then sets the cooldown +0x44C to
  **400** and plays sound `0x124` (RVA `0x179BCE`-`0x179C03`; DEC:212863-212883). M. If the target
  has become invalid, the unit looks for another one and re-aims in state 5 instead
  (DEC:212911-212925). M.
- **Timing:** about 3 + 33 + 60 = 96 updates (2.4 s) per throw; the release comes about 57 updates
  (1.4 s) after the start. I (static).
- **Facing:** state 5 turns the unit towards its target each update: a building for command 9, a
  ground position for command 5 or target -2, otherwise the target unit (DEC:212799-212817). State 6
  keeps facing the target unit (DEC:212862). M.
- **Ammunition:** there is no javelin count. One javelin is in hand when the cooldown is 0; a throw
  sets 400 updates (10 s), which count down only outside melee and building attack. State 0 starts a
  throw when the javelin is in hand, the last command is 4, 5, 9 or 34, and a target exists
  (target search `0x18E9A0`) (DEC:212634-212641, 212663-212666; RVA `0x1787E8`-`0x178819`,
  `0x1788E1`). Fighting in melee does not need the javelin. M code. DESIGN.md's "ammo raised from
  1 to 4" therefore needs our own code: the carrier has a cooldown, not ammunition.

### Melee (state 106)

- **Formula:** slot = 8 x phase + 504 + facing, phases 1-32, so **512-767**. The end-of-variant update
  draws phase 1 (slot 512 + facing). M (RVA `0x17A39C`-`0x17A3A0`, `0x17A38B`).
- **Delay 3**, 4 updates per entry. M (RVA `0x17A2DC`).
- **Variants:** +0x37C selects the table: 0 uses `0x320FF8` (`1-16`), 1 and 2 use `0x321020`
  (`17-32`); it counts 0, 1, 2, 0... at the end of each variant, and entering melee resets it to 0
  (D195:384). So the order is **A, B, B, A, B, B...**; each variant is 16 entries, 64 updates
  (1.6 s). M (RVA `0x17A350`-`0x17A364`, `0x17A3B5`-`0x17A3CA`).
- **What it shows** (I, by eye): 1-8 a guard stance with blade and small shield; 9-16 a lunge with
  the blade extended at 12-13; 17-24 a second guard; 25-32 a second lunge extended at 28-29.
- **Hit beat:** the target's hit sound plays when the counter advances to 11 or 27
  (`(counter - 11) AND 0xFFFFFFEF = 0`, RVA `0x17A304`-`0x17A31B`). With 16-entry tables only 11
  occurs: **phase 12 in variant A, phase 28 in variant B**, both the extended blade. M. Damage is
  applied every update outside the animation, as for the Pikeman (D195:390). I.
- **Facing:** the attack direction (LOOP:690-691). M.

### Attack a building (state 107)

- Uses **melee variant A's slots 512-639**, table `0x320FF8` (`1-16`), **delay 1** (2 updates per
  entry, 32 updates per blow). M (DEC:213245-213261; RVA `0x178E73`).
- Faces the target tile (DEC:213248-213249). M.
- Building hit sound (`0xA4` or `0xA3`) when the counter advances to 7, phase 8 (DEC:213262-213274);
  building damage 8 (3 or 4 in special cases) at the end of each pass (DEC:213276-213304). M.

### Dig and fill moat (states 124 and 125, aliases 12 and 13)

- **Formula:** slot = 8 x phase + 760 + facing, phases 1-15, so **768-887**; the end-of-pass update
  draws phase 1. M (RVA `0x179377`-`0x179387`, `0x1795C2`-`0x1795D3`).
- **Delay 3**; tables `0x32E338` (`1-15`, dig) and `0x32E360` (`15-1`, fill), the same tables as the
  Pikeman's. Dig sound `0x45` when the counter advances to 5 (phase 6 dig, phase 10 fill); one unit
  of moat work per 60-update pass. M (DEC:213042-213109, 213110-213177; RVA `0x17929A`, `0x1794E4`).
- **What it shows:** a shovel dig with a throw of soil at 14-15, like the Pikeman's. I (by eye).
- **Trigger:** state 0 with the last command 6 (dig) or 7 (fill) (DEC:212572-212632). M.

### Climb a ladder (state 104)

- **Permission:** the Skirmisher is one of the four types allowed to use ladder connections (class
  1 row of the permission table at RVA `0x32BDB0`, read by `FUN_180181E00`, DEC:217547; Archer,
  Spearman, Maceman, Skirmisher). M.
- **How it is drawn:** reaching a ladder sets state 104 (`FUN_1801988F0`, DEC:231928). The handler
  sets mode 0 and sprite base 0x379 (DEC:213178-213182; RVA `0x1796A4`). The ladder movement code
  `FUN_18019AB10` then writes each update: image = base - 8 + 8 x phase + facing, so slot =
  8 x phase + 880 + facing, phases 1-12, **888-983** (DEC:233613). M.
- **Phase clock:** a counter runs 0-95 per rung; phase = table[counter / 8], so each phase shows 8
  updates and a rung takes 96 updates (2.4 s). Climbing up uses `0x32CB88` (`1-12`), climbing down
  `0x32CBA0` (`12-1`). Each rung changes the height by 15; the climb ends when the height passes the
  target or after 5 rungs (DEC:233447-233466, 233606). M code; I total climb time.
- **Skirmisher-specific:** `FUN_18019AB10` has a separate branch for type 0x52 with its own
  per-facing vertical draw offsets while climbing (DEC:233478). M.
- **What it shows:** hand-over-hand climbing, shield slung. The frames already raise the body: its
  lowest solid pixel runs from 11 px below the pivot to 30 px above (median 12 above), against 7-12
  px below when standing. M (pixels); I (reading).
- **Facing:** taken from the ladder holder's direction (`FUN_1801988F0`). M.

### Fall from a ladder (state 112)

- **Trigger:** the ladder disappears while the unit is on it (for example the ladder man is pushed
  off): `FUN_18019AB10` sets state 112 and the dead flag (DEC:233438). M.
- **Formula:** image = 8 x phase + facing + 0x939 for facings 0-3, or + 0x931 for facings 4-7
  (RVA `0x17A0DA`-`0x17A0F1`). Slot = 8 x phase + 2360 + facing (facings 0-3) or 8 x phase + 2352 +
  facing (4-7): phases 1-8 give **2364-2427**, and **within each group of 8 slots the facing order is
  4, 5, 6, 7, 0, 1, 2, 3**. M.
- **Delay 1**, table `0x32CBD0`: phases 1-7 once, then phase 8 held for 121 entries: a 14-update fall
  and about 6 s lying, 256 updates in all. From entry 4 the height drops by (counter - 3) per update
  until it reaches the ground. The end keeps the last image and goes to state 110. M
  (DEC:213429-213461; RVA `0x17A096`).
- **What it shows:** arms flung up, falling backwards, landing at 3-4, lying 5-8. I (by eye).

### Idle (states 8 and 11) and celebrate (state 7)

- **Formula:** slot = 8 x phase + 976 + facing, phases 1-32, so **984-1239**, plus 256 when the
  javelin cooldown is running (**1240-1495**). M (RVA `0x179D1F`-`0x179D32`, `0x179E2E`-`0x179E3C`,
  `0x179F29`-`0x179F37`: `+0x3D1`, `+0x100`).
- **Delay 4**, 5 updates per entry; each 16-entry loop lasts 80 updates (2.0 s). M (RVA `0x179C6F`,
  `0x179D87`, `0x179E79`).
- **Two loops per kit:** `0x3210B0` (`1-16`, loop A) and `0x3210D8` (`17-32`, loop B). Each loop closes
  on its own start (step 16 to 1: 0.086; 32 to 17: 0.068; normal steps 0.04-0.12). Both are subtle
  standing idles, **in all 8 facings**. M tables and distances; I by eye.
- **Which loop plays:**
  - State 11 (relaxed): nearest enemy farther than 400 (DEC:212652-212655). Always loop B
    (DEC:213018). M.
  - State 8 (alert): enemies within 400, and no javelin or no target (DEC:212656-212661). Loop A for
    odd unit-array indices, loop B for even ones (RVA `0x179DE7`/`0x179DF3`). M.
  - State 7 (celebrate): the post-victory condition of the Pikeman's state 3 (per-player value
    `0x18379D044` above 0, and nearest enemy over 400 or the value 100000) (DEC:212645-212650).
    Plays **loop A** while turning one step per update towards building global `0x1837EFA9C`
    (DEC:212947-212949), so the carrier has **no cheer art of its own**. M code; I trigger meaning.

### Deaths (states 111, 113, 114-116) and the corpse

- **Formulas**, all with **delay 2** and table `0x32D1F8` (phases 1-23 once, then 24 held 4 entries:
  27 entries, 81 updates; the corpse shows 12 updates before the fade), M:

  | State | Slots | Formula (slot = 8 x phase + base + facing) | End image | RVA |
  |---|---|---|---|---|
  | 111 | 1752-1943 | base 1744 | slot 1936 + facing, then 110 | `0x17A1AB`, `0x17A18C` |
  | 113 | 2172-2363 | base 2164 | slot 2356 + facing, then 110 | `0x17A22F`, `0x17A210` |
  | 114, 115, 116 | 1944-2135 | base 1936 | slot 2128 + facing, then 110 | `0x17A2B3`, `0x17A294` |

- **What the blocks show** (I, by eye at facing 3): 111 and 114-116 are the same backward collapse
  with blood on the body and a blood pool from about phase 22, and 111 adds **an arrow in the head**.
  They are not pixel-identical (per-slot distance 0.04-0.32, against 0.24 or more between
  neighbouring phases). M distances. 113 is a different collapse that folds forward first, also
  ending in a blood pool.
- **Causes:** the same writers as for the Pikeman: melee kills by the types listed there give 113,
  other melee kills 114, ordinary lethal projectiles 111, projectile type 0x16 gives 115 (see
  CARRIER_PIKEMAN.md, "Which cause picks which state"). I (shared code, not traced for this unit).
- **Corpse fade:** state 110 raises the fade value by 1 per update to 32, then removes the unit
  (DEC:213390-213409). M.

### Other states

- **State 0** decides and draws nothing, except the walk image during a fade-in. State 109 only
  changes the fade value. M (DEC:212549-212667, 213359-213389).

## Javelin projectile (`body_javelin`)

- **Selection:** projectile types 0x26 and 0x27 map to GM file 220 (table RVA `0x2DAB60`) with base
  image 1 (table `0x2DAC30`), set by `FUN_1800A1DB0` (DEC:93500-93546). Their flight update is RVA
  `0x9AAB0` (dispatch table RVA `0x2DA9C0` + 8 x type). M.
- **Formula:** image = base + 16 x pitch + direction, so **slot = 16 x pitch + direction: 9 pitch
  rows x 16 directions = 144 sprites (0-143)** (RVA `0x9AAC5`-`0x9AADE`). M.
- **Pitch:** `FUN_18009E0B0` (DEC:90828) turns the flight angle into 0-8: below -49 gives 0, up to -35
  gives 1, up to -17 gives 2, up to -5 gives 3, -4 to 5 gives 4 (level), then 5 up to 20, 6 up to
  35, 7 up to 50, 8 up to 90. M. The direction field (projectile +0x30) holds 16 steps of rotation:
  I (the 16 columns rotate through a full turn by eye).
- **Sizes:** PPU 64; rects 8-113 px wide and 5-104 px tall. M.

## Native frame sizes and pivot

All 2,904 sprites use **64 pixels per unit**, each image is exactly its `m_Rect`, and every pivot
lands on a whole pixel (2,904 of 2,904). Transparent margins run 0-35 px (median 4). The pivot
convention is the Pikeman's: the unit's ground point, fixed while the body moves off it. M.

"Top" is the highest pixel with alpha 250 or more above the pivot; "below" is the lowest pixel of
any alpha below it (usually shadow). M (ASSET).

| Block | Slots | Rect height min/median/max | Rect width median/max | Top median/max | Below max |
|---|---|---|---|---|---|
| Walk, javelin | 0-127 | 93 / 109.5 / 131 | 59.5 / 81 | 82 / 93 | 24 |
| Walk, no javelin | 128-255 | 89 / 98 / 111 | 54 / 73 | 72 / 77 | 23 |
| Run, javelin | 256-383 | 84 / 100 / 137 | 91 / 140 | 65.5 / 74 | 52 |
| Run, no javelin | 384-511 | 83 / 96.5 / 112 | 73 / 104 | 65.5 / 74 | 30 |
| `x` alternates | 0x-511x | 84 / 97-110 / 135 (medians per block) | 53.5-92.5 / 141 | 65.5-81.5 / 92 | 41 |
| Melee | 512-767 | 88 / 98 / 112 | 62 / 112 | 69 / 78 | 37 |
| Dig and fill | 768-887 | 62 / 87 / 118 | 64 / 110 | 61 / 81 | 36 |
| Climb | 888-983 | 67 / 89 / 108 | 50 / 73 | 89 / 107 | 22 |
| Idle, javelin | 984-1239 | 91 / 105 / 131 | 72 / 111 | 73 / 79 | 30 |
| Idle, no javelin | 1240-1495 | 90 / 100 / 113 | 54.5 / 69 | 72 / 74 | 25 |
| Throw | 1496-1751 | 78 / 98 / 154 | 56 / 130 | 69 / 118 | 49 |
| Death 111 | 1752-1943 | 42 / 74 / 110 | 83 / 108 | 42 / 75 | 32 |
| Death 114-116 | 1944-2135 | 43 / 71 / 111 | 83 / 117 | 39 / 75 | 32 |
| Death 113 | 2172-2363 | 48 / 72 / 112 | 78 / 111 | 43.5 / 74 | 33 |
| Fall from ladder | 2364-2427 | 42 / 71.5 / 107 | 90.5 / 110 | 31 / 88 | 60 |

Size reference, M: the **turban top is 69-74 px above the pivot** (walk without javelin, phase 0,
all facings), a little lower than the Pikeman's helmet at 84-85 px. The javelin carried upright
reaches 93 px.

## Render plan for the Vanguard

One Vanguard atlas replaces all 2,904 Skirmisher sprites plus the 144 javelin sprites. "Javelin in
hand" and "no javelin" are the two kits the cooldown switches between; for the Vanguard the second
kit is its melee weapon (the design is under review).

| Native block | Slots | Frames per facing | Facings | Total | Vanguard action to fill it |
|---|---|---|---|---|---|
| Walk, javelin | 0-127 + x | 16 + 16 `x` | 8 | 256 | Walk carrying a javelin, one full stride over 0-15; `x` = halfway poses |
| Walk, no javelin | 128-255 + x | 16 + 16 | 8 | 256 | Walk with the melee kit |
| Run, javelin | 256-383 + x | 16 + 16 | 8 | 256 | Run with a javelin ready (this is the ordinary move) |
| Run, no javelin | 384-511 + x | 16 + 16 | 8 | 256 | Run with the melee kit |
| Melee | 512-767 | 32 | 8 | 256 | Two 16-phase attacks, each a guard (1-8, 17-24) then a strike peaking at 12-13 and 28-29, ending near the guard pose. Also used against buildings (1-16) |
| Dig and fill | 768-887 | 15 | 8 | 120 | Shovel dig loop with a soil throw at 14-15, played backwards to fill |
| Climb | 888-983 | 12 | 8 | 96 | One rung of hand-over-hand climbing; must loop 12 to 1 and read backwards for climbing down; body raised as in the native frames |
| Idle, javelin | 984-1239 | 32 | 8 | 256 | Two 16-phase standing idle loops (A 1-16, B 17-32), each closing on its start; loop A doubles as the celebration |
| Idle, no javelin | 1240-1495 | 32 | 8 | 256 | The same two loops with the melee kit |
| Throw | 1496-1751 | 32 | 8 | 256 | 1 ready; 2-12 turn and draw back; 13-19 cock; **20 the javelin leaves the hand**; 21-24 follow-through; 25-32 recover into the no-javelin stance (32 should match the no-javelin idle) |
| Death A, arrow | 1752-1943 | 24 | 8 | 192 | Backward collapse with an arrow in the head or chest, blood pool from about 22 |
| Death B | 1944-2135 | 24 | 8 | 192 | The same collapse without the arrow |
| (absent) | 2136-2171 | 0 | - | 0 | Nothing: no native sprite, never requested |
| Death C | 2172-2363 | 24 | 8 | 192 | Forward-folding collapse, blood pool at the end |
| Fall from ladder | 2364-2427 | 8 | 8 | 64 | Fall backwards off the ladder (1-2 in the air, 3-4 landing, 5-8 lying). **Pack each 8-slot group in facing order 4,5,6,7,0,1,2,3** |
| **Total** | | | | **2,904** | = 2,392 primary + 512 `x` |
| Javelin projectile | `body_javelin` 0-143 | 16 directions | 9 pitches | 144 | A javelin at 9 pitch steps (steep down to steep up) x 16 rotations |

Unique poses: 4 gaits x (16 + 16), 2 melee attacks x 16, dig 15, climb 12, 2 kits x 2 idle loops
x 16, throw 32, two collapses x 24 (death B reuses A without the arrow), fall 8, and the javelin
turntable.

What this settles for the playbook's section 6.2 and the tracker:
- **Run:** yes, and it is the default gait; walking is the patrol gait.
- **Ladder climbing:** yes, up and down, plus a fall-from-ladder death.
- **Dig and fill moat:** yes.
- **Celebrate and sit:** no art slots: celebrating replays idle loop A; there is no sit.
- **Hit or flinch:** no state.
- **Ammunition:** a 10 s cooldown per javelin, not a count; four javelins need our own code.

## Not resolved offline, and the one trace that settles it

1. **Run cadence:** the run bonus changes sub-steps as well as the interval (SPD:216-218).
2. **Walk versus run in play:** which orders set the patrol flag or fields +0x2B8, +0x408 and
   +0x28A.
3. **On-screen time of primary against `x`** frames (the Pikeman doc's item 2).
4. **Throw timing:** confirm release at the first update of phase 20, the target-invalid re-aim, and
   the cooldown pausing in melee.
5. **Climbing:** time per rung, number of rungs on a wall, and the Skirmisher's draw offsets.
6. **Death causes** for this unit (111 versus 114, and whether 115/116 occur).

The trace spec is the Pikeman doc's (every update: state, counter, delay, phase, image, mode, base,
facing, walk phase, speed fields, plus each `SetBodySprite` call), with **+0x44C** and **+0x37C**
added and unit type 82. Scenario, about 3 minutes: one Skirmisher throws at a unit and at the
ground, fights in melee, walks on patrol and runs on a move order, digs and fills a moat, climbs a
ladder up and down, is pushed off a ladder (the ladder man killed), and is killed by an archer, a
Maceman and a Swordsman. Only the author starts the game.

## Reproducing these numbers

As in the Pikeman doc, with type 82 and handler RVA `0x178350`. The sprite ranges and sizes come
from UnityPy over `body_skirmisher` and `body_javelin`; the projectile tables are read at the RVAs
given above.

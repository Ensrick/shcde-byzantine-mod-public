# Horse Archer carrier: animation slot table for the Border Rider

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

The Border Rider runs on the Horse Archer's game logic (`CHIMP_TYPE_ARAB_HORSEMAN`, type 74).
The Cataphract runs on the **Knight**, not on this carrier (DESIGN.md's behaviour-bases table;
[ANIMATION_TRACKER.md](../ANIMATION_TRACKER.md) since commit 0432641). That choice matters: the
Cataphract has no bow (DESIGN.md, 2026-09-25), and on the Horse Archer it would still shoot arrows,
because shooting is the carrier's logic. The Knight is partly measured in
`RSP\HOBILAR_RUNTIME_ROUTE.md`. This file measures the Horse Archer only.

**Status (2026-09-26):** static analysis of the installed game code plus a read-only survey of both
sprite files. No game was launched and no live trace was run.

**No Firefly data here.** Numbers, addresses and descriptions only; the contact sheets stayed in a
local scratch folder.

## Sources and confidence

Same keys, hashes and labels as [CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md#sources-and-confidence)
(DLL, RVA, DEC, LOOP, D195, D199, AC, SEU, ASSET; M measured, I inferred, G guessed). Added here:

| Key | Source |
|---|---|
| Handler | Unit-update table (RVA `0x321CB0`) entry 74: **RVA `0x16E440`-`0x16F58B`** (0x114B bytes, SHA-256 `569B2E3458FCB4E77E204427284623F84C13CC04EC6A8318886D1383B0D287AF`). State switch: selector bytes `0x16F510`, targets `0x16F4D8`, default branch `0x16F4B8`. DEC `FUN_18016e440`, lines 207574-208075. |
| Shot | `FUN_180180BE0`, the Horse Archer's shooting routine (RVA `0x180BE0`-`0x18119F`, DEC lines 216877-217064). |
| Files | Layer 1 **horse**: `body_horse_archer`, GM 199 (`GM_BODY_ARAB_HORSE`, AC `Enums.cs:4323`), registered at AC `spriteLoader.cs:357` with the `knightColours` palette. Layer 2 **rider**: `body_horse_archer_top`, GM 194 (`GM_BODY_ARAB_HORSEMAN`, `Enums.cs:4318`), `spriteLoader.cs:358`. |

## Two layers: how each image is chosen

1. **Layer 1 is the horse file.** Unit init sets the file field (+0x08) from the per-type table at
   RVA `0x321F80`; entry 74 is **199** (DEC:233035-233037). That table gives 40 for the Pikeman, 18
   for the Archer and 44 for the Knight, as expected. M.
2. **Layer 2 is the rider file.** Unit init sets the layer count (+0x2AA) from the table at RVA
   `0x3220F0`: **2** for type 74, 1 for every other carrier (DEC:233087). M. The native render record
   adds the second layer when that count is above 1: file2 = +0x7A, image2 = +0x70, colour2 = +0x7C
   (`FUN_1801A13C0`, DEC:236946-236966). The managed side reads them as record fields 13 and 14
   (AC `GameMap.cs:1068-1071`). M.
3. **Every update the handler sets file2 = 194** (DEC:207606, RVA `0x16E497`) and colour2 = the owner
   (DEC:207616). M.
4. **The horse's colour is not the owner.** Layer 1's colour (+0x0C) is set to `unit index AND 7`
   (DEC:207617, RVA `0x16E506`), where the Pikeman's handler writes the owner. The horse file uses the
   10-entry `knightColours` palette (`spriteLoader.cs:64-76`: browns, greys, white), so **the horse's
   tinted mask region gets one of 8 coat colours by unit slot; the team colour is on the rider
   layer**. M for the code; I for "coat".
5. **Draw order:** the rider draws over the horse (sorting base + 10 against + 8,
   `GameMap.cs:1863` and 2076). M.
6. **The same slot number is used in both files, except while shooting.**
   - States 1, 106, 107 and 111-116 copy the horse image into the rider image (for example
     DEC:207690, 207826, 207848, 208035). M.
   - In the walk, the loop copies it after building the walk frame, but only when the shot
     sub-state (+0x420) is not 4, 5 or 6 (LOOP:1119-1142 for mode 8; LOOP:1167-1185 for mode 16,
     where it must be 0). M.
   - While shooting, `FUN_180180BE0` writes the two layers separately, and the **rider faces the
     target while the horse keeps its heading**. The shot direction is stored at +0x412; the
     movement direction +0x2B0 is restored (DEC:216903-216929). M.
7. **Content split (by eye, I):**
   - Walk, melee, idle and death frames: layer 1 is the complete mounted figure (horse and rider).
     Layer 2 is the rider's visible pixels only, with the parts the horse hides already cut away
     (in the front view the gap between the legs is empty).
   - Shooting: layer 1 is the horse, saddle and **rider's legs only**; layer 2 is the **rider's upper
     body only**, which can face any of the 8 directions over any horse facing.
8. **`x` alternates.**
   - They exist for horse walk (0x-127x), horse moving-shot gait (272x-399x) and rider walk
     (0x-127x). Every one lies between phase p and p + 1 of the same facing, at a median 0.50 of the
     change (horse 128/128 and 128/128, rider 128/128, pivot-aligned pixel comparison). M.
   - **The managed renderer only swaps layer 1 to its `x` sprite** (`GameMap.cs:2634-2637`). Layer 2
     is always set with `altFrame: false` (`GameMap.cs:2085`, 2279-2290), so **the rider's 128 `x`
     frames are never shown** in the code as decompiled. M.
9. **Facings** follow the standard order (0 right-back, 1 right, 2 right-front, 3 front ... 7 back),
   checked by eye on slots 0-7 of both files. I.

Slot = image - 1 for both files (GM 194 and 199 are in the `image - 1` branch of
`SpriteMapping.getBodyImage`, `SpriteMapping.cs:309-465`). M.

## Sprites present

| File | Primary | `x` | Total |
|---|---|---|---|
| Horse `body_horse_archer` | 0-399, 560-1455 (1,296) | 0-127, 272-399 (256) | 1,552 |
| Rider `body_horse_archer_top` | 0-527, 560-943, 1200-1455 (1,168) | 0-127 (128) | 1,296 |

M (ASSET). Horse 400-559 and rider 528-559 and 944-1199 do not exist, and no formula below requests
them.

## Summary

Each table entry shows for delay + 1 updates, 40 per second at default speed (see the Pikeman
file's timing rules).

| State and trigger | Horse slots | Rider slots | Phases | Facings | Delay (updates per entry) | Play order | Loop | Hit or release | Conf. |
|---|---|---|---|---|---|---|---|---|---|
| **Ride** (101, 105; 122) | 0-127 + 0x-127x | same slot (0-127) | 16 (+16 `x`) | 8 | none: 2 frames per movement step | 0-15 wraps | loop | - | M; I cadence |
| **Idle** (1) | 1200-1455 | same slot | 32 exist, 24 used | 8 | 5 (6) | 29 x phase 1, 2-21, 20, 19, 19, 20-24, 24, 24, 23-12 | loop | - | M |
| **Shoot standing** (4) | 944-1199, a 32-phase loop on the global clock | 272-527, facing the target | draw 1-20, aim 21, release 22-32 | 8 | 1 (2) | draw once, aim, release | per shot | **arrow at release counter 1 (phase 22)** | M |
| **Shoot while riding** (101 with shot sub-state 4-6) | 272-399 + 272x-399x | 272-527, facing the target | horse 16 (+16 `x`); rider as above | 8 | horse: movement steps; rider: 1 (2) | as above | per shot | as above | M |
| **Melee** (106) | 128-271 | same slot | 18 | 8 | 3 (4) | 1-18 | loop | hit sounds at counters 7 and 16 (phases 8, 17) | M |
| **Attack a building** (107) | 128-271 | same slot | 18 | 8 | 3 (4) | 1-18 | loop | sound at counter 15, damage at the end | M |
| **Death, fall** (112-116, **including 113**) | 560-751 | same slot | 24 | 8 | 2 (3) | 1-23, 24 held 60 entries | one-shot | - | M; I causes |
| **Death, fall with arrow** (111) | 752-943 | same slot | 24 | 8 | 2 (3) | as above | one-shot | - | M; I causes |
| **Corpse fade** (110) | keeps phase 24 | same | - | - | per update | fade to 32 | one-shot | - | M |

**Not present:** separate run, hit or flinch, celebrate (no state 3), sit or rest, ladder climb,
dig or fill, brace, a distinct fall-from-height death.
- The switch handles only states 0, 1, 4, 101, 105-116 and 122 (selector at `0x16F510`). M.
- There is no ladder state (104) and type 74 is not in the ladder permission row (RVA `0x32BDB0`).
  M.
- There is no dig or fill state (124/125). M.

## State details

### Ride (states 101, 105 and 122)

- **Formula:** in mode 8 (states 101 and 105, DEC:207703, 207764; RVA `0x16E7F6`) the loop builds
  `image = base + facing + 8 x (gait + half)` (LOOP:1119-1123).
  - The gait counter +0x374 advances by 2 per movement step and wraps at 16 (LOOP:840-844).
  - The half flag +0x18 is set in the second half of each step and cleared at the step
    (LOOP:801-805, 845).
  - So **16 frames per cycle, two per step**. With base 1 that is slots 0-127. M.
- **State 122** uses mode 16 instead: one frame per step (DEC:208051; LOOP:1167-1173). M.
- **Always at run speed.** State 101 sets the speed bonus to **2** (DEC:207702, 207711; RVA
  `0x16E7E1`, which is SE's `gArabHorsemanRunSpeedBonus`, `GameGlobalsManager.cs:1960-1969`).
  - The step routine then moves bonus + 1 = **3 sub-steps per step** (DEC:219611-219613, 219879).
  - A step still happens every speed + bonus + [+0xF0] + 1 updates. Speed is 1 (speed table RVA
    `0x3230C0`, entry 74), so nominally 4 updates per step: 0.75 sub-steps per update, against 0.5
    for a foot Archer.
  - One 16-frame cycle takes 32 updates (0.8 s) and covers 24 sub-steps, about 3 tile moves (a tile
    is 8 sub-steps, DEC:219628-219660).
  - M for the constants; I for the cadence (+0xF0 not observed).
- **Slower cases:**
  - The bonus drops to 0 when byte +0x408 is set (on the Archer the same flag selects walk over run,
    `RSP\runtime-research\native-decomp-13f540.txt:186-199`) or when +0x28A is 1-70.
  - At +0x28A of 71 or more, the bonus is -1 and mode 0 freezes the frame (DEC:207709-207720).
  - The horse uses the same 16 frames in every case. **There is no second, slower gait.** M; I for
    the meaning of the flags.
- **Frame content:** a single fast gait, the horse cantering with legs gathered and extended. Phase
  15 flows into 0 (pixel step 0.89 against 0.85 between neighbours). I (by eye); M (distance).
- **Triggers:** 101 is the move order; 105 comes from state 0 when +0xAC is set (DEC:207659-207667);
  122 steps to a tile and continues as 101 (DEC:208049-208072). Gameplay meaning of 105 and 122:
  unverified.

### Idle (state 1)

- **Formula:** slot = 8 x phase + 1192 + facing, so phases 1-32 give **1200-1455, in 8 facings**
  (RVA `0x16F0DC`, DEC:207687). The rider gets the same slot (DEC:207690). M.
- **Delay 5**, 6 updates per entry (RVA `0x16F037`). M.
- **Table** RVA `0x330280`, 71 entries (10.65 s): phase 1 held for 29 entries (4.35 s), then 2-21,
  20, 19, 19, 20-24, 24, 24, and back down 23-12. The pass ends on 12, returns to state 0 and starts
  again at 1. The 12-to-1 jump is small (0.18, against 0.06-0.09 between neighbours). M.
- **Phases 25-32 (slots 1392-1455) exist but no formula requests them.** Phase 32 is almost phase 1
  (0.02), so the art was made as a 32-phase loop. M.
- **Triggers:** state 0 picks idle when no enemy is within 431 or no target is found
  (DEC:207643-207647). An attack order cuts a pass short (DEC:207673-207678). M.

### Shoot standing (state 4) and shoot while riding

`FUN_180180BE0` runs the shot through sub-state +0x420 = 4 (draw), 5 (aim), 6 (release)
(DEC:216937-216951). Delay is **1** (2 updates per entry, RVA `0x180C2D`). M.

| Sub-state | Table | Entries | Phases | Duration |
|---|---|---|---|---|
| 4 draw | `0x330370` | 20 | 1-20 | 1.0 s |
| 5 aim | `0x3303E0` | 2 | 21, 21 | 0.1 s |
| 6 release | `0x330450` | 17 | 22 x 4, 23-31, 32 x 4 | 0.85 s |

M (tables).

- **Rider image:** slot = 8 x phase + 264 + shot facing, phases 1-32, so **272-527**
  (RVA `0x180DD4`-`0x180DDE`). The shot facing is the direction to the target minus camera rotation
  (DEC:216926-216929). M.
- **Horse image while standing (state 4):** slot = 944 + 8 x ((global tick / 4) mod 32) + facing, so
  **944-1199**. It is a 32-phase loop at 4 updates per phase (3.2 s) driven by the global tick at
  `0x183665F58`, so it is not tied to the shot and all standing Horse Archers are in step
  (RVA `0x180D9C`-`0x180DCC`). M. The loop closes: 32 to 1 is 0.05 against 0.09 between phases. M.
- **Horse while riding:** state 101 switches the walk base to `0x111` whenever a shot is running
  (DEC:207721-207723, RVA `0x16E88C`), giving the gait **272-399** (16 + 16 `x`). These frames show
  the horse with the rider's legs only. M; I for the content.
- **Release:** the arrow is created when the release counter advances to **1**, that is phase 22's
  second entry, about 46 updates (1.15 s) after the draw starts (RVA `0x180F11`; DEC:217004-217050).
  - At a unit target it is projectile type 1, created by `FUN_1801883B0`; at a ground target, type
    0x18. The bow sound is 5.
  - Type 1 is also what other bow users create (for example DEC:176053), so the flying arrow is the
    game's stock projectile.
  - M; type names I.
- **Triggers:**
  - State 0 picks state 4 for an attack order (order values 4, 5, 9 or 34) or when an enemy within
    431 can be targeted (DEC:207634-207657).
  - While riding, a shot can start every 101 updates if an enemy is within 432 (the +0x422 counter,
    DEC:207724-207738).
  - After the release the unit re-targets and shoots again, or goes to state 0
    (DEC:217031-217040, 217057-217062).
  - M.

### Melee (state 106) and attack a building (state 107)

- **Formula:** slot = 8 x phase + 120 + facing, phases 1-18, so **128-271**, both layers
  (RVA `0x16EFDA`; DEC:207824-207826). M.
- **Delay 3** (4 updates per entry; RVA `0x16EE79`/`0x16EE7E`). **Table** `0x330340`: 1-18 once,
  72 updates (1.8 s) per cycle. M.
- **What it shows:** the rider draws a curved sword and cuts twice: raising at 3-6, cutting at 7-8,
  raising again at 13-15, cutting at 16-17. The horse stands. I (by eye).
- **Hit beats** (on the update the counter reaches the value, DEC:207791-207813), M:
  - swish (`0x91`) at counters 4 and 13;
  - a metal clash (`0x41`) at 5 and 14, against Spearmen to Knights (types 24-28) and Lords;
  - the target's hit sound (`FUN_196D30`) at **7 and 16**, which are phases 8 and 17.
- **Damage** comes from the common melee routine every update, not from the animation (as for the
  Pikeman, D195:390). I.
- A variant flag toggles at the end of each cycle (DEC:207828) but does not change the table. M.
- **Building attack** plays the same frames and table with delay 3. The building-hit sound comes at
  counter 15; damage (4, or 1 or 2 in special cases) at the end of each 72-update pass
  (DEC:207849-207890). M.
- **Triggers:** melee targeting for 106 (D195:375-384). State 107 comes from a walking unit that
  reaches a building target (DEC:207750-207756). I.

### Deaths (states 111-116) and the corpse (state 110)

Delay 2, table `0x32D670` (phases 1-23 once, then 24 held for 60 entries: 1.7 s of fall and 4.5 s
of corpse). Both layers use the same slot (DEC:208035). M.

| State | Slots | Image formula | End image | RVA |
|---|---|---|---|---|
| 111 | 752-943 | 8 x phase + 744 + facing | slot 936 + facing, then 110 | `0x16F293`, `0x16F27B` |
| 112, 113, 114, 115, 116 | 560-751 | 8 x phase + 552 + facing | slot 744 + facing, then 110 | `0x16F3A3`, `0x16F388` |

- **Unlike the Pikeman, 113 (melee kill) shares the block with 112-116**, so there are two deaths,
  not three. M (switch map).
- **What they show:** the horse rears and falls onto its side with the rider, in both layers. Block
  752-943 has an **arrow in the rider** from phase 1 and a larger blood pool at 24. The two blocks
  are separate renders of a similar fall: the same slot differs by 0.82 against 0.86 between
  neighbouring phases. I (by eye); M (distance).
- **Sounds:** `0x5A` at counter 1 and `0x5B` at counter 15 (RVA `0x16F2F2`, `0x16F32C`). M.
- **Causes:** the same writers as for the Pikeman (arrow and other projectiles give 111; melee and
  other kills give 113 or 114). Here both 113 and 114 play the plain fall. 112 is written for ladder
  falls, which a Horse Archer cannot make. I.
- **Corpse:** state 110 fades it out as for the Pikeman. It also decrements two counters on the
  linked stable (+0x3D2, SE's `r_LinkedStableBuildingId`), which reads as freeing its horse
  (DEC:207990-207997). M code, I meaning.

### States with no art of their own

State 0 decides and draws nothing. State 108 sets mode 0 and base 1, which freezes the frame.
State 109 fades in or out (DEC:207622-207667, 207934-207969). M; meanings unverified.

## Native frame sizes and pivot

All 2,848 sprites use **64 pixels per unit**. Every pivot lands on a whole pixel (2,848 of 2,848),
and both layers share the unit's ground point: the rider sprite floats above it, its lowest pixel
4-15 px above the pivot outside the deaths. M. "Top" is the highest pixel at alpha 250 or more above
the pivot; "below" includes the baked shadow.

| Layer | Block | Slots | Rect height min/median/max | Rect width median/max | Top above pivot median/max | Below pivot max |
|---|---|---|---|---|---|---|
| Horse | Ride | 0-127 | 125 / 149 / 183 | 121.5 / 180 | 98 / 109 | 72 |
| Horse | Melee | 128-271 | 123 / 158 / 215 | 121.5 / 185 | 101 / 136 | 64 |
| Horse | Ride during shot | 272-399 | 104 / 121.5 / 184 | 121.5 / 177 | 75 / 107 | 64 |
| Horse | Death, fall | 560-751 | 81 / 127.5 / 195 | 138 / 190 | 72.5 / 118 | 63 |
| Horse | Death, arrow | 752-943 | 80 / 130.5 / 192 | 146.5 / 179 | 72 / 118 | 63 |
| Horse | Standing during shot | 944-1199 | 109 / 129 / 176 | 117 / 173 | 74 / 103 | 56 |
| Horse | Idle | 1200-1455 | 131 / 153 / 178 | 116.5 / 168 | 100 / 104 | 56 |
| Rider | Ride | 0-127 | 73 / 87 / 96 | 77.5 / 111 | 95 / 103 | -10 |
| Rider | Melee | 128-271 | 68 / 95 / 145 | 85 / 157 | 100 / 137 | -5 |
| Rider | Shot 1-16 | 272-399 | 51 / 74 / 101 | 59 / 100 | 92.5 / 108 | -12 |
| Rider | Shot 17-32 | 400-527 | 53 / 74 / 97 | 54 / 95 | 93.5 / 108 | -15 |
| Rider | Death, fall | 560-751 | 26 / 81 / 110 | 88 / 119 | 68.5 / 118 | 52 |
| Rider | Death, arrow | 752-943 | 24 / 79 / 111 | 94 / 141 | 68 / 118 | 51 |
| Rider | Idle | 1200-1455 | 60 / 80 / 110 | 73 / 114 | 99 / 104 | -4 |

A negative "below" means the lowest pixel is above the pivot. M (ASSET).

## Render plan for the Border Rider

Two atlases, both at the unit's ground pivot: a horse atlas of 1,552 sprites and a rider atlas of
1,296.
- Layer 1 is the full mounted figure, with the horse coat as the tint region.
- Layer 2 is the rider, carrying the team colour, rendered with the horse as an occluder so that
  only the rider's visible pixels remain.
- In the shooting blocks, split at the hips: legs, saddle and horse in layer 1; upper body in
  layer 2.

| Block | Horse slots | Rider slots | Frames per facing | Border Rider action |
|---|---|---|---|---|
| Ride | 0-127 + `x` | 0-127 (+ `x`, never shown) | 16 + 16 `x` | Canter carrying bow, lance and shield; phase 15 flows into 0. |
| Melee (also building attack) | 128-271 | 128-271 | 18 | Two lance thrusts in place of the sword cuts: strike beats at phases 8 and 17. |
| Shot, rider | - | 272-527 | 32 | Upper body only: draw 1-20, hold 21, loose at 22, follow-through 23-32. Rendered for every facing, since it faces the target whatever the horse does. |
| Shot while riding, horse | 272-399 + `x` | - | 16 + 16 `x` | The ride gait with the rider's legs only, and no upper body. |
| Shot while standing, horse | 944-1199 | - | 32 | Standing horse loop with the rider's legs only; phase 32 flows into 1. |
| Death, fall | 560-751 | 560-751 | 24 | Horse rears and falls onto its side with the rider; lance, bow and shield drop. |
| Death, arrow | 752-943 | 752-943 | 24 | The same fall, arrow in the rider from phase 1, blood pool at 24. |
| Idle | 1200-1455 | 1200-1455 | 32 (1-24 used) | Calm mounted idle with a gesture; render 32 as a loop in which 32 returns to 1. |

Unique motions to author: one ride gait (plus its legs-only copy), one idle loop, one horse
standing loop, one 32-phase upper-body shot, one 18-phase two-strike melee, and two falls (the
second with an arrow).

## Not resolved offline, and the one trace that settles it

1. Ride cadence and stride length in play (+0xF0 and the +0x408 and +0x28A cases).
2. How long the horse primary and `x` frames stay on screen, and confirmation that the rider's `x`
   frames never appear.
3. Shot timing end to end (sub-state switches, the release update, a re-target without a new draw)
   and the moving-shot interval.
4. Which cause produces 111 against 113 or 114 on a Horse Archer.
5. Whether idle phases 25-32 ever show.

**Trace:** log one tagged Horse Archer every native update, with the same fields as the Pikeman
trace plus +0x70, +0x7A, +0x7C, +0x0C, +0x420, +0x412, +0x422, +0x374, +0x18 and the global tick.
Also log every managed `SetBodySprite` call on both renderers. Scenario: stand idle 30 s; ride about
10 tiles; shoot at a target while standing, then while riding past; fight in melee; attack a wall;
be killed once by arrows and once in melee.

## Reproducing these numbers

As for the Pikeman file. The handler is vtable entry 74. The tables are at `0x330280`, `0x330340`,
`0x330370`, `0x3303E0`, `0x330450` and `0x32D670`. Survey both sprite files with UnityPy, and
compare layers pivot-aligned at the unit's ground point.

# Pikeman carrier: animation slot table for the Hoplite

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

The Hoplite runs on the Pikeman's game logic (DESIGN.md, "Behaviour bases"), so it must fill the
Pikeman's sprite slots exactly. This file measures those slots: which state shows which slots, in
what order, for how long, and where the hit lands. It closes the "Pikeman: not measured" row in
[ANIMATION_PLAYBOOK.md section 6.0](../ANIMATION_PLAYBOOK.md#60-first-step-for-every-unit-measure-the-carrier).

**Status (2026-09-25):** static analysis of the installed game code plus a read-only survey of the
installed sprites. No game was launched and no live trace was run. Anything that needs a live
observation is listed in [Not resolved offline](#not-resolved-offline-and-the-one-trace-that-settles-it).

**No Firefly data here.** This file holds numbers, addresses and descriptions only. The contact
sheets used for the visual checks contain Firefly pixels and stayed in a local scratch folder.

## Sources and confidence

Paths starting `RSP\` are in the sibling repository `..\ranger-sprite-prototype\` (the paused
Expansion mod). Only its research files were read.

| Key | Source |
|---|---|
| DLL | Installed `CrusaderDE.dll`, SHA-256 `FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2` (same build as all RSP research). Read with capstone through `RSP\inspect_native_archer.py`. |
| RVA | An instruction or table address in that DLL. **PikemanUpdate** is entry 25 of the unit-update table at RVA `0x321CB0`: RVA `0x145030`-`0x146A6A` (0x1A3A bytes, SHA-256 `FAAEB8B48CB776673D10327FB60363D296A53EAF3A0FAEBEF60776D3B17FBEF8`). Its state switch uses selector bytes at `0x1469EC` and targets at `0x1469A4`. |
| DEC | `RSP\vendor\runtime-research\Serpens66\_inspect\CrusaderDE-Native-Baseline\FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2\exports\decompiled-functions.c`. PikemanUpdate is `FUN_180145030`, lines 186115-186951. |
| LOOP | `RSP\runtime-research\native-decomp-182b00.txt`, the common unit loop that advances counters and calls PikemanUpdate. |
| D195, D196, D199 | `RSP\runtime-research\native-decomp-195170.txt` (melee targeting), `-196d30.txt` (target hit sound), `-199110.txt` (melee damage and death). |
| AC | `RSP\vendor\runtime-research\Serpens66\_inspect\AssemblyCSharp\` (managed game code). |
| SEU | `RSP\vendor\runtime-research\SHCDESE-2.8.0\src\SHCDESE.BepInEx\Interop\GameUnit.cs` (unit field offsets). |
| ASSET | Installed `resources.assets`, SHA-256 `9567EBDCE10EF16BAF12CF49A9CBDFA064D6B159CDBF3B2D180EA6D04C79730A` (same file as `RSP\HOBILAR_RUNTIME_ROUTE.md:15`), sprites `body_pikeman-N` and `body_pikeman-Nx`, read with UnityPy. |

Confidence labels:
- **M (measured):** read directly from the DLL's bytes and instructions or from the sprite data.
- **I (inferred):** follows from reading the code path or from looking at the native frames, but was
  not observed in a running game.
- **G (guessed):** plausible, without direct support.

Unit fields named below are offsets from the start of the 0x490-byte unit record (SEU). DEC writes
them as `0x1867E8A5C + unit*0x490 + offset`; LOOP writes them as the manager base plus
`offset + 0x65C`.

| Offset | Role in this file | Evidence |
|---|---|---|
| +0x00 | Image number, one-based (SE: `r_AnimationFrame`) | SEU:12; written by every image formula below |
| +0x04 | Walk sprite base (always 1 for the Pikeman) | LOOP:1168-1173 |
| +0x2C | Sprite mode: 16 = walk assembler, 0 = image written by the state code | LOOP:1118, 1167 |
| +0x38, +0x3C, +0x40 | Last clock, current clock, **delay** | LOOP:670-676 |
| +0x4C | "Counter advanced this update" flag | LOOP:677, 684 |
| +0x50 | Camera-relative facing 0-7 (SE: `r_Direction`) | SEU:36; LOOP:688-701 |
| +0x2AC | Table counter (SE: `r_AnimationTimer`) | SEU:208; LOOP:675-676 |
| +0x2BC | State (SE: `r_AIState`) | SEU:214 |
| +0x37A | Walk phase 0-15 | LOOP:830-834 |
| +0x37C | Rest sub-state, reused as the melee variant | DEC:186279-186358, 186678-186705 |
| +0x380 bit 0 | Per-unit variation bit that picks between two tables | RVA 0x1463BF, 0x14610C |

## How a slot is chosen (every state)

1. **Slots.** The game registers `body_pikeman` slots 0-1177 (AC `spriteLoader.cs:297`). The asset
   file holds **1,142 primary sprites (0-253 and 290-1177) and 128 `x` alternates (0x-127x)**,
   1,270 in all. Slots **254-289 do not exist**, and no Pikeman formula below can request them. M
   (ASSET enumeration).
2. **Index.** The managed renderer subtracts one from the native image number: slot = image - 1
   (AC `SpriteMapping.cs:329`, `:465`). All slot numbers in this file are after that subtraction. M.
3. **Two modes.** In mode 16 the unit loop builds the image after the state code runs:
   `image = 1 + 8 x walkPhase + facing` (LOOP:1167-1173). In mode 0 the state code writes the image
   itself. M.
4. **Facing.** 0 right-back, 1 right, 2 right-front, 3 front (towards the camera), 4 left-front,
   5 left, 6 left-back, 7 back, as in the playbook's section 5.9 table. I (checked by eye on slots
   0-7, 32-39 and 128-135). The loop recomputes it every update as logical direction minus camera
   rotation, modulo 8; in melee it uses the attack direction instead (LOOP:688-701). M.
5. **Timing.** Each update the loop adds 1 to the current clock and advances the table counter when
   `current > last + delay`, so **each table entry lasts delay + 1 updates** (LOOP:669-686). M.
   The default engine step is 0.025 s, **40 updates per second** (AC `Director.cs:85`); it follows
   game speed (`Director.cs:267`), and headless runs measured 50 and 90 per second at other speeds
   (`RSP\output\color-detail-review\ANIMATION_SMOOTHNESS_AUDIT.md:29,134`). Times below assume 40.
6. **Ends and first entries.** Tables are signed bytes that end at the first value of 0 or less.
   On that update the state code usually leaves the image unchanged, so the last entry lasts one
   update longer and the next sequence's first entry one update shorter. I (DEC terminal branches).
   Where a sequence ends by going to state 0, the unit spends one update in state 0 first. At delay 0
   the counter keeps moving during that update, so the **next sequence starts at entry 2**. I.
7. **`x` alternates exist only for the walk (0-127).** The managed renderer shows the `x` sprite
   from the midpoint of a render interpolation window onwards (AC `GameMap.cs:2634-2637`), resets
   only when the image number changes (`GameMap.cs:2251-2264`), and falls back to the primary where
   no `x` exists (`spriteLoader.cs:581-588, 621-634`). M. **Every `x` frame lies between walk phase
   p and p + 1 of the same facing, at a median 0.50 of the pose change** (128 of 128; 10th-90th
   percentile 0.43-0.57). M (pixel comparison, pivot-aligned).

## Summary

| State and trigger | Slots | Phases | Facings | Delay (updates per entry) | Play order | Loop | Hit beat | Conf. |
|---|---|---|---|---|---|---|---|---|
| **Walk:** 101, 105, 122; the approach part of 124/125 | 0-127 + 0x-127x | 16 (+16 `x`) | 8 | none; 1 phase per movement step, about 3 updates | 0 to 15, wraps | loop | - | M slots, I cadence |
| **Celebrate:** 3 | 128-191 | 8 (two sets of 4) | 8 | 4 (5) | bit 0 = 0: 5,5,6,6,7,7,8,8 twice; bit 0 = 1: 1,2,3,4,3,2,1,2,3,4,3,2 | loop | - | M; I trigger |
| **Idle:** 1 (and 2) | 192-221 | 30 | 1 (front) | 0 (1) | ping-pong, see below | loop | - | M |
| **Sit down and rest:** 1, sub-states 0x65/0x6A/0x6B/0x64 | 222-253 | 32 | 1 (front) | 2 (3) | sit 1-15 then 14-12; rest loops 12-32; stand 12-1 | loop | - | M; I trigger |
| **Melee:** 106 | 290-353 up, 354-417 level, 418-481 down | 8 per pitch | 8 | 2 (3) | 4 variants in turn, see below | loop | counter 3 = phase 4 or 7 | M |
| **Attack a building:** 107 | 354-417 (level melee) | phases 1-4 | 8 | 3 (4) | 2,3,4,4,3,2,1 | loop | end of each pass | M |
| **Dig moat:** 124 (4) | 482-601 | 15 | 8 | 3 (4) | 1 to 15 | loop | sound at counter 5 | M; I name |
| **Fill moat:** 125 (5) | 482-601 | 15 | 8 | 3 (4) | 15 to 1 | loop | sound at counter 5 | M; I name |
| **Death, backward fall, clean:** 112, 114, 115, 116 | 602-793 | 24 | 8 | 2 (3) | 1-23 once, 24 held 60 entries | one-shot | - | M; I causes |
| **Death, backward fall with arrow:** 111 | 794-985 | 24 | 8 | 2 (3) | as above | one-shot | - | M; I causes |
| **Death, forward fall:** 113 | 986-1177 | 24 | 8 | 2 (3) | as above | one-shot | - | M |
| **Corpse fade:** 110 | keeps phase 24 | - | - | per update | fade 0 to 32 | one-shot | - | M |

The Pikeman has **no run, no hit or flinch, no ladder climb, no brace and no four-facing block**.
Its state switch handles only states 0-5, 101, 105-116, 122, 124 and 125; every other state value
returns without drawing (RVA `0x1469EC` selector: 104 values map to the default branch
`0x146984`). The walk base is always 1, never 129, so there is no second gait: across every
assignment to the walk base in DEC (`DAT_1867e8a60`), PikemanUpdate only ever assigns 1, while the
Archer, Spearman, Maceman and Knight handlers also assign 129. M.

## State details

### Walk (states 101, 105, 122, and the approach part of 124 and 125)

- **Slots and formula:** slot = 8 x phase + facing, phase 0-15, so 0-127. M (LOOP:1167-1173; mode
  16 and base 1 set at DEC:186585, 186590, 186645-186646, 186926-186927 and 186451-186452).
- **Phase clock:** +1 per completed movement step, wrapping at 16 (LOOP:830-834). A step happens
  after `speed + speedBonus + [+0xF0] + 1` updates (LOOP:794-803). The Pikeman's default speed is
  **2** (speed table RVA `0x3230C0`, entry 25; found by the SE AOB in
  `RSP\vendor\runtime-research\SHCDESE-2.8.0\src\SHCDESE.BepInEx\GameGlobals\GameGlobalsManager.cs:620-628`).
  With no bonus and a zero +0xF0 term that is **3 updates per phase, 48 updates (1.2 s) per 16-phase
  cycle**. M for the speed value; I for the cadence, because the +0xF0 term (SE calls it
  `r_PathPlanRelated1`) and the bonus were not observed.
- **Stride:** a unit crosses one tile in 8 steps (step counter +0xF4 wraps at 8,
  DEC:219628-219660), so one 16-phase cycle covers **two tile moves**. Phases 0-7 and 8-15 are the
  two steps of one full stride (the leading leg alternates; checked by eye at facing 1). I.
- **`x` frames:** the halfway pose between phase p and p + 1 (see "How a slot is chosen", item 7).
  M.
- **Edge case:** in state 101, when field +0x28A is 71 or more, the speed bonus becomes -1 and the
  mode becomes 0, which freezes the last walk image (DEC:186591-186598). Meaning of +0x28A
  unverified.
- **Triggers:** 101 is the ordinary move. 105 is entered from state 0 when field +0xAC is non-zero
  (DEC:186257-186258, 186643-186657). 122 steps to a tile, then continues as 101
  (DEC:186924-186948). 124 and 125 walk until they arrive (DEC:186454-186459). Gameplay meaning of
  105 and 122: unverified. The walk frames also show while state 0 fades a unit in (field +0x36E,
  DEC:186172-186183).

### Celebrate (state 3)

- **Formula:** slot = 8 x phase + 120 + facing, so phases 1-8 give 128-191. M (RVA `0x1463FC`,
  DEC:186438-186439).
- **Delay 4**, 5 updates per entry. M (RVA `0x146346`/`0x146361`).
- **Tables, chosen by bit 0 of +0x380** (RVA `0x1463BF`):
  - Bit 0 clear, RVA `0x32E190`: `5,5,6,6,7,7,8,8,5,5,6,6,7,7,8,8`. Each phase holds 10 updates,
    one 5-8 sweep takes 1.0 s, a pass 2.0 s. M.
  - Bit 0 set, RVA `0x32E058`: `1,2,3,4,3,2,1,2,3,4,3,2`, a ping-pong over phases 1-4 lasting 1.5 s.
    M.
- **What it shows:** the pike is grounded upright. Phases 1-4 pump the pike; phases 5-8 raise and
  shake the free arm. I (by eye).
- **Loop:** after each pass the unit returns to state 0 and re-enters state 3 while the condition
  holds. I.
- **Facing:** unless global `0x183665F28` equals 3, each update turns the unit one step towards the
  building whose id is in global `0x1837EFA9C` (RVA `0x146391` calls `0x197BC0`). Which building that
  is: unverified.
- **Trigger:** state 0 picks state 3 when the owner's per-player value at `0x18379D044` is above 0
  and either field +0x2A2 is over 400 or that value equals 100000 (DEC:186242-186248). That value is
  set to 600 and counted down per update in `FUN_18010C340` (DEC:154322-154343). Field +0x2A2 holds
  the distance to the nearest enemy unit (`FUN_18018C040`, DEC:218614). Reading: **troops cheer for
  about 15 s after a victory**. I.

### Idle (states 1 and 2)

- **Formula:** slot = phase + 191, phases 1-30, so 192-221, **one facing** (front). M
  (RVA `0x1462A8`, DEC:186300, 186404).
- **Delay 0**, 1 update per entry. M (RVA `0x1460F0` and `0x14644E`).
- **Tables, chosen by bit 0 of +0x380** (RVA `0x14610C`):
  - Bit 0 clear, RVA `0x32E100`, 120 entries (3.0 s): `1-15, 15-1, 1-30, 30-15, 16-30, 29-1`
    (each run counts one by one). M.
  - Bit 0 set, RVA `0x32E080`, 96 entries (2.4 s): `1-30, 30-1`, then phase 1 held for 36
    entries. M.
- **Start:** after a move, the first pass starts at entry `unit index AND 7`, so neighbouring units
  are out of step (DEC:186281-186283). M. Later passes start at entry 2 (item 6 above). I.
- **State 1:** one pass, then state 0. An unselected unit then goes on to sit (next section)
  (DEC:186362-186369). M for the code path, I for the gameplay reading.
- **State 2:** the same frames and tables, one pass, then state 0 (DEC:186385-186411). State 0 picks
  it when the owner's count at `0x18379CF18` is above 0 and the nearest enemy is within 400
  (DEC:186249-186253). That count is the number of enemy military units (DEC:217167-217245). So
  near enemies, units stand in the plain idle and never sit. State 1 also cuts its pass short when
  that count is non-zero and the nearest enemy is under 400 (DEC:186274-186278). I.

### Sit down and rest (state 1, sub-states in +0x37C)

- **Formula:** slot = phase + 221, phases 1-32, so 222-253, **one facing** (front). M (RVA
  `0x14616B`, `0x146278`).
- **Delay 2**, 3 updates per entry. M (RVA `0x146066`/`0x14607A`).
- **What it shows:** phases 1-12 go from standing to seated on the ground with the pike held
  upright; 13-15 settle; 12-32 are a slow seated loop. Phase 32 almost equals phase 12 (difference
  0.06, against a median step of 0.14 inside the loop), so **32 flows back into 12**. I by eye, M
  for the pixel distances.
- **Sequence** (sub-state, table RVA, entries):

  | Sub-state | Table | Entries | Duration | Order |
  |---|---|---|---|---|
  | 0x65 sit down | `0x32E1B8` | 18 | 1.35 s | 1-15, then 14, 13, 12 |
  | 0x6A rest A | `0x32E1E0` | 60 | 4.5 s | 12-17, 17 twice more, 18-27, 27 three more, 28-32, then 32 held for 34 more |
  | 0x6B rest B | `0x32E260` | 78 | 5.85 s | 12-22, 22 six more, 23-26, 28-32; 12-17, 17 five more, 18-26, 28-32, 32; 12, 12, 12, 13-27, 27 three more, 28-32 |
  | 0x64 stand up | `0x32E238` | 12 | 0.9 s | 12 down to 1 |

  M (tables); order of use M (DEC:186311-186358).
- **Flow:** at the end of an idle pass, a unit that is not selected, on a tile without flag bits
  `0x10000100`, gets sub-state 0x65 (DEC:186362-186369). Sit down leads to rest A, and rest A and
  rest B then alternate. Selecting the unit cuts the current rest short: from rest A or B it plays
  stand up and returns to the idle; during sit down it jumps straight back to the idle
  (DEC:186359-186382). A non-zero global `0x188574B90` makes selection irrelevant
  (DEC:186273, 186365). M for the code path. Meaning of the tile flags and of that global:
  unverified.
- **Entry skips two frames:** sit down is entered through state 0 while the delay is still 0, so it
  starts at entry 2 (phase 3). Phases 1-2 then only appear at the end of stand up. I.
- Phase 1 of this block is not the idle's pose: it is offset from the pivot by about a full pose
  step (pixel distance 1.2 against 0.13 between neighbouring idle frames). M.
- This matches the Strategikon line in the playbook's section 6.1: waiting troops sit down to rest.

### Melee (state 106)

- **Formula:** slot = base + 8 x phase + facing, phases 1-8. M (RVA `0x146891`-`0x146895`).
- **Pitch**, from the tile heights of the unit (own) and its target, `own - target`
  (RVA `0x1467A9`-`0x1467FF`), M:

  | Condition | Block | Slots |
  |---|---|---|
  | -16 or less (target higher) | up | 290-353 |
  | -15 to 15 | level | 354-417 |
  | 16 or more (target lower) | down | 418-481 |

- **Delay 2**, 3 updates per entry. M (RVA `0x14676A`/`0x146770`).
- **Four variants in turn.** +0x37C counts 0, 1, 2, 3, 0... at the end of each variant
  (RVA `0x1468A3`-`0x1468B8`), and entering melee resets it to 0 (D195:379-384). M:

  | Variant | Table | Entries | Duration | Order |
  |---|---|---|---|---|
  | 0 and 2 | `0x32E2F0` | 7 | 0.53 s | 2,3,4,4,3,2,1 |
  | 1 | `0x32E2C8` | 15 | 1.13 s | 1,2,3,4,4,4,4,3,3,2,2,1,1,1,1 |
  | 3 | `0x32E310` | 15 | 1.13 s | 5,6,6,7,7,8,8,8,8,8,8,3,2,1,1 |

  One full 0-1-2-3 cycle is 44 entries, 132 updates, 3.3 s.
- **What it shows:** phase 1 guard with the pike levelled, 2-3 draw back, 4 thrust at full
  extension, 5 guard again, 6 raise, 7 raised high, 8 strike. So the carrier has **two attacks**: a
  thrust (1-4) and an overhead blow (5-8). I (by eye). **Phase 5 is the phase 1 pose** (pixel
  distance 0.06-0.07, against 0.6-1.2 between neighbouring phases, all three pitches). M. Variant 3
  goes from 8 straight to 3; that step is a normal-sized change (0.65-0.71). M.
- **Hit beat:** on the update the counter advances to **3**, the target's hit sound plays
  (RVA `0x1467BA`-`0x1467CA` calls `0x196D30`; D196 is sound only and skips targets under 11 %
  health). Counter 3 is **phase 4** in variants 0, 1 and 2 (variant 1: the first frame of the
  extended hold) and **phase 7** in variant 3, whose strike frame 8 follows at counter 5. M.
- **Damage is not tied to the animation.** Melee targeting calls the damage routine on every
  update the target stays valid (D195:390, D199:26-52; LOOP:755 runs before the state code at
  LOOP:770-773). I for the Pikeman; measured for the Archer carrier as one damage event per update
  (`RSP\runtime-research\MELEE_RECOVERY_NATIVE_AUDIT.md:7-9`,
  `RSP\output\color-detail-review\ANIMATION_SMOOTHNESS_AUDIT.md:35-37`).
- **Facing:** the attack direction, field +0x2B2 (LOOP:690-691). M.
- **Trigger:** melee targeting sets state 106 once it has a valid target and the unit stands at the
  end of a tile step (+0xF4 equal to 8) (D195:375-384). M for the code path.

### Attack a building (state 107)

- Uses the **level melee slots 354-417**, table `0x32E2F0` (`2,3,4,4,3,2,1`), **delay 3**
  (4 updates per entry, 28 updates per blow). M (DEC:186709-186724; RVA `0x145854`-`0x14585D`).
- Faces the target tile (DEC:186712-186713). M.
- **Hit beat: the end of each pass**, after the last entry: the building hit sound (`0xA4` or
  `0xA3`) and the building damage (20, or 4 or 6 in special cases) happen together
  (DEC:186729-186767). That is 20 updates (0.5 s) after the thrust first reaches full extension
  (entry 2 starts at update 8, the end comes at update 28). M for the code, I for the visual timing.
- **Trigger:** a walking unit that reaches a building target (DEC:186611-186640). I.

### Dig moat (state 124) and fill moat (state 125)

- **Formula:** slot = 8 x phase + 474 + facing, phases 1-15, so 482-601. M (RVA `0x145D52`-`0x145D55`,
  `0x145F98`).
- **Delay 3**, 4 updates per entry, **60 updates (1.5 s) per pass**. M (RVA `0x145C6C`, `0x145EAC`).
- **Tables:** 124 uses `0x32E338`, `1-15` in order. 125 uses `0x32E360`, `15-1` (the same frames
  backwards). The end-of-pass update shows phase 1 (slot 482 + facing), for both. M
  (RVA `0x145D45`, `0x145F87`).
- **What it shows:** the man digs with a **shovel**; the pike is not in these frames. Phase 1 is the
  shovel held out after a throw; 2-10 dig in; 11-13 lift the load; 14-15 throw, with clods flying in
  15. The loop closes: 15 to 1 is a small step (0.34, against 0.28-1.11 between phases). I (by eye);
  M (distances, facing 3).
- **Hit beat:** the dig sound `0x45` plays when the counter advances to 5: phase 6 when digging,
  phase 10 when filling (RVA `0x145CD4`-`0x145D06`, `0x145F14`-`0x145F46`). One unit of moat work
  is done at the end of each pass (DEC:186506 for dig, 186562 for fill). M.
- **Facing:** towards the work tile (DEC:186467-186475). M.
- **Trigger:** state 0 with field +0x398 (SE: `r_AI_LastIssuedTribeCommand`) equal to 6 for dig or 7
  for fill (DEC:186184-186241); also a walking unit that reaches an order target of type 0x3F7 goes to
  125 (DEC:186621-186636). States 4 and 5 are rewritten as 124 and 125 (DEC:186448-186450,
  186516-186518). M. That 125 means "fill": I (table reversed, and it only works on moat tiles,
  DEC:186557).

### Deaths (states 111-116) and the corpse (state 110)

- **Formulas**, all with **delay 2** (3 updates per entry) and table `0x32D670`, M:

  | State | Slots | Image formula (slot = phase x 8 + base + facing) | End image and next state | RVA |
  |---|---|---|---|---|
  | 111 | 794-985 | base 786 | slot 978 + facing, then state 110 | `0x146659`-`0x14665C`, `0x146639` |
  | 113 | 986-1177 | base 978 | slot 1170 + facing, then 110 | `0x1466E1`-`0x1466E4`, `0x1466C1` |
  | 112, 114, 115, 116 | 602-793 | base 594 | slot 786 + facing, then 110 | `0x14674C`-`0x14674F`, `0x14672C` |

- **Table `0x32D670`**, 83 entries: phases 1-23 once each, then **phase 24 held for 60 entries**.
  The fall takes 69 updates (1.7 s) and the corpse lies for 180 updates (4.5 s). M.
- **Corpse:** phase 24 is the corpse. State 110 then raises the fade value at +0x32A by 1 per update
  to 32 and marks the unit dead (AliveState 3), about 0.8 s (RVA `0x1468D8`-`0x1468FE`). M.
- **What the three blocks show** (I, by eye):
  - **602-793: backward collapse**, pike dropped around phases 6-10, lying on the back by 20. No
    blood.
  - **794-985: the same collapse with an arrow in the chest** from phase 1, and a blood pool in
    phase 24. The two blocks are not pixel-identical but match closely (alpha overlap 0.82-0.98 in
    40 sampled pairs, pivot-aligned). M.
  - **986-1177: forward fall**, face down, blood pool in phase 24.
- **Facing:** the facing at the moment of death. A unit killed in melee first turns to its attack
  direction (D199:125-133). M.
- **Death starts:** the killing code resets the clock and counter and sets delay 2 (D199:122-124),
  so the first entry lasts 2 updates. I.
- **Which cause picks which state:**

  | State | Cause | Evidence | Conf. |
  |---|---|---|---|
  | 113 | Killed in melee by an Archer, Crossbowman, Spearman, Pikeman, Swordsman, Knight, Assassin, Horse Archer, Arabian Swordsman, Fire Thrower, Camel Lancer, Ambusher, Skirmisher or Heavy Camel (types 22-25, 27, 28, 73-76, 78, 81-83) | D199:134-157; names from AC `Enums.cs` eChimps | M |
  | 114 | Killed in melee by any other type (Maceman, for example) | D199:151-156 | M |
  | 114 | Siege projectile types 2-4 or 0x14 doing more than 20000 damage; projectile types 0x17 and 0x21 | DEC:228147-228164, 228265-228267 | M (names of the types: unverified) |
  | 111 | Any other lethal projectile hit (arrows and bolts, matching the arrow in the art) | DEC:228265-228272 | M code, I "arrows" |
  | 111 | Fallback: the loop sets 111 for a unit flagged dead without a death state | LOOP:711-722 | M |
  | 115 | Projectile type 0x16 | DEC:227834-227904 | M (type name unverified) |
  | 112 | Only writer found pushes Laddermen off ladders | DEC:224223-224256 | I: not expected for a Pikeman |
  | 116 | Only writer found belongs to another unit's handler (`FUN_18012B980`) | DEC:173242-173293 | I: not expected for a Pikeman |

  Other writers of 113 and 114 exist (mission events and special cases: `FUN_180080770`,
  `FUN_1800C23C0`, `FUN_180090830`, `FUN_1800C1B40`, `FUN_1800C70B0`, `FUN_180192400`,
  `FUN_18019AB10`; DEC lines 74081-74193, 111090-111106, 83907, 110658, 113867, 227730, 233640).
  Their causes were not traced.

### States with no art of their own

- **State 0** decides the next state and draws nothing, except the walk image during a fade-in
  (DEC:186170-186265). M.
- **State 108** sets mode 0 and draws nothing, so the last image freezes (DEC:186820-186824). M.
  Meaning unverified.
- **State 109** changes only the fade value and returns to a saved state after 33 updates
  (DEC:186825-186855). M. Meaning unverified (it looks like fading into or out of something).

## Native frame sizes and pivot

All 1,270 sprites use **64 pixels per unit**. Each image is exactly its `m_Rect` size. The pivot is
stored normalised from the rect's bottom-left corner and **always lands on a whole pixel**
(1,270 of 1,270). M.

**Pivot convention:** the pivot is the unit's ground point, between the feet in standing frames.
It stays on that spot when the body moves off it: the seated frames sit behind it, falls land away
from it, and lunges lean over it. Rects are cropped per frame, so the normalised pivot changes from
frame to frame while the pixel position of the ground point is what stays fixed. Rects are not
tight: the transparent margin is 0-52 px, with a median of 4-5 px per side. M for the numbers; I for
"ground point", by eye. This matches the playbook rule "pivot = projected world origin, never
recentre per pose".

Per block, in native pixels (M, ASSET). "Top" is the highest pixel at alpha 250 or more above the
pivot; "below" is the lowest pixel of any alpha below it, which is usually the baked shadow.

| Block | Slots | Rect height min/median/max | Rect width median/max | Top above pivot median/max | Below pivot max |
|---|---|---|---|---|---|
| Walk | 0-127 | 88 / 127 / 171 | 108 / 160 | 89.5 / 120 | 49 |
| Walk `x` | 0x-127x | 88 / 125.5 / 168 | 110 / 163 | 89.5 / 120 | 54 |
| Celebrate | 128-191 | 111 / 138 / 169 | 55 / 112 | 111 / 135 | 32 |
| Idle | 192-221 | 123 / 134 / 154 | 89 / 116 | 108 / 110 | 13 |
| Sit and rest | 222-253 | 114 / 132.5 / 164 | 63 / 72 | 98 / 102 | 30 |
| Melee up | 290-353 | 87 / 123 / 167 | 96 / 138 | 91.5 / 130 | 42 |
| Melee level | 354-417 | 83 / 117 / 166 | 84 / 160 | 80.5 / 128 | 42 |
| Melee down | 418-481 | 86 / 109 / 177 | 94.5 / 182 | 79 / 128 | 37 |
| Dig and fill | 482-601 | 63 / 91.5 / 137 | 63.5 / 139 | 72 / 95 | 26 |
| Death, back | 602-793 | 39 / 93.5 / 162 | 104 / 175 | 50.5 / 118 | 58 |
| Death, back, arrow | 794-985 | 39 / 93.5 / 167 | 105.5 / 175 | 50.5 / 118 | 55 |
| Death, forward | 986-1177 | 44 / 90 / 158 | 97.5 / 192 | 50 / 120 | 54 |

Size references, M: the **helmet top is 84-85 px above the pivot** where the pike is carried low
(walk phase 0, facings 3-6). The upright pike tip reaches 105-110 px in the idle and 135 px in the
celebration at facing 0. The playbook's section 5.9 range for the Pikeman (94-171 px) came from the
8 walk-phase-0 sprites only; across all states the rect height runs from 39 to 177 px.

## Render plan for the Hoplite

One Hoplite atlas replaces all 1,270 Pikeman sprites. Action names are descriptive, not decided.
Continuity requirements come from the tables above.

| Native block | Slots | Frames per facing | Facings | Total | Hoplite action to fill it |
|---|---|---|---|---|---|
| Walk | 0-127 | 16 | 8 | 128 | Walk carrying spear and shield. One full stride (two steps) over phases 0-15; phase 15 must lead into 0. |
| Walk `x` | 0x-127x | 16 | 8 | 128 | The same walk sampled halfway between each phase and the next (p + 0.5). |
| Celebrate | 128-191 | 8 | 8 | 64 | 1-4: spear grounded and pumped, played as a ping-pong. 5-8: a cheer with the arm raised, looping 8 back to 5. Which arm and what it holds (spear, shield or fist): the author's call. |
| Idle | 192-221 | 30 | 1 (front, facing 3) | 30 | Standing breathing idle, spear grounded. The tables ping-pong over 1-15 and 1-30, so every frame must read both forwards and backwards; the movement is subtle (native step 0.09-0.15). |
| Sit and rest | 222-253 | 32 | 1 (front) | 32 | 1-12 sit down on the ground; this is also played backwards (12 to 1) to stand up. 13-15 settle. 12-32 a seated loop in which 32 returns into 12. Make phase 1 match the idle pose. Spear and shield set down or held; the author's call. |
| (absent) | 254-289 | 0 | - | 0 | Nothing: no native sprite, never requested. |
| Melee up | 290-353 | 8 | 8 | 64 | 1 guard; 2-3 draw back; 4 thrust at full extension (the hit sound plays here); 5 guard, identical to 1; 6 raise; 7 cocked high (the hit sound plays here in variant 3); 8 strike, held. The spear points upwards. Phase 8 must also lead into 3. |
| Melee level | 354-417 | 8 | 8 | 64 | The same attack, level. This block is also the attack on buildings (phases 1-4 only). |
| Melee down | 418-481 | 8 | 8 | 64 | The same attack, spear pointing down. |
| Dig and fill | 482-601 | 15 | 8 | 120 | A shovel dig loop: 1 recover from the throw, 2-10 dig in, 11-13 lift, 14-15 throw with soil flying. It is also played backwards to fill a moat. Needs a shovel prop; spear and shield stowed or left out. |
| Death A | 602-793 | 24 | 8 | 192 | Backward collapse, spear and shield dropped; 24 is the corpse, with no blood. |
| Death B | 794-985 | 24 | 8 | 192 | The same collapse as A, plus an arrow in the chest from phase 1 and a blood pool at 24. |
| Death C | 986-1177 | 24 | 8 | 192 | Forward fall, face down; blood pool at 24. |
| **Total** | | | | **1,270** | = 1,142 primary + 128 `x`, as in the native files. |

Unique poses to animate: walk (16 + 16 `x`), celebrate 8, idle 30, sit 32, one attack of 8 poses
at three pitches, dig 15, and two falls of 24 (death B reuses fall A with an arrow and a blood pool).

What this settles for the playbook's section 6.1 table:
- **Sit variant:** yes, 32 front-facing frames.
- **Two attacks:** yes. Phases 1-4 fit the underarm jab and phases 5-8 an overhand stab, so the open
  "underarm or overhand" question can be answered "both" if the author wants.
- **Hit:** no slot. The carrier has no hit or flinch state, so no hit animation is needed.
- **Brace:** no matching state.
- **Dig moat:** yes, 15 phases in 8 facings, played backwards for filling.
- **Death:** two distinct falls (backward and forward), plus the arrow variant of the backward fall.

## Not resolved offline, and the one trace that settles it

What static analysis cannot settle:
1. **Walk cadence in play:** the path term +0xF0 and the speed bonus are unknown, so the updates per
   walk phase (3 at nominal) and the world distance per phase are unconfirmed. The stride length
   decides whether the feet slide.
2. **On-screen time of walk primary against `x`:** GameMap only swaps at a render midpoint and does
   not swap back until the image number changes, so the split depends on render and update timing.
3. **Start-of-sequence skips:** whether the sit down really starts at phase 3 and later idle passes
   at entry 2 (item 6 under "How a slot is chosen").
4. **Celebrate:** confirm it follows a victory, and which building units turn to.
5. **Death causes:** confirm arrow deaths give 111, Maceman kills 114 and Swordsman kills 113, and
   whether 112, 115 or 116 ever happen to a Pikeman.
6. **The update rate** at the author's usual game speed.

**One short live trace answers all six.** A read-only logger (the game running normally, nothing
written to game state) records, for one tagged Pikeman by global id, on **every native update**:
- the update number and wall-clock time;
- state (+0x2BC), sub-state (+0x37C), counter (+0x2AC), delay (+0x40), the advanced flag (+0x4C),
  phase (+0x44), image (+0x00), mode (+0x2C), base (+0x04), facing (+0x50);
- walk phase (+0x37A), step counter (+0xF4), +0xF0, speed (+0x346), speed bonus (+0x2BA), variation
  byte (+0x380), fade (+0x32A), tile position;
- every managed `SpriteMapping.SetBodySprite` call for that unit: sprite name including `x`,
  `altFrame`, and render time;
- every lethal hit on it: attacker type, projectile type and the death state that follows.

Scenario, about 3 minutes in a sandbox map:
1. Idle unselected for 20 s, so it sits and rests.
2. Select it, so it stands up.
3. Walk about 10 tiles in a straight line, then 10 diagonally.
4. Fight a Maceman on level ground, and one target on a wall or slope for the up and down pitches.
5. Attack a wall section.
6. Dig two moat tiles, then fill one.
7. Be killed three times (respawn in between): by an archer, by a Maceman and by a Swordsman.
8. End on a victory.

The paused Expansion mod logged this kind of per-update frame data for the Archer
(`RSP\output\color-detail-review\ANIMATION_SMOOTHNESS_AUDIT.md`). The same approach with unit type
25 works here. Only the author starts the game.

## Reproducing these numbers

- **DLL:** check the SHA-256 above, then read vtable entry 25 at RVA `0x321CB0` and disassemble
  `0x145030`-`0x146A6A` with `RSP\inspect_native_archer.py` (`pe.vtable`, `pe.read`,
  `pe.disasm_function`).
- **Tables:** read signed bytes at each table RVA until the first value of 0 or less.
- **Sprites:** open the `resources.assets` above with UnityPy, from `RSP\.deps`, on the Python 3.12
  runtime described in `RSP\HOBILAR_RUNTIME_ROUTE.md:67`. Read every Sprite named `body_pikeman-N`
  or `body_pikeman-Nx`: `m_Rect`, `m_Pivot` and `m_PixelsToUnits`.
- **Keep it read-only:** nothing is written to the game folder, and no Firefly pixels are committed.

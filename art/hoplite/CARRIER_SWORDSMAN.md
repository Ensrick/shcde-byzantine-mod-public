# Swordsman carrier: animation slot table for the Varangian

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

The Varangian runs on the Swordsman's game logic (DESIGN.md, "Behaviour bases"), so it must fill
the Swordsman's sprite slots exactly. This file measures them the same way as
[CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md), which defines the shared conventions (evidence keys,
unit-field offsets, timing rules, `x` alternates, pivot convention). Only what differs is restated
here.

**Status (2026-09-26):** static analysis of the installed game code plus a read-only survey of the
installed sprites. No game was launched and no live trace was run.

**No Firefly data here.** Numbers, addresses and descriptions only. The contact sheets used for the
visual checks stayed in a local scratch folder.

## Sources and confidence

Keys as in the Pikeman doc (DLL, RVA, DEC, LOOP, D195, D196, D199, AC, SEU, ASSET; same DLL and
`resources.assets` hashes). Confidence: **M** measured from the DLL or sprite data, **I** inferred
from code reading or by eye, **G** guessed.

| Item | Value |
|---|---|
| Chimp type | 27, `CHIMP_TYPE_SWORDSMAN` (AC `Enums.cs`) |
| Handler | Unit-update table (RVA `0x321CB0`) entry 27: **SwordsmanUpdate** RVA `0x1483F0`-`0x1493DF` (0xFEF bytes, SHA-256 `BB3A0176D284C3CD271444B9E5BD81D9F2947335F9C6F8512804D7E51121C6DE`). DEC `FUN_1801483F0`, lines 187739-188242. Earlier decompile: `RSP\runtime-research\native-decomp-1483f0.txt`. |
| State switch | `cmp eax, 0x7A` at RVA `0x148483`, selector bytes `0x149364`, targets `0x149328`, default `0x14930A` |
| Sprite file | `body_swordsman`, `GM_BODY_SWORDSMAN` = 42 (AC `Enums.cs:4169`); registered slots 0-1087 (AC `spriteLoader.cs:351`); slot = image - 1 (AC `SpriteMapping.cs:331`, `:465`) |
| Speed table | **4** (RVA `0x3230C0`, entry 27), the slowest of the carriers (Pikeman 2, Archer 1) |

## How a slot is chosen

The rules in the Pikeman doc's "How a slot is chosen" hold unchanged: mode 16 builds walk images in
the unit loop, mode 0 lets the state code write the image, each table entry lasts delay + 1 updates
at 40 updates a second, tables end at the first value of 0 or less, and `x` sprites are managed
midpoint alternates. Differences for the Swordsman:

1. **Slots.** 1,184 sprites: **1,056 primary (0-415 and 448-1087) and 128 `x` (0x-127x)**. Slots
   **416-447 do not exist**, and no Swordsman formula can request them (melee ends at 415, the
   celebration starts at 448). M.
2. **Four-facing blocks.** The idle and the celebration use the **facing pair** `facing / 2`
   (0 = facings 0-1, 1 = 2-3, 2 = 4-5, 3 = 6-7) instead of all eight facings. M (RVA `0x148FCC`-`0x148FD7`,
   `0x148EEC`-`0x148EF1`). The art for pair 0 faces right, 1 front-right, 2 front-left, 3 back-left.
   I (by eye).
3. **No state 2, no rest sub-states, no dig orders.** State 0 only chooses between idle (1),
   celebrate (3) and state 105 (DEC:187781-187811). M.

## Summary

| State and trigger | Slots | Phases | Facings | Delay (updates per entry) | Play order | Loop | Hit beat | Conf. |
|---|---|---|---|---|---|---|---|---|
| **Walk:** 101, 105, 122 | 0-127 + 0x-127x | 16 (+16 `x`) | 8 | none; 1 phase per movement step, about 5 updates | 0 to 15, wraps | loop | - | M slots, I cadence |
| **Idle:** 1 | 128-223 | 24 per pair | 4 (pairs) | 2 (3) | one of 4 tables by `unit index AND 3`, ping-pong with long holds | loop | - | M |
| **Celebrate:** 3 | 448-511 | 16 | 4 (pairs) | 4 (5) | 1 to 16 | loop | - | M; I trigger; see the layout warning |
| **Melee, overhead chop:** 106, variant 0 | 224-319 | 12 | 8 | 2 (3) | 1,2,3,4,4,5,6,7,8,9,9,9,10,11,12 | alternates with variant 1 | counter 7 = phase 7 | M |
| **Melee, lunge:** 106, variant 1 | 320-415 | 12 | 8 | 2 (3) | 1,2,3,4,5,6,7,7,7,8,9,10,11,12 | alternates with variant 0 | counter 6 = phase 7 | M |
| **Attack a building:** 107 | 224-319 (chop) | 12 | 8 | 3 (4) | as variant 0 | loop | sound at counter 7, damage at pass end | M |
| **Death A:** 112, 114, 115, 116 | 512-703 | 24 | 8 | 2 (3) | 1-23 once, 24 held 60 entries | one-shot | - | M; I causes |
| **Death B (arrow):** 111 | 896-1087 | 24 | 8 | 2 (3) | as above | one-shot | - | M; I causes |
| **Death C:** 113 | 704-895 | 24 | 8 | 2 (3) | as above | one-shot | - | M |
| **Corpse fade:** 110 | keeps phase 24 | - | - | per update | fade to 32 | one-shot | - | M |

The Swordsman has **no run, no sit or rest, no dig or fill, no ladder climb, no brace, no hit or
flinch, and no separate fall-from-height death**. Its switch handles only states 0, 1, 3, 101,
105-116 and 122 (selector at RVA `0x149364`). M.

## State details

### Walk (states 101, 105, 122)

- **Slots and formula:** slot = 8 x phase + facing, phases 0-15, so 0-127; mode 16 and base 1 are set
  at DEC:187881, 187886 (101), 187916-187917 (105), 188218-188219 (122). The handler never writes a
  walk base other than 1, so there is no run gait. M.
- **Phase clock:** +1 per movement step (LOOP:830-834). A step takes `speed + speedBonus +
  [+0xF0] + 1` updates (LOOP:794-803). With speed **4** and no bonus or path term that is **5
  updates per phase, 80 updates (2.0 s) per 16-phase cycle**. M for the speed value; I for the cadence.
- **What it shows:** one full stride (two steps) per 16 phases, with the sword arm swinging once per
  cycle: sword low and forward at phase 0, raised upright around phases 6-8, lowered again by 14.
  Shield on the left arm. I (by eye, facings 1, 3 and 5).
- **`x` frames:** every one of the 128 lies between walk phase p and p + 1 of the same facing, at a
  median 0.50 of the pose change (10th-90th percentile 0.46-0.53). M (pixel comparison).
- **Edge case:** as the Pikeman, in state 101 a value of 71 or more at +0x28A sets the speed bonus to
  -1 and mode 0 (frozen walk image) (DEC:187887-187893). Meaning unverified.
- **Triggers:** 101 is the ordinary move; on arrival next to a building target it switches to 107
  (DEC:187904-187912). 105 is entered from state 0 when +0xAC is non-zero (DEC:187804-187811,
  187915-187927). 122 steps to a tile and continues as 101 (DEC:188216-188239). Gameplay meaning of
  105 and 122: unverified.

### Idle (state 1)

- **Formula:** slot = phase + 127 + 24 x (facing / 2), phases 1-24. Each facing pair owns a run of 24
  consecutive slots: pair 0 = 128-151, pair 1 = 152-175, pair 2 = 176-199, pair 3 = 200-223. M
  (RVA `0x148FC3`-`0x148FDB`, DEC:187835-187836).
- **Delay 2**, 3 updates per entry. M (RVA `0x148F28`).
- **Four tables, chosen by the unit's index `AND 3`** (RVA `0x148F66`-`0x148F9F`, DEC:187818-187829), M:

  Each table plays the half shown twice. "7 for 10" means phase 7 shown for 10 entries in a row.

  | Index AND 3 | Table | Entries | Duration | Phases | One half |
  |---|---|---|---|---|---|
  | 0 | `0x32F0A0` | 192 | 14.4 s | 1-24 | 1 for 11, 2-6, 7 for 10, 8-11, 12 for 11, 13-24, 23-18, 17 for 11, 16-13, 12 for 11, 11-1 |
  | 1 | `0x32F180` | 92 | 6.9 s | 1-17 | 1 for 7, 2-16, 17 for 8, 16-1 |
  | 2 | `0x32F220` | 156 | 11.7 s | 1-24 | 1 for 6, 2-11, 12 for 2, 11-7, 6 for 4, 7-12, 13 for 3, 14-16, 17 for 5, 18-23, 24 for 5, 23-1 |
  | 3 | `0x32F310` | 172 | 12.9 s | 1-17 | 1 for 6, 2-11, 12 for 12, 11-7, 6 for 14, 7-12, 13 for 3, 14-16, 17 for 5, 16-2, 1 for 7 |
- **What it shows:** standing, the sword lifted from a low diagonal to upright in front of the face
  and lowered again; the holds sit on the key poses. The movement step between neighbouring frames
  is small (0.07-0.38, median 0.23). I (by eye); M (pixel steps).
- **Flow:** one pass, then state 0, which returns to state 1 at once. While the owner's victory
  countdown (per-player value at `0x18379D044`) is above 0, the pass is cut short every update so
  state 0 can pick the celebration (DEC:187838-187848). M code, I meaning.
- Unlike the Pikeman, the idle **faces the unit's direction** (four facing pairs) and there is **no
  sit or rest**.

### Celebrate (state 3)

- **Formula:** slot = 444 + 4 x phase + (facing / 2), phases 1-16, so 448-511. M (RVA
  `0x148EE5`-`0x148EFA`, DEC:187869-187870).
- **Delay 4**, 5 updates per entry; table `0x32F078` = `1-16` in order, 16 entries, 2.0 s per pass. M.
- **Facing:** unless global `0x183665F28` equals 3, each update turns the unit one step towards the
  building in global `0x1837EFA9C` (RVA `0x148E97` calls `0x197BC0`), as for the Pikeman. M code.
- **Trigger:** state 0 picks state 3 when the victory countdown is above 0 and the nearest enemy is
  over 400 away, or the countdown equals 100000 (DEC:187795-187799). Reading: the post-victory cheer. I.
- **Layout warning.** The art is authored **facing-major**: four runs of 16 consecutive frames, one
  per facing pair (448-463 facing right, 464-479 front-right, 480-495 front-left, 496-511
  back-left; each run is one continuous sword-waving cheer). M for the pixel steps: 0.17-0.49 inside
  a run, 0.86-1.05 across run boundaries; I for the directions. The formula reads the block
  **phase-major** (4 slots per phase). So in play a cheering Swordsman shows frames
  0, 4, 8, 12 of the right-facing run, then the same frames of the front-right run, then front-left,
  then back-left: **he appears to turn through all four directions**, 0.5 s each. I, needs the trace.

### Melee (state 106)

- **No pitch variants.** Unlike the Pikeman, there is one block per variant, whatever the height
  difference. M (DEC:187928-188000).
- **Delay 2**, 3 updates per entry. M (RVA `0x148BE6`).
- **Two variants, alternating.** +0x37C flips between 0 and 1 at the end of each attack
  (DEC:187994-187998) and entering melee resets it to 0 (D195:379-384), so every fight opens with
  variant 0. M:

  | Variant | Slots | Formula | Table | Entries | Duration |
  |---|---|---|---|---|---|
  | 0 | 224-319 | 8 x phase + 216 + facing | `0x32F028`: 1,2,3,4,4,5,6,7,8,9,9,9,10,11,12 | 15 | 1.13 s |
  | 1 | 320-415 | 8 x phase + 312 + facing | `0x32F050`: 1,2,3,4,5,6,7,7,7,8,9,10,11,12 | 14 | 1.05 s |

  M (RVA `0x148C11`/`0x148C3E` and `0x148CE3`/`0x148D10`). This matches the Expansion research's
  table (`RSP\output\color-detail-review\ANIMATION_SMOOTHNESS_AUDIT.md:63-68`).
- **What it shows:** variant 0 is an **overhead chop**: guard at 1, the sword raised overhead over
  2-8, brought over at 9, striking down and forward at 10-11 (the phase-9 hold of three entries sits
  just before the blow), recovery at 12. Variant 1 is a **lunge**: guard at 1, the sword drawn back
  at the hip over 2-5, thrust at 6, the full lunge held at 7 (three entries) through 11, recovery at
  12. I (by eye, facings 1, 3, 5). Phase 1 is the same guard pose in both variants (pixel distance
  0.07, against 0.45-1.15 between neighbouring phases), and phase 12 leads back into 1 with a normal
  step (0.64-0.68). M.
- **Sounds and hit beat**, each on the update the counter advances (M):

  | Beat | Variant 0 | Variant 1 | Evidence |
  |---|---|---|---|
  | Swish (sound 0x91) | counter 4 = phase 4 | counter 4 = phase 5 | RVA `0x148DC9`-`0x148DF3` |
  | Steel clash (0x41 / 0x42), armoured targets only | counter 5 = phase 5; target types 24-28, 55, 73, 75 | counter 5 = phase 6; types 24-28, 73 | RVA `0x148C97`-`0x148CD8`, `0x148D69`-`0x148D95` |
  | Target hit sound (`0x196D30`) | **counter 7 = phase 7** | **counter 6 = phase 7** | RVA `0x148C6F`-`0x148C82`, `0x148D41`-`0x148D54` |

  In variant 0 the stock art's blade reaches the target two to three phases after the sounds (the
  downstroke is at 9-11). In variant 1 phase 7 is the lunge itself. I. The swish and clash counters
  and the target masks agree with `RSP\runtime-research\COMBAT_AUDIO_AUDIT.md:13`.
- **Damage is not tied to the animation:** melee targeting calls the damage routine on every update
  (D195:390, D199:26-52), as for the Pikeman. I for the Swordsman; measured for the Archer carrier.
- **Facing:** the attack direction, +0x2B2 (LOOP:690-691). M.

### Attack a building (state 107)

- Uses the **variant 0 chop, slots 224-319**, with table `0x32F028`, **delay 3** (4 updates per entry,
  60 updates or 1.5 s per blow). M (RVA `0x148870`-`0x1488EB`, DEC:188001-188016).
- Faces the target tile (DEC:188004-188005). M.
- **Hit beat:** the building hit sound (0xA4 or 0xA3) plays when the counter advances to 7 (phase 7);
  the building takes its damage at the end of the pass: 70, or 6 or 10 in special cases (RVA
  `0x14890D`-`0x148967` for the sound, `0x1489C7`-`0x148A49` for the damage; DEC:188017-188060). M.
- **Trigger:** a walking unit that reaches a building target (DEC:187904-187912). I.

### Deaths (states 111-116) and the corpse (state 110)

- **Formulas**, all with **delay 2** and table `0x32D670` (phases 1-23 once, then phase 24 held for 60
  entries: 1.7 s fall, 4.5 s corpse), M:

  | State | Slots | Slot formula | End image, then state 110 | RVA |
  |---|---|---|---|---|
  | 112, 114, 115, 116 | 512-703 | 8 x phase + 504 + facing | slot 696 + facing | `0x14925A`-`0x14925D`, `0x149250` |
  | 113 | 704-895 | 8 x phase + 696 + facing | slot 888 + facing | `0x14920C`-`0x14920F`, `0x149202` |
  | 111 | 896-1087 | 8 x phase + 888 + facing | slot 1080 + facing | `0x14919E`-`0x1491A1`, `0x149177` |

- **Corpse:** phase 24; state 110 fades it out over about 0.8 s (RVA `0x149267`). M.
- **What the blocks show** (I, by eye at facings 3, 5 and 7): all three are the same kind of fall:
  hit, stagger, drop the shield around phase 8, reel, fall face-down by about phase 16. A blood pool
  grows from about phase 20 in **all three** (the Pikeman's clean block has none).
  - **Death A (512-703):** the base fall.
  - **Death B (896-1087):** the same fall with an **arrow** in the body.
  - **Death C (704-895):** the same collapse, but the sword arm swings up while falling.
  A and B overlap with a median alpha overlap of 0.68 (range 0.56-0.77), and A and C with 0.67
  (0.57-0.77), in 39 sampled pairs each. The thin sword and small offsets keep these numbers lower
  than for the Pikeman. M.
- **Facing:** the facing at the moment of death; a melee victim first turns to its attack direction
  (D199:125-133). M.
- **Causes:** the same shared code as the Pikeman (see its cause table): 113 for melee kills by types
  22-25, 27, 28, 73-76, 78, 81-83; 114 for other melee kills, heavy siege hits and projectile types
  0x17/0x21; 111 for other lethal projectiles and the unit-loop fallback; 115 for projectile type 0x16.
  **State 112** (falling off a ladder, set by `FUN_18019AB10`) cannot happen to a Swordsman because
  he cannot climb; it would show death A anyway. M code, I causes.

### States with no art of their own

- **State 0** decides and draws nothing. Unlike the Pikeman it does not set the walk image during a
  fade-in (DEC:187781-187793). M.
- **States 108 and 109** behave as for the Pikeman: 108 freezes the image with mode 0, 109 only fades
  (DEC:188113-188148). M.

### Ladders, moats, run, sit

- **Ladder climb: no.** The class-1 ("LadderClimb") row of the connection-permission table
  (RVA `0x32BDB0`, read by `FUN_180181E00` at RVA `0x181E00`) allows only types 22, 24, 26 and 82
  (Archer, Spearman, Maceman, Bedouin Skirmisher), and the handler has no state-104 branch. M.
- **Dig or fill moat: no.** No 124/125 (or 4/5) branch, and state 0 never issues them. M.
- **Run: no.** Only walk base 1 is ever written. M.
- **Sit or rest: no.** M.
- **Celebrate: yes**, state 3. M.
- **Fall from height: no separate death** (112 shares death A), and no ladder to fall from. M.

## Native frame sizes and pivot

All 1,184 sprites use **64 pixels per unit**, every image is exactly its `m_Rect` size, and every
pivot lands on a whole pixel (1,184 of 1,184). Transparent margins are 0-46 px, median 4-6 px per
side. The pivot is the ground point, as for the Pikeman. M.

Per block, native pixels (M, ASSET). "Top" is the highest pixel at alpha 250 or more above the
pivot; "below" is the lowest pixel of any alpha below it (mostly the baked shadow).

| Block | Slots | Rect height min/median/max | Rect width median/max | Top above pivot median/max | Below pivot max |
|---|---|---|---|---|---|
| Walk | 0-127 | 103 / 118.5 / 156 | 66.5 / 115 | 87 / 105 | 45 |
| Walk `x` | 0x-127x | 102 / 120 / 163 | 67 / 113 | 87 / 104 | 36 |
| Idle | 128-223 | 106 / 143 / 168 | 59.5 / 90 | 109.5 / 119 | 24 |
| Melee, chop | 224-319 | 102 / 133 / 197 | 81.5 / 165 | 96 / 133 | 56 |
| Melee, lunge | 320-415 | 98 / 115 / 153 | 84 / 197 | 79.5 / 111 | 60 |
| Celebrate | 448-511 | 91 / 139 / 170 | 62 / 90 | 100 / 112 | 26 |
| Death A | 512-703 | 69 / 107 / 173 | 106 / 155 | 73 / 114 | 52 |
| Death C | 704-895 | 71 / 116.5 / 172 | 103 / 165 | 79 / 114 | 58 |
| Death B | 896-1087 | 74 / 106 / 175 | 102.5 / 171 | 73 / 112 | 51 |

Size references, M: the **helmet top is 80-87 px above the pivot** at walk phase 0 (sword low), over
all eight facings; the raised sword reaches 119 px in the idle and 133 px in the chop. The lunge
reaches up to 109 px sideways from the pivot, the chop 99 px.

## Render plan for the Varangian

One Varangian atlas replaces all 1,184 Swordsman sprites. Action names are descriptive.

| Native block | Slots | Frames per facing | Facings | Total | Varangian action to fill it |
|---|---|---|---|---|---|
| Walk | 0-127 | 16 | 8 | 128 | Heavy walk with the axe carried; one full stride (two steps) over 0-15, 15 leading into 0. The stock unit swings its weapon once per cycle; an axe on the shoulder is equally valid. |
| Walk `x` | 0x-127x | 16 | 8 | 128 | The same walk halfway between each phase and the next. |
| Idle | 128-223 | 24 | 4 (pairs) | 96 | Standing idle with the axe. The tables ping-pong over 1-24 with long holds at phases 1, 6, 7, 12, 13, 17 and 24, so those should be restful key poses, and every frame must read backwards. |
| (absent) | 416-447 | 0 | - | 0 | Nothing: no native sprite, never requested. |
| Chop | 224-319 | 12 | 8 | 96 | Two-handed overhead axe chop: 1 guard, 2-8 raise, 9 bring over, 10-11 strike, 12 recover. The hit sound comes at phase 7, so consider putting contact at 7-9 instead of the stock 9-11. Also used for attacking buildings. |
| Lunge | 320-415 | 12 | 8 | 96 | Second attack: 1 guard (same pose as the chop's 1), 2-5 wind-up, 6 strike, 7 held longest (the hit beat), 8-11 follow-through, 12 recover. For an axe: a horizontal sweep or a hooking pull; the author's call. |
| Celebrate | 448-511 | 16 | 4 (pairs) | 64 | Axe raised in a cheer. **Decide the layout first** (see the warning under Celebrate): facing-major reproduces the stock turning effect, phase-major (`slot = 448 + 4 x (phase - 1) + pair`) gives a steady 16-phase cheer per facing pair. |
| Death A | 512-703 | 24 | 8 | 192 | Stagger, drop the axe and shield around 8, fall face-down by 16, blood pool from about 20; 24 is the corpse. |
| Death C | 704-895 | 24 | 8 | 192 | Death A with the weapon arm flung up during the fall; can reuse death A if the author accepts less variety. |
| Death B | 896-1087 | 24 | 8 | 192 | Death A plus an arrow in the body from phase 1. |
| **Total** | | | | **1,184** | = 1,056 primary + 128 `x`, as in the native files. |

## Not resolved offline, and the trace that settles it

1. **Walk cadence and stride** in play (+0xF0 path term, speed bonus); nominal is 5 updates per phase.
2. **The celebration layout:** whether a stock Swordsman really spins through four directions while
   cheering, as the formula implies.
3. **The idle table** actually chosen per unit (`unit index AND 3`) and whether the victory cut
   works as read.
4. **Death causes** for a Swordsman victim (111, 113, 114; whether 115 occurs).
5. The primary against `x` on-screen split, and the update rate at the author's usual speed.

The single trace described in the Pikeman doc answers all five if it follows one Swordsman instead
(unit type 27): log state, counter, delay, phase, image, facing and sub-state (+0x37C) every update,
plus every managed `SetBodySprite` name. Scenario: idle 20 s, walk 10 tiles, fight a Swordsman and a
Maceman, attack a wall, win the mission (celebration), and be killed by an archer, a Maceman and a
Swordsman.

## Reproducing these numbers

- **Handler:** vtable entry 27 at RVA `0x321CB0`; disassemble `0x1483F0`-`0x1493DF` with
  `RSP\inspect_native_archer.py`.
- **Tables:** signed bytes at `0x32F0A0`, `0x32F180`, `0x32F220`, `0x32F310` (idle), `0x32F078`
  (celebrate), `0x32F028`, `0x32F050` (melee), `0x32D670` (deaths), each read up to the first value of
  0 or less.
- **Sprites:** `body_swordsman-N` and `-Nx` Sprite objects in the `resources.assets` above, read with
  UnityPy as described in the Pikeman doc.

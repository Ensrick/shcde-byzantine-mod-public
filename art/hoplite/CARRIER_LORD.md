# Lord carrier: animation slot table for the Byzantine Lord

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

The Byzantine Lord (DESIGN.md: "A custom Lord model", plus four AI lords) is drawn over the game's
lord unit. This file records which unit type and sprite file the player's lord uses, what picks
the file, and the lord's full animation table: slots, phases, facings, delays, play order and hit
beats. Format and conventions follow [CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md); read its "How a slot
is chosen" section first, because the index, timing and `x`-frame rules are the same here.

**Status (2026-09-26):** static analysis of the installed game code plus a read-only survey of the
installed sprites. No game was launched and no live trace was run. What needs a live observation
is listed at the end.

**No Firefly data here.** Numbers, addresses and descriptions only. The contact sheets used for
the visual checks contain Firefly pixels and stayed in a local scratch folder.

## Sources and confidence

The keys `RSP\`, DLL, RVA, DEC, LOOP, D195, D196, D199, AC, SEU and ASSET mean the same as in
[CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md#sources-and-confidence) (same DLL SHA-256 `FBCB9319...31E2`,
same `resources.assets` SHA-256 `9567EBDC...730A`). Additions:

| Key | Source |
|---|---|
| LordUpdate | Entry 55 of the unit-update table at RVA `0x321CB0`: RVA `0x15A950`, 0x2AB0 bytes. It has no jump table; it tests the state with a chain of comparisons. Decompiled as `FUN_18015a950`, DEC lines 197405-198695. |
| Spawn | `FUN_1800C23C0` (starts at DEC 111053): creates each player's Lord and Lady and sets the Lord's appearance field. Called per player from `FUN_1800CEF00` (DEC 119856). |
| Options | AC `CrusaderDE\HUD_Options.cs`, `CrusaderDE\IntroSequence.cs`, `ConfigSettings.cs` (the player's lord choice). |

Confidence labels as in the Pikeman file: **M** measured from the DLL bytes or sprite data, **I**
inferred from the code path or by looking at the frames, **G** guessed.

## Which unit type and sprite file the player's lord uses

- **Unit type:** `CHIMP_TYPE_LORD` = 55 (AC `Enums.cs` eChimps). Every lord, the player's and the
  AI lords', is this one type with one handler (LordUpdate). M.
- **Default file:** unit creation copies the GM file from the table at RVA `0x321F80`; entry 55 is
  **100 = `GM_BODY_LORD` = `body_lord`** (`FUN_18019A240`, DEC 233035-233037). M.
- **The appearance switch.** Every update, LordUpdate rewrites the GM file (unit field +0x08) from
  the unit's appearance field +0x430 (DEC 197472-197497, M):

  | +0x430 | GM | Sprite file | Registered at (AC `spriteLoader.cs`) |
  |---|---|---|---|
  | 0 or any other value | 100 (kept from creation) | `body_lord` | 338 |
  | 1 | 205 `GM_BODY_ARABIC_LORD` | `body_saladin` | 374 |
  | 2 | 226 `GM_BODY_BEDOUIN_LORD` | `body_bedouin_lord` | 386 |
  | 3 | 227 `GM_BODY_SCRIBE_LORD` | `body_scribe_lord` | 388 |
  | 4 | 228 `GM_BODY_LORD_FEMALE` | `body_lord_female` | 389 |
  | 5 | 230 `GM_BODY_LORD_BESSY` | `body_bessie` | 390 |
  | 6 | 231 `GM_BODY_ARABIC_LORD_FEMALE` | `body_arab_lord_female` | 391 |
  | 7 | 232 `GM_BODY_BEDOUIN_LORD_FEMALE` | `body_bedouin_lord_female` | 392 |

  GM values: AC `Enums.cs:4227, 4328, 4346-4352`. All eight files take the managed "image - 1"
  route (AC `SpriteMapping.cs:309-465`). M.
- **Who sets +0x430.** The spawn routine writes it when it creates the lord (Spawn, DEC
  111154-111220), M for the code:
  - If global `0x188574B90` is 0 (the single-player path; I), it is set only when game mode
    `0x183665F28` is 2, and then from the local lord type `0x18366A0C8`.
  - Otherwise it comes from `FUN_18001CE40` (DEC 17414). An AI player (`0x188574BCC[player] == -1`)
    gets the lord type stored in its AI character record (offset +8 of the record at
    `0x18404C950 + (id - 1) x 0x5E4`). A human gets the per-player lobby value `0x18366A0CC[player]`.
- **Game mode 2** is set by `DLL_LoadMapToPlay` (through `FUN_18008AE80`) and by
  `DLL_PreInitMap_EcoMap`, `_Invasion`, `_JustBuild`, `_Multiplayer` and `DLL_PreInitTutorial` (through
  `FUN_18008ADC0`) (DEC 77112-77117, 77698, 77791, 77824, 77869, 77929, 81015, 81066). Campaign
  missions set their own mode (DEC 74527). Reading: **custom and multiplayer games show each player's
  chosen lord; campaign lords stay `body_lord`**. I.
- **Where the local choice comes from:** Options sets `ConfigSettings.Settings_LordType` to 0-7 and
  sends it with `EngineInterface.GameAction(LordType = 1059, ...)` (AC `CrusaderDE\HUD_Options.cs:1272-1340`,
  `CrusaderDE\IntroSequence.cs:168-299`, `Enums.cs:4416`); `FUN_18008AE80` copies it into
  `0x18366A0C8` (DEC 81126). Type 3 (scribe) and type 5 (Bessie) fall back to 0 unless unlocked
  (AC `ConfigSettings.cs:3526-3535`). M.

**What this means for the Byzantine Lord.** All eight files share one slot layout (below), so one
Byzantine lord atlas fits under any of them. Two routes, each with its evidence:
- **Replace one stock file.** This reskins every lord that uses that file. Replacing `body_lord`
  would also change every campaign lord and every player who picks type 0. I.
- **Per-player route.** Keep the native appearance value and substitute the Byzantine sprites only
  for the lord unit of the player who chose the Byzantine lord, at `SpriteMapping.SetBodySprite`.
  This is the route the paused Expansion mod used for the Ranger (identity by owner or global id).
  It is the only way to have a ninth appearance: the native switch maps only 1-7 (DEC
  197472-197496) and Options offer only 0-7, so a new appearance number would need a native patch. I.
- **The four Byzantine AI lords** get their appearance from their AI character record, so they need
  the same per-player route (or edited AI records). I.

## Slot layout, shared by all eight files

Each file has 1,680 primary slots (0-1679) and 256 `x` alternates (0x-255x), all present
(ASSET). M. Spot check, I: the same 11 slots (3, 171, 355, 515, 721, 889, 1041, 1203, 1323, 1435,
1563) show the same pose in all eight files, across walk, armed walk, greeting, three melee phases,
death and inspection (88 frames). Weapons differ by file: axe, scimitar or sword.

| Slots | Content | Requested by |
|---|---|---|
| 0-127 (+ 0x-127x) | Walk, weapon sheathed, 16 phases x 8 facings | movement, base 1 |
| 128-255 (+ 128x-255x) | Armed walk, weapon in hand, 16 phases x 8 facings | movement, base 129 |
| 256-639 | Greeting and talking gestures, 48 phases x 8 facings | state 6 |
| 640-1199 | Melee, three chained swings, 70 phases x 8 facings | states 106 and 107 |
| 1200-1215 | Two more melee guard poses (phases 71-72) | **nothing**: tables stop at phase 70. M |
| 1216-1439 | Defeat death, 28 phases x 8 facings | states 111-116 |
| 1440-1679 | Inspection gestures, 30 phases x 8 facings | state 8; state 13 in multiplayer |

Facing order is the usual 0 right-back, 1 right, 2 right-front, 3 front, 4 left-front, 5 left,
6 left-back, 7 back. I (checked by eye on slots 0-7 and 168-175).

## Summary

Slot = image - 1; each table entry shows for delay + 1 updates, 40 per second at default speed.

| State and trigger | Slots | Phases | Facings | Delay (updates per entry) | Play order | Loop | Hit beat | Conf. |
|---|---|---|---|---|---|---|---|---|
| **Walk** (1, 3, 5, 7, 11, 12, 101, 120), when calm | 0-127 + x | 16 (+16 x) | 8 | step-driven, about 3 updates per phase | 0-15, wraps | loop | - | M |
| **Armed walk**, same states when alert | 128-255 + x | 16 (+16 x) | 8 | step-driven | 0-15, wraps | loop | - | M; I trigger |
| **Stand guard** at the keep door (13, single-player path) | 168-175 | 1 | 8 | 2 (3) | armed-walk phase 5, held 8 entries | one-shot | - | M |
| **Greet a unit** (6) | 256-639 | 48 | 8 | 3 (4) | 5 variant tables in turn | loop per visit | - | M |
| **Inspect a building** (8) | 1440-1679 | 30 | 8 | 2 (3) | 1-30 once | one-shot | - | M |
| **Stand guard** (13, other path) | 1440-1679 | 30 | 8 | 2 (3) | 1-30 three times, then phase 1 held 110 entries | one-shot | - | M |
| **Melee** (106) | 640-1199 | 70 | 8 | 1 (2) | swings A, B, C, B in turn | loop | target hit sound at counter 12 | M |
| **Attack a building** (107) | 640-1199 | 70 | 8 | 1 (2) | same | loop | hit sound counter 10, damage at pass end | M |
| **Defeat death** (111-116, any cause) | 1216-1439 | 28 | 8 | 2 (3) | 1-28 once, 28 held 63 entries | one-shot | - | M |
| **Inside the keep** (2) | none | - | - | - | - | - | - | M |

**No celebration, no sit or rest, no run gait, no ladder climbing and no moat digging.** The lord
is not in the ladder permission row (class 1 allows only the Archer, Spearman, Maceman and
Skirmisher; table RVA `0x32BDB0`) and LordUpdate has no state 104, 124 or 125. There is **no
fall-from-height death**: every death state plays the one defeat animation. M.

## State details

### Walk and armed walk

- **Formula:** mode 16 with base `alert + 1`, so slot = 8 x phase + facing (+128 when armed),
  phase 0-15. M (LOOP 1167-1173; the base is written in every walking branch: DEC 197556,
  197575, 197625, 197661, 197779, 197889, 198010).
- **Armed or not:** `alert` is 0x80 in the multiplayer path always, and in the single-player path
  when the owner's enemy-military count at `0x18379CF18` is above 0 or globals
  `0x1837EFA74 + 0x1837EFA78` exceed 2 (DEC 197499-197522). M code; meaning of the two globals
  unverified.
- **Pace:** LordUpdate sets its speed field (+0x348) to 2 in states 1, 5, 7, 101 and 120, to 1
  in state 12, and to `[+0xF6] + 2` (at most 4) in state 3 (DEC 197558, 197579-197582, 197609,
  197757, 197845, 198012). Each step, `FUN_18019B260` copies it into the step field (+0x346) and
  adds an uphill penalty (DEC 233700-233765). Speed 2 gives about 3 updates per walk phase, like
  the Pikeman. I (the uphill terms and the +0xF6 value were not traced).
- **`x` frames** exist for both gaits. 254 of 256 lie between phase p and p + 1, at a median 0.50
  of the pose change (10th-90th percentile 0.42-0.56). M.
- **Which states walk:**
  - 1: go home to the keep door, then enter the keep.
  - 3: walk with the Lady.
  - 5: go to a unit, then greet it.
  - 7: go to a building, then inspect it.
  - 11: patrol a route (`FUN_180197050`).
  - 12: go to the keep door, then stand guard.
  - 101 and 120: player move orders.

  I for the gameplay names; M for the code (DEC lines in the table below).

### Greet a unit (state 6)

- **Formula:** slot = 8 x phase + 248 + facing, phases 1-48, so 256-639; the end-of-pass update
  shows phase 1 (slot 256 + facing). M (RVA `0x15B459`, `0x15B444`; DEC 197717-197729).
- **Delay 3**, 4 updates per entry. M (RVA `0x15B38A`-`0x15B392`).
- **Five variants in turn** (+0x37C counts 0-4, then wraps; DEC 197701-197733). M:

  | Variant | Table | Entries | Duration | Order |
  |---|---|---|---|---|
  | 0 | `0x333830` | 62 | 6.2 s | 1-48, then 1-7, 7-1 |
  | 1 | `0x3338C0` | 100 | 10.0 s | 48-1, then short swings over 1-7 and 1-13 |
  | 2 | `0x333940` | 100 | 10.0 s | 1-48, then 1-13-1, 1-19, then back to 2 in steps of 2 |
  | 3 | `0x3339C0` | 126 | 12.6 s | 1-37-1, then 1-48, then 1, 2, 3, 2, 1 |
  | 4 | `0x333AC0` | 100 | 10.0 s | 1-37-1, 1-13 with a hold at 13, back to 1 |

- **What it shows:** standing gestures while talking, such as hands on the hips, a raised arm and
  arms spread. Phase 1 is the rest pose that every variant returns to. I (by eye).
- **Flow:** after each variant the lord either greets up to three units in a row (back to
  state 5) or goes home (state 1) (DEC 197734-197754). M.

### Inspect a building (state 8) and stand guard (state 13)

- **Inspect:** slot = 8 x phase + 1432 + facing, phases 1-30, so 1440-1679. Table `0x3335B0` plays
  1-30 once (30 entries, 2.25 s); the end-of-pass update shows phase 1. **Delay 2.** M (RVA
  `0x15B6FD`-`0x15B75A`; DEC 197796-197843). On arrival at the building the lord gets a random
  facing (DEC 197789-197792). M. What it shows: hand on hip, a hand to the chin, small head and
  arm movements. I.
- **Stand guard, single-player path:** the lord faces the keep door (`FUN_180197CF0`) and table
  `0x3335E8` holds phase 1 for 8 entries (24 updates). Phase 1 maps to slot **168 + facing, which is
  armed-walk phase 5** (DEC 197903-197946; RVA `0x15BBDE`-`0x15BC60`). M. The code also maps phases
  2-5 to the slots one and two facings either side (a look left and right, I), but this table
  never reaches them. M.
- **Stand guard, other path:** table `0x333610` (200 entries, 15 s) plays the inspection block
  1-30 three times, then holds phase 1 for 110 entries (DEC 197948-197968). M.

### Melee (state 106) and attack a building (state 107)

- **Formula:** slot = 8 x phase + 632 + facing, phases 1-70, so 640-1199. **Delay 1**, 2 updates per
  entry. M (RVA `0x15BF6B`, `0x15D004`; DEC 198086-198088, 198261-198263, 198033, 198238).
- **Four variants in turn** (+0x37C counts 0-3, then wraps; DEC 198093-198096, 198298-198301). M:

  | Variant | Table | Entries | Phases | What it shows (I, by eye) |
  |---|---|---|---|---|
  | 0 | `0x333B38` | 22 | 1-22 | Swing A: crouched guard, overhead raise, heavy chop back to guard |
  | 1 and 3 | `0x333888` | 28 | 22 (held 6), 23-38, 38, 39-41, 43, 47 | Swing B: sweeping blow that turns the lord through a full spin |
  | 2 | `0x333A58` | 23 | 47-56, 58-70 | Swing C: low crouch, raise, diagonal chop |

  The chain is continuous: A ends on 22, where B starts, and B ends on 47, where C starts. Two
  jumps remain: after C comes B again (phase 70 back to 22), and after the second B comes A
  (47 back to 1). One full A-B-C-B cycle is 101 entries, 202 updates, about 5 s. M.
- **Hit beats, melee (106):** a swing sound (`0xE9`) at counter 7; the target's hit sound
  (`FUN_180196D30`) at counter **12**, that is phase 13 in swing A, 29 in B and 60 in C; sound
  `0x41` at counter 10 when the target is another lord. A warning sound plays for the local
  player's lord, at most once every 120 s. M (DEC 198265-198293). HP damage is not tied to the
  animation, as for every melee unit (D195:390). I.
- **Hit beats, building (107):** swing sound at counter 8 and building hit sound (`0xA4`/`0xA3`)
  at counter 10. Damage comes at the end of each pass: 70, or 6 for flagged building types and 10
  on flagged tiles. M (DEC 198035-198122). The lord faces the target tile (DEC 198059-198061). M.
- **Triggers:** 106 from melee targeting (D195:375-384); 107 when a walking lord reaches a
  building target (DEC 198023-198029). M.

### Defeat death (states 111-116) and fade (110)

- **One animation for every cause:** LordUpdate tests only "state is 111-116"
  (`FUN_180199D50`, DEC 198189) and never branches on the cause. M.
- **Formula:** slot = 8 x phase + 1208 + facing, phases 1-28, so 1216-1439. The end image is slot
  1432 + facing (phase 28), then state 110. **Delay 2.** M (RVA `0x15CDCC`-`0x15CE19`; DEC
  198579-198590, 198607-198611).
- **Table `0x32D7D0`**, 91 entries: phases 1-28 once each (84 updates, 2.1 s), then phase 28 held
  for 63 entries (189 updates, 4.7 s). M.
- **What it shows:** the lord drops his weapon (phases 1-8), raises both arms to the sky (9-21),
  then sinks to his knees and slumps forward (22-28). He does not fall flat. I (by eye).
- **Sound:** a speech line at counter 16 for the local player's lord, or for the killer's side
  (DEC 198591-198602). M.
- **Defeat bookkeeping** runs once when the lord dies (score and goods transfer, player-defeated
  handling; DEC 198306-198578). No art is involved. M.
- **State 110** raises the fade by 1 per update to 32 and removes the unit after 33 updates
  (DEC 198193-198237). M.

### States with no art of their own

- **0:** start and fade-in (DEC 197525-197540).
- **2:** inside the keep. No image is written. After 11 updates the lord picks his next outing
  (walk with the Lady, visit a building, greet a unit, patrol, or guard the door) and leaves the
  keep (DEC 198626-198694).
- **108:** freeze (DEC 198177-198182).
- **109:** switches straight to the saved state (DEC 198183-198188).

M for the code, I for the names.

## Native frame sizes and pivot (`body_lord`)

1,936 sprites at **64 pixels per unit**. Each image equals its `m_Rect`, and all 1,936 pivots land
on whole pixels. Transparent margin: median 3-4 px per side, at most 28. M. The pivot is the
unit's ground point and stays fixed while the body moves (lunges, spin, kneeling), as for the
Pikeman. I.

| Block | Slots | Rect height min/median/max | Rect width median/max | Top above pivot median/max | Below pivot max |
|---|---|---|---|---|---|
| Walk | 0-127 | 116 / 127 / 138 | 71.5 / 96 | 98.5 / 104 | 26 |
| Armed walk | 128-255 | 119 / 129.5 / 155 | 76 / 101 | 102 / 110 | 26 |
| Walk `x` | 0x-255x | 116 / 127 / 154 | 72.5 / 98 | 100 / 111 | 34 |
| Greet | 256-639 | 110 / 124 / 147 | 69 / 114 | 96 / 103 | 30 |
| Melee | 640-1199 | 97 / 130 / 170 | 98 / 161 | 93 / 130 | 56 |
| Unrequested | 1200-1215 | 110 / 119 / 135 | 92 / 122 | 88 / 96 | 34 |
| Death | 1216-1439 | 86 / 130 / 182 | 124 / 153 | 95 / 122 | 50 |
| Inspect | 1440-1679 | 110 / 122 / 145 | 71 / 92 | 97 / 104 | 30 |

"Top" is the highest pixel at alpha 250 or more above the pivot; "below" is the lowest pixel of
any alpha below it (mostly the baked shadow). **Size reference:** the helmet top stands 93-101 px
above the pivot in walk phase 0 (facings 0-7), taller than the Pikeman's 84-85 px; the great helm
accounts for part of that. M. The other seven files were checked for layout only, not for size.

## Render plan for the Byzantine Lord

| Native block | Slots | Frames per facing | Facings | Total | Byzantine Lord action to fill it |
|---|---|---|---|---|---|
| Walk | 0-127 | 16 | 8 | 128 | Calm walk, sword sheathed; one full stride over 0-15 |
| Walk `x` | 0x-127x | 16 | 8 | 128 | Halfway poses (p + 0.5) |
| Armed walk | 128-255 | 16 | 8 | 128 | Walk with the weapon in hand. **Phase 5 doubles as the standing guard pose**, so it must read as standing |
| Armed walk `x` | 128x-255x | 16 | 8 | 128 | Halfway poses |
| Greet | 256-639 | 48 | 8 | 384 | Talking and greeting gestures. Phase 1 is the rest pose; tables run 1 to 48, 48 to 1 and short swings from 1, so frames must read both ways |
| Melee | 640-1199 | 70 | 8 | 560 | Three chained swings: A 1-22, B 22-47 (spin), C 47-70; 22 and 47 are shared guard poses |
| Unrequested | 1200-1215 | 2 | 8 | 16 | Never shown; copy the guard pose (phase 70 or 1) to be safe |
| Defeat death | 1216-1439 | 28 | 8 | 224 | Drop the weapon, raise the arms, kneel and slump; phase 28 is held 4.7 s |
| Inspect | 1440-1679 | 30 | 8 | 240 | Inspection gestures (hand on hip, chin); 30 must lead back into 1 (the guard table loops it) |
| **Total** | | | | **1,936** | = 1,680 primary + 256 `x`, as in each native lord file |

- **Not needed** for this carrier: run, celebrate, sit or rest, hit or flinch, ladder climbing,
  moat digging and a fall-from-height death.
- **Out of scope:** the Lady is a separate unit (type 56, `body_lady`) and stays stock unless the
  author asks.

## Not resolved offline, and the trace that settles it

1. **The game-mode gate:** confirm that single-player skirmish and custom maps take the path where
   `0x188574B90` is non-zero (per-player lord types), and whether AI lords in single-player games
   really take the local player's lord type (DEC 111164-111194 would give them that).
2. **Walk pace:** updates per walk phase for each lord state, including the uphill penalty.
3. **Armed walk trigger:** what the globals `0x1837EFA74` and `0x1837EFA78` count.
4. **In and out of the keep:** whether the lord is hidden inside the keep (state 2) and how the
   fade in state 109 looks.
5. **Stock guard pose:** whether players actually see slot 168 + facing as a standing pose.

**One short trace:** a read-only logger (nothing written to game state) records, on every native
update, the player's lord (by global id): state, the saved state at +0x2BE, sub-state +0x37C,
counter, delay, phase, image, mode, base, GM file (+0x08), appearance (+0x430), facing, the speed
fields +0x346 and +0x348, and the fade byte +0x32A. It also records every managed `SetBodySprite`
call for that unit. Scenario:
1. Start a skirmish with one AI.
2. Set the player's lord type to a non-default look before starting.
3. Leave the castle calm for 3 minutes.
4. Order the lord to walk.
5. Let an enemy unit approach.
6. Make the lord fight it.
7. Let the lord die.

Only the author starts the game.

## Reproducing these numbers

- **DLL:** read unit-update entry 55 at RVA `0x321CB0` with `RSP\inspect_native_archer.py`, and read
  the tables listed above as signed bytes up to the first value of 0 or less.
- **Sprites:** read the eight lord files with UnityPy from `resources.assets` (read-only), as
  described in [CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md#reproducing-these-numbers).
- **Keep it read-only:** nothing is written to the game folder, and no Firefly pixels are committed.

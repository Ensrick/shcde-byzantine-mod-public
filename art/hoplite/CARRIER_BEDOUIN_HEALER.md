# Bedouin healer carrier: animation slot table for the Icon Bearer

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

The Icon Bearer runs on the Bedouin healer's game logic (DESIGN.md, "Behaviour bases": "Healer"),
so it must fill the Bedouin healer's sprite slots. This is the military Bedouin healer, chimp type
79 (`CHIMP_TYPE_BEDOUIN_HEALER`), sprite file `body_bedouin_healer`; it is not the European town
healer (type 34, `body_healer`). This file follows the format of
[CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md).

**Status (2026-09-26):** static analysis of the installed game code plus a read-only survey of the
installed sprites. No game was launched and no live trace was run.

**No Firefly data here.** Numbers, addresses and descriptions only. The contact sheets used for
the visual checks contain Firefly pixels and stayed in a local scratch folder.

## Sources and confidence

The source keys (DLL, RVA, DEC, LOOP, AC, SEU, ASSET), the `RSP\` path prefix and the M / I / G
labels are defined in [CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md#sources-and-confidence), and so are the
unit-field offsets. Additions for this unit:

| Key | Source |
|---|---|
| Handler | **Bedouin healer update**, entry 79 of the unit-update table at RVA `0x321CB0`: RVA `0x174100`-`0x174F8B` (0xE8B bytes, SHA-256 `214F5DC0D4BD8B1B2DDB31D34316FCD3814D3A85FF564B01777AF05688212C6F`). State switch: selector bytes RVA `0x174F10`, targets RVA `0x174ED0`, switch at `0x174196`. DEC `FUN_180174100`, lines 210412-210880. |
| Sprites | ASSET `body_bedouin_healer`: **1,856 sprites = 1,600 primary (0-1599, none missing) + 256 `x` (0x-127x and 1472x-1599x)**, all 64 px per unit, pivot on a whole pixel in 1,856 of 1,856. The body file is GM 209 (`GM_BODY_BEDOUIN_HEALER`, AC `Enums.cs:4331`), and the unit-init file table at RVA `0x321F80` gives type 79 exactly that file. M. |

## How a slot is chosen

Items 2-7 of the Pikeman doc's
["How a slot is chosen"](CARRIER_PIKEMAN.md#how-a-slot-is-chosen-every-state) apply unchanged:
- slot = image - 1;
- mode 16 (walk assembler) or mode 0 (image written by the state code);
- facings 0 right-back to 7 back;
- each table entry lasts delay + 1 updates, at 40 updates per second by default;
- the terminal and first-entry effects;
- the `x` midpoint frames.

Specific to this unit:
- **`x` alternates exist for both gaits, walk (0-127) and run (1472-1599).** Every `x` frame lies
  between phase p and p + 1 of the same facing: 128 of 128 in each gait, at a median of 0.49 of the
  pose change (10th-90th percentile 0.45-0.53 for walk, 0.46-0.53 for run). M (pivot-aligned
  pixel comparison).
- **Default speed 1** (speed table RVA `0x3230C0`, entry 79). M.

## Summary

| State and trigger | Slots | Phases | Facings | Delay (updates per entry) | Play order | Loop | Beat | Conf. |
|---|---|---|---|---|---|---|---|---|
| **Run:** 101 on an ordinary move | 1472-1599 + x | 16 (+16 `x`) | 8 | step-driven, about 3 per phase, 2 sub-steps per step | 0 to 15 | loop | - | M slots, I trigger |
| **Walk:** 101 when a walk flag is set, 105, 122 | 0-127 + x | 16 (+16 `x`) | 8 | step-driven, about 2 per phase | 0 to 15 | loop | - | M slots, I trigger |
| **Heal:** 7 | 384-639 | 32 | 8 | 2 (3) | 1 to 32 | loop | +10 HP to the patient **every update** | M |
| **Idle, no enemy near:** 1 | 640-895 | 32 | 8 | 2 (3) | 1 to 32 with holds | loop | - | M |
| **Idle, enemy within 400:** 2 | 640-711 | phases 1-9 | 8 | 2 (3) | 1 to 9 and back | loop | - | M |
| **Death with arrow:** 111 | 896-1087 | 24 | 8 | 2 (3) | 1-23 once, 24 held 60 entries | one-shot | - | M; I cause |
| **Death:** 114, 115, 116 | 1088-1279 | 24 | 8 | 1 (2) | 1-23 twice each, 24 held 30 entries | one-shot | - | M; I causes |
| **Death, doubled over:** 113 | 1280-1471 | 24 | 8 | 1 (2) | as 114 | one-shot | - | M; I cause |
| **Corpse fade:** 110 | keeps phase 24 | - | - | per update | fade 0 to 32 | one-shot | - | M |
| Not requested by any state | 128-383 | 32 | 8 | - | - | - | - | M |

The switch handles only states 0, 1, 2, 7, 101, 104, 105, 108-116 and 122; every other state value
returns without drawing (RVA `0x174196`: default branch `0x174EB1`). M.

**The Bedouin healer has:**
- **no melee** (no 106 or 107);
- **no celebrate** (no state 3 or 7-as-cheer: its state 7 is the heal);
- **no sit or rest**;
- **no dig or fill moat** (no 124 or 125);
- **no ladder climb**, see below;
- **no fall-from-height death**, see state 112 below.

M (switch decode).

## State details

### Run and walk (states 101, 105, 122)

- **Formula:** mode 16, slot = base - 1 + 8 x phase + facing, phase 0-15. The state code writes base
  **0x5C1 (run, slots 1472-1599)** or **1 (walk, slots 0-127)** (RVA `0x17443A`;
  DEC:210651-210674, 210692-210695, 210853-210856). M.
- **Which gait:**
  - An ordinary move in state 101 **runs**, with speed bonus +1.
  - It walks when field +0x2B8 is non-zero, when the tribe flag at `0x187CC6CA2 + tribe x 0x688` is
    set, or when byte +0x408 is set (DEC:210654-210662). The Archer and Skirmisher handlers use the
    same test, and those forks read it as patrol and formation walking.
  - States 105 and 122 always walk (DEC:210692-210695, 210853-210856).

  M for the code; I for the meaning of the flags.
- **Cadence:** a step comes every `speed + bonus + [+0xF0] + 1` updates (LOOP:794-803). The step
  function moves `bonus + 1` sub-steps per step (DEC:219611-219630), and a tile move is 8 sub-steps
  (DEC:219628-219660). With speed 1:
  - **walk:** 2 updates per phase, 1 sub-step per step, 32 updates (0.8 s) and two tile moves per
    16-phase cycle;
  - **run:** 3 updates per phase, 2 sub-steps per step, 48 updates (1.2 s) and four tile moves per
    cycle.

  Both assume a zero +0xF0 path term. M for the formula; I for the cadence in play.
- **Edge case:** when field +0x28A is 71 or more the bonus becomes -1 and the mode 0, which freezes
  the last walk image (DEC:210664-210673). As on the Pikeman, the meaning of +0x28A is unverified.
- **What they show:** a man in a white robe and turban with a shoulder satchel. The walk is a calm
  stride; the run is a longer, more dynamic stride. I (by eye, facing 3).

### Heal (state 7)

- **Formula:** slot = 8 x phase + 376 + facing, so phases 1-32 give 384-639. The end-of-pass update
  shows phase 1 (slot 384 + facing). M (RVA `0x17475C`, `0x174752`; DEC:210539-210548).
- **Delay 2**, 3 updates per entry (RVA `0x17470F`/`0x174716`). Table RVA `0x320B50`: `1-32` in
  order, 96 updates (2.4 s) per cycle. The counter resets while the unit stays in state 7, so the
  gesture loops (DEC:210647-210649). M.
- **What it shows:** both hands rise, palms out (phases 1-8); they stay raised with a slow sway
  (9-24); then they lower (25-32). Phase 32 flows back into phase 1: the difference is 0.06, against
  a median step of 0.21. The gesture does **not** start from the idle pose (difference 0.50), so
  native units pop into and out of it. I by eye; M for the distances.
- **Heal beat: every update, not tied to the animation.** Each update in state 7 (DEC:210549-210640;
  RVA `0x17491A`-`0x174928`):
  - **Patient check:** the patient must still exist (same global id), be below full HP and not be
    dead.
  - **Range:** it must be closer than 32 world units by the game's distance approximation, or share
    the same tower with the healer (building types 74-78, `STRUCT_TOWER1-5`, AC `Enums.cs` eStructs).
  - **One heal per patient per update:** the patient must not have been healed already this update.
    That per-unit flag, +0x458, is cleared for every unit at the start of each update (LOOP:108) and
    set when healed.
  - **Heal:** the patient then gains **+10 HP** and its health-bar blocks update.
  - **Otherwise:** the healer re-targets (`FUN_18018DE10`). A patient at full HP also triggers a
    re-target. With nobody left, the healer returns to state 0.

  M for the code. At 40 updates per second that is 400 HP per second: I.
- **Facing:** every 8th update (the low 3 bits of +0x380 matched against the global tick) the healer
  turns one 45-degree step towards the patient (RVA `0x174A47` calls `0x197A10`; DEC:210643-210646).
  M.
- **Who gets healed** (`FUN_18018DE10`, DEC:225162-225288; list built in `FUN_180181340`,
  DEC:217185-217215). M for the code, I for the gameplay reading:
  - the owner's own living units (allies too when global `0x1887EE318` is set), excluding siege
    engines (types 39-41, 58-61, 77) and units whose field +0x2A0 is 0 (meaning unverified);
  - the nearest within **32**, or 56 or 80 when the tribe setting at `0x187CC6D54 + tribe x 0x688`
    is 1 or 2 (a stance setting; not verified);
  - within a tower, anyone in the same tower.

  A patient beyond 32 but inside the search radius makes the healer run to it (state 101,
  DEC:225274-225284).
- **Trigger:** state 0 runs the patient search first and enters state 7 when it finds someone
  (DEC:210462-210473). Idle states 1 and 2 repeat the search every 9th update (DEC:210515-210528). M.
- **No effect sprite.** `anim_healer` (GM 162, 42 sprites) is not this unit's heal effect: nothing in
  the DLL loads GM 162 as a constant (no immediate store of 0xA2 as a file id, and no unit-init
  entry). By eye, it is the apothecary's workplace animation: a man mixing at a table, with a green
  puff. The only visible heal feedback is the patient's **health bar**. The render record shows it
  for the local player's units healed this update (DEC:237107-237111, `FUN_1801A13C0`). M for the
  absence; I for what `anim_healer` is.

### Idle (states 1 and 2)

- **Formula:** slot = 8 x phase + 632 + facing, phases 1-32, so 640-895, **8 facings** (RVA `0x174ACA`;
  DEC:210513-210514). M.
- **Delay 2**, 3 updates per entry (RVA `0x174A7E`, `0x174B82`). M.
- **Tables:**
  - **State 1, no enemy within 400,** RVA `0x320BC0`, 50 entries (3.75 s): phase 1 held for 9
    entries, 2-8, 9 held for 6, 10-25, 26 held for 6, 27-32. A pass ends at 32 and the next pass
    starts again at 1. The loop closes: 32 to 1 is a difference of 0.08, against a median step of
    0.06.
  - **State 2, enemy within 400,** RVA `0x320B88`, 25 entries (1.9 s): 1-9, 9 held for 4 more,
    8-1, 1 held for 4 more. It only uses phases 1-9.

  M.
- **What it shows:** standing with arms crossed, a slow breathing sway. I (by eye).
- **Trigger:** state 0 picks 1 when field +0x2A2 (distance to the nearest enemy) is over 400, else 2
  (DEC:210474-210483). Each pass returns to state 0 (DEC:210506-210510). M.

### Deaths (states 111-116) and the corpse (110)

| State | Slots | Formula (slot = 8 x phase + base + facing) | Delay | Table | End image | RVA |
|---|---|---|---|---|---|---|
| 111 | 896-1087 | base 888 | 2 | `0x32D670` (83 entries: 1-23 once, 24 held 60) | 1080 + facing, then 110 | `0x174CDE`, `0x174CBA` |
| 113 | 1280-1471 | base 1272 | 1 | `0x32D230` (76 entries: 1-23 twice each, 24 held 30) | 1464 + facing, then 110 | `0x174D61`, `0x174D3D` |
| 114, 115, 116 | 1088-1279 | base 1080 | 1 | `0x32D230` | 1272 + facing, then 110 | `0x174DE4`, `0x174DC0` |

M. Delays: 111 at RVA `0x174C84`; 113 at `0x174D05`; 114-116 at `0x174D88`.

- **Timing:**
  - **111:** the fall takes 69 updates (1.7 s) and the corpse lies for 180 updates (4.5 s).
  - **113-116:** the fall takes 92 updates (2.3 s) and the corpse lies for 60 updates (1.5 s).

  In both cases state 110 then fades the corpse over 33 updates, as on the Pikeman. M.
- **What they show** (I, by eye):
  - **111:** an arrow in the chest from phase 1, then a sideways collapse onto the back.
  - **114-116:** a similar collapse without the arrow.
  - **113:** the man doubles over first. It starts and ends almost exactly like 111 (difference 0.08
    at phase 1 and 0.14 at phase 24) but falls by a different path (0.99 at phase 6).

  All three grow a blood pool from about phase 19-20.
- **Causes:** the same writers as on the Pikeman
  ([CARRIER_PIKEMAN.md, deaths](CARRIER_PIKEMAN.md#deaths-states-111-116-and-the-corpse-state-110)):
  - 111: arrows and other ordinary projectiles;
  - 113: melee by blade and pierce types;
  - 114: other melee and siege hits;
  - 115: projectile type 0x16.

  I for this unit.
- **State 112 is unreachable, and it would show the wrong art.** Its branch (RVA `0x174BB7`;
  DEC:210780-210812) is a byte-for-byte copy of the Archer's fall-off-a-ladder code: same table
  `0x32CBD0`, same bases 0x3CD / 0x3D5 (RVA `0x174C11`/`0x174C16` here, `0x1418C2`/`0x1418C7` in
  the Archer). On the Archer those slots, 984-1047, are the ladder fall. On this unit they fall
  inside death 111 (phases 12-19), with the facing order turned by 180 degrees. M.
  - The only writers of 112 are:
    - the ladder push, which targets Laddermen only (DEC:224223-224256);
    - the vanishing-ladder case in `FUN_18019AB10`.
  - The Bedouin healer cannot climb, so neither can reach it. I.

### States with no art of their own

- **State 0** draws nothing (DEC:210449-210492). It runs the patient search and picks 7, 1 or 2. It
  also handles the fade-in counter, and state 105 when field +0xAC is set. M.
- **State 104 (ladder climb) exists but is unreachable.** It sets mode 0 and base 0x181
  (RVA `0x1745DF`; DEC:210687-210691). `FUN_18019AB10` would then draw slot 376 + 8 x phase + facing
  for climb phases 1-12, which is **heal phases 1-12 (slots 384-479)**. But the ladder permission
  table (class 1, RVA `0x32BDB0`, read by `FUN_180181E00`) does not allow type 79, so the pathfinder
  never routes it up a ladder. M for the table and formula; I that 104 never occurs.
- **State 108** sets mode 0 and base 1 and draws nothing (DEC:210707-210711). **State 109** fades
  and returns to a saved state (DEC:210712-210742). **State 110** fades the corpse
  (DEC:210743-210760). M.
- **Slots 128-383 (32 phases x 8 facings) are never requested.** No state writes base 0x81 and no
  formula reaches them. M. By eye they hold **two high backward kicks** (phases 5-10 and 21-26),
  apparently melee art that this unit's code never uses. I.

## Native frame sizes and pivot

All 1,856 sprites use **64 px per unit** and have their pivot on a whole pixel. The pivot is the
unit's ground point, as on the Pikeman. M.

Per block, in native pixels (M, ASSET). "Top" is the highest pixel at alpha 250 or more above the
pivot; "below" is the lowest pixel of any alpha below it (mostly the baked shadow).

| Block | Slots | Rect height min/median/max | Rect width median/max | Top above pivot median/max | Below pivot max |
|---|---|---|---|---|---|
| Walk | 0-127 | 88 / 98 / 111 | 47 / 72 | 69 / 74 | 28 |
| Walk `x` | 0x-127x | 88 / 98 / 114 | 46 / 69 | 69 / 74 | 23 |
| Not requested | 128-383 | 80 / 93 / 124 | 48 / 112 | 66 / 72 | 34 |
| Heal | 384-639 | 81 / 99 / 117 | 49 / 79 | 70 / 83 | 29 |
| Idle | 640-895 | 83 / 86 / 105 | 31 / 41 | 68 / 71 | 18 |
| Death 111 | 896-1087 | 44 / 71.5 / 109 | 72 / 113 | 38.5 / 72 | 36 |
| Death 114-116 | 1088-1279 | 45 / 69 / 106 | 71 / 122 | 36 / 72 | 36 |
| Death 113 | 1280-1471 | 38 / 72.5 / 106 | 68 / 119 | 40.5 / 72 | 35 |
| Run | 1472-1599 | 79 / 93 / 112 | 58.5 / 85 | 62.5 / 69 | 29 |
| Run `x` | 1472x-1599x | 79 / 93 / 115 | 57.5 / 85 | 62.5 / 69 | 28 |

Size reference: the standing figure's turban top is **65-71 px above the pivot** (idle), against
84-85 px for the Pikeman's helmet top. The native healer is drawn about a fifth shorter. The raised
hands in the heal reach 83 px. M.

## Render plan for the Icon Bearer

| Native block | Slots | Frames per facing | Facings | Total | Icon Bearer action to fill it |
|---|---|---|---|---|---|
| Walk | 0-127 | 16 | 8 | 128 | Walk carrying the icon (patrol and formation moves). |
| Walk `x` | 0x-127x | 16 | 8 | 128 | Midpoints of the walk (p + 0.5). |
| Heal | 384-639 | 32 | 8 | 256 | The blessing: 1-8 raise the icon, 9-24 hold it up with a slow sway, 25-32 lower it; 32 must flow into 1. Frames 1-12 also stand in for the unreachable climb state. |
| Idle | 640-895 | 32 | 8 | 256 | Standing with the icon. State 1 plays 1-32 as a loop, so 32 must flow into 1. State 2 ping-pongs over 1-9, so 1-9 must read well in both directions. |
| Death 111 | 896-1087 | 24 | 8 | 192 | Fall with an arrow in the chest from phase 1, icon dropped; blood pool at the end. |
| Death 114-116 | 1088-1279 | 24 | 8 | 192 | The same kind of fall without the arrow. |
| Death 113 | 1280-1471 | 24 | 8 | 192 | Double over, then fall; it may share its end pose with death 111. |
| Run | 1472-1599 | 16 | 8 | 128 | Run carrying the icon. **This is the gait an ordinary move order shows.** |
| Run `x` | 1472x-1599x | 16 | 8 | 128 | Midpoints of the run. |
| Not requested | 128-383 | 0 (optional) | 8 | 0-256 | Never shown. A copy of the idle loop is a cheap safety net if our runtime ever requests these slots. |
| **Total** | | | | **1,600** | (+256 if 128-383 is filled; the native file has 1,856) |

Unique poses to animate: walk 16 + 16 `x`, run 16 + 16 `x`, the blessing 32, idle 32 and three falls
of 24 (two of them may share an end pose).

**Carrier facts that touch the design** (for the author; not decisions):
- The native heal stays active on this carrier: +10 HP per update to one own unit in range. Unless
  our code switches it off, the Icon Bearer will heal as well as give the planned armour aura.
- The carrier has no melee state, so the Icon Bearer's sword can only be carried, not used, unless
  our code adds fighting.
- It cannot climb ladders or dig moats, and it never celebrates or sits.

## Not resolved offline, and the trace that settles it

1. **Gait choice:** which orders actually walk instead of run (the three walk flags).
2. **Cadence:** real updates per phase and stride length for both gaits.
3. **`x` frames:** how long the primary and `x` frames each stay on screen in both gaits.
4. **Heal in play:**
   - that healing is +10 HP on every update;
   - the 32-unit range and the 56 or 80 search radius, and which unit setting selects it;
   - that only the owner's own units are healed.
5. **Idle:** that state 2's short 1-9 idle really shows when an enemy is within 400.
6. **Death causes:** which cause gives 111, 113 or 114 for this unit.
7. **Never shown:** that 112, 104 and slots 128-383 never appear.

One short author-run trace answers these. Use the per-update capture list of the Pikeman doc, for
one tagged Bedouin healer, plus:
- the patient id (+0x450);
- the patient's HP before and after each update;
- each patient's healed-this-update flag (+0x458).

Scenario: stand idle with and without an enemy in view; heal two wounded units at different
distances, one of them in a tower; order a move and a patrol; be killed by an archer and by a
Maceman.

## Reproducing these numbers

As in the Pikeman doc, using handler RVA `0x174100` (vtable entry 79) and sprite group
`body_bedouin_healer`. Tables are signed bytes read until the first value of 0 or less.

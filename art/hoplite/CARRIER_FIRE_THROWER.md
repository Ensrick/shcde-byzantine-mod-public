# Fire Thrower carrier: animation slot table for the Fire Siphoner

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

The Fire Siphoner runs on the Fire Thrower's game logic (DESIGN.md, "Behaviour bases"). In the code
the Fire Thrower is the Arabian grenadier: chimp type 76 (`CHIMP_TYPE_ARAB_GRENADIER`), sprite
file `body_arab_grenadier`. This file measures its slots the same way as
[CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md): which state shows which slots, in what order, for how
long, and where the hit and the release land.

**Status (2026-09-26):** static analysis of the installed game code plus a read-only survey of the
installed sprites. No game was launched and no live trace was run. Open points are listed in
[Not resolved offline](#not-resolved-offline-and-the-one-trace-that-settles-it).

**No Firefly data here.** Numbers, addresses and descriptions only. The contact sheets used for the
visual checks contain Firefly pixels and stayed in a local scratch folder.

## Sources and confidence

The source keys (DLL, RVA, DEC, LOOP, D195, D196, D199, AC, SEU, ASSET), the confidence labels
(**M** measured, **I** inferred, **G** guessed) and the unit field offsets are defined in
[CARRIER_PIKEMAN.md, "Sources and confidence"](CARRIER_PIKEMAN.md#sources-and-confidence). Paths
starting `RSP\` are in the sibling repository `..\ranger-sprite-prototype\`.

Fire Thrower specifics:

| Item | Value | Evidence |
|---|---|---|
| Update handler | Entry 76 of the unit-update table at RVA `0x321CB0`: RVA `0x170570`-`0x171C48` (0x16D8 bytes, SHA-256 `164466AEC047EAB1BB0932A71BDD5DBA0CBA65CEBE0BFD95C70C683D8545D0D1`) | M (DLL) |
| Decompile | `FUN_180170570`, DEC lines 208568-209258 | M |
| State switch | States 0-123; selector bytes RVA `0x171BCC`, targets RVA `0x171B80`, default `0x171B62` (RVA `0x170617`-`0x17063B`) | M |
| Sprite file | GM 196 `GM_BODY_ARAB_GRENADIER` = `body_arab_grenadier` (AC `spriteLoader.cs:359`); the unit-init GM table at RVA `0x321F80` (one int32 per chimp type) holds 196 at entry 76 | M |
| Speed | 2 in the speed table at RVA `0x3230C0` (entry 76), the same as the Pikeman | M |

Branch RVAs per state (M): 0 `0x17063D`; 2/101/123 `0x1708C9`; 4 `0x170F2C`; 5 `0x1710C6`;
6 `0x1712A2`; 8 `0x17156F`; 11 `0x17163C`; 104 `0x170EE8`; 105 `0x1707B9`; 106 `0x1719DE`;
107 `0x170BDE`; 108 `0x170F0C`; 109 `0x171747`; 110 `0x171AC3`; 111 `0x171843`; 113 `0x1718CC`;
112/114/115/116 `0x171955`; 122 `0x170ADA`. Every other state value, including 3 and 7, returns
without drawing.

## How a slot is chosen

The general rules are the Pikeman's
([CARRIER_PIKEMAN.md, "How a slot is chosen"](CARRIER_PIKEMAN.md#how-a-slot-is-chosen-every-state)):
slot = native image - 1; each table entry lasts delay + 1 updates (40 per second at default
speed); tables end at the first value of 0 or less; facing 0-7 is camera-relative in the order
right-back, right, right-front, front, left-front, left, left-back, back. Differences for this unit:

1. **Sprites:** 1,384 in all, **1,256 primary (0-1255, no gaps) and 128 `x` alternates (0x-127x)**.
   Every primary slot is used by a formula below. M (ASSET enumeration).
2. **`x` frames:** only for the walk. All 128 lie between walk phase p and p + 1 of the same facing,
   at a median 0.49 of the pose change (10th-90th percentile 0.46-0.53). M (pixel comparison,
   pivot-aligned).
3. **Idle tables are picked by the parity of the unit's slot index** (`unit index AND 1`), not by
   field +0x380 as on the Pikeman (DEC:208909-208914, 208944-208949). M.

## Summary

| State and trigger | Slots | Phases | Facings | Delay (updates per entry) | Play order | Loop | Hit or release beat | Conf. |
|---|---|---|---|---|---|---|---|---|
| **Walk:** 2, 101, 123, 105, 122 | 0-127 + 0x-127x | 16 (+16 `x`) | 8 | none; 1 phase per movement step, about 3 updates | 0 to 15, wraps | loop | - | M slots, I cadence |
| **Melee:** 106 | 128-383 | 32 | 8 | 2 (3) | 1 to 32 | loop | hit sound at counter 4 = phase 5 | M |
| **Attack a building:** 107 | 128-383 (the melee block) | 32 | 8 | 3 (4) | 1 to 32 | loop | damage at the end of each pass | M |
| **Throw:** 4, then 5, then 6 | 384-639 | 32 | 8 | 6 (7), 1 (2), 2 (3) | 1-2, then 3-17, then 18-32 and 32 held 18 more | one throw per pass | **pot released at phase 19** | M |
| **Idle, enemies near:** 8 | 640-655 | 16 | 1 (front) | 3 (4) | per slot parity, see below | loop | - | M |
| **Idle, no enemy near:** 11 | 655-679 | 25 (16-40) | 1 (front) | 3 (4) | per slot parity, see below | loop | - | M |
| **Death with arrow:** 111 | 680-871 | 24 | 8 | 2 (3) | 1-23 once, 24 held 60 entries | one-shot | - | M; I causes |
| **Death:** 113 | 872-1063 | 24 | 8 | 2 (3) | as above | one-shot | - | M |
| **Death:** 112, 114, 115, 116 | 1064-1255 | 24 | 8 | 2 (3) | as above | one-shot | - | M; I causes |
| **Corpse fade:** 110 | keeps phase 24 | - | - | per update | fade 0 to 32 | one-shot | - | M |

The Fire Thrower has **no run, no celebrate, no sit, no dig or fill, no working ladder climb, no
separate fall-from-height death and no hit or flinch state**. Its movement states only ever write
walk base 1 (DEC:208658-208659, 208976, 209235); no state 3 or 7 exists in its switch, and its
state 0 has no victory branch (DEC:208612-208654).

## State details

### Walk (states 2, 101, 123, 105 and 122)

- **Formula:** slot = 8 x phase + facing, phase 0-15, so 0-127; mode 16 with base 1
  (DEC:208658-208659; LOOP:1167-1173). M.
- **Cadence:** +1 phase per movement step (LOOP:830-834). Speed 2 gives about 3 updates per phase
  and 48 updates (1.2 s) per 16-phase cycle with no bonus and a zero path term (LOOP:794-803).
  State 105 adds a speed bonus of +1, about 4 updates per phase (DEC:208978). I (not traced).
- **Stride:** phases 0-7 and 8-15 are the two steps of one full stride. I (by eye, facing 1).
- **What it shows:** walking with a round clay pot held low in one hand. I (by eye).
- **Edge case:** when field +0x28A is 71 or more, the speed bonus becomes -1 and the mode 0, which
  freezes the walk image, as on the Pikeman (DEC:208660-208666). M; meaning unverified.
- **Triggers:** 101 is the ordinary move. 123 is an attack-move: on arrival the unit goes to the
  throw (state 4) (DEC:208693-208704). A tribe leader in a moving group checks for targets every
  32 updates and orders its group to attack (DEC:208667-208684). 105 is entered from state 0 when
  field +0xAC is set (DEC:208636-208643); every 40 updates it starts a throw if an enemy is within
  160 and a target is found (DEC:208981-208990). 122 steps to a tile and continues as 101
  (DEC:209232-209255). Reaching a building target switches to 107 (DEC:208712-208715). M for the
  code; gameplay meaning of 105 and 122 unverified.

### Throw (states 4, 5 and 6)

- **Formula (all three states):** slot = 8 x phase + 376 + facing, phases 1-32, so 384-639. M (RVA
  `0x1710B0`, `0x1711BA`, `0x1712DF`; DEC:208724, 208800-208801, 208831).
- **Sequence**, M:

  | State | Delay | Table | Entries | Duration | Order | What it shows (I, by eye) |
  |---|---|---|---|---|---|---|
  | 4 prepare | 6 (7) | `0x3307E0` | 2 | 14 updates | 1, 2 | fighting stance, sword low |
  | 5 aim | 1 (2) | `0x3307F8` | 15 | 30 updates | 3 to 17 | pot raised and drawn back while turning to the target |
  | 6 throw | 2 (3) | `0x330820` | 33 | 99 updates | 18 to 32, then 32 held for 18 more entries | arm swings through, lunge, recovery to the stance |

  One throw takes about **143 updates (3.6 s)**. Phase 32 returns to the phase 1 pose (pixel
  distance 0.05, against a median step of 0.41 in this block), so throws chain cleanly. M.
- **Release:** in state 6, on the update the counter advances to the entry with **phase 19**, the
  unit fires a projectile (RVA `0x171303`-`0x171312` checks phase 0x13 and the advanced flag). That
  is about 47 updates (1.2 s) after the throw starts. The projectile is type **0x22** aimed at a
  unit, or type **0x24** aimed at the ground (RVA `0x17144C`, `0x1714ED`; call `0x1883B0` at
  `0x1714FE`), with sound `0xED` (`0x17150A`). Aim is led ahead of a moving target by
  `FUN_180180590`. M.
- **Range:** at the end of state 4 the unit gives up if the target is more than 11 tiles away (plus
  half a building's size for building targets) (DEC:208754-208768). M.
- **Facing:** state 5 turns to the target unit, building or ground point (DEC:208775-208793);
  state 6 keeps facing it (DEC:208834). M.
- **Ammunition:** none. The unit throws for as long as it has a target in range; after each throw
  it returns to state 0 and starts again (DEC:208894-208897). M.
- **Triggers:** state 0 starts a throw when a target is found (`FUN_18018E9A0`) and no pending order
  prevents it (DEC:208617-208634). M.

### Melee (state 106) and building attack (state 107)

- **Formula:** slot = 8 x phase + 120 + facing, phases 1-32, so 128-383; at the end of a pass the
  image is phase 1 (RVA `0x171A5F`; DEC:209011, 209015). M.
- **Table `0x330730`:** `1` to `32` in order, one table for everything. The variant counter
  (+0x37C) still counts 0, 1, 2 but selects nothing (DEC:209020-209023). M.
- **Melee:** delay 2, 96 updates (2.4 s) per pass (RVA `0x1719E0`-`0x1719E5`). What it shows: a
  curved sword in one hand and the pot in the other; one pass holds a swing across, a forward cut, a
  thrust, an overhead raise and a downward cut, then recovery. Phase 32 flows back into phase 1
  (distance 0.37, against a median step of 0.32). I (by eye), M (distances, facing 1).
- **Hit beat:** the target's hit sound plays when the counter advances to **4**, i.e. **phase 5**
  (RVA `0x171A03`-`0x171A1D` calls `0x196D30`). HP damage lands every update through the shared
  melee routine and is not tied to the animation (D195:390, D199:26-52). M for the sound; I for the
  damage on this unit.
- **Building attack (107):** the same 32 frames with delay 3 (4 updates per entry, 128 updates per
  blow), facing the target tile (DEC:209027-209047). At the end of each pass it damages the
  building by 4 (1 for some building types, 2 on tiles flagged `0x100`) (DEC:209054-209073). There
  is no building-hit sound in this handler. M.

### Idle (state 8 near enemies, state 11 otherwise)

- **Formula:** slot = phase + 639, phases 1-40, so 640-679, **one facing** (front). The end of a
  state 8 pass shows slot 640 (RVA `0x1715F7`, `0x17160C`, `0x1716F6`). M.
- **Delay 3**, 4 updates per entry (RVA `0x171571`/`0x171576`, `0x17163E`/`0x171651`). M.
- **Tables:**

  | State | Slot parity | Table | Entries | Duration | Phases |
  |---|---|---|---|---|---|
  | 8 | even | `0x330780` | 72 | 7.2 s | 1-16, with holds and back-and-forth |
  | 8 | odd | `0x330698` | 31 | 3.1 s | 1 held 7, 2-8, 9 held 10, 10-16 |
  | 11 | even | `0x330860` | 48 | 4.8 s | 16-40 |
  | 11 | odd | `0x3308B0` | 48 | 4.8 s | 16-40 |

  M. The full sequences are in the DLL at those addresses.
- **What it shows:** standing, pot in hand, small weight shifts. Nobody sits: phases 16-40 are a
  second standing loop, not a rest pose. Phase 1, phase 16 and phase 40 are almost the same pose
  (distances 0.048, against a median step of 0.077), so the two loops join at 16 and state 11 loops
  cleanly from 40 back to 16. I (by eye), M (distances).
- **Triggers:** state 0 picks 11 when the nearest enemy is more than 400 away, otherwise 8 when no
  target is found (DEC:208621-208628). State 8 returns to state 0 after each pass
  (DEC:208927-208929); state 11 stays until an enemy comes within 400 or an attack order is pending
  (DEC:208962-208967). M for the code, I for the reading.

### State 104 (ladder climb): present in code, never used

State 104 sets the climb base `0x379` (DEC:208970-208974), which `FUN_18019AB10` would draw as
slots 888-983. Those slots are frames of the 113 death, not climb art. The Fire Thrower is not in
the ladder permission table (class 1: Archer, Spearman, Maceman and Skirmisher only; table RVA
`0x32BDB0`, read by `FUN_180181E00`), so it never enters state 104. M.

### States with no art of their own

State 0 decides and draws nothing, except a fade-in (DEC:208646-208653). 108 freezes the image
(DEC:209116-209120). 109 fades in or out and returns to a saved state after 33 updates
(DEC:209121-209151). 110 fades the corpse and removes the unit (DEC:209152-209171). M.

### Deaths (states 111-116)

- **Formulas**, all with delay 2 (3 updates per entry) and table `0x32D670` (phases 1-23 once,
  then 24 held for 60 entries: a 1.7 s fall and a 4.5 s corpse), M:

  | State | Slots | Slot = 8 x phase + base + facing | End image, then state 110 | RVA |
  |---|---|---|---|---|
  | 111 | 680-871 | base 672 | 864 + facing | `0x1718A5`, `0x171880` |
  | 113 | 872-1063 | base 864 | 1056 + facing | `0x17192E`, `0x171909` |
  | 112, 114, 115, 116 | 1064-1255 | base 1056 | 1248 + facing | `0x1719B7`, `0x171992` |

- **What they show** (I, by eye): in all three the pot drops and rolls away, the man staggers and
  falls face down, and a blood pool spreads from about phase 16-20. **111 has an arrow in the
  body.** 111 and 113 start alike and then diverge (pixel distance 0.07 at phase 1, 0.26-0.40
  later); 112-116 is a third, hunched fall.
- **Causes:** the same shared rules as the Pikeman (CARRIER_PIKEMAN.md, "Which cause picks which
  state"). 113 for melee kills by the listed blade and pierce types, 114 for other melee kills
  and siege rocks, 111 for arrows and as the fallback, 115 for projectile type 0x16. 112 is only
  written for ladder falls, which this unit cannot have. I.

## Projectile and fire

- **What it throws:** neither candidate file. The projectile-type tables set the file and base
  image when the projectile is created (`FUN_1800A1DB0`, DEC:93500-93546). For types 0x22 and 0x24
  the file is **GM 158, `rock_chips`** (AC `spriteLoader.cs:407`, 32 frames, drawn without the
  minus one, `SpriteMapping.cs:472-481`) and the base image is **1** (tables at RVA `0x2DAB60` and
  `0x2DAC30`). M.
- **The image does not change in flight:** the per-type routine for 0x22 and 0x24 (`FUN_18009A8E0`,
  per-type table at RVA `0x2DA9C0`) keeps the image at the base (DEC:89603). Only the Ambusher's
  pot (GM 219) spins through 32 frames (DEC:89595-89600). I.
- **The other two files belong to other units:** `body_missile_firepot` (GM 219) is set only for the
  Bedouin Ambusher (type 0x51, DEC:221674). `body_missile_fire` (GM 145) is the fire-arrow override
  for projectiles flagged at +0xD0, which projectile types 0x5B-0x5E set (spawn function
  `FUN_18009B2B0`, RVA `0x9B3CB`-`0x9B507` and `0x9B81A`-`0x9B826`). M.
- **Fire:** on impact the pot starts a fire through `FUN_18009C450` with kind 2; the Ambusher's pot
  uses kind 3 and sound `0x12F` (DEC:89606-89617). The flames come from the shared fire system, not from this unit's
  sprites. The Fire Thrower never sets itself alight, and there is no effect file of its own. I.
- **For the Fire Siphoner:** a spray needs its own code (DESIGN.md already says so). Stock gives one
  projectile per throw at phase 19. Custom projectile art would need a runtime remap, because
  `rock_chips` is shared.

## Native frame sizes and pivot

All 1,384 sprites use **64 pixels per unit**. Each image is exactly its `m_Rect` size, and the pivot
always lands on a whole pixel (1,384 of 1,384). The transparent margin is 0-51 px, with a median of
3-5 px per side. The pivot convention is the Pikeman's: the ground point, kept fixed while the body
moves off it. M (ASSET).

| Block | Slots | Rect height min/median/max | Rect width median/max | Top above pivot median/max | Below pivot max |
|---|---|---|---|---|---|
| Walk | 0-127 | 88 / 105 / 129 | 50.5 / 93 | 74 / 78 | 26 |
| Walk `x` | 0x-127x | 91 / 103.5 / 129 | 51 / 76 | 74 / 78 | 27 |
| Melee | 128-383 | 82 / 96 / 134 | 61 / 122 | 65 / 90 | 55 |
| Throw | 384-639 | 80 / 100 / 125 | 62 / 110 | 68 / 83 | 34 |
| Idle | 640-679 | 87 / 95 / 110 | 42 / 55 | 74 / 75 | 15 |
| Death 111 | 680-871 | 36 / 88.5 / 128 | 86 / 129 | 59 / 75 | 53 |
| Death 113 | 872-1063 | 39 / 86 / 126 | 85 / 130 | 55.5 / 75 | 44 |
| Death 112-116 | 1064-1255 | 39 / 80 / 123 | 85 / 129 | 49 / 75 | 44 |

"Top" is the highest pixel at alpha 250 or more; "below" is the lowest pixel of any alpha, usually
the baked shadow. M.

Size reference: the helmet top stands **73-76 px above the pivot** (walk phase 0, facings 3-6),
lower than the Pikeman's 84-85 px. M.

## Render plan for the Fire Siphoner

One Fire Siphoner atlas replaces all 1,384 sprites.

| Native block | Slots | Frames per facing | Facings | Total | Fire Siphoner action to fill it |
|---|---|---|---|---|---|
| Walk | 0-127 | 16 | 8 | 128 | Walk carrying the siphon; one full stride over 0-15. |
| Walk `x` | 0x-127x | 16 | 8 | 128 | The same walk halfway between phases. |
| Melee | 128-383 | 32 | 8 | 256 | A close-combat sequence with a sidearm, looping 32 back to 1. The hit sound plays at phase 5, so put the first contact there. Also used for attacking buildings. |
| Throw | 384-639 | 32 | 8 | 256 | The ranged attack: 1-2 ready, 3-17 aim (the unit turns to the target), 18-32 fire and recover, with **the shot leaving at phase 19**. Phase 32 must match phase 1. |
| Idle | 640-679 | 40 | 1 (front) | 40 | Standing idle: 1-16 alert, 16-40 relaxed. 1, 16 and 40 are the same pose. |
| Death 111 | 680-871 | 24 | 8 | 192 | Fall with an arrow in the body; blood pool by 24. |
| Death 113 | 872-1063 | 24 | 8 | 192 | Fall without the arrow; blood pool by 24. |
| Death 112-116 | 1064-1255 | 24 | 8 | 192 | A third fall; blood pool by 24. |
| **Total** | | | | **1,384** | = 1,256 primary + 128 `x`. |

Not needed: run, celebrate, sit, dig or fill, ladder climb, fall from height, hit reaction.

## Not resolved offline, and the one trace that settles it

1. **Projectile look:** whether `rock_chips` frame 1 is really what shows in flight, and whether
   the fire at impact is the shared fire effect.
2. **Throw timing:** the full cycle (about 143 updates), the phase-19 release, re-aiming when a
   target is lost, and the 11-tile range.
3. **Walk:** cadence and stride in play, and how long the normal and `x` frames each stay on
   screen.
4. **Idle switching:** alert and relaxed idle by enemy distance, and which parity table each unit
   gets.
5. **States 105 and 122:** what gameplay puts a unit in them.
6. **Death causes:** which cause gives 111, 113 or 114 for this unit.

A read-only logger for one tagged Fire Thrower would record, **every native update**: state, the
table counter, delay, advanced flag, phase, image, mode, base, facing, walk phase and
`unit index AND 1`. It would also log each projectile it creates (type, GM file and image, every
update until impact, and the fire it starts), every `SetBodySprite` call with its sprite name, and
lethal hits (attacker type, projectile type, resulting state).

Scenario (about 3 minutes; the author runs it):
1. Idle with enemies far away, then near.
2. Walk 10 tiles.
3. Throw at a standing target, a moving target and the ground.
4. Fight in melee, then attack a wall.
5. Be killed three times: by an archer, a Maceman and a Swordsman.

## Reproducing these numbers

- Handler, switch and formulas: `RSP\inspect_native_archer.py` (vtable entry 76) and capstone,
  as in CARRIER_PIKEMAN.md.
- Tables: signed bytes at each RVA above, up to the first value of 0 or less.
- Projectile tables: FUN_1800A1DB0 reads int32 rows at RVA `0x2DAB60` (GM file) and `0x2DAC30`
  (base image), indexed by projectile type.
- Sprites: UnityPy on the `resources.assets` named in CARRIER_PIKEMAN.md, reading every
  `body_arab_grenadier-N` and `-Nx` sprite's `m_Rect`, `m_Pivot` and `m_PixelsToUnits`.
- Everything is read-only: nothing is written to the game folder, and no Firefly pixels are
  committed.

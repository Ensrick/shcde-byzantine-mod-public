# Archer carrier: animation slot table for the Sentinel

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

The Sentinel runs on the Archer's game logic (DESIGN.md, "Behaviour bases"), so it must fill the
Archer's sprite slots exactly. This file lists every state the Archer uses: slots, phases, facings,
timing, play order, the release and hit beats, and triggers. It follows the format and evidence rules
of [CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md) and reuses its conventions: slot = native image - 1,
each table entry lasts delay + 1 updates at about 40 updates a second, and facings 0-7 run right-back,
right, right-front, front, left-front, left, left-back, back.

The paused Expansion mod measured most of the Archer for its Ranger. This file cites that work,
re-checks it against the DLL, and adds what it left open: slots 888-1175, the celebration, the ladder
states, dig and fill, and the unused slots.

**Status (2026-09-26):** static analysis of the installed game code plus a read-only sprite survey.
No game was launched and no new live trace was run. The live traces cited below are the Expansion
mod's.

**No Firefly data here.** Numbers, addresses and descriptions only; the contact sheets stayed in a
local scratch folder.

## Sources and confidence

Keys as in [CARRIER_PIKEMAN.md](CARRIER_PIKEMAN.md#sources-and-confidence) (`RSP\` =
`..\ranger-sprite-prototype\`; DLL SHA-256 `FBCB9319...31E2`; ASSET `resources.assets` SHA-256
`9567EBDC...730A`), plus:

| Key | Source |
|---|---|
| ArcherUpdate | Unit-update table (RVA `0x321CB0`) entry 22: RVA `0x13F540`-`0x141D94` (0x2854 bytes, SHA-256 `A30B704C5877FC39B0A230B50F88E9A9E489ECB693F8D15641C99B361708D1E0`). State switch: selector bytes at `0x141CF4`, targets at `0x141C98`. |
| DEC | ArcherUpdate is `FUN_18013F540`, lines 183329-184555 of the decompile named in the Pikeman doc. `RSP\runtime-research\native-decomp-13f540.txt` is the Expansion mod's copy of the same function. |
| CLIMB | `FUN_18019AB10`, DEC lines 233405-233654: moves and draws a unit on a ladder. `FUN_1801988F0`, DEC from line 231858: starts a climb (state 104 set at line 231928). |
| ASW | `RSP\output\color-detail-review\ANIMATION_SMOOTHNESS_AUDIT.md` |
| NIDF | `RSP\output\art-coverage-research\NATIVE_IDLE_DEATH_FINDINGS.md` |
| CTR | `RSP\output\feedback-coverage\COVERAGE_TIMING_REPORT.md` |
| PNE | `RSP\prepare_native_expansion.py` |
| DPP, ILP | `RSP\scripts\build-draw-pacing-plan.py`, `RSP\scripts\build-idle-loop-plan.py` |

Confidence labels M, I and G mean measured, inferred and guessed, as in the Pikeman doc.

## Differences from the Pikeman's rules

- **Two gaits.** Mode 16 with base 1 is the walk (0-127); base 0x81 is the run (128-255). The run
  adds 1 to the step interval and moves **2 sub-steps per step** instead of 1: the step function
  loops `bonus + 1` times (DEC:219611-219612, 219878-219879). M.
- **A four-facing block.** The celebration uses `facing / 2`, so each of its 4 art facings covers
  two directions. M.
- **Ladder frames are drawn outside the state code.** While climbing, the unit loop calls CLIMB
  instead of the normal step, and CLIMB writes the image itself (LOOP:794, 1112-1113). M.
- **The ladder fall shows the opposite facing** (below). M.
- **Pitch variants for shooting**, chosen by the target finder (below). M.

## Summary

| State and trigger | Slots | Phases | Facings | Delay (updates per entry) | Play order | Loop | Release or hit beat | Conf. |
|---|---|---|---|---|---|---|---|---|
| **Walk:** 2/101/123, 105, 122; approach of 124/125 | 0-127 + 0x-127x | 16 (+16 `x`) | 8 | step-driven, 2 updates per phase | 0 to 15 | loop | - | M; I cadence |
| **Run:** 2/101/123 when not held to a walk | 128-255 + 128x-255x | 16 (+16 `x`) | 8 | step-driven, 3 updates per phase | 0 to 15 | loop | - | M; I conditions |
| **Draw:** 4 | 256-319 | 8 | 8 | 2 (3) | 1 x4, 2 x3, 3-8 x2 each | one-shot, then 5 | - | M |
| **Aim:** 5 (level / up / down) | 320-327 / 448-479 / 544-575 | 1 / 4 / 4 | 8 | 2 (3) | 1 / 1,1,2,2,3,3,4,4 | one-shot, then 6 | - | M |
| **Release:** 6 (level / up / down) | 384-447 / 480-543 / 576-639 | 8 | 8 | 2 (3) | 1, 2 x2, 3 x3, 4 x4, 5 x5, 6, 7, 8 x6 | one-shot, then 0 | arrow leaves at **phase 6** | M |
| **Celebrate:** 7 | art 640-687, **requests 643-690** | 12 | **4** | 2 (3) | ping-pong, 155 entries | loop while it holds | - | M; I trigger |
| **Alert idle:** 8 | 688-703 | 16 | 1 (front) | 5 (6) | ping-pong, 34 or 42 entries | loop | - | M |
| **Rest idle:** 11, sub-state 0x66 | 688-703 | 16 | 1 (front) | 4 (5) | one of 8 tables, 110-118 entries | per-unit length | - | M |
| **Sit, rest, stand:** 11 sub-states 0x65/0x6A/0x6B/0x64 (stand also in 8) | 704-718 | 15 | 1 (front) | 2 (3) | sit 1-11; rest 12-15 loop, then 12 held; stand 11-1 | loop | - | M |
| **Melee:** 106 | 792-887 (phases 7-9 unused) | 12 | 8 | 3 (4) | primary, alternate, primary | loop | hit sound at **counter 4** (phase 5 or 11) | M |
| **Attack a building:** 107 | 792-839 (melee primary) | 6 | 8 | 3 (4) | 1-6-2 | loop | end of each pass | M |
| **Climb ladder:** 104 (drawn by CLIMB) | 888-983 | 12 | 8 | 8 updates per phase | up 1-12, down 12-1, once per rung | loop per rung | - | M |
| **Fall from a ladder:** 112 | 984-1047 | 8 | 8 (shown turned 180 degrees) | 1 (2) | 1-8, then 8 held 120 entries | one-shot | - | M |
| **Dig moat:** 124 (12) | 1048-1175 | 16 | 8 | 3 (4) | 1 to 16 | loop | dig sound at counter 5 | M |
| **Fill moat:** 125 (13) | 1048-1175 | 16 | 8 | 3 (4) | 16 to 1 | loop | dig sound at counter 5 | M |
| **Death, arrow:** 111 | 1176-1367 | 24 | 8 | 2 (3) | 1-23, 24 held 4 entries | one-shot | - | M; I causes |
| **Death, forward fall:** 113 | 1368-1559 | 24 | 8 | 2 (3) | as above | one-shot | - | M |
| **Death, backward fall:** 114, 115, 116 | 1560-1751 | 24 | 8 | 2 (3) | as above | one-shot | - | M; I causes |
| **Corpse fade:** 110 | keeps phase 24 | - | - | per update | fade 0 to 32 | one-shot | - | M |

**Answers:** the Archer **can climb ladders** (it is in the class 1 "LadderClimb" permission row,
RVA `0x32BDB0`, read by `FUN_180181E00`) and **can dig and fill moats**. It has a **run**, a
**celebration**, a **sit-and-rest** and a **fall-from-height death** (off a ladder). It has no hit or
flinch state and no brace. M.

Its switch handles states 0, 2, 4-8, 11-13, 101, 104-116 and 122-125; every other value returns
without drawing (selector `0x141CF4`). M.

## State details

### Walk and run (states 2/101/123, and the movement in 105, 122, 124 and 125)

- **Formula:** mode 16, slot = base - 1 + 8 x phase + facing, phase 0-15 (LOOP:1167-1173). Base 1
  gives the walk, 0-127; base 0x81 gives the run, 128-255. M.
- **Which gait:** state 2/101/123 sets base 0x81 and a +1 speed bonus unless field +0x28A is set, or
  field +0x2B8, a flag of the unit's group, or byte +0x408 is set; then it walks with base 1
  (DEC:183514-183535; run base at RVA `0x13FCFE`, bonus at `0x13FD0A`). States 105, 122, 124 and 125
  always walk (DEC:184236, 184531, 184098, 184166). The gameplay meaning of those fields is
  unverified (the SE community notes also flag +0x28A, +0x2B8 and +0x408 as unnamed:
  `RSP\vendor\runtime-research\Serpens66\BugfixesAndQoL\_inspect\SpeedTestResults.md:491-508`). M for
  the code; I for the reading "run is the default when moving on your own".
- **Cadence:** the Archer's speed-table value is 1 (RVA `0x3230C0` + 22 x 4). The walk steps every
  `1 + 0 + [+0xF0] + 1` = **2 updates per phase** (0.8 s per 16-phase cycle, 2 tile moves). The run
  steps every **3 updates** but moves 2 sub-steps each time, so one run cycle (1.2 s) covers **4 tile
  moves**: the run's stride per phase is twice the walk's. M for the formula; I for the values, as
  the +0xF0 term was not observed.
- **`x` frames:** 0x-255x cover both gaits. Each lies between phase p and p + 1 of the same facing
  (walk: 126 of 128, median 0.50 of the pose change; run: 128 of 128, median 0.49). M.
- Matches ASW:92-94 (walk phase +1 per step; bases 1 and 129 in states 2/101/123) and PNE:32-35.

### Shooting (states 4, 5 and 6)

- **Draw (4):** slot = 8 x phase + 248 + facing, phases 1-8, so 256-319 (RVA `0x1408E2`). Table
  `0x32D298`, 19 entries: `1,1,1,1,2,2,2,3,3,4,4,5,5,6,6,7,7,8,8`. Delay 2. Then state 5. M.
- **Aim (5):** faces the target first (DEC:183623-183655). The pitch comes from field +0x386, which
  the target finder sets: 0 = level; -1 = up when the target stands more than 70 height units higher
  and is closer than 101; +1 = down in the opposite case (DEC:225808-225826, 226199-226214 in
  `FUN_18018E9A0`). M.

  | Pitch | Aim slots | Aim table | Release slots | Evidence |
  |---|---|---|---|---|
  | level | 320-327 (phase 1 only) | `0x32D478`: `1` | 384-447 | RVA `0x140A37`, `0x140BEC` |
  | up | 448-479 | `0x32D840`: `1,1,2,2,3,3,4,4` | 480-543 | RVA `0x140A9C`, `0x140C43` |
  | down | 544-575 | `0x32D748`: `1,1,2,2,3,3,4,4` | 576-639 | RVA `0x140A69`, `0x140C17` |

- **Release (6):** all pitches use table `0x32D860`, 23 entries:
  `1,2,2,3,3,3,4,4,4,4,5,5,5,5,5,6,7,8,8,8,8,8,8`. **The arrow leaves on the update the counter
  reaches phase 6** (entry 15; `cmp [+0x6A0], 6` at RVA `0x140C77`). The bow sound is 5, or 0xAC for a
  fire arrow; a fire source next to the archer (`FUN_1800A0310`) switches to the fire-arrow
  projectile (DEC:183742-183789). M.
- **One shot, level:** 19 + 1 + 15 = 35 entries before the arrow leaves, **105 updates (2.6 s)**,
  then 7 entries of follow-through. DPP:6-21 lists the same 35 entries but prices them at one update
  each (875 ms); at delay 2 each entry lasts 3 updates. M for the tables; I for the total.
- **Live confirmation:** the Expansion traces saw state 4 on 256-319 with phases 1-8, state 5 on
  320-327 with phase 1 and state 6 on 384-447 with phases 1-8 (DPP:15-17). M (live).
- **Loop:** after the release the unit returns to state 0, which starts a new draw while the last
  order is an attack (orders 4, 5, 9 or 34) and a target exists (DEC:183436-183446). If the target
  becomes invalid at phase 6, it goes straight back to aim or to state 0 (DEC:183838-183848). I.
- **Arrows in flight** are drawn by the shared projectile system, not from `body_archer`. The
  projectile files are `body_missile` and `body_missile_2` (AC `spriteLoader.cs:398-399`); which
  frames each arrow type uses was not traced. I.
- **Unused aim frames:** the level aim block has art for phases 2-8 (328-383), but the table only
  requests phase 1. They look like the same held full draw. M (table), I (by eye).

### Celebrate (state 7)

- **Trigger:** state 0 picks state 7 when the owner's value at `0x18379D044` is above 0 and either
  the nearest enemy is over 400 away or that value equals 100000 (DEC:183489-183509). This is the
  same post-victory condition as the Pikeman's state 3. M for the code; I for "after a victory".
- **Formula:** image = `facing / 2 + 0x280 + 4 x phase`, so **slot = 639 + 4 x phase + facing / 2**
  (RVA `0x14113D`-`0x14118C`: the phase is multiplied by 4, the facing is halved). Table `0x32DF00`,
  155 entries, delay 2: `1,1,2,2,3,3`, then 4-12 and back in runs of three, three sweeps, ending
  `...,3,3,2,2,1,1`. The end of a pass shows slot `640 + facing / 2`, 640-643 (DEC:183871-183873:
  image `facing / 2 + 0x281` when the table entry is 0). M.
- **The art and the request are three slots apart.** The art is 12 phases x 4 facings at
  **640-687**, laid out as 640 + 4 x (phase - 1) + f, with f = 0 side, 1 front, 2 other side, 3 back
  (checked by eye). The code requests 643-690. Only f = 3 then lands on its own phase; the other three
  land one phase later and one facing lower, and phase 12 with f = 1-3 lands on 688-690, the first
  alert-idle frames. The Expansion mod found the same offset and left it open (NIDF:11-13). M for
  both ranges; what the game really shows needs a live trace.
- **Facing:** unless global `0x183665F28` equals 3, the unit turns one step per update towards
  building `0x1837EFA9C` (RVA `0x141112` calls `0x197BC0`). A pass ends early if an attack order is
  pending (DEC:183859-183863). M.
- **What it shows:** the archer raises and swings the bow above his head. I (by eye).

### Idle (states 8 and 11)

- **Formula:** slot = phase + 687, phases 1-16, so 688-703, **one facing** (front)
  (RVA `0x1412CC`, `0x141685`). M.
- **Alert idle (8):** used when an enemy is within 400 but there is no target (DEC:183493-183497).
  Delay **5** (RVA `0x1411D0`). The table depends on the unit index parity (RVA `0x14128F`-`0x14129B`):
  even index `0x32D8D0`, 34 entries, `1-16, 16-1, 1, 1`; odd index `0x32D890`, 42 entries,
  `1, 2, 3 (x8), 2, 1, 2-16, 15-1`. One pass, then state 0. M.
- **Rest idle (11, sub-state 0x66):** used when no enemy is within 400 (DEC:183503-183505). Delay
  **4** (RVA `0x14159D`). The table is one of eight, chosen by `unit index AND 7` (jump table
  `0x141D74`; tables `0x32D910`, `0x32D9A0`, `0x32DA50`, `0x32DAE0`, `0x32DBA0`, `0x32DC30`,
  `0x32DCE0`, `0x32DD70`, 110-118 entries). Each holds phase 1 for a long time around a single
  1-16-1 gesture. A new rest starts at entry `unit index AND 15`. It lasts until the counter passes
  `(+0x380 AND 31) x 4 + 2`, a per-unit random length (DEC:184026-184061). Then the unit sits. M.
- **Live trace:** the Expansion trace only ever saw phases 1-15 of this block (ILP:6-9), though
  every table reaches 16. Open.

### Sit, rest and stand (state 11 sub-states; stand also in state 8)

- **Formula:** slot = phase + 703, phases 1-15, so **704-718**, **one facing** (front)
  (RVA `0x141499`, `0x14150F`, `0x141276`). Delay 2. M.

  | Sub-state | Table | Entries | Order |
  |---|---|---|---|
  | 0x65 sit down | `0x32DA28` | 16 | 1-6, then 7-11 two entries each |
  | 0x6A rest A | `0x32DB68` | 32 | 12,12,13,13,14,14,15,15 three times, then 15 held 8 more |
  | 0x6B rest B | `0x32DE20` | 192 | 12 held for all 192 entries (14.4 s) |
  | 0x64 stand up | `0x32DCB8` | 11 | 11 down to 1 |

  M; order of use M (DEC:183960-184023). Matches CTR:9.
- **What it shows:** 704-714 turn and sit on the ground with the bow across the lap; 715-718 are the
  seated loop. I (by eye).
- **Flow:** as for the Pikeman. After the rest idle, an unselected unit on a tile without flag bits
  `0x10000100` sits (sub-state 0x65); rest A and rest B then alternate (DEC:184063-184091). Selecting
  it plays stand up. An enemy within 400 aborts to state 0, and state 8 then plays stand up
  (0x32DCB8) before its own idle (DEC:183913-183921). M.
- Slots **719-720 exist but are never requested**: 719 is another seated frame, 720 a different
  figure. M (tables), I (by eye).

### Melee (state 106)

- **Formula:** slot = 8 x phase + 784 + facing, phases 1-12, so 792-887; the end of a pass shows
  phase 1 (RVA `0x141B83`, `0x141B6D`). **Delay 3** (4 updates per entry). M.
- **Tables:** primary `0x32DFF0`, 12 entries, `1,2,3,4,5,6,6,6,5,4,3,2`; alternate `0x32E038`, 6
  entries, `1,10,11,12,11,10`. The variant counter +0x37C runs 0, 1, 2, 0: **primary, alternate,
  primary**, 30 entries (3.0 s) per cycle (RVA `0x141B41`-`0x141BA9`). Matches ASW:63-70. M.
- **Unused:** phases 7-9 (840-863) are never requested. M.
- **Hit beat:** the target's hit sound (`0x196D30`) plays on the update the counter reaches **4**:
  primary phase 5, alternate phase 11 (RVA `0x141AF3`-`0x141B03`; CTR:33-34). HP damage is applied
  every update and is not tied to the animation
  (`RSP\runtime-research\MELEE_RECOVERY_NATIVE_AUDIT.md:7-9`; measured for the Archer there). M.
- **What it shows:** 1-6 swing the bow as a club; 10-12 a short second blow. I (by eye; ASW:63 calls
  it "punch-style").

### Attack a building (state 107)

Uses the melee primary table `0x32DFF0` (12 entries, delay 3, 48 updates per blow) on slots 792-839,
facing the target tile. Building damage and its sound come at the end of each pass (damage 4, or 1
or 2 for some building and tile types) (DEC:184291-184379). M.

### Climb a ladder (state 104, drawn by CLIMB)

- **Start:** when a path step reaches a ladder connection (class 1), `FUN_1801988F0` saves the state,
  sets **state 104**, turns the unit to the ladder's direction and lowers the height by 40 if the
  unit is going down (DEC:231902-231928). The Archer's state 104 sets mode 0 and **base 0x379**
  (RVA `0x140853`; DEC:184230-184234). M.
- **Drawing:** CLIMB writes `image = base - 8 + 8 x phase + facing` (DEC:233613), so **slot =
  880 + 8 x phase + facing, phases 1-12: 888-983**. M.
- **Timing:** a tick counter (+0x358) counts 0-95 per rung. Phase = table[tick / 8], so each phase
  shows for 8 updates and one 12-phase cycle takes **96 updates (2.4 s) per rung**. Up uses
  `0x32CB88` (`1-12`), down uses `0x32CBA0` (`12-1`). Each rung moves the height 15 units; the climb
  ends when the height reaches the wall top, or after at most 5 rungs, and the saved state resumes
  (DEC:233450-233476, 233613-233631). M for the code; I for the durations.
- **Screen offset:** CLIMB sets a per-facing vertical draw offset that grows with the rung, with a
  separate set of values for the Skirmisher (DEC:233476-233611). The climbing figure is drawn above
  its pivot: its lowest solid pixel is a median 6 px, and up to 24 px, above the ground point. M.
- **What it shows:** hand-over-hand climbing, bow slung across the back. I (by eye).
- **Who may climb:** only the Archer, Spearman, Maceman and Bedouin Skirmisher have the class 1
  permission (table RVA `0x32BDB0`, rows of 90 entries per class). M.

### Fall from a ladder (state 112)

- **Trigger:** if the ladder goes away while the unit is on it, CLIMB sets **state 112**, the dead
  flag and delay 2 (DEC:233424-233447). No other 112 writer applies to the Archer (the ladder-push
  writer `FUN_18018CD10` only affects Laddermen). M.
- **Formula:** delay **1** (RVA `0x13F5AB`/`0x14187B`). Table `0x32CBD0`: `1-8`, then 8 held for 120
  entries (the fall takes 16 updates, the body then lies 6 s). Image = `0x3D5 + 8 x phase + facing`
  for facings 0-3 and `0x3CD + 8 x phase + facing` for 4-7 (RVA `0x1418BF`-`0x1418D6`), so **slot =
  984 + 8 x (phase - 1) + (facing + 4) mod 8: 984-1047**. The fall is shown **turned 180 degrees**
  from the climbing direction: a unit that climbed facing the wall falls towards the viewer. After
  entry 3 the height drops by `counter - 3` per update (DEC:184475-184483). At the end it goes to
  state 110 with the last image. M.
- **What it shows:** falling backwards off the ladder, tumbling, and lying still; no blood. I (by eye).

### Dig moat (124) and fill moat (125)

- **Formula:** slot = 8 x phase + 1040 + facing, phases 1-16, so **1048-1175**; the end of a pass
  shows phase 1 (RVA `0x140534`, `0x140524`; fill `0x140782`, `0x140771`). Delay 3, 64 updates
  (1.6 s) per pass. M.
- **Tables:** dig `0x32EF78`, `1-16`; fill `0x32EFA0`, `16-1`. M.
- **Beats:** the dig sound 0x45 plays when the counter reaches 5 (phase 6 digging, phase 11
  filling; RVA `0x1404AF`, `0x1406FB`); one unit of moat work at the end of each pass
  (DEC:184152, 184208). M.
- **What it shows:** a shovel dig with the bow slung on the back: 1 stand, 2-10 dig, 11-13 lift,
  14-15 throw (clods in 15), 16 back to standing. I (by eye).
- **Triggers:** last order 6 (dig) or 7 (fill) in state 0 (DEC:183412-183488); states 12 and 13 are
  rewritten as 124 and 125. M.

### Deaths (111, 113, 114-116) and the corpse (110)

| State | Slots | Image formula | End slot | RVA |
|---|---|---|---|---|
| 111 | 1176-1367 | slot = 8 x phase + 1168 + facing | 1360 + facing | `0x141990`, `0x14196C` |
| 113 | 1368-1559 | 8 x phase + 1360 + facing | 1552 + facing | `0x141A19`, `0x1419F5` |
| 114, 115, 116 | 1560-1751 | 8 x phase + 1552 + facing | 1744 + facing | `0x141AA2`, `0x141A7E` |

- All use delay 2 and table `0x32D1F8`, 27 entries: phases 1-23 once, then **24 held for 4
  entries**. The whole death takes 81 updates (2.0 s), then state 110 fades the corpse over about 33
  updates (DEC:184416-184434). Matches NIDF:7 and ASW:102-106. M.
- **What they show:** 111 has an arrow in the chest from phase 1; 113 bends and falls forward;
  114-116 stagger and fall backwards. All three end in a blood pool. I (by eye).
- **Causes:** the same writers as for the Pikeman (CARRIER_PIKEMAN.md, "Which cause picks which
  state"): 111 for lethal arrows and the loop's fallback, 113 for lethal melee by the listed blade and
  missile types, 114 for other melee and for siege projectiles, 115 for projectile type 0x16. M for
  the code, I for the causes.

### States with no art of their own

State 0 decides (DEC:183387-183510). States 105 and 122 walk (above). State 108 sets mode 0 and base
1 and draws nothing; CLIMB turns it into death 114 if its connection (types 3-7) disappears
(DEC:184380-184384, 233636-233643). State 109 fades in or out without changing the image
(DEC:184385-184415). M.

## Slots that exist but are never requested, and slots that are absent

| Slots | Status | What it is |
|---|---|---|
| 328-383 | present, never requested | aim phases 2-8 (the table only uses phase 1) |
| 719-720 | present, never requested | a 16th seated frame and a stray figure |
| **721-768** | **absent** | nothing requests them |
| 769-791 | present, never requested | a different figure's shoot-and-fall sequence, one facing |
| 840-863 | present, never requested | melee phases 7-9 |

The file holds **1,704 primary sprites (0-720, 769-1751) and 256 `x` (0x-255x), 1,960 in all**;
**1,599** primaries are requested by the code above. M. (Slots 640-642, celebrate phase 1 at facings 0-2
in the stock layout, are requested: the end of each celebrate pass shows `640 + facing / 2`,
DEC:183873. An earlier version of this table listed them as never requested.)

## Native frame sizes and pivot

All 1,960 sprites use 64 pixels per unit, and every pivot lands on a whole pixel. The pivot is the
ground point, and it stays there in the climbing, falling and seated frames. M.

| Block | Slots | Rect height min/median/max | Rect width median/max | Top above pivot median/max | Below pivot max |
|---|---|---|---|---|---|
| Walk | 0-127 | 104 / 118 / 149 | 52 / 74 | 94 / 105 | 23 |
| Run | 128-255 | 108 / 122.5 / 142 | 57.5 / 79 | 94 / 100 | 20 |
| Draw | 256-319 | 89 / 135 / 169 | 64 / 122 | 104 / 131 | 40 |
| Aim, level | 320-327 | 126 / 138 / 163 | 82 / 109 | 104 / 113 | 38 |
| Release, level | 384-447 | 98 / 133 / 168 | 67.5 / 117 | 99 / 126 | 41 |
| Aim, up | 448-479 | 123 / 138.5 / 174 | 78.5 / 119 | 107.5 / 118 | 39 |
| Release, up | 480-543 | 102 / 127 / 166 | 64 / 139 | 98.5 / 126 | 30 |
| Aim, down | 544-575 | 112 / 135.5 / 166 | 80 / 119 | 102.5 / 115 | 51 |
| Release, down | 576-639 | 100 / 120.5 / 145 | 65 / 117 | 89 / 123 | 35 |
| Celebrate | 640-687 | 80 / 105.5 / 149 | 81 / 132 | 70.5 / 110 | 36 |
| Idle | 688-703 | 103 / 110.5 / 120 | 44.5 / 65 | 68 / 70 | 39 |
| Sit and rest | 704-718 | 69 / 83 / 138 | 85 / 129 | 41 / 88 | 35 |
| Melee | 792-887 | 83 / 105.5 / 141 | 76.5 / 148 | 76 / 94 | 32 |
| Climb | 888-983 | 65 / 94 / 126 | 81 / 151 | 83 / 105 | 23 |
| Ladder fall | 984-1047 | 41 / 80 / 131 | 92 / 123 | 46.5 / 102 | 69 |
| Dig and fill | 1048-1175 | 68 / 96 / 139 | 85.5 / 152 | 66 / 97 | 35 |
| Death 111 | 1176-1367 | 50 / 110 / 147 | 73 / 131 | 76 / 113 | 47 |
| Death 113 | 1368-1559 | 40 / 104.5 / 153 | 65 / 131 | 73 / 107 | 47 |
| Death 114-116 | 1560-1751 | 48 / 108 / 151 | 78.5 / 150 | 75 / 106 | 44 |

"Top" is the highest pixel at alpha 250 or more; "below" the lowest pixel of any alpha, usually the
shadow. In the idle frames, where the bow is held low, the head top is 66-70 px above the pivot. M.

## Render plan for the Sentinel

| Native block | Slots | Frames per facing | Facings | Sentinel action to fill it |
|---|---|---|---|---|
| Walk + `x` | 0-127, 0x-127x | 16 + 16 | 8 | Walk, bow carried; one full stride per cycle; `x` = halfway poses. |
| Run + `x` | 128-255, 128x-255x | 16 + 16 | 8 | Run; stride twice the walk's per phase. |
| Draw | 256-319 | 8 | 8 | Take an arrow and draw; DPP:31-40 shows how the Ranger spread the pull over these slots. |
| Aim, level | 320-327 (+328-383) | 1 (+7 unused) | 8 | Full draw held; fill the unused 7 with the same pose. |
| Release, level | 384-447 | 8 | 8 | 1-5 still drawn, **6 = loose**, 7-8 follow-through. |
| Aim and release, up | 448-479, 480-543 | 4 + 8 | 8 | The same, aimed up at wall height. |
| Aim and release, down | 544-575, 576-639 | 4 + 8 | 8 | The same, aimed down. |
| Celebrate | 640-687 | 12 | **4** | A cheer with the bow or axe raised; phases must read in both directions. Mind the +3 request offset. |
| Idle | 688-703 | 16 | 1 (front) | Standing idle; played as a ping-pong and from a held phase 1. |
| Sit and rest | 704-718 (+719-720) | 15 | 1 (front) | Sit 1-11 (also played 11-1 to stand); seated loop 12-15; phase 12 is the long hold. |
| Melee | 792-887 | 12 (9 used) | 8 | Hand-axe blow: primary 1-6 (5 = the hit), second blow 10-12 (11 = the hit), phase 1 = guard. Fill 7-9 with in-betweens. |
| Climb | 888-983 | 12 | 8 | Hand-over-hand ladder climb, bow and axe stowed; also played 12-1 going down; loops each rung. |
| Ladder fall | 984-1047 | 8 | 8 | Fall backwards off the ladder and land; author each facing as its own view (the game shows it turned 180 degrees). |
| Dig and fill | 1048-1175 | 16 | 8 | Shovel dig loop, bow and axe slung; played backwards to fill. |
| Death, arrow | 1176-1367 | 24 | 8 | Hit by an arrow, collapse, blood pool at 24. |
| Death, forward | 1368-1559 | 24 | 8 | Fall forward, blood pool at 24. |
| Death, backward | 1560-1751 | 24 | 8 | Stagger and fall backwards, blood pool at 24. |

To mirror the native file, fill every present slot (1,704 primaries plus 256 `x`). The unrequested
slots in the previous section can repeat neighbouring poses. 721-768 stay empty.

## Not resolved offline

1. **Celebrate offset:** what the game shows for requests 643-690 against the art at 640-687.
2. **Idle phase 16:** the Expansion trace saw phases 1-15 only (ILP:6-9).
3. **Walk or run:** which gameplay conditions pick each gait, and the real cadence (+0xF0 term).
4. **Climb:** the real time per rung and the vertical offsets; whether 12-1 going down looks right.
5. **Ladder fall:** that the 180-degree turn is what the game shows.
6. **Rest B:** the 14.4 s hold on phase 12.
7. **Death causes:** as for the Pikeman.

One short trace answers all of them with the Pikeman doc's capture list, plus field +0x386 (pitch),
+0x358 and +0x360 (climb tick and rung) and +0x35A (climb direction). Scenario: idle unselected until
it sits, select it, move it both when grouped and alone, shoot up and down at a wall, climb a ladder
up and down, have a ladder pushed away mid-climb, dig and fill, win a mission, and be killed by an
archer and a Maceman.

## Reproducing

As in CARRIER_PIKEMAN.md: disassemble unit-update entry 22 with `RSP\inspect_native_archer.py`, read
the tables at the listed RVAs up to the first value of 0 or less, read the class 1 permission row at
`0x32BDB0` (90 entries per class row), and list `body_archer-N` / `body_archer-Nx` sprites with
UnityPy.

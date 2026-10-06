# Varangian animation checklists

Updated 2026-10-05 by Claude Code (Opus 5.5). The Varangian has three animated variants, each with
its own checklist:

- [Danish greataxe, shield on the back](CHECKLIST_DANISH_AXE.md)
- [Sword and round shield](CHECKLIST_SWORD_SHIELD.md)
- [One-handed axe and round shield](CHECKLIST_ONE_HAND_AXE.md)

Scope (author, 2026-10-05): every variant needs every animation the game's Swordsman has, at
least at the Swordsman's fidelity, **plus ladder climbing**, and **no moat digging**. Voices and
sounds are tracked elsewhere (ISSUES.md A-01, A-02, R-01); these lists are animation only.

## Required set, the same for all three variants

Native slots and timings are from [../hoplite/CARRIER_SWORDSMAN.md](../hoplite/CARRIER_SWORDSMAN.md)
(the carrier all three variants use). The two ladder rows have no Swordsman block; their minimum
is taken from the native climbers in [../hoplite/CARRIER_SKIRMISHER.md](../hoplite/CARRIER_SKIRMISHER.md).

| # | Animation | Native slots | Minimum fidelity (Swordsman or native climber) |
|---|---|---|---|
| 1 | Walk | 0-127 + 128 halfway frames | 16 phases + 16 halfway poses, 8 facings, one stride per 2.0 s cycle |
| 2 | Idle | 128-223 | 24 phases, 4 facing pairs, ping-pong with long holds |
| 3 | Melee 1, overhead chop (also used to attack buildings) | 224-319 | 12 phases, 8 facings, hit on phase 7 |
| 4 | Melee 2, a second distinct attack (the Swordsman's is a lunge) | 320-415 | 12 phases, 8 facings, hit on phase 7; must differ from melee 1 |
| 5 | Celebrate | 448-511 | 16 phases, 4 facing pairs |
| 6 | Death A: mace kills, heavy siege hits, some projectiles (states 112, 114-116) | 512-703 | 24 phases, 8 facings; 1-23 play once (about 1.7 s), 24 held |
| 7 | Death C: melee kills by most unit types (state 113) | 704-895 | 24 phases, 8 facings |
| 8 | Death B: arrows and other lethal projectiles (state 111) | 896-1087 | 24 phases, 8 facings; the native block shows an arrow in the body |
| 9 | Ladder climb (Varangian addition) | new block | 12 phases, 8 facings; up plays 1-12, down 12-1; body rises each cycle |
| 10 | Fall from a ladder (Varangian addition) | new block | 8 phases, 8 facings; 1-7 once, 8 held. On the Swordsman carrier this state (112) plays death A today |

The native Swordsman shows the same face-down fall in all three death blocks (B adds an arrow, C
swings the sword arm up), so the Varangian may reuse one fall across blocks where you choose.

Not required: moat dig/fill. Corpse fade is the engine holding the last death frame.

Ladder climbing also needs runtime work that is not art: the Swordsman is not one of the unit
types allowed on ladders and has no climb state, so exact-tagged Varangians need their own route
(the Hoplite's is the precedent: ISSUES.md H-06 and the Hoplite ladder entries in DESIGN.md:
a ladder leaning about 30 degrees, visible ascent every cycle, no ground shadow while climbing,
sideways alignment to the ladder).

## How to read the per-variant lists

- **In game now**: what the installed atlas shows (runtime/units/installed.json, ByzantineUnits
  0.1.45). All three variants have all 8 native blocks filled, but with the older B3 placeholder
  art (9830db3 gear, 2026-09-27), not the current-model motions under review.
- **Current-model 3D review**: the newest review of that animation on the current model, its
  state word (CONVENTIONS.md section 3) and the author's words where recorded.
- **Verified in game**: the author's box. An animation is complete only when this is checked.

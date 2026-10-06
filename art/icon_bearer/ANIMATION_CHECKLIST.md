# Icon Bearer animation checklist

Carrier: Bedouin healer ([slot table](../hoplite/CARRIER_BEDOUIN_HEALER.md)). Current outfit: helmet 10, gold lamellar,
team sleeves, the R85W cape and the R84D banners. [Machine-readable](ANIMATION_CHECKLIST.json); per-action history in
[APPROVALS.md](APPROVALS.md). Updated 2026-10-06.

**Next: re-simulate the current cape and banners on the approved thrust, then one frozen sprite export.**

| Animation | Carrier slots | Status | Version / evidence | Author |
|---|---|---|---|---|
| Idle (relaxed state 1, alert state 2 = phases 1-9) | 640-895 | Author-approved in 3D | R89 [idle_r89](review/idle_r89/README.md) | "Good, let's get the death's done" |
| Walk: raised standard, drawn sword | 0-127 + x | Author-approved in 3D | R86 [walk_r86](review/walk_r86/README.md) | "Excellent, next!" |
| Run: sprint, forward lean, standard tipped forward | 1472-1599 + x | Author-approved in 3D | R88 [run_r87](review/run_r87/README.md) | "Excellent! Next?" |
| Attack 1: stepping thrust | none on the healer (runtime route) | Motion author-approved; **cape and banners not yet on the current recipe** | R61 [stab_r61](review/stab_r61/README.md) | "That's good, now a horizontal swing." |
| Attack 2: horizontal cut | none on the healer (runtime route) | Author-approved in 3D | R82 + R84D + R85W [free_cape_r85](review/free_cape_r85/README.md) | "That'll do"; "Excellent! Next"; "this actually looks good" |
| Arrow death | 896-1087 (111) | Author-approved in 3D | R90 [deaths_r90](review/deaths_r90/README.md) | "The ranged death is fine" |
| Melee death (also doubled-over 113) | 1088-1279 (114-116), 1280-1471 (113) | Author-approved in 3D | R91 [deaths_r90](review/deaths_r90/README.md) | "Excellent!" |
| Heal / blessing | 384-639 (state 7) | Not needed | | "He has an aura he's not healing like the healer" |
| Third attack | | Not needed | | "Two attacks will be enough" |
| Fire death | | Shared by all units | | |

Not on the healer carrier: celebrate, sit/rest, dig/fill moat, ladder climb, fall from height.

Open beyond the art (ISSUES.md I-03 to I-06): the healer has no melee states, so the two attacks need a runtime route;
the runtime must keep him out of the heal state (or map its slots to the idle); the run's 4.1 m stride vs game travel
(as the Hoplite); one frozen sprite export after the thrust's cloth. No sprites, atlas or installs have been made from
these 3D approvals yet.

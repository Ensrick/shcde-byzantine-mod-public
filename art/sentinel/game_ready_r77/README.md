# Sentinel R77 approved chaining installation

The author approved the R76 two-shot level preview on 2026-10-08:
"Ok good, let's get it in-game". Its frozen source commit is
2eb16b7d655828a81a6a117dec8427b2aeeb2847. R27/R31 historical action approvals
remain separate. This export applies the same planted ready-reload recipe to
the previously approved upward/downward actions; those derivatives require
their own export checks and author acceptance in game.

Export retains the current equipment, seven shield patterns, eight facings,
production 64 samples, 85% sprite scale and original native projectile clock.
Each height has 57 draw poses, one aim pose and 69 release poses at 40 Hz.
The arrow still leaves at release update 45. Combat ready is a separate state;
ordinary alert and relaxed idle use the original eight-second actions, sampled
64 times, with all facings. Unchanged staged R72 accelerated melee is included.

The runtime must preserve ready between shots only while the exact live
Sentinel has a living ranged target and uses a native stationary ranged/idle
owner. Movement, melee, death, cheers, identity reuse, load/tick rewind and
missing banks reset or fall back. Native AI/counters/damage/audio are untouched.

Build from the actual installed committed-source snapshot, with only this
committed cosmetic route delta layered over it. Preserve unrelated compiled
methods, plugin files and configuration; retain an exact rollback. No game
launch or desktop control. Installation and in-game author acceptance are
separate stages; acceptance remains pending.

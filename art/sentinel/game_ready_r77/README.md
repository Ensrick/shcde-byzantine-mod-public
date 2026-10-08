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

Version 0.1.57 was built over actual installed 0.1.56, rebuilt against the
complete official SE 2.14 bundle. Nine complete owner-word reads, three low-word
reads and four byte-owner reads retain their native offset/value semantics.
The compiled comparison separately reports 818 exact preserved methods,
12 narrowly audited compatibility methods and three Sentinel epoch additions.
One existing bounded diagnostic now formats the complete owner word. No Fire
Siphoner gameplay correction or dependency runtime activation is claimed.
See ENGINEERING_AUDIT.md for that compatibility boundary and remaining live QA.

Full export can run disjoint pattern queues concurrently. After pausing the
owned original scheduler and allowing its children to finish, the remaining
queues own 3/4/5 and 7/6 respectively; neither writes the other's output folders.
The final packer still requires all 77 complete groups and every finished crop.

The finished atlas contains 62,832 entries, with 28,504 new dense entries.
Every new crop/mask round-trips exactly; all legacy rows and pages are preserved.
Exact pixel deduplication shares 5,978 new entries without dropping their slots
or pivots. The added decoded RGBA color/mask pages sum to 1.139 GiB; the complete
Sentinel atlas sums to 2.688 GiB. These are texture-page byte sums, not measured
Unity/GPU memory. Loading and performance remain part of the author's live QA.
See pack_audit.json and visual_review.json for exact inspection coverage.

The first pre-install dry run refused a concurrent bootstrap change before game
writes. The refreshed candidate uses the already installed full official
BepInEx 5.4.23.5 distribution and rechecks every executable bundle member.
It does not update dependencies. Whole-install ABI/native-site checks run before
and after the copy; the write phase holds the shared lock and records its journal.
The earlier BepInEx 5.4.23.4 build remains an uninstalled checkpoint.

Installed for author review on 2026-10-08 from d270e0d7, DLL SHA-256
887916911C05929675F862448EAD6A949C80DBCEB742CB777193DE4FA6A9E8EC.
All 407 staged and 407 installed production checks pass. Whole-install AbiCheck
passes for 23 assemblies with five existing shared-native-site warnings; those
warnings and the inherited Fire Siphoner incident remain separate live concerns.
The install journal and rollback are recorded in install_receipt.json. Chained
shots, idle, movement/exits, both axe swings, loading/performance and the exact
installed appearance still need the author's game verdict. Dig/fill is a placeholder.

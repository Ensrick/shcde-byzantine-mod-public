### Hoplite three attacks approved for native playback — 2026-10-02

Author: "Ok, we'll call that good make sure they're smooth and fast in-game to
fit the attack window." APPROVED all three R2 attacks shown in review commit
66776ece, source 65ebf399. Export/install deeper underarm, higher and overhand
single-strike motions for all fourteen shield/beard appearances. Timing may be
compressed to native windows; preserve the look and unrelated approvals.

Native melee remains four passes: low / high / low / overhand, durations
21 / 45 / 21 / 45 updates (0.525 / 1.125 seconds at 40 Hz). Full extension
must align with native counter 3. Add intermediate sprite poses driven by the
native current-minus-last clock; do not alter native state, delay, counters,
targets, damage or audio cadence. State 107 uses the low level-aim thrust in
its native 28-update pass; its building damage/sound still occur at pass end.
Recipes and installation receipts: `art/hoplite/attacks_game_ready_r2/`.

The approved source has three styles and three aims, with sampled preservation
and contact checks. Game-scale smoothness and live interrupted-action behavior
remain author QA after installation. The game is not launched by this work.

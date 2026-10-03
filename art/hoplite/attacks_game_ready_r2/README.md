# Approved three stabs: native attack-window export

Author approved review commit 66776ece / source 65ebf399 and requested smooth,
fast playback inside the game attack window. `inputs.json` freezes the nine
approved aimed motions and all seven shield / two beard scenes. The established
production Cycles appearance renderer exports 32 poses per style/aim/direction,
64 samples, original fingers, helmet/buckle metal and shield team masks.

The private `body_pikeman_attack` track has 2,304 slots per appearance. Source
extension is pose 9; preparation and recovery retain their approved trajectories.
`check_transitions.py` verifies that all twelve native style/aim transitions
share the same exported guard pose, without a rotation or translation jump.
Runtime reads native counter and current-minus-last clock, drawing intermediate
poses without changing AI, counters, delay, targets or damage. Four native passes
select low / high / low / overhand, preserving 21 / 45 / 21 / 45 engine updates
(0.525 / 1.125 s at 40 Hz). All reach pose 9 on counter 3 and guard pose 31 by
the last update. Speed and pause follow the engine clock. Short preparation draws
one pose per update; long recovery draws about 25 unique poses per second.

State 107 draws the low level-aim stab over its existing 28 updates. Its native
building hit/damage remains at pass end; unlike melee, it is not moved to the
visible extension. Existing spear audio already plays one of 16 shuffled impacts
on Pikeman counter 3, so the bank and sound observer need no changes.

Optional loading retains compatibility with prior packages. New art must be
complete for all fourteen appearances before any variant texture is allocated.
Missing/mixed private packages fail preflight; ordinary Pikemen never enter the
exact-identity route. Interruptions immediately yield to the current native
state, including movement, climbing and death.

Reproduce: headless Blender `prepare.py`, Python `run.py` and `package.py`,
`freeze_runtime.py`, isolated Release build, complete `PreviewChecks`, then
`test_installer.ps1`, `install.ps1 -DryRun` and `install.ps1`. Build source is
recovered against the installed source SHA inventory; 37 unrelated source files
remain byte-identical, three existing route/loader files change and one is added.
Foreign working-tree changes stay outside the implementation commit.

For overlapping finishing, start `prefinish.py` after both canonical star
appearances have finished, then `package.py --prefinished`. Two workers use the
same lossless finishing recipe in separate temporary folders and publish each
folder only after all nine groups complete. The package verifier waits for these
complete outputs and still checks every packed crop and the entire inventory.

`package.py` adds attack tracks without repacking any existing track. It verifies
all original unit files unchanged, every new crop round-trips through the packer,
every PNG/mask/table/pivot and complete inventory, and the default plain copy.
Installation is a scoped transaction with baseline-drift checks, backup, retained
audio/config/deaths/climbing and tested rollback. Live game behavior remains
author QA; the game is not launched by these scripts.

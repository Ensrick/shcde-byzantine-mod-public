# Approved Hoplite deaths with blood

Author approved the R4 knees-first melee fall on 2026-10-02 and requested blood
pooling on both selected deaths, then installation. The R2 ranged fall remains
approved. Both 24-phase state files and all seven accepted shield scenes are
immutable render inputs. This folder reuses the production Cycles appearance
renderer at 64 samples and the existing ground-aligned blood constructor.

Blood appears in phase 24 beneath the settled chest; its dark-red irregular
pool has no team mask or shadow. The native clock holds the corpse for 4.5
seconds before fade. Arrow slots 794–985 use R2. Both non-arrow blocks,
602–793 and 986–1177, use R4, covering ordinary melee plus the other native
death causes without retaining a third animation. Cause mapping comes from
the local native-code measurements in `../CARRIER_PIKEMAN.md`.

`prepare.py`, `run.py`, `package.py`, `check_runtime.ps1`, then
`install.ps1 -DryRun` and `install.ps1` are the reproduction sequence.
The package starts from the current staged unit, replaces only death sprite
crops, proves all 694 other main-track crops/pivots per appearance identical,
and leaves every private action/voice/config/runtime intact. Installation
checks the complete installed inventory, makes rollback copies and records
the receipt; it never launches the game. Runtime playback needs author QA.

# ByzantinePreview 0.1.18.8: PRV-05 Hoplite special-victim kill cue (fixed in source, not installed)

**Carry forward: the next Preview build must include commit `d6115c35` (branch
`claude/preview-01188-prv05-20261128`).** Every Preview release after 0.1.18.7 (PERF-02 work builds Preview too)
merges or cherry-picks it; otherwise PRV-05 is lost again.

Built on the installed 0.1.18.7 (`49c65051`). The Hoplite kill-sound route also accepts the native special-victim
cue 186 at the attacker's tile: the melee routine 0x199110 plays it there for Pikeman carriers, and 0.1.18.7 accepted
only 242 there, which type 25 never produces. The tile test is the pure `SpearKillMix.AcceptsCueTile`.

Not installed (lead, 2026-11-28): the sound quarantine keeps `SpearAudio/SpearImpacts.dat` archived, so the route
never installs. The fix takes effect when a later Preview carries it and the author reopens spear sounds.

Evidence (2026-11-28): the build recipe reproduces the installed 5EE023CF byte-identically from 49c65051; two
0.1.18.8 builds identical (DLL `0DBFECDE...`, info.json `5C14CCA8...`); spear-audio-checks 23 new tile cases PASS,
a mutant with the 0.1.18.7 rule fails "Hoplite special-victim 186 at the attacker tile rejected (PRV-05)";
ParityGate against the installed DLL: 9 differences, all intended (assembly version, Version constant and Awake
string, BepInPlugin attribute, AcceptsCueTile, OnSound); AbiCheck --native PASS with the pre-existing 0xEDF0 shared
warning; install_abi_migration --dry-run PASS. Staged bundle (ignored): `_work/prv05-20261128/preview-0.1.18.8`.
Native evidence: `../shcde-framework-plan/handoffs/PRV_KILL_SOUND_2026-10-14.md`.


### Hoplite live approval; speed and size correction — 2026-10-03

Author: "Everything looks good" approves the installed R3 double pokes/R6 overhead after live review. Preserve those animations and the existing shield/beard appearances. New direction: movement should match the live stock Spearman, replacing the alternating3/2 walking schedule. Enlarge ordinary Hoplite sprites by10% relative to the installed90% display scale (new99% scale). Author exception: "On the ladder I noticed they must be smaller, so leave that one the same". Preserve the private ladder track's original size, pixels, pivots and timing. Apply display enlargement through pixels-per-unit metadata; no model, image or motion edits. Speed/size live verdict pending the new installation.

### Hoplite Spearman speed and size installed — 2026-10-03

INSTALLED at11:14:45 CDT for author live review. Exact Hoplites use the live Spearman base movement delay in ordinary, pursuit and formation walking states101/105/122. The engine retains the active/pending wait and recalculates native terrain and formation limits; run/pause modifiers and movement-based walk/run playback stay intact. Stock units, unknown speed overrides, multiplayer and ladder/combat/dig/fill/death action states are not written by the movement route. Static measurement confirms Spearman ID24 delay1 and Pikeman ID25 delay2; native type tables are unchanged.

Display size is10% larger relative to the previous90% scale, now99%, across105 non-ladder tracks for all fourteen appearances and the default copy. All60 ladder-track files retain their exact prior size and hashes. PNG pixels, sprite rectangles, normalized pivots and approved animation/combat timing remain unchanged. The separately installed spear-audio R4 Preview DLL is retained byte-identical.

Release build, native table/enum checks, actual movement runtime against a simulated engine (including pursuit/formation, action isolation, pending/load waits, terrain/formation/run modifiers, multiplayer and gait/stall), complete sprite package checks and injected post-copy rollback test passed. The scoped install verified actual game files and saved a rollback backup. No game launch by the agent. Live speed/size approval remains pending the author's restart; the previously installed combat is approved by "Everything looks good".

Recipe, validation, installation receipt and rollback: `art/hoplite/speed_scale_r1/`. Size comparison: `art/hoplite/review/speed_scale_r1_2026-10-03/size_comparison.png`. Backup: `runtime/preview/backups/20261003-111435-hoplite-speed-scale-r1/`. Movement DLL SHA256: `52242C82FF60E97798A50F86EF0DB0F5FDBE7FD4374D6F43F1050A5658349717`.

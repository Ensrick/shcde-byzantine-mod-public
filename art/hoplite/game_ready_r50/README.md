# Hoplite R50 game delivery

Author request: install the new approved digging/filling and shield/model
updates for the Hoplite only. Vanguard and Sentinel remain with their owners.
Approved R47 motion and R49 equipped back shield are immutable inputs.

Runtime release: ByzantinePreview 0.1.9 (BepInPlugin and info.json). The assembly
identity remains the deployed 0.1.8.0 identity for binary compatibility. The
scoped patch clones the ABI-migrated deployed baseline and retains every other
unit method, native hook, movement/combat route and sound setting. New digging
uses existing guarded identity/alive/native-clock reads and managed sprite
refresh; no native work counter or game-state writes are introduced.

Delivery includes six spawnable shield patterns, clean/black beards, smooth
shield faces, brighter cream-gold motifs, white flower/crescent and widened
crosses. Existing movement/combat poses and timing, scale 0.99, smaller
shadow-free ladder scale 0.90, dialogue and current sound policy are preserved.
New digging uses one source pose per native update; filling reverses those
poses. The source 3.2s review cycle fits the existing 60-update (1.5s at default
40Hz) native work window. Native work counters and gameplay remain untouched.

Raw pixels, builds and rollback copies live in the external review workspace,
so large intermediate files do not accumulate in this repository. Installation
requires committed inputs, dependency currency, exact baseline comparison,
closed game, single-writer lock and whole-install ABI. Live acceptance remains
pending until the author tests digging and filling in game.

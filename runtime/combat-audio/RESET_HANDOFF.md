# Combat audio reset requested by the author

2026-10-04: the author rejects the current melee sound result. Stock Swordsman
sword clanking is reportedly lost beneath an endlessly overlapping repeated
sound, with the problem occurring across attacker/defender matchups. The author
requests removing this work and starting again with a different model.

Do not treat earlier builds, shuffle tests or clip dispatch counts as acceptance.
Do not continue this implementation or reinstall an older release as a presumed
fix. Existing code is preserved as historical evidence, not as the accepted base
for the next implementation.

Reset scope: remove the standalone `ByzantineCombatAudio` plugin and its config
from the game's load paths. This removes custom shield contacts, bow-release
overrides, ordinary melee/projectile hurt filtering and all diagnostics/hooks
owned by that plugin. Native game files are not patched on disk by these routes.
Archive the exact deployed DLL, packs, config, receipt and latest game log/traces.

The separate `ByzantinePreview` spear impact/Hoplite kill mix and `ByzantineUnits`
armor order accents predate this standalone reset and remain active. They are
integrated into plugins that also own art, identities and voices; do not remove
those whole plugins to remove an audio layer. This reset does not claim to remove
all mod audio or prove a completely vanilla soundscape. Voices, art and gameplay
work stay intact. The next session must explicitly account for these remaining
audio owners before implementing any new contact layer.

Status: reset script prepared; deployment removal pending. Use `reset.ps1` only
with the game closed. Its receipt records source commit, archived file hashes,
native DLL hash and verification that unrelated plugin DLLs stayed unchanged.
Prior source commits remain in Git; local audio assets remain in ignored output
and Downloads. In-game baseline listening is the author's task.

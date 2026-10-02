# Complete Hoplite sprite update — 2026-10-01

Completed and installed: seven shield patterns, each clean-shaven and black-bearded,
with stable independent choices from the soldier's saved identity. The two R3
crosses replace the smaller R2 layouts; the requested preview preceded export.
All accepted source motions and the complete current model look are retained.

The package contains 29,540 frames across 84 appearance tracks. Every PNG decoded,
every frame slot and pivot passed, color/mask alpha matched, and page/table hashes
and the lossless crop round-trip passed. Default art matches plain/clean. Runtime
checks passed against all fourteen appearances and the current shared mod assets;
the combined runtime built with zero warnings/errors and retains the other chats'
Lord changes. The checks bind to the exact DLL and unit inventory hashes.

Delivery: `out/package/` and `out/Hoplite-game-ready-2026-10-01.zip` (329,956,977
bytes, 412 files). Every archived file and main-repository copy is byte-identical
to the validated package. `archive_checks.json`, `delivery_checks.json` and the
package's `evidence/` record coverage. The package is an immutable offline release
snapshot; later source-copy utility maintenance does not change its atlas/DLL bytes.

Installed into the existing Byzantine preview. The read-only dry run passed;
the actual installer verified all new assets and preserved every other BepInEx
file, including other units, audio and configuration. See
`installation_checks.json` and `runtime/preview/installed.json` for the receipt.
Game rollback backup:
`runtime/preview/backups/20261001-211815-hoplite-complete/`.
The previous repository Hoplite art is separately retained at
`out/previous-runtime-Hoplite/`; the main runtime art folder now contains the
complete package so a later shared deployment keeps this update.

The game was never launched. Actual gameplay, save/load presentation and angled
ladder fit remain untested in this release. The existing LadderMode remains Off;
climb art is complete, with no rendered ladder and no separate authored fall clip.

The source-copy helper now prunes `out/` before walking directories; render caches
and the check mirror's junctions are excluded. This prevents unnecessary scanning
without altering model, animation, atlas or runtime data.

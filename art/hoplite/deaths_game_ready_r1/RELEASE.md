# Installed selected deaths with blood

Installed 2026-10-02 at 15:58:09 -05:00. Author-approved R4 knees-first melee
and R2 arrow deaths now fill all native death blocks across fourteen shield /
beard appearances and the default copy. Both use a ground-aligned blood pool
in phase 24, retained through the native corpse hold and fade. Blood has no
team tint or projected shadow. Ordinary body / equipment shadows remain.

Native routing: arrow slots 794–985 use R2; 602–793 and 986–1177 both use R4,
covering non-arrow native death causes with the two selected animations.
The 24-phase clock remains 75 ms per fall phase and a 4.5-second corpse hold.

Verified 5,376 unique Cycles frames and 8,640 installed native death slots
including default; every packed sprite crop reads back identically. All
9,716 unrelated main-track variant crops and pivots are identical to the
previous installation. All private tracks, including shadow-free climbing,
audio, runtime and configuration are preserved. Complete package validation
covers 29,540 frames and 84 tracks; PreviewChecks passed against the installed
DLL. The mocked installation succeeded, and an injected post-write failure
restored every original Hoplite file and the original receipt.

91 main-atlas / inventory file changes, including removal of 30 unused pages.
All 408 installed preview inventory files and 1,409 other plugin / config
fingerprint entries were verified. A prior inventory receipt contained the
older ladder hashes; all 46 mismatches were reconciled only after proving they
exactly match the approved R5 export and live / mirrored files. No ladder art
was changed by this task. Evidence: `receipt_reconciliation.json`.

Receipt: `installation.json`; export source freeze / validation commit
`7e18b2b7`. Installed-art previews: `../review/deaths_game_ready_2026-10-02/`.
The game was not launched; live gameplay remains for the author's test.

Existing startup log line in `BepInEx/LogOutput.log`:
`Hoplite: fourteen complete shield/beard appearances loaded, with stable saved-ID selection and private run art.`
This confirms loading the complete appearance set; it does not certify death
playback. The installation receipt and asset SHA256 verify the new art version.

Rollback copies of all changed files from both the game and repository mirror:
`runtime/preview/backups/20261002-155803-hoplite-deaths-ragdoll-r1`.
With the game closed, restore the backed-up `game/` files into the installed
`units/Hoplite/` and `repo/` files into the staged `units/Hoplite/`, including
the removed pages and `assets.sha256`. The backed-up `installed.json` describes
that state; preserve any later unrelated updates when reconciling the receipt.

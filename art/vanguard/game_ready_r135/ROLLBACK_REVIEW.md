# Pre-install art-upgrade rollback gap

Self-review: Sol, 2026-10-09. No game writes had occurred when found.

Contract: the approved appearance update must restore every replaced file to
its exact original hash when rolled back, remove only genuinely new files from
plugin scanning, preserve other plugins/configs and check the complete ABI.

Observed production defect: the installer backed up `new-files.json` upgrades,
but omitted their input hash in its receipt. Manual rollback moved those files
out as new files and never restored their originals. An isolated call to the
unmodified production rollback reproduced the missing upgraded target. Only
the global running-game query was stubbed; actual filesystem/hash operations
ran on a temporary fixture. The old tool incorrectly reported restoration.
See `rollback_baseline_red.json`.

Correction: input hashes are recorded for upgrades, all owned targets are
rechecked under the install lock before writing, and upgrade backup hashes are
verified. Manual rollback checks original/current bytes, preserves candidate
files, restores upgrades, uses the shared lock/journal, verifies protected
inventory, and requires whole-install native ABI success. An exception restores
the installed candidate. Older upgrade receipts without recorded input hashes
are refused; no original hash is guessed.

`tools/abi/test_art_upgrade_rollback.py` executes the production installation
function and rollback entry point against isolated fixtures. Nine cases pass:
mixed upgrade/new-file roundtrip, ABI and final ABI refusal with candidate
restoration, modified target, corrupted backup, older unhashed upgrade receipt,
dry run, lock refusal, and target drift during pre-write inventory.
See `rollback_candidate_checks.json`.

Boundaries: running-game/other-installer queries, committed-tool/build and ABI
external processes are explicitly stubbed in this regression. Production hashes,
filesystem mutations, receipts, protected inventory and lock are exercised.
The fixture does not establish actual game ABI or live acceptance. Actual
whole-install checks remain mandatory during R135 installation. No native hook,
dependency, unit stats, voice or source animation changed in this correction.

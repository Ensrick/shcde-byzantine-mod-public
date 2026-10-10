# R135: approved installation still pending

No game files from R135 have been written. The author has authorized installation;
no further appearance approval is needed for the unchanged approved source.
See PENDING_RELEASE.json for the last export snapshot. All work is headless.

Staging and plan are at `C:/CodexArtWork/vanguard-game-r135/`. The single-pattern
controller (last exec session70883/PID54396) waits for20GiB available system
commit, stable across three reads ten seconds apart. It holds about16MB while
waiting and never touches other apps. Do not start a second exporter; first
check whether this controller is still active. Completed/partial source banks
are retained and verified on resume. Do not lower the reserve to force a run:
captured concurrent memory bursts caused multiple guard exits and earlier
Windows1450 write failures. The author was offered pausing other render chats
or continuing to wait; no choice was received as of this checkpoint.

50/108 complete banks contain12,800/23,904 finished beauty/mask pairs. All four
movement groups/all nine paints and alert-javelin/all nine paints are complete;
rest-javelin has five complete paints. Six native red multi-angle sheets were
actually inspected (four phases/eight facings/one paint per group,192 pairs),
plus the previous nine-paint alert sheet. They retain dark red cloth, neutral
steel and shadows. This is a partial pixel review: remaining sword idles,
attacks/cheer and nine-pattern complete overlays must still be checked.
`review/partial_proof.json` explicitly refuses installation approval.

The sound owner installed quiet quarantine0.1.60.2 while export was in progress.
**Use only the rebased0.1.65 candidate recorded by current build.json.** The old
0.1.60 baseline/candidate is retained solely for provenance. The committed
rebase recipe carries all Units removals forward and preserves the quiet UI
helper. See QUARANTINE_REBASE.md: actual quiet-to-quiet comparison825 unchanged
methods/22 scoped appearance-routing changes, production quarantine mutation
checks,32 helper cases and candidate/whole binding gates pass. Dependency stack
checked current at2026-10-10T02:25:41Z; refresh immediately before installation.

Remaining sequence, using the existing committed tools:

1. Finish all108 banks with `resume_pattern_banks.py`; original source/provider
   hashes and sample counts/eight facings remain pinned in the plan.
2. Run `pack.py`, actual production `AtlasChecks.dll`, then `review_package.py`.
   Inspect all generated sheets; only then record `review/INSPECTED.json`.
3. Fresh official dependency stack, candidate and whole native ABI gates. Compare
   actual Units DLL to the new7791E0E35BA4 baseline; rebase again if it changed.
4. `prepare_install.py`, guarded `install_abi_migration.py` dry-run then install,
   whole native ABI0BROKEN, actual installed AtlasChecks and `verify_install.py`.
   Guarded upgrade rollback was corrected and tested; keep the real backup and
   verify a manual rollback dry-run without actually restoring withdrawn audio.
5. Update only owned root installed metadata/U-VAN-12/13/parent evidence and
   WORK_LOG through rowcommit. Preserve foreign source, plugin and config work.

U-VAN-13's48 carrying-pose surface contacts and old legacy-bank appearance remain
open. This release does not certify whole-unit completion, zero intersections,
live activation or author acceptance. Never launch the game or use the desktop.

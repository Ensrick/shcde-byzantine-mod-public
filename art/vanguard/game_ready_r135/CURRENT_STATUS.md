# R135: author resumed export and installation

Historical hold: the author said “Hold off” and redirected this chat to the approved Hoplite
moat-digging transfer and an additional triangular Vanguard shield shape. No
R135 game files have been written. The previous idle owned exporter
(session70883/PID54396) was stopped only after checking its command line and
confirming it had no child process. All50 complete banks and source inputs are
retained. Author resumed on2026-10-10: “Excellent. I think that covers everything now. Shall we get it in-game?” Exporter session24412/PID55128 is verifying/reusing retained banks and waiting at the unchanged20GiB commit reserve. New R137 integrates approved R136 digging and triangular shield. No game write has occurred.

Staging and plan remain at `C:/CodexArtWork/vanguard-game-r135/`. The previous
20GiB system-commit reserve remains unchanged for a future bulk-export resume;
other apps and other chats were not stopped. New R136 work is a separate
headless3D preview under `art/vanguard/dig_shared_r136`, with no runtime writes.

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

Historical R135-only sequence below is insufficient for resumed R137 scope.
Do not install the nine-bank R135 release alone: approved receiving dig and
additional triangular shield now belong to this handoff. Use
`../game_ready_r137/README.md` and its explicit incomplete18-bank graphics gate.
No automatic install worker is active.

Remaining original-shape sequence, using the existing committed tools:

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

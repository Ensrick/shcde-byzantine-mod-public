# Mameluk voice installation — 2026-10-23

**Installed; launch verification pending resources. Not yet ready for author QA.**

The new standalone 0.1.0 plugin and the committed human VA DAT/manifest are
installed. Exact sources/hashes are in `INSTALLED.json`; the guarded installer
receipt is `_work/mameluk-voice/install1/receipts/20261023-184049.json`.
It preserved all 5,251 pre-existing plugin/config files. Final native ABI:
34 assemblies, zero errors, 14 pre-existing warnings. The three-file rollback
dry-run passes. No shared plugin, Script Extender, artwork, stats or stock speech
file was replaced. Other sessions' staged/working source remains theirs.

Passed from the exact committed export `ae60ff3ff36bd8f0c81bc292271c8fb86f14e335`:

- Warnings-as-errors build; 439 actual policy/save/parser assertions.
- All 20 decoded PCM hashes match the private committed prepared masters.
- Seven metadata contracts against the installed game/SE/Preview, including
  the actual queue and asynchronous clip-loader calls into the composed bridge.
- Candidate and whole-install native ABI; fresh official SE 2.14.3 currency.

The maintained G0 preflight refused to launch with only 5.9–8.1 GiB available
physical RAM; its default requires 7 GiB reserve plus 4 GiB scenario allocation.
Its obsolete harness build was independently rebuilt from current committed
source into the owned work area; that provenance gate now passes. No memory
guard was reduced, no user app closed, and no candidate game process launched.
The latest preflight also saw our install transaction lock while installation
was finishing; that transaction has since completed and released normally.

Required remaining checks, after resources are available:

1. Maintained `tools/selftest/run_headless.ps1 -Scenario S0 -GraphicsStartup`
   against the actual installed candidate, using the owned committed harness.
   Verify frontend/menu, repeated Unity/render-hook progress and process closure;
   inspect both the candidate and existing cohort failures without suppressing them.
2. The same runner with `-Scenario S1`, which activates the exact-run-only
   `[MMVOX_TEST]` probe on its disposable map. Require native editor creation of
   custom and ordinary Horse Archer units, all 19 isolated voice decisions and
   all 20 Unity AudioClip PCM readbacks. Run `check_log.py <log> --probe`.
3. Preserve raw logs/hashes and actual process/memory/restore results; keep batch
   boundaries separate from audible speech. The existing voice owner intentionally
   skips its native audio detours in batch mode. Ordinary interactive selection,
   commands, sound playback and actual save-file round trips still need author QA.

The UI entry is **Place Mameluk (voice test)** on editor troop pages below the
existing developer buttons. It uses Horse Archer placeholder art/stats and its
own saved global identities. Normal Horse Archers and Border Riders retain their
existing routes. This does not finish the full Mameluk export, economy, gameplay,
recruitment or balance work item. The recruitment recording is packed for the
future successful paid-recruitment path; editor placement does not play it.

Review is a single-agent source/contract audit, not an independent review.
Runtime identity/clip behavior remains unobserved until the pending probe runs.

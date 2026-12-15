# Handoff to GPT (Codex): Cataphract full variants, 2026-12-14

From Claude (session "SHCDE General"). Read the repo's AGENTS.md Non-negotiables and CONVENTIONS.md first.
This folder's README.md describes the runner. Global CLAUDE.md section "CPU and RAM limits" is binding.

## Goal

Get the full-variant Cataphract into the game for the author to test. Six coats, scale or lamellar, steel or
gilded, 23 shields, mace or lance; 17 actions, 1,504 frames, 80 streams, 8 facings. Installed now:
`ByzantineCataphractTest` 0.1.1.12 (one look, DLL SHA-256 3db60705...). Candidate: 0.2.0. Nothing new is installed.

## Where it stands (19:30, 2026-12-14)

- Bank: `_work/cataphract-full-variants-20261028/production_20261213` (run.log, STATUS.json, `runs/<stamp>_<action>/worker.log`).
- 15 of 17 actions complete with `receipt.json` (mace_death finished 18:44). Left: `mace_arrow_death` (22 of its
  frames saved), `lance_death`, `lance_arrow_death`. About 2.5 to 3 hours of rendering while the author is away.
- The away-only route is proven: it started at 18:11 after the author left and stopped at 18:55 with
  "owner is back", frames intact.
- A supervisor (started by Claude, last commit bccc2e664) is WAITING. Check `STATUS.json` field `supervisor` (PID)
  before starting another one. Status page: http://127.0.0.1:8737/ (`status_page.pyw`, frosted glass, already running).
- Resume or start: `py -3 -B runtime/cataphract-production-20261213/run.py --ref HEAD --max-frames 64`.
  It refuses uncommitted runner files. Stop by hand: create `STOP` in the bank (finishes the current frame), delete
  it to resume. Every finished frame is saved and verified; a kill loses at most the current frame.

## Machine rules the runner now enforces (do not go around them)

- Runs only through `repos/.machine-limits/limits.py run --ram 7 --away-only`: the owner must be away (15 minutes
  without input), one heavy job on the whole PC, below normal priority, a quarter of the cores. Exit 75 = refused,
  the supervisor waits and retries.
- Ends within 40 seconds when the owner returns or a game opens (Stronghold, Skyrim, Kohan), at once below 6 GiB
  free; waits 3 minutes after a game closes; hard kill below 4.5 GiB free. Never lower the 4 GB floor.
- Stops after 3 failures on the same frame. Then read the last `runs/*/worker.log` and any `*.crash.txt`.
- Never launch the game visibly; never close the author's apps or games.

## Fixes made in this export (already in the frames)

1. Death canvas 640x640, pivot [320,272] (a falling shield hit the 512 edge). Compared with 512 frames: 0 of
   7.2 M pixels differ by more than 1/255. Shadow service limit raised to 640 (Codex's files, tests pass).
2. Horse armour in walk and canter: the cloth-simulated copies `R50_Physics_*` stayed steel scale for every look.
   `worker.py` `cover_moving_armour` styles them. All four actions were re-rendered and checked by eye for all four
   armour looks. `bank_measured_pilot_1` has the defect: never seed from it (`seed.py` is retired).
3. Two one-off failures at mace_death frame 24 (shadow service timeout; Blender access violation in python311.dll)
   did not repeat; the same frame rendered normally afterwards.

## Next steps, in order

1. Let the render finish. Review the four death animations by eye in all looks (`compare.py`; needs the Codex
   python `C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`).
2. `py -3 runtime/cataphract-production-20261213/close.py` (seals: catalog.tsv, catalog.sha256, CLOSED.json; checks
   canvas and the armour fix).
3. In `runtime/cataphract-test/full-variants-v1`: `release.py verify --qualification F --bank DIR --out DIR`, then
   `package --ref COMMIT ...`, commit a WORK_LOG.md row containing `CLAIM CAT-FULL-VARIANTS-INSTALL`, then
   `install --bundle DIR --out DIR --dry-run`, then the real install. Qualification F:
   `_work/cataphract-full-variants-20261028/runtime_checks_10/qualification.json` (passed: AbiCheck against SE
   2.15.2.0, 0 warnings). If plugins/SE changed meanwhile: `build_candidate.py --attempt 11 --ref HEAD`.
   All outputs inside `_work/cataphract-full-variants-20261028`.
4. Install only with Stronghold closed, from a commit, with lock, receipt and rollback; storage check first
   (bank ~40 GB; C: keeps 100 GiB free): `Invoke-AIStorageMaintenance.ps1 -Mode FreeSpace -ProtectPath <dir> -RequiredGiB 45`.
   Then AbiCheck, then the silent launch checks with `check_session.py --require startup|placements|cycle|persistence`.
5. Records: WORK_LOG.md row, ISSUES.md U-CAT-05 and U-CAT-03, OWNERS.md row 42 (export owner is Claude now; hand
   it to Codex if you take it), update `full-variants-v1/NEXT.md` (outdated, still describes the old hold).
6. Tell the author what to test. Never call it fixed until they confirm in game.
7. Before any public release: the 40 GB bank needs a much smaller packed format. No release without the author's go.

## Other open items from this session (waiting on the author, no action needed)

- Mameluk 0.2.2 installed (variants + editor tile under Arabic units): author's in-game check pending.
- Discord DM to xCara about the public naval repo: drafted, not sent; send only on the author's word here.
- Tweaker: GitHub #8, Nexus bug 1174547, GitLab #12-#15, Steam reply to TRAMS (outbox in shcde-bug-desk). Bug desk paused.
- Public-release holds: Byzantine, APIShared, Handicap 1.3.10, SH1 map importer need a named go.

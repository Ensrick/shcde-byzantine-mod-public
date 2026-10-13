# tools/selftest: silent background verification runs

The author, 2026-10-12: "For things you can verify by running the game without having it pop up in my face while
I'm doing other things, keep it silent and run it in the background." The rules for such runs are
[CONVENTIONS.md](../../CONVENTIONS.md) section 10 (and section 9 for the BZSTAT evidence grammar). This folder is
the harness that follows them: one windowless game launch with a test-only plugin, evidence for log-checkable
facts, and everything the run changed in the game folder put back afterwards. Visual and feel verdicts stay with
the author.

Adapted from the proven CrusaderDEHandicap self-test (branch `hc/support`, commit 56c9488:
`scripts/test_headless.ps1`, `scripts/HiddenDesktopProcess.cs`, `tests/CrusaderDEHandicap.SelfTest`).

## What it never does

- Never starts while a Stronghold process runs, never touches a process it did not start, and stops its own run at
  once if a foreign Stronghold process appears. If one appears after the game, the remaining restore steps stop
  (the author's session owns the logs and configs from then on) and the journal says what is left.
- Never shows a window: the game runs with `-batchmode` on a private desktop that is never switched to; every
  250 ms the runner looks for a visible window of any process of the run (the job and every descendant, because
  the game starts a Chromium child and a hidden `Unity.BatchModeWindow`) on the user's desktop and kills the run
  on sight. The runner refuses to start unless it is itself on the user's desktop (`WinSta0\Default`), because
  that is the only desktop its window watch can see. No crash dialog either (the job sets
  DIE_ON_UNHANDLED_EXCEPTION, `-silent-crashes`).
- Never deletes anything: files the run created are moved into the run folder, files it changed are copied there
  and put back from their before-copies, the test plugin goes to
  `BepInEx\plugins_archive\ByzantineSelfTest.bak.<stamp>`. The Script Extender deletes the oldest crash dumps at
  every start-up (`MaxNativeCrashDumpFiles = 5`); the runner hard-links every crash dump into the run folder before
  the launch and puts back each one the trim removed.
- Never reverts someone else's edit: only differences that happened during the game's lifetime (launch listing
  differs from the exit listing, and nothing changed after the exit) are put back. A file changed before the
  launch or after the game exited (for example the author editing a config) is left in place and reported as a
  FAIL ("No file changed outside the run"), with the run's and the before versions kept in the run folder.
- Never writes into the game without the install lock (`tools/game_install/install_lock.py`); every change is in
  the journal (`BepInEx/byzantine-install-journal.jsonl`). The lock's purpose names the runner PID and the run's
  `run-state.json`, so a later session can tell a live run from a dead one.
- Never installs the harness from an uncommitted tree (AGENTS.md rule 3): the DLL's informational version must name
  a commit that contains `runtime/selftest`, unchanged since and clean (`-AllowUncommittedBuild` only while
  developing the harness itself).
- Never changes the Script Extender, BepInEx.cfg or any installed plugin. Configs and plugin files the run itself
  wrote (BepInEx caches, plugin session logs, `LogOutput.log`, `abi-guard.txt`) are put back or moved out.
- Never changes the author's plugin load order: the harness declares exactly one dependency (hard, on the Script
  Extender). Soft dependencies would make BepInEx's topological sort pull the named plugins forward; BindingCheck
  FAILs any, and the runner compares the run's `Loading [..]` order with the author's last session.

## The guard (`runtime/selftest/src/SelfTestGuard.cs`)

Plugin GUID `byzantine.selftest`, folder `ByzantineSelfTest`, never shipped. Its `Awake`:

| Command line / environment | Decision |
|---|---|
| no `-byz-selftest` (any letter case) | **Inactive**: returns at once, hooks and logs nothing |
| `-byz-selftest` without `-batchmode` | **RefuseAndQuit**: one error line, `Application.Quit()` |
| batch mode, but run folder missing/relative, `-byz-run` missing/twice/invalid, `BYZ_SELFTEST_RUN` unset or different, bad `-byz-scenario` / `-byz-deadline` / `-byz-stall-ms` | **RefuseAndQuit** |
| batch mode, existing run folder, `BYZ_SELFTEST_RUN` equals `-byz-run`, scenario S0/S1 (default S0), deadline 60-3600 s (default 400), stall limit 20-5000 ms (default 100) | **Active**; first line `[ByzSelfTest] BATCHMODE SELF-TEST RUN <id>; NOT AN AUTHOR SESSION` |

Only dependency: hard on `000shcdese` (it sorts first, so nothing moves; the harness loads after `byzantine.sdk`
and before `ByzantineArmorerUI`). Proof: `GuardTests` (42 cases), BindingCheck (harness metadata).

## Verdict

`result.txt` and `overall.txt` start with **PASS**, **FAIL** or **INCOMPLETE**. FAIL: any FAIL check. INCOMPLETE:
no FAIL, but a required check is SKIP (or an expected check was never reported): something the scenario promises
was not measured, for example no Byzantine unit placed, PERF-02 without the art path having run, the author's
editor button not reachable, or the roster config unreadable. A run is PASS only when every required check
PASSed. Optional SKIPs are marked `SKIP (optional)` (S1's travel speed, which needs a movement scenario). Runner
exit codes: 0 PASS, 1 FAIL, 4 INCOMPLETE, 3 refused.

## Scenarios

- **S0 boot census.** Waits for the Script Extender's LibraryLoaded and the main menu; one BZSTAT line per loaded
  BepInEx plugin (GUID, version, DLL path relative to the game, SHA-256 from disk); every Byzantine DLL's SHA-256
  in the result header; per-source Info/Warning/Error counts from `LogOutput.log` (complete since the launch) and
  from an `ILogListener`; FAIL checks for: a Byzantine plugin refused by BepInEx (`Chainloader.DependencyErrors`
  and BepInEx's own `Error loading [..]` / `Could not load` / `Skipping` lines, which a throwing plugin load gets
  without any DependencyErrors entry); a BepInPlugin GUID declared by a Byzantine/companion DLL on disk but not
  loaded with an instance; Error/Fatal lines of Byzantine/companion sources (verbatim); Unity Log and Script
  Extender errors that name a Byzantine plugin (Unity Log lines reach only a listener: `WriteUnityLog = false`;
  the SE asset-mod "Mod has no info.json" scan line is a packaging NOTE); the `ABI guard:` line. It states the
  batch-mode scope (see Known limits), then creates a disposable editor map (`createNewMap(160, BUILD)`, never
  saved), records whether its simulation ticks, and quits.
- **S1 placement timing and stat readback** (PERF-02 freeze, P-12 speed). S0, then on the editor map: dumps the
  installed roster profile and its config switches (BZSTAT `kind=profile`); places 3 of each stock reference
  (Crossbowman, Spearman, Skirmisher, Archer, Bedouin Healer, Fire Thrower, Horse Archer, Knight, Swordsman,
  Pikeman) with the native editor tool, then 12 Vanguards and 3 of every other Byzantine key the installed plugins
  offer (UnitCatalog: Sentinel, Fire Siphoner, Cataphract, Icon Bearer, three Varangian loadouts; editor-menu
  externals: Hoplite, Border Rider), alternating players 1 and 2, around the game tile at the screen centre (the
  Byzantine units nearest, so they are drawn). Arming is the author's route: the "Place Byzantine Troops" tab's
  own Click handler (`EditorPanel.OnByzantineClick`), then each unit tile's own Click handler
  (`EditorPanel.OnTile`), so the tile's precondition (`UnitSprites.Covers` / `ExternalAction.Ready`), `Place` /
  `TryArm` and the armed editor-cursor ghost all run. Only if the tab cannot be opened: the tile body with the same
  precondition (a false precondition is FAIL "the author's tile would refuse"; a fallback placement makes the
  route check SKIP, so the run is INCOMPLETE). The unit is placed with the editor's mouse-release call
  `EngineInterface.PlaceMapperItem(CurrentSubAction, x, y, 0, ActivePlayerID, false, false, 3)`. Per placement:
  UTC, arm ms, lock wait ms, call ms, units created (SE OnUnitCreate), and over its settle window frames over
  50 ms and over the limit (`Time.unscaledDeltaTime` and a Stopwatch), simulation tick gaps over 100 ms, every
  Byzantine/companion log line, the UNCAPPED art counters of the owning assembly
  (`ByzantineStartupArt.DeferredArt.GetStatistics`: pages and sprites realized, decodes, file reads) and whether
  each unit is drawn (`IsRendered`). Readback right after the placements and again after up to 200 simulation
  ticks: global id, carrier, owner, exact key, max/current HP, `r_CurrentSpeed` +0x348, `r_CurrentSpeed2` +0x346,
  `r_SpeedBonus` +0x2BA, `r_AIState` +0x2BC, path flags, raw +0x2B8 and +0x408, the Vanguard shield bank.
  - **HP**: a unit PASSes only at the APPROVED value (profile `Hp`; the stock default for stock units, or when
    RosterBalance `[General] Enabled` or `[Profile] Health` is off). Per roster key, the live carrier default must
    equal the profile's `NativeHp`; otherwise the writer's own ratio (`default x Hp / NativeHp`) lands on an
    unapproved value, and that is a FAIL.
  - **PERF-02** (`-StallMs`, default 100 ms, the PERF-02 acceptance proposal and CONVENTIONS 9.8): PASS only when
    every Byzantine kind's art path demonstrably ran (pages or sprites realized in its windows, or a unit drawn),
    no Byzantine window has a call or frame over the limit, and the stock baseline is under it. Over-limit
    Byzantine windows FAIL; a stock baseline itself over the limit makes the check SKIP (inconclusive) unless a
    Byzantine window exceeds it by more than the limit (FAIL). The worst stock and Byzantine windows are printed
    side by side.
  - **Identity**: a stock unit "stays stock" only when every Byzantine identity reader that could claim its
    carrier is bound (Units `TryReadTag` and both Preview readers); otherwise SKIP naming the missing reader.
  - Speed outcome (travel) is an optional SKIP: S1 orders no movement.

Every unmeasurable check is SKIP with its reason, never PASS. A missing installed member is SKIP naming it.

## Evidence (`_work/selftest/run-<stamp>/`, git-ignored)

| File | Content |
|---|---|
| `overall.txt` | `OVERALL PASS/FAIL/INCOMPLETE` (or `REFUSED` from a detached child's preflight), runner checks (window hits, foreign process, end reason, restore steps and actions, crash dumps, outside changes, hashes, Saves, lock release, load order, Unity exceptions, AbiCheck before/after, peak job memory, duration), then the driver's `result.txt` |
| `result.txt` | first line PASS/FAIL/INCOMPLETE (FAIL until the run ends), header (harness and every Byzantine DLL SHA-256), PASS/FAIL/SKIP/NOTE lines, `INCOMPLETE ...` (the unmeasured required checks), `END ...` |
| `result.jsonl` | schema `byz-selftest/1`: run, header, dll, declared_plugin, plugin census, placement, window_log, bindings, check (with `required`), end records and every BZSTAT line as JSON |
| `bzstat.log` | every BZSTAT line (`BZSTAT schema=1 kind=... plugin=byzantine.selftest ver=... sha256=... tick=... utc=... k=v`) |
| `captured-log.txt`, `LogOutput.log`, `unity.log`, `abi-guard.txt`, `unity-exceptions.txt` | the run's logs (the author's own LogOutput.log/Player.log are put back) and the Unity exception blocks with a Byzantine frame |
| `run-state.json`, `runner.log`, `transcript.txt`, `preflight.txt`, `detach-args.json` | the runner's phase record (for `-Recover`), progress log, detached transcript, preflight and plan |
| `before/` | `hashes.json`/`hashes.txt`, `listing-before.json`, `listing-launch.json`, `user-launch.json`, `crashdumps.json` + `crashdumps/` (hard links), `files/` (before-copies), `userdata/`, `saves.txt` |
| `game-exit.json`, `game-after/`, `game-created/`, `userdata-after/`, `crashdumps/`, `hashes-after.txt` | the exit listings, the run's versions of changed files, files the run created, the run's own crash dumps |
| `summary.md` | written by `summarize.py` |

## How to run

```powershell
# build (outputs stay in bin/ and obj/, git-ignored)
dotnet build runtime\selftest\ByzantineSelfTest.csproj -c Release
dotnet build tools\selftest\BindingCheck -c Release
# offline proofs (no game)
dotnet run --project tools\selftest\GuardTests -c Release
dotnet tools\selftest\BindingCheck\bin\Release\net9.0\BindingCheck.dll "<game>" --harness runtime\selftest\bin\Release\net481\ByzantineSelfTest.dll
pwsh -NoProfile -File tools\selftest\test_runner_lib.ps1 -WorkDir <empty scratch folder>
py -3 -I tools\selftest\test_summarize.py --work <empty scratch folder>
pwsh -NoProfile -File tools\selftest\test_recover.ps1 -WorkDir <empty scratch folder>
# preflight and plan only: writes nothing, takes no lock, launches nothing
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S1 -DryRun
# a real run, after a WORK_LOG.md claim, built from a commit. ALWAYS -Detach: the whole cycle (hashing 3+ GB
# twice, up to -TimeoutSeconds of game, restores, AbiCheck) can exceed an agent's 10-minute foreground call, and
# a killed foreground runner leaves the cleanup undone. -Detach starts the runner through WMI as
# `conhost.exe --headless pwsh ...` (no console window for it or its py/dotnet children, outside the agent's
# shell) and returns the run folder at once.
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S1 -WorkLogClaim "<text of your claim line>" -Detach
#   watch <run>\runner.log; the run is over when <run>\overall.txt exists
# if a runner died (preflight then refuses every new run and names the folder):
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Recover _work\selftest\run-<stamp>
py -3 -I tools\selftest\summarize.py _work\selftest\run-<stamp>
```

Preflight refuses a real run when: the runner is not on `WinSta0\Default`; an earlier run is unfinished
(`_work\selftest\ACTIVE_RUN.json`, a leftover `ByzantineSelfTest` folder or a `byz-selftest` lock: use
`-Recover`); the game runs; Steam does not; the BepInEx console is on; the install lock is held; no WORK_LOG.md
claim matches `-WorkLogClaim`; available RAM minus `-RamFloorGB` (7) is under `-MinJobMemoryGB` (12); a drive has
less than `-MinFreeDiskGB` (15) free; baseline `AbiCheck --native` is not PASS; the harness DLL does not link
(`AbiCheck --plugin`) or is not built from committed source. The job is capped at the available RAM minus the
floor (`-JobMemoryCapGB` to set it; a batch run committed about 30 GB on this 32 GB PC); `PeakJobMemoryUsed` is
reported, and a run is killed when the available RAM falls under `-RamKillFloorGB` (3). Default timeout 480 s
(`-TimeoutSeconds`); the driver gets that minus 90 s as its deadline and the runner ends the process 60 s after the
driver's END line. The lock is taken for the timeout plus 10 minutes.

`-Recover <run folder>` refuses while that run's runner is still alive, while a Stronghold process runs, or while
another session holds the lock. It continues under the dead runner's lock (or takes a new one), archives the test
plugin, puts back trimmed crash dumps, restores what the run changed (by the exit listing, or, when the runner died
before taking it, by file time inside the game's lifetime, which ended with the runner because the job is
kill-on-close), releases the lock and writes `overall.txt`. Each step is idempotent.

## Files

| File | Role |
|---|---|
| `runtime/selftest/` | the test-only plugin (`ByzantineSelfTest.csproj`, `info.json`, `src/`) |
| `run_headless.ps1`, `RunnerLib.ps1` | the runner (preflight, detach, run, recover, verdict) and its file-level helpers |
| `HiddenDesktopProcess.cs` | private desktop + kill-on-close job + memory cap + the runner's own desktop (provenance header: hc/support 56c9488) |
| `summarize.py` | run folder -> `summary.md` (verdict, SHA header, FAIL/SKIP and unmeasured checks, PERF-02 line, stall table, batch-mode scope, readback mismatches, profile, Unity exceptions, BZSTAT counts) |
| `GuardTests/`, `BindingCheck/`, `test_runner_lib.ps1`, `test_summarize.py`, `test_recover.ps1` | offline tests (`test_recover.ps1`: `-Recover` end to end on a fixture game folder) |

## Name-bound members (verified against the installed bytes, 2026-10-12)

Read in the ilspycmd 9.1 decompiles of the installed DLLs and re-checked by `BindingCheck` (every target PASS):
ByzantineUnits 0.1.71 (sha256 178aedb3...), ByzantinePreview 0.1.12 (4f4908f8...), ByzantineRosterBalance 0.1.4
(754c3a81...), ByzantineCombatAudio 0.2.0 (8f383ba7...), Assembly-CSharp (bc8b6a39...), SHCDESE 2.14.1
(b170f163...).

- ByzantineUnits: `UnitsPlugin.placement`, `UnitsPlugin.panel`, `UnitCatalog.Variants`, `UnitVariant.{Index,Key,
  Loadout,DisplayName,Chimp,Mapper}`, `UnitSprites.Covers(UnitVariant)`, `UnitPlacement.{Arm(UnitVariant, Action),
  ArmedVariant, IsReady, TryReadTag(int, out int, out UnitVariant, out int, out int), VanguardShieldFor(int)}`,
  `EditorPanel.{Place(UnitVariant), OnByzantineClick(object, RoutedEventArgs), OnTile(Tile), tiles}`,
  `EditorPanel.Tile.{Key, Label, Variant}`, `ByzantineEditorMenuApi.{IsActive, IsAvailable, GetExternal(string),
  external}`, `ExternalAction.{TryArm, Ready}`, `ByzantineStartupArt.DeferredArt.GetStatistics()` and
  `ArtStatistics.{PagesRealized, SpritesRealized, DecodeAttempts, FileReads, ResidentRgbaBytes, Failures}`; log
  text `placed in the editor: unit `.
- ByzantinePreview: `PreviewPlugin.{hoplites, borderRiders}`; `HoplitePlacement`/`BorderRiderPlacement`
  `.{Arm(Action), IsArmed, ReadIdentity(int, out int, out bool)}`, `const Mapper` 272/354; its own copy of
  `DeferredArt.GetStatistics()`; log texts `Hoplite editor unit placed id=`, `Border Rider editor unit placed id=`.
- ByzantineRosterBalance: `ByzantineStats.StatProfile.{Profiles, Key, Carrier, NativeHp, Hp, NativeSpeed, Speed}`;
  config `[General] Enabled`, `[Profile] Health` (public BepInEx API).
- ByzantineCombatAudio: log text `Combat audio swaps bypassed in batch mode.` (batch-mode scope evidence).
- Assembly-CSharp: `EngineInterface.threadLock`. Compile-time game, SE, BepInEx and Mono.Cecil members link
  (`AbiCheck --plugin` PASS).
- SHCDESE `GameUnit` (Pack=1, size 1168): `r_CurrentSpeed2` 0x346, `r_CurrentSpeed` 0x348, `r_SpeedBonus` 0x2BA,
  `r_AIState` 0x2BC, `r_ContextCurrentPositionTileId` 0x400, `r_CurrentHealth` 0x3C4, `r_MaxHealth` 0x3C8; +0x2B8 is
  the unnamed `N000000AA` (ushort) and +0x408 the unnamed `N000000D4` (uint; S1 reads its low byte, the walk flag
  of the carrier notes art/hoplite/CARRIER_*.md). The plugin re-checks the named offsets at run time
  (`Marshal.OffsetOf`); a mismatch makes every speed field SKIP. Note: +0x2B8 is NOT `r_AIState` (that is +0x2BC).

## Known limits

- **Batch-mode subset.** In batch mode the installed plugins do not install, or silence, part of what runs in the
  author's sessions (installed bytes, 2026-10-12): ByzantineUnits skips the unit voices of Varangian, Sentinel,
  Vanguard, Icon Bearer, Fire Siphoner and Cataphract, the ArmorOrders audio runtime and the Icon Bearer AuraRing;
  ByzantineCombatAudio bypasses its swaps and the hurt filter; ByzantinePreview's Hoplite voice and spear impact
  audio run silent. Their native hooks never run here, so PERF-02 and the error checks cover the batch-mode subset
  only (the PERF-02 check is named `[batch-mode subset]`; S0 prints the scope with the DLL hashes it was derived
  from and flags a changed DLL). Nothing is presented either: frame times exclude rendering and GPU upload.
- The placement call runs on the main thread under `EngineInterface.threadLock`; the game makes the same call on
  its simulation thread inside `EngineInterface.run` under the same lock.
- The page-realized notices (`startup-art|stage=page-realized ... elapsed_ms`) stop after 16 per assembly and
  session; S1 counts art work with the uncapped `DeferredArt.GetStatistics` deltas and keeps the notices only as
  elapsed-time samples.
- `IsRendered` uses `Camera.main`; when it throws or no camera exists in batch mode, a kind's art path can still be
  proven by realized pages or sprites, otherwise PERF-02 is SKIP (INCOMPLETE).
- Whether the Byzantine tab's Noesis UI opens in batch mode is unobserved; if it does not, the route checks are
  SKIP and the run is INCOMPLETE, never PASS.
- The meaning of +0x2B8 and +0x408 comes from the carrier notes (reverse engineering), not from a named SE field.
- An edit someone makes inside the game's lifetime (between launch and exit) cannot be told apart from the run's
  own and is put back; both versions are kept in the run folder (`game-after/`, `before/files/`).
- Binary plugin files the run changes have no before-copy (only text-like files of 4 MB or less are copied); such
  a change is reported as a failed restore action.
- Subfolders of the game's user folder (Vuplex.WebView and others) are not compared or restored, only its
  top-level files and the Saves listing.
- No live run has been made yet (2026-10-12): every in-game behaviour above is designed against the installed
  bytes but unobserved.

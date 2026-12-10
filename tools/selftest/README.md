# tools/selftest: silent background verification runs

The author, 2026-10-12: "For things you can verify by running the game without having it pop up in my face while
I'm doing other things, keep it silent and run it in the background." The rules for such runs are
[CONVENTIONS.md](../../CONVENTIONS.md) section 10 (and section 9 for the BZSTAT evidence grammar). This folder is
the harness that follows them: one silent game launch on an isolated private desktop with a test-only plugin,
evidence for log-checkable facts, and everything the run changed in the game folder put back afterwards. Visual and feel verdicts stay with
the author.

Adapted from the proven CrusaderDEHandicap self-test (branch `hc/support`, commit 56c9488:
`scripts/test_headless.ps1`, `scripts/HiddenDesktopProcess.cs`, `tests/CrusaderDEHandicap.SelfTest`).

## Required before author testing (2026-10-19)

Run this maintained background verification against the exact installed runtime candidate before asking the author to test or declaring it ready. Startup, loader, rendering and dependency changes require G0 (`-Scenario S0 -GraphicsStartup`) plus the relevant batch S0/S1/S2 diagnostics. Exhaust available script/diagnostic checks, preserve failures, and record actual frontend/render-hook progress, process exit, crash/error review and relevant loading/RAM evidence. A build/ABI/plugin-ready check alone is insufficient. An aborted or blocked run keeps the handoff pending. See [CONVENTIONS.md section 10](../../CONVENTIONS.md#10-silent-background-game-runs-author-2026-10-12) for the mandatory gate and safety conditions.

Batch/nosound coverage does not establish interactive graphics, Present hooks, input or audio. Report those unexecuted paths explicitly; the author supplies visual/feel acceptance after programmatic verification.

## What it never does

- Never starts while a Stronghold process runs, never touches a process it did not start, and stops its own run at
  once if a foreign Stronghold process appears. If one appears after the game, the remaining restore steps stop
  (the author's session owns the logs and configs from then on) and the journal says what is left. The foreign
  check is repeated right before the launch (after the before-copies and launch listings; until 2026-11-27 the last
  check was about 70 s earlier, RIG_COINSTALL_2026-11-27 finding 4); a process found then stops the run unlaunched.
- Never runs two at once on this PC, whatever `-GamePath` and `-EvidenceRoot` are (2026-11-27: a rig runner on
  `D:\SHCDE-rig\game` with its own evidence root and a live runner launched together and killed each other, because
  the install lock is per game folder and `ACTIVE_RUN.json` per evidence root). A real run (also a detached child)
  and a `-Recover` hold an exclusive handle on one fixed file, `%ProgramData%\ByzantineSelfTest\runner.lock`
  (`Enter-RunnerLock` in RunnerLib), from the start of their preflight until after the restore and the verdict;
  a second runner is REFUSED at its first preflight check (`No other self-test runner on this PC`, naming the
  holder's PID, scenario, game, evidence root and run) before it touches anything. A dry run or a `-Detach` parent
  only probes the lock and writes nothing. No parameter changes the path. The OS closes the handle when a runner
  dies, so a crash never leaves the lock held; the holder record `runner.lock.json` names the dead runner's run,
  and until that run's `run-state.json` says `done` every other runner is refused with the exact
  `-Recover "<run>"` command (only the `-Recover` of that run may take the lock; an unreadable state blocks too).
  `test_recover.ps1` alone uses `BYZ_SELFTEST_RUNNER_LOCK_FIXTURE`, which the runner accepts only when both that
  lock path and `-GamePath` lie under the temp folder (a fixture game), and refuses otherwise.
- Keeps game windows on the isolated private desktop, which is never activated or switched to. Batch uses
  `-batchmode` and `SW_HIDE`; G0 uses windowed graphics and `SW_SHOWNOACTIVATE` on that same private desktop. Every
  250 ms the runner checks the user's desktop for visible windows owned by the run or its descendants and ends
  its own job if one appears. The runner itself must be on `WinSta0\Default` so that watch is valid. The
  generic MainWindowHandle refusal applies only to batch; G0 permits its private graphics window. Crash-dialog
  suppression remains enabled (the job sets DIE_ON_UNHANDLED_EXCEPTION, `-silent-crashes`).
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
| `-byz-selftest` without either batch mode or explicit `-byz-graphics-startup` | **RefuseAndQuit**: one error line, `Application.Quit()` |
| S5 without exactly one `-byz-s5-opponents <1-7>` (whole number, no sign), or that flag with any other scenario | **RefuseAndQuit** |
| either mode with a missing/relative run folder, invalid or duplicate run/timing/scenario flags, or missing/mismatched `BYZ_SELFTEST_RUN` | **RefuseAndQuit** |
| graphics combined with batch, a duplicate graphics flag, S1/S2/S3/S4/S5, or an unavailable/mismatched current private-desktop identity | **RefuseAndQuit** |
| valid batch activation, existing run folder, matching run environment, S0/S1/S2/S3/S4/S5 (default S0), valid deadline and stall limit | **Active**; marker `[ByzSelfTest] BATCHMODE SELF-TEST RUN <id>; NOT AN AUTHOR SESSION` |
| valid nonbatch graphics activation, S0 only (default S0), all common checks, and `BYZ_SELFTEST_DESKTOP` exactly matching the actual current thread desktop `ByzSelfTest-<exact run id>-<32 lowercase hex>` | **Active**; marker `[ByzSelfTest] PRIVATE-DESKTOP GRAPHICS STARTUP SELF-TEST RUN <id>; NOT AN AUTHOR SESSION` |

Only dependency: hard on `000shcdese` (it sorts first, so nothing moves; the harness loads after `byzantine.sdk`
and before `ByzantineArmorerUI`). Proof: production-source `GuardTests` cover batch/G0 activation, refusal and graphics progress rules; BindingCheck covers harness metadata. Exact executed counts and remaining coverage belong in each run receipt.

`-S2CadenceObserver` is a default-off temporary diagnostic for batch S2 only; the runner refuses it with
any other scenario, graphics startup or recovery. It survives detach forwarding and appears in the dry-run plan
and `run-state.json`. Only the copied child environment receives `BYZ_SELFTEST_S2_CADENCE_RUN=<exact generated run id>`;
without the switch the runner explicitly removes any inherited token. The independent pure guard enables
`GuardDecision.S2CadenceObserver` only after ordinary activation succeeds for batch S2 and the token matches exactly:
absent/empty is off, a nonempty mismatch or non-S2/graphics token refuses, and an inactive harness stays inert.
The observer has one activation attempt per private process and retains its complete owner and bounded buffers
until process exit after any Enable attempt; capture retirement and proven entry restoration do not establish
native quiescence or authorize freeing those resources. Its narrow consumed-cadence evidence does not establish
full displacement, drawn gait or the four broad Sentinel/Icon verdicts; missing, overflow and fault coverage
remain SKIP/fault.

## S1 loaded DDS body preflight (default OFF)

`-S1DdsBodyPreflight` is permitted only for batch S1, excluding graphics and
recovery. It survives detach forwarding. The runner sets the copied child's
`BYZ_SELFTEST_S1_DDS_BODY_RUN` to its exact generated run id only for opt-in;
without the switch it removes any inherited token. Do not set this token by hand.

The required `S1 DDS loaded Mono bodies (no Hooks)` check runs once immediately
after Census and before editor-map demand. It admits six already-loaded owners
by exact identity/module/MVID/path/size/hash before the non-inlined eleven-body
qualifier. Missing or lazy owners refuse; there is no force-load, retry or demand
warming. A false result writes required FAIL and finishes before map setup.
Read back six `s1-dds-owner` rows and the `s1-dds-preflight` terminal from the
actual result file; a missing terminal is incomplete evidence. Only normal
helper return proves `methods_validated=11` and ManualApply qualification.
`helper_entered` alone means the dispatch reached the attempt, not success.

Terminals state `method_signature_mode=decoded-runtime-types-and-modifiers`
and `raw_methoddef_blob_checked=false`: raw MethodDef signatures are static
provenance only; the retained raw local signature is a StandAloneSig contract.
This entry invokes no selected target and constructs/applies no Hook. Ordinary
S1 may use its existing later probes. Default-OFF binding, actual Mono APIs,
Evidence persistence and opt-in readiness require separately admitted native
runs of the committed harness. No decoder/GPU/pixel/performance claim follows.
See the [0.1.1 changelog](../../runtime/selftest/CHANGELOG.md) for exact private
qualification evidence and its desktop/stub boundaries.

## Cold-run measurement (2026-12-03; proposal `runtime/units/recipes/0.1.77.8-cold/README.md` section 4)

- **Deterministic slow reads, `-S1ColdReadDelayMs N` (default 0, off; 1-2000, batch S1 only).** The runner sets
  `BYZ_SELFTEST_READ_DELAY_MS=N` in the game child's environment only (the parent and the user environment are
  unchanged); without the option it removes any inherited value. Other scenarios, G0 and `-Recover` refuse it; it
  survives detach forwarding. The Byzantine page loader (Units/Preview, startup-perf's side) honours it only under
  the MamelukVoiceTest self-test gate (batch mode, `BYZ_SELFTEST_RUN`, `-byz-run` with that id, `-byz-scenario`,
  `-byz-selftest`), sleeps N ms before every page-file read on whichever thread reads, and writes one
  `event=read-delay delay_ms=N gate=on|off|invalid` row per plugin. The runner reports that row as a NOTE in
  overall.txt ("acknowledged by ..." or "NOT acknowledged ..., so this run had no added read delay"); a `gate=on` row
  in a run that requested no delay FAILs (`No page read delay without -S1ColdReadDelayMs`). It tests that slow
  reads never block the Unity thread; it does not reproduce the game's own cold behaviour.
- **Cold/warm label (S1 and S5, every run).** Before its before-state hash, the runner records system uptime
  (`Win32_OperatingSystem.LastBootUpTime`), the NTFS last-access setting (`NtfsDisableLastAccessUpdate`) and, per
  `BepInEx/plugins/Byzantine*` folder, the page files' (`*.dds`) count, size and newest last-access time, metadata
  only (`page-cache-state.json`, a NOTE `page cache before the run: ...` in overall.txt). NTFS stores a newer last
  access only when it is more than an hour after the stored one, so a stored age A means no page read for at least
  A - 60 min. Labels: `cold` (no page read since boot), `idle` (stored age over 60 min), `warm`, `unknown` (updates
  off, unreadable, or no page files). The before-state hash then reads every file under `BepInEx/plugins` (about 6.9
  GiB, the pages included) a few seconds before the launch, so the label describes the system before the run, not
  the page files' cache state at the game's first read.

## Verdict

`result.txt` and `overall.txt` start with **PASS**, **FAIL** or **INCOMPLETE**. FAIL: any FAIL check. INCOMPLETE:
no FAIL, but a required check is SKIP (or an expected check was never reported): something the scenario promises
was not measured, for example no Byzantine unit placed, PERF-02 without the art path having run, the author's
editor button not reachable, or the roster config unreadable. A run is PASS only when every required check
PASSed. Optional SKIPs are marked `SKIP (optional)` (S1's travel speed, which S2 measures). `MEASURE` lines carry
numbers (S2's speeds) and never change the verdict. Runner exit codes: 0 PASS, 1 FAIL, 4 INCOMPLETE, 3 refused.

Modal dialogs (2026-12-04, N1 run A run-20261204-015313): a visible standard dialog (class `#32770`) owned by the
run's processes on the private desktop for 20 s ends the run at once as FAIL `The run ended normally: blocked by a
modal dialog: '<title>': <its static text>`; the text and window go to `<run>\modal-dialog.json`, and the restore runs
as usual. Before this the game waited for a button nobody can press until the timeout. Separately, every Script
Extender mod-compatibility line `[PrepareAllAndCheckCompatibility] ... unmet dependency ...` in the run's
`LogOutput.log` is a runner FAIL `Script Extender mod compatibility check: no unmet dependency` with the messages.

Known issues: an Error/Fatal record listed in committed `known_issues.json` (ordinal source/level and the tracked cause's full identifying text, bounded by `max_lines`) is reported `KNOWN <row>`. Distinct observed records in either disk or listener still exhaust that budget; unapproved or over-budget records FAIL. Equal source/level/text across disk and listener is not occurrence identity. If that overlap is otherwise covered but cannot be correlated, its check is required SKIP/INCOMPLETE; a definite error takes precedence. This includes old pre-listener events, deferred disk flushes and delayed callbacks beyond the census read. Capture and raw evidence remain unchanged. Each known entry names a tracked open row; the runner copies the list into the run folder and records its hash. See the [occurrence-accounting incident](../../runtime/selftest/KNOWN_OCCURRENCE_20261112.md) for actual regression results and remaining runtime limits.

## Scenarios

- **S0 batch boot census (without `-GraphicsStartup`).** Waits for the Script Extender's LibraryLoaded and the main menu; one BZSTAT line per loaded
  BepInEx plugin (GUID, version, DLL path relative to the game, SHA-256 from disk); every Byzantine DLL's SHA-256
  in the result header; per-source Info/Warning/Error counts from `LogOutput.log` (complete since the launch) and
  from an `ILogListener`; FAIL checks for: a Byzantine plugin refused by BepInEx (`Chainloader.DependencyErrors`
  and BepInEx's own `Error loading [..]` / `Could not load` / `Skipping` lines, which a throwing plugin load gets
  without any DependencyErrors entry); a BepInPlugin GUID declared by a Byzantine/companion DLL on disk but not
  loaded with an instance; Error/Fatal lines of Byzantine/companion sources (verbatim); Unity Log and Script
  Extender errors that name a Byzantine plugin (Unity Log lines reach only a listener: `WriteUnityLog = false`;
  the SE asset-mod "Mod has no info.json" scan line is a packaging NOTE); the `ABI guard:` line; a startup
  timeline for #60 (NOTE plus BZSTAT `topic=startup`: each plugin loaded after the harness, from its BepInEx
  `Loading [..]` line to the next one, that is its constructor and Awake, then chainloader complete to the SE
  `ViewModel Linked [SEMainMenuContainer]` line; batch mode, so the game's own share differs). It states the
  batch-mode scope (see Known limits), then creates a disposable editor map (`createNewMap(160, BUILD)`, never
  saved), records whether its simulation ticks, and quits.
- **S1 placement timing and stat readback** (PERF-02 freeze, P-12 speed). S0, then on the editor map: dumps the
  installed roster profile and its config switches (BZSTAT `kind=profile`); places 3 of each stock reference
  (Crossbowman, Spearman, Skirmisher, Archer, Bedouin Healer, Fire Thrower, Horse Archer, Knight, Swordsman,
  Pikeman) with the native editor tool, then 12 Vanguards and 3 of every other Byzantine key the installed plugins
  offer (UnitCatalog: Sentinel, Fire Siphoner, Cataphract, Icon Bearer, three Varangian loadouts; editor-menu
  externals: Hoplite, Border Rider), all for player 1, around the game tile at the screen centre (the
  Byzantine units nearest, so they are drawn). One player since run-20261014-112630: players 1 and 2 on tiles
  1-6 apart fought, units died, later placements reused their slots and the fight loaded the later frames; the
  readbacks are keyed by the created unit and its global id, so a reused slot reads as gone. Arming is the author's route: the "Place Byzantine Troops" tab's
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
  - **PERF-02** (`-StallMs`, default 100 ms, CONVENTIONS 9.8): PASS only when every Byzantine kind's art path
    demonstrably ran (pages or sprites realized in its windows, or a unit drawn), no Byzantine placement call is over
    the limit, every Byzantine window frame passes the accepted frame rule below, and the stock baseline is under the
    limit. A stock baseline itself over the limit makes the check SKIP (inconclusive) unless a Byzantine window
    exceeds it by more than the limit (FAIL). The worst stock and Byzantine windows are printed side by side.
    Accepted frame rule (lead, 2026-11-27; since 0.1.21; `Perf02GcAcceptance.cs`, definitions in
    `runtime/units/recipes/0.1.77.6-perf02e/README.md` "Exact definitions for the S1 check"):
    (1) a Byzantine window frame without a collection is at most the limit; (2) a frame holding a collection passes
    when (a) it is at most the limit after the run's own GC cost and (b) the Byzantine window GC rate is at most 2x
    the stock rate; (3) no Byzantine window frame over 150 ms, and (amendment b5b5a5c5, 0.1.22) no other frame of the
    placement phase (stock windows, between windows) over 150 ms that holds any of our rows: work rows of its
    interval, ByzantineUnits `alloc-frame` rows (written at frame F for growth during F-1) and `event=art-phase` rows of
    a `Byzantine*` plugin whose utc lies in [frame_utc - frame length, frame_utc]; such a frame without our rows is
    reported (`topic=perf02-frame-reported`), not counted. Since 0.1.26 (lead, 2026-12-03, run-20261203-165549 frame
    5779) such a frame with our rows counts only when frame time minus our rows' time is under 150 ms or our rows
    are at least half of the frame; otherwise it is reported with both numbers. Our rows' time (0.1.27, startup-perf's
    definition, `runtime/units/recipes/0.1.77.9-engine-reads/README.md`): the top-level Units/Preview phases
    (`driver-panel`, `driver-refresh`, `driver-late`, `driver-menu`, `tab-click`, `place-call`), plus `hook-covered`
    (its `outside_ms` when present, else all of it), plus the `parent_id=0` art rows of CataphractTest and
    IconBearerController; not engine-wait/hold, alloc-frame, nested phases or other art rows (they lie inside). Such
    an art row without `elapsed_ms` keeps the frame counted. Byzantine placement-window frames are unchanged (lead). (2b) as amended (c1bc06060, 0.1.22; the collector-mode row
    of run-20261127-172740 showed `incremental=true`): only blocking collections count, a GC row matched to a long-frame
    record (over 50 ms), in that record's window; the all-collection rates are reported for reference. Units 0.1.77.7's
    `tab-click` and `tab-native` rows are work rows. Since 0.1.25 Units 0.1.77.8 / Preview 0.1.18.8 `engine-wait` and
    `engine-hold` (matched by `lock_frame=`) and `hook-slow` (by `frame=`) are work rows too, for (3) and attribution;
    only `hook-slow` disqualifies a GC-only frame (a collection's pause inflates lock waits and holds). MEASURE
    `S1 PERF-02 engine lock (engine-wait vs engine-hold)` reports per run both stages' totals and maxima, per
    Byzantine window the largest rows and every hook-slow row (`topic=perf02-engine`, `perf02-engine-window`,
    `perf02-hook-slow`). Inputs: every long frame (each record carries
    `unity_frame`, Time.frameCount, which the ByzantineUnits/ByzantinePreview `event=frame-phase` rows are matched by:
    a `stage=gc` row of frame F reports collections during frame F-1, the record taken at F), every placement window
    (a GC row's window by its utc inside `[start_utc, start_utc + window_s]`) and the frame-phase rows of the
    uncapped harness log capture (the disk log when the capture is capped). Our work in a frame = `driver-panel`,
    `driver-refresh`, `driver-late`, `driver-menu`, `hook-covered` (by its `paint_frame`), `place-call`,
    `place-native` rows of 2 ms or more. Run GC cost = median frame length of the GC-only long frames between the
    first window open and the last close; none: such a frame is INCOMPLETE. (2b) = gen2 collections per window-second
    in Byzantine against stock windows, the stock count floored at one. Verdict per Byzantine window frame over the
    limit, in order: over 150 ms FAIL (3); no collection FAIL (1); cost not measurable INCOMPLETE; over the limit
    after the cost FAIL (2a); rate over 2x FAIL (2b); else PASS (2). Without ByzantineUnits frame-phase rows (Units
    absent, older than 0.1.77.4, not loaded) the GC parts are INCOMPLETE and frames over the limit are judged by (1)
    alone: never PASS. Records: BZSTAT `topic=perf02-gc` (evidence, cost, both rates), `topic=perf02-frame` per
    judged frame, `topic=perf02-gc-frame` per long frame holding a collection. GuardTests reproduce the amended
    reference dry run's verdicts on run-20261127-153351, -163333 and -172740 (fixtures in `GuardTests/fixtures`).
    Tab-click baseline (0.1.23, measurement only, never a gate): before the first Byzantine placement S1 clicks the
    first visible stock troop tab (setup page), the stock Bedouin tab through its own Click route (measured), the
    setup tab, then the Byzantine tab (measured, first open with the Mameluk voice probe); after the ghost probe the
    setup tab and the Byzantine tab again (measured). Per click BZSTAT `topic=perf02-tab-click`
    (`which=stock|byzantine-first|byzantine-second`: frame dt/sw/script, next 10 frames max, GC, Units 0.1.77.7
    `tab-click`/`tab-native` rows with `alloc_bytes`, our share, other rows, pre- and post-state) and the MEASURE line
    `S1 PERF-02 tab-click baseline`; tab rows absent before Units 0.1.77.7 or under 2 ms are reported, not failed.
    Before the first placement S1 waits (at most 45 s) for Landscape themes' deferred art load when that plugin is
    loaded (its LPD snapshot line with `loading=0 art_loaded=1`): the load starts 6-8 s after the editor map, holds
    the main thread about 7 s (ground atlas, 4144 tree frames, olive frames), and fell inside the stock Crossbowman
    windows of run-20261015-193200 and run-20261015-212710, making both PERF-02 checks SKIP. The wait is a NOTE.
  - **Identity**: a stock unit "stays stock" only when every Byzantine identity reader that could claim its
    carrier is bound (Units `TryReadTag` and both Preview readers); otherwise SKIP naming the missing reader.
  - Speed outcome (travel) is an optional SKIP: S1 orders no movement (S2 measures it).
  - **Placement preview (#2, S-EDITOR-02)**, after the readbacks (`EditorGhostProbe.cs`; optional checks, so a SKIP
    leaves the verdict alone, a FAIL is a FAIL): arms one item of each Byzantine kind through the same route, then
    the stock Skirmisher and Knight tools as controls, and hovers each over one tile 6 east of the centre with no
    click. A hook on `EditorDirector.preDLLCallActions` sets the editor's mouse tile (`mouseTileX/Y`, from
    `GameMap.mapGameTileToTilemapCoord`) and `overNoesisUI` false for that call only, so the editor makes its own
    hover request (mouse state 0, `PlaceMapperItem(..., constructingOnly true, 0)`); the hover is refused when the
    editor's mouse state is not 0, and a unit created during a hover is a FAIL. Outermost hooks on
    `SpriteMapping.SetBodySprite` (the two `GameMap.mouseCursorGO` renderers) and `GameMap.addUpdateFly` (id, file,
    image, `gameObjectType`, info), plus any `GameMap.chimps` entry that appears during the hover (no unit is
    created then), record where the preview is drawn; LateUpdate compares what each preview renderer
    shows with the stock sprite of its request (`SpriteMapping.getBodyImage`). Verdict (`GhostVerdict.cs`,
    GuardTests): a Byzantine kind PASSes when no sample shows the stock sprite and FAILs when any does (the donor
    preview of #2); a stock control PASSes only when every sample is stock; no preview drawn is SKIP. BZSTAT
    `kind=editor_ghost` per kind. Why flies too: the Units/Preview ghost code changes only the case-5 cursor, the
    author's logs never show it drawing, and the Expansion mod's EDITOR-01 diagnostics saw `cursorPaints=0` while
    the armed carrier file was painted at image 1 on unbound pooled sprites. So a renderer of no fly or unit entry
    alive before the hover, painted during it, is sampled too (`paint`). Census in each detail and BZSTAT line,
    because the 2026-10-15 run (`run-20261015-164814`) drew nothing in 360 hover ticks, stock controls included:
    the hover's `EngineInterface.PlaceMapperItem` calls, the draw records `GameMap.processTestMap` received by type
    (case 5 is the cursor), every `SetBodySprite` call, and the hover tile against the engine's render bounds.
    The rerun (`run-20261015-193200`) found the preview there: no cursor record, but an unbound pooled `simpleSprite`
    painted with the donor's body sheet at image 1 (Vanguard: file 212 `body_skirmisher-0`, the same as the stock
    Skirmisher control). So a `paint` sample is judged only on a unit body sheet (stock sprite `body_*`); a pooled
    marker painted in every hover, stock controls included (file 172 image 261 `floats_new-260`), is listed, not judged.
    That sprite is a pixie (`GameMap.addUpdatePixie`, draw records 8 and 9, kept in `GameMap.pixies`): since then
    the census counts every record type and the pixie records, and a pixie that appears during the hover is sampled
    as `pixie` (its `type`/`state` request against what it shows), judged by the same body-sheet rule.
- **S2 measured travel speed** (P-12, [REPORT](../../docs/issues/unit-speed-20261012/REPORT.md)). S0, then on the
  editor map:
  - **Why the editor map.** Units move in the editor's simulation: the author's 19:06 session (LogOutput sha256
    215198668d55...) placed Vanguards "in the editor" (lines 1287-1340) and moved them there (VANGUARD_ROUTE state 101
    with native movement slots at 1446-1449, Static preview `editor=True ... sim=True`, no map start in between), and
    SE OnTick fired there (the roster's OnTick HP writer logged "Exact byzantine:vanguard HP" at 1343, 1364). The
    editor's simulation is the game's own tick (Director.runSimTickTest -> EngineInterface.run -> DLL_RunTick, decompile
    Director.cs:156,407, EngineInterface.cs:6783) and SE raises OnTick inside that native loop (SE v2.14.1
    BulkTimeDetours.cs). A skirmish would not help: the tagged units are placed only through the editor routes
    (EditorPanel needs IsMapEditorMode); in a skirmish only Garrison recruitment makes them.
  - **Probe first.** One stock Crossbowman is ordered 8 tiles; it must come at least 2 tiles (Chebyshev) closer to the
    target within 160 OnTick events (a world-position change alone, a settle or a nudge, does not count). Order routes,
    in this order: `tribe`, the player's order (SE `GameTribeManagerAPI.IssueMoveHereCommand` on the unit's own
    one-unit tribe; writes nothing); `plugin`, the installed plugins' order (SE `GameUnitManagerAPI.MoveToTile`, then
    `r_AIState = 101` only when the unit accepted the route: target tile = the order, path flags & 2, path length > 0,
    exactly as ByzantineUnits FireSiphonerRange does, Units 178aedb3 decompile :252-255; VanguardPitchScoop.MoveTo and
    MountedHybrid HybridController also set 101 after their order). `MoveToTile` alone plans a path; every installed
    caller sets the AI state itself. That write is the harness's only unit-field write (registry line
    `topic=s2-order-route`). Every order logs its route, the unit's tribe and whether it is a one-unit tribe, and the
    target/path state before and after (`s2_order`); an order counts as accepted only when the target or the path
    changed. No progress under either route: `SKIP S2 probe` (required), the run is INCOMPLETE and no speed is reported.
  - **Area.** 27 lanes (3 columns x 9 rows, rows 4 tiles apart, columns leg+6 apart) and a probe lane around the screen
    centre, else the map centre 400,400; every tile of every straight and diagonal path must be inside the map diamond
    and walkable without a building (SE `GameTileManagerAPI`); legs of 20 tiles, else 16, else 12. Lanes of unequal
    height make the area check SKIP (the speeds are still measured).
  - **Units**, all for player 1, through the editor route S1 verifies (`EditorPlacement.cs`, shared): Crossbowman x2,
    Spearman x2, Archer, Maceman, every stock carrier (Skirmisher, Fire Thrower, Knight, Bedouin Healer, Swordsman,
    Pikeman, Horse Archer), every Units catalog variant (Vanguard until both shield shapes, `VanguardShieldFor / 9`, are
    present, at most 4; Sentinel, Fire Siphoner, Cataphract, Icon Bearer, three Varangian kits) and the Hoplite and
    Border Rider editor actions. A kind the author's entry cannot place is reported and not measured.
  - **Order-route coverage.** Legs 0–3 request the probe-proven route with the existing per-unit fallback.
    Legs 4–7 request the existing plugin route for every unit, giving target and carrier references four shared-route
    opportunities across axis/diagonal out-and-back moves. Native path acceptance and clean travel remain required;
    comparisons still use the same leg and actual route, with at least two clean shared target legs. This does not
    establish tribe-route target parity or observe Sentinel/Icon writes inside native movement updates.
  - **Legs.** Eight: axis out 20, back, diagonal (+1,+1) out 20, back, twice; every unit ordered in the same frame under
    `EngineInterface.threadLock`. Every SE OnTick samples every unit TWICE: the harness's first handler (subscribed at
    LibraryLoaded, before the roster and Hoplite writers) and a second handler subscribed when S2 starts, last in SE's
    invocation list (OnTick is one multicast delegate called in subscription order: SE v2.14.1
    StrongholdFrameProvider.cs:105, GameTimeManagerAPI.cs:137-141). So every speed field has a value before and after
    the OnTick writers of that tick. Sampled: world and tile position, target tile, `r_CurrentSpeed` +0x348,
    `r_CurrentSpeed2` +0x346, `r_SpeedBonus` +0x2BA, +0x408 (byte and uint), +0x2B8, `r_PathPlanRelated1` +0xF0,
    `r_AIState`, path flags, path index and length, substep, tribe, last tribe command, `r_AliveTicks1` +0x34C, the
    roster writer's `MovementAdjustments` and the Hoplite writer's `SpeedApplications` (GLOBAL counters, read in both
    handlers: `roster_global_in` = steps between the two samples of a tick, `roster_global_out` = steps outside that
    bracket, which would mean the ordering assumption broke), and the unit's roster speed record (`AppliedSpeed` while
    active, and whether it wrote at this tick's +0x34C marker). Ticks are OnTick EVENTS (one per native tick that ran);
    SE's tick argument is `Director.simTickCount`, which advances even when `EngineInterface.run` finds no free render
    buffer and never calls DLL_RunTick (decompile Director.cs:407 then :426; EngineInterface.cs:6763-6764, :6800), so
    it is kept beside the event count and their difference is reported as dropped native ticks. A leg ends when every
    unit arrived and stood still 16 events, stopped, never moved (240 events), or at 2400 events / 120 s. Process
    memory (private bytes, working set, GC) and the uncapped art counters are logged after every placement and every
    leg (`kind=counter topic=s2-memory`), so a cap hit mid-run shows where memory went.
  - **Results per unit**: pace = tiles / OnTick events from the first tile entry toward the target to the arrival tile
    entry (Chebyshev distance d to the target; progress = d reaching a new minimum; arrival = first tick with d = 0, and
    the unit must still be there at the end), so neither the order latency nor whether the world position updates
    continuously or once per completed step enters it. Only CLEAN legs are paced: no stall (a per-tile progress gap
    over 2 x the median), no detour (a tile more than 1 off the straight line, or 2 tiles of backtracking), no leaving
    the target after arriving; an unclean leg is named in the MEASURE line and the travel line (WARN). Headline: the
    median over AXIS legs (ticks per tile; tiles/s at the nominal 40 ticks/s, Director.engineFrameTime 0.025 s,
    Director.cs:85; SE DeterministicClock.BASE_TICKS_PER_SECOND 40), the diagonal median apart; a leg that lost native
    ticks inside its pace window is left out of the absolute pace (kept in the ratios, which compare units on the same
    leg). Ratios to Crossbowman, Spearman and the stock carrier: median over the unit's clean legs of its pace over the
    references' clean pace on the same leg ordered through the same route, with the number of legs. Also: the
    dominant +0x348/+0x346/bonus/walk while moving (after the writers; before-writer signature beside it), the speed
    bonus `r_SpeedBonus` (reported as "speed bonus", never as the drawn gait), the dominant AI state and its share,
    `GetDefaultSpeed(carrier)`, the speed-field change series (`tick field old->new`, BZSTAT `kind=move`, 48 per unit
    and leg in bzstat.log, all in the CSV), its flips (A->B->A) before and after the writers, and per field the ticks
    it was re-applied by an OnTick writer (before != after) and put back between ticks. Files: `speed-<unit>.csv` (every
    sample, both values), BZSTAT `kind=registry` (the four speed writers seen in the installed bytes, which of them
    are observable at OnTick, `WARN conflict=true` for Sentinel and Icon Bearer, the harness's own order route),
    `kind=profile` (targets and defaults), `kind=sight` (at rest, with the identity read back for stock units too),
    `kind=travel` (per unit and leg), `kind=counter` (probe, area, legs, memory), `kind=summary topic=s2-unit`, and
    `MEASURE S2 <label> u<id> [<key>]` lines in result.txt. (CONVENTIONS 9.1 has no `kind=observed`: 9.6's observed
    outcome is `kind=travel`.)
  - **Verdicts** (`S2Analysis.cs`, proven offline by GuardTests; every per-unit check is named
    `S2 [<key>] <label> u<id>: ...`, so two units of one label stay apart). FAIL only on internal contradictions of a
    tagged unit: (1) it did not arrive (and covered fewer than the reference's tiles - 1) in a leg where its reference
    (carrier, else Crossbowman), ordered through the same route, arrived; (2) a speed field, before or after the OnTick
    writers, flips more than K=4 times in a leg while its stock carrier (same chimp only) moved and stayed at K or
    less; without a carrier, or for Sentinel and Icon Bearer, whose writers run inside a native update, this is a
    required SKIP, never PASS (a fight inside one tick is not observable at OnTick); (3) its pace is more than 20 % off
    stock units moving cleanly with the SAME effective speed fields, same leg, same route, in at least half of at
    least 2 comparable legs (fewer than 2: required SKIP; stock units with equal fields that disagree: optional SKIP;
    Sentinel and Icon Bearer: required SKIP). Targets: data in `tools/selftest/s2_speed_targets.json` (copied into the
    run folder), one entry per key with a `confirmed` flag. The author confirmed all eight targets and the 10 %
    tolerance on 2026-10-16; Hoplite matches Spearman and Fire Siphoner matches Crossbowman. A target is
    PASS/FAIL only when it AND the tolerance (`target_tolerance_confirmed`, 10 % per REPORT acceptance 3) are
    confirmed, with at least 2 clean legs shared with the reference through the same route and at least half the legs
    arrived; else `SKIP ... target unconfirmed (P-12 REPORT)` or `not enough evidence` (required), so the run is
    INCOMPLETE. A gait in a target stays a required SKIP until the drawn gait bank is measured (a future drawn-gait census). The
    author's later ruling becomes PASS/FAIL by editing the table, no code change. Stock units are measured, never
    judged; a stock unit that reads back a Byzantine identity or a roster speed record is excluded from the references
    (`S2 stock references carry no Byzantine identity or roster speed record` FAILs).
  - **Coverage** (required, expected, so a run cannot read PASS without them): `S2 every planned move leg run` (8 of 8;
    else SKIP with the reason, e.g. the time budget), `S2 every planned kind placed through the author's editor entry`,
    one `S2 [<key>]: travel measured` per expected key (the target table, the roster profiles, the Units catalog
    variants and the external editor actions; PASS needs at least 2 clean legs; else SKIP saying whether the key was
    not planned, not placed, excluded or short of legs) and `S2 every expected Byzantine kind measured`.
  - Default `-TimeoutSeconds` 900 (S0/S1: 480); the driver starts no leg with less than 165 s left and reports the legs
    it measured.

Every unmeasurable check is SKIP with its reason, never PASS. A missing installed member is SKIP naming it.

- **S3 native Armorer employment/setup probe (P-11).** Uses the actual ordinary Free Build frontend route for the pinned shipped `Cactus Valley.map`, loaded read-only. File-only FBCB native, BC8 managed and map SHA gates run once before the new header/native calls. The real builtin parser receives the stock catalog's lowercase absolute key/original absolute path and supplies `RestartMapInfo`; the published VM calls `PreStartMapMission`, then public `StartMap` once. Stock `postLoading` handles native success; the harness does not call it twice. Required ordinary-map admission waits for native MAP2, managed BUILD, a fresh native snapshot and two distinct new ticks with no editor/network state. S0/S1/S2 keep their editor paths.
  - The former editor fixture proved five native prefabs/13 parts but failed natural employment: native D1AD0 skips peasant respawn for editor mode1. Advancing editor ticks did not prove economic population growth. S3 now requires ordinary initialization before any prefab; a source/build/static PASS is not native hiring observed.
  - Retains a live owned native Keep1 main identity when present; other Keep identities are explicitly refused. If absent, creates the audited nine-part Keep. Then places native hovel, granary, Armory and Armorer using normal native validation/free fixture placement. Reports four new calls/four captures with a retained Keep, or five/thirteen with a new Keep; retained auxiliaries are not claimed as new captures. No redundant stores prefab, direct unit creation, population/worker-link/timer/production-choice writes or terrain edits occur.
  - Searches at most 64 deterministic pitch20 layouts, at most one full candidate per frame/10 seconds. Every new padded reservation must be inside the native map diamond, valid, unoccupied, walkable, uniformly flat and disjoint before the first prefab. Rechecks each next envelope after native placements; no clear layout means FAIL, not a placement bypass. Native baseline player counts and retained Keep identity are logged separately from the new captures (24 spawn/128 event caps).
  - Setup has a separate required verdict: all requested primary building types exist with live identities, native Keep/housing initializes within 15 seconds, and public player APIs supply popularity, full rations/no taxes, 100 bread and 10 iron with native stock readback.
  - Employment is a separate required verdict: within 120 seconds / 4800 OnTick events, the workshop's actual worker must be a live owned Armorer whose reciprocal workshop slot/global links agree. The same worker global must appear on two distinct simulation ticks. Missing setup/hiring is a bounded FAIL, not assumed success.
  - Polls employment at most twice per second and emits at most 26 employment snapshots (`type=s3-employment`). Stops at the first reciprocal Armorer identity stable across two distinct ticks. AI state, workshop iron/Heavy and player stock are observations only. These do not validate Medium forging, pickup/yield, delivery, rejected-deposit bookkeeping, deletion, retry or save/load; those P-11 cases remain open.
  - The exact fresh JustBuild route sets native gameType2/runtime BUILD3; header fileKind0 is a separate normal-file classification. Native automatic saves require network-manager mode nonzero/non99; JustBuild initialization clears it, and fresh normal-map postprocessing clears it again after deserialization. No autosave setting/path or raw field is changed. The native-mode/single-player guards remain active. This bounded pinned-route finding does not qualify arbitrary third-party writes or make a runtime Saves-untouched claim before the guarded run. The selected synchronous scene/load chain has no direct display/fullscreen/cursor-lock/desktop-focus calls; the existing private-desktop/window/resource guards remain mandatory.
  - Batch only; graphics mode remains S0-only. Default timeout 900 seconds and at least S2's 16 GiB job / 6 GiB physical preflight profile, even with lower explicit minimum overrides. Existing RAM reserve, memory watchdog, storage, install-lock, committed-build and restoration gates stay in force. A source-admitted probe is not an observed native employment result.

### S5 skirmish AI/unit stress (2026-11-26, source and offline tests only)

`run_headless.ps1 -Scenario S5 -S5Opponents <1-7>`: an ordinary skirmish against N computer lords with staged military
load. Plan: the committed `tools/selftest/s5_stress_plan.json` (schema `byz-s5-stress-plan/1`, copied to
`<run>/s5-stress-plan.json`, its SHA-256 in every result). The copied bytes must match the plan the runner checked against the launch memory floors. One run serves one opponent count; run it once each for 2, 4
and 7 opponents. Source: `runtime/selftest/src/ScenarioS5Stress.cs` (driver), `S5StressContract.cs` (pure rules,
GuardTests). Live runs so far: run-20261127-130958 / -131804 (start and memory fixes) and run-20261127-133339
(harness 0.1.15, 2 opponents, all three steps, two exact save/load cycles, END INCOMPLETE 19 PASS / 0 FAIL). The
0.1.17 changes below (front spawn, init wait, kill counting, accounting, pause gap) are [unverified] until a live run.

- **Start.** After the S0 census, at the main menu: the first plan map whose real builtin header parser
  (`MapFileManager.GetFileInfoFromFileName`, folder 1) reports a multiplayer map with at least N + 1 players (plan order:
  The Killing Plains, MP-Valley of the lords, Happy Land, Conquest, The Valley; an offline header read lists all five as
  8-player maps). Native skirmish defaults from `EngineInterface.initMultiplayerGame(true)` (the skirmish menu's own
  first call), then game speed 40 and `autosave` 0. Slots: human 1 with the author's colour, computer lords in slots
  2..N+1 with the plan's distinct lord types (full type `lordType*8+1`, `MPLobbyMember.SetSkirmishPlayer`), each its own
  team (the stock start turns one-member teams into team 0, no alliance), other slots empty (`-9999`). Route: the stock
  in-game Restart entry `MainViewModel.FRONTMultiplayer.RestartSkirmishGame(RestartSkirmishMapInfo)`, which builds the
  lobby, registers the computer lords, loads the map and starts the simulation. The briefing it opens pauses the game;
  S5 invokes the briefing's own Resume handler (`MainViewModel.ButtonBriefingResume`). Admission (required check `S5
  skirmish started ...`): simulation running and ticking on two distinct OnTick counts, unpaused, not editor, managed
  `game_type` 3 with `Director.SkirmishModeGame`, no network game, local player 1, and exactly N live computer lords in
  slots 2..N+1 (`GamePlayerManagerAPI.IsAIPlayer`, `GetAlivePlayerIds`). SE counts a player alive only once it has a
  lord unit (`r_LordUnitId != 0`), which the first live run (run-20261127-130958) showed is not yet true at the first
  ticks: admission polls until every expected lord exists and fails only after `start_seconds`.
- **Limits.** `S5 native unit pool limits recorded`: the engine's own `PlayState` counts and limits
  (`GameData.lastGameState.chimps_count/chimps_limit`, tribes, structures) and the SE unit record span
  (`GameUnitManagerAPI` array, records 1..9999; SE `GameUnitManager.NativeUnitSlotCount` 10,000 with record 0 reserved).
  Records are shared by military, civilians and animals; the military count uses the plan's explicit allowlist (lords
  counted apart).
- **Stock Extreme Troops (explicit opt-in; live verification pending).** Add `-S5ExtremeTroops` to batch S5 to set
  only `MultiplayerSetupData.extreme_troops` on the existing stock start. Omission preserves the original defaults;
  other scenarios, graphics startup and recovery refuse the switch. It is passed as `-byz-s5-extreme-troops` and an
  explicit Boolean in detached parameters. Before staging, the driver must read the actual returned stock setup,
  require `extreme_troops == 1` and `PlayState.chimps_limit == 9999`, and retain the occupied-record census and
  400-record reserve. Missing or inconsistent readback refuses staging. This selects no raw limit write or new hook,
  changes no plan/schema or resource budget, and does not persist a new user setting: the existing runner transaction
  preserves/restores the game/user configuration files it covers and verifies its protected files and Saves listing.
- **Naval reachability census (0.1.43, explicit opt-in, default off).** `-NavalReachabilityCensus` (batch S5 only;
  other scenarios, graphics startup and recovery refuse it) appends `-naval-reachability-census` to the game command
  line. ByzantineNaval 0.2.9.11+ then registers its test-only 0xE2610 census and a 3-call positive control and logs
  `REACHABILITY-CENSUS-ROUTE`, `REACHABILITY-CENSUS-CONTROL` and periodic/quit `REACHABILITY-CENSUS reason=... outside=..
  outside_changed=.. control_seen=<n>/3 ...` lines (APIShared #202 item 2: S5's computer lords run the unrelated
  0xE2610/0xDB650 callers that N1 never does). After the game the runner copies the last summary, the control and the
  route line into one `[runner]` line: PASS when the last summary has outside > 0, outside_changed 0 and control_seen
  3/3, otherwise a NOTE (never a FAIL). Production Naval is unchanged without the argument.
- **Steps** 500, 2,000 and the 10,000 requested military target, in total over all players. The ordinary setup observed
  on The Killing Plains reports `PlayState.chimps_limit` 2999 (run-20261127-131804): the native allocation-ID search
  bound is 3,000 with ID0 reserved. Stock Extreme Troops selects a bound of 10,000, exposing the existing 9,999 shared
  IDs; it does not enlarge the record array. Civilians, animals, existing records and the 400-record reserve still
  reduce the reachable military total. A capped run is never evidence of 10,000 simultaneous military units. Each step is capped at what the engine
  can represent: `min(target, military alive + headroom)`, headroom = min(chimps_limit, record span) - max(engine count,
  occupied records) - `pool_reserve_units` (400, left for the lords' civilians and recruits). A cap is a NOTE with both
  numbers, never claimed as reached. The deficit is split over the players (fewest military first), spawned with the SE
  dev API `GameUnitManagerAPI.CreateUnitLocal` on walkable free tiles (3 per tile), the type drawn from the plan mix
  (spear, mace, pike, sword, archer, crossbow, Arab bow, Arab sword) by the plan seed; every return is read back (live
  record, owner, type) and its global id recorded. `spawn_anchor` `front` (shipped): one anchor per player on a ring of
  `front_radius_tiles` (16) around the rally point, at the angle of that player's meeting point, tiles 0..30 around it
  that are at least 3 tiles nearer that anchor than any other (`S5Anchors`), so the armies start about 24-28 tiles apart
  and meet inside the move window; `lord` is the run-20261127-133339 placement (3..30 tiles around each lord, which
  left the armies so far apart that only 20 of 438 ordered units reached their meeting point in the 60 s move window). The step is judged only once no unit it spawned is still
  `AliveState` 1 NeedsInit (window `spawn-init`, at most `spawn_init_seconds` 30): run-20261127-133339 judged right after
  the spawn calls, when 264 / 1481 / 162 records were still NeedsInit and not counted as alive, which read as 200 / 437 /
  2276 harness units alive; ten seconds later 464 / 1918 / 2438 were (every spawned unit). `S5 step <T>: military units
  spawned and alive`: PASS when every confirmed unit of the step is alive or was deleted with an observed event and the
  deficit was spawned; FAIL when a returned record contradicts the request, a unit is still NeedsInit at the timeout, or
  a unit left its record without an observed delete; SKIP (required) when the step stopped early or the engine refused
  spawns before the cap (the refusal count is the measured limit).
- **Per step**, windows `spawn`, `spawn-init`, `settle` (10 s), optional save/load and `post-load` (20 s), `move-orders`,
  `move` (60 s), `battle-orders`, `battle` (120 s). Move: every live harness unit is ordered to its player's meeting
  point 6 tiles around the walkable tile nearest the grid centre (400,400): its tribe's `IssueMoveHereCommand` (one
  order per tribe), or, for a unit without a live owned tribe (the human slot's spawned units), `MoveToTile` plus
  `r_AIState = 101` when the route was accepted (S2's plugin route). Moved = arrived or 3 tiles closer after 60 s. `S5
  mass move orders moved units`: judged on the first step with accepted orders (at least half moved); later steps are
  MEASURE lines (the stress outcome). Since 0.1.20 the check is judged by an early probe `move_probe_seconds` (10)
  after the orders: progressed = arrived or `move_probe_tiles` (2) closer, counted on units not engaged in combat (no
  melee/projectile damage dealt or taken since the orders: SE `OnUnitTakeMeleeDamage` Post,
  `OnUnitTakeProjectileDamageEx` Pre) of the route the harness drives itself, the direct route (`MoveToTile` +
  `r_AIState = 101` on units without a tribe, the human slot); at least 20 such units or SKIP. Since 0.1.24 the steps'
  direct-route probes are pooled in order from the first step with accepted orders (`S5MovePool`; run-20261128-123321
  had 6, 9 and 18): the check is decided at the first step where the pooled unengaged count reaches 20, by the pass
  fraction over the pooled set, reported per step and pooled (`move_pool`, MEASURE `S5 step N move pool`); a first
  step with 20 or more decides alone, as before. The computer lords'
  tribes (`IssueMoveHereCommand`) are reported per route (`tribe`, `tribe-refused`, `tribe-unordered`) with why each
  non-mover did not progress (`S5MoveJudge.NonMoverReason`: its tribe objective re-tasked, an attack or follow target,
  no path plan, farther than at the order, ...), the tribes' stances and the direct non-movers' `r_AIState` values
  (`move_probe`). The 60 s figures stay a MEASURE. Why: 0.1.19 judged at 60 s on unengaged units, but a unit that
  walks to a meeting point beside the battle gets engaged, so the unengaged set was mostly units that never walked
  (run-20261127-153650: 8 of 125 moved and 0 of them arrived, while every arrival was an engaged unit). Battle: each tribe holding harness units gets `SetStance(Aggressive)` and
  `AttackUnit` on an index-paired harness unit of the next player; a unit without a tribe is routed (`MoveToTile` +
  `r_AIState = 101`) to its target's current tile. The `move` and `battle` windows are also recorded in
  `battle_slice_seconds` (10 s) slices: melee/projectile kills, kills per second, deletions, OnTick count and p50/p99/max.
  Each window names its kills by victim owner, melee kills by attacker owner, and harness units killed and deleted.
  `S5 melee/projectile battle observed`: SE `OnUnitKilledByMelee`/`OnUnitKilledByProjectile` over the run, with each
  step's battle-window kills per second, peak slice and OnTick timing (projectile kills alone: optional check). SE 2.14.6
  raises both kill events from context hooks at `EventHookPhase.Pre` only (`BulkUnitDetours`); 0.1.15 counted Post and
  so read 0 kills while harness units died. Since 0.1.17 kills are counted at Pre (`S5EventCounting`).
- **Harness accounting** (`S5 harness units accounted for ...`, required; `S5HarnessAccount`). Every harness unit is
  tracked by global id: alive (IsAlive record), NeedsInit, deleted (an `OnUnitDelete` was seen for it: the global id is
  read from the record at the Pre phase, counted at Post) after a melee kill, after a projectile kill or without a kill
  event, another record state (`MarkedForDeletion`, `Paused`, ...), or missing (left its record without an observed
  delete). PASS when nothing is missing or still NeedsInit; a deletion without a kill event is reported with examples,
  not judged. Per step `harness_account_after_init`, `harness_account_step_end` (that step's units) and
  `harness_account_all_end`; at the end `harness_account`.
- **Save + load** after the steps in `save_load_after_steps` (2,000 and 10,000), after the settle window, before the
  move: the stock pause (`Director.SetPausedState(true)`), quiet ticks, identity read (global id, owner, type of every
  live record), `EditorDirector.SaveSaveGameOrMap(<run>/s5-saves/s5-after-step-<T>.sav, "")` (the in-game save's own
  call; the SE embeds its mod archive in that file), then the stock single-player load (`SetPausedState(false)`,
  `stopGameSim`, `gameMembers = null`, `loadSaveGame(header)` with the real header parser, folder 0), pause, the same
  read, resume. Since 0.1.19 every difference between the two reads must be named (`S5Conservation` classified
  comparison, `missing_detail` per unit): a unit a kill event had already named, or whose health read 0, while its
  record still read IsAlive at the pre-save read ("killed before the save"; run-20261127-150053 global 96023, a
  harness CHIMP_TYPE_ARCHER of player 2, was such a unit: 0 kill events between the reads, yet the run accounts it as
  deleted after a kill event, so that event came before the read); a unit killed, or deleted without a kill event,
  during the ticks the stock load route runs before the read (4 to 7 per load in that run); a unit created then (its
  global id above every pre-save id) or a peasant recruited then. Anything else (missing, extra or changed) is a loss
  and FAILs. The cycle also records how many live records at the pre-save read were already killed
  (`before_read_dying`). The OnTick gap across this pause is the cycle's `ontick_gap_ms` (last OnTick before the pause to the
  first after the resume, with `ontick_events_while_paused` and `deleted_while_paused`) and is excluded from the step and
  window OnTick histograms (`S5TickGate`): the run-20261127-133339 step maxima 1815 and 2839 ms were this pause (quiet
  wait 0.5 s + save 1.2-1.3 s + load 0.9-1.1 s + resume; one OnTick fell inside the first load and split its gap), while
  every window maximum, spawning included, was at most 164 ms (the order bursts). `S5 save after step <T> written`: a new non-empty file. `S5 load after step <T>: unit identities
  conserved`: PASS on identical identities, or when every difference is a missing unit within the kill events observed
  between the two reads; FAIL on an extra or changed unit, a load that leaves no running simulation, or a skirmish state
  not ready after the load. Skipped when `Director.MultiplayerGame` is true (the in-game Load is unavailable then).
  The game's Saves folder is never used; the runner's Saves comparison still FAILs a run that changes it (the plan
  sets `autosave` 0).
- **Measured per window** (`s5-result.json` and BZSTAT `kind=counter topic=s5-window`): SE OnTick intervals (1 ms
  histogram: count, mean, p50/p90/p99, max, counts over 50/250/1000 ms); OnTick events per second; `Director` tick count
  and ticks without an OnTick event; the game's own per-tick calculation time (`Director.getAverageCalcTime` /
  `getHighestCalcTime`, ms granularity, after `resetEngineTimer` at the window start); Unity Update intervals (batch
  mode: no rendering, so not frame cost); kills; units created outside harness calls (all, military); deletions;
  per-source Error/Fatal deltas of the listener. Memory every 0.5 s: available physical RAM, system commit headroom,
  job commit (`QueryInformationJobObject` on the process's own job: limit, current, peak), private bytes, working set.
  Unit deletions per window are counted at `OnUnitDelete` Post. OnTick intervals that fall in no window (between
  windows: census, spawn-tile scan, the ticks right after a load's resume) go to the step's
  `tick_interval_outside_windows`, by the driver phase they ended in (0.1.19; run-20261127-150053 step 2000 had a 302
  ms interval in no window, while its windows peaked at 170 ms and its spawn window at 26 ms). run-20261127-153650
  named them: the 201 and 275 ms maxima of steps 2000 and 10000 were in phase `PostLoad` (5 and 6 intervals), the
  first ticks of the freshly loaded game between the resume and the opening of the post-load window.
  The process working set and private bytes come from `K32GetProcessMemoryInfo` (source recorded as
  `working_set_source`): in the game's Mono `System.Diagnostics.Process.WorkingSet64` reads 0 (run-20261127-131804,
  which made the projection refuse step 500); the managed value is used only when the Windows call fails.
- **Step admission by projection** (`S5Projection`, lead 2026-11-27). Before every step, including the first, the driver
  projects the step's memory: per-unit growth = the largest (step peak - baseline) / (step peak occupied records -
  baseline records) over the executed steps that added at least `projection_min_units_for_rate` (50) units, separately
  for working set and job commit, never below `projection_min_mib_per_unit` (0.05 MiB); until such a step exists the
  plan's `projection_prior_mib_per_unit` (0.25 MiB) is used. Projected peak = max(now, the last step's peak) + rate x
  new units x `projection_safety_factor` (1.25) + the step allowance + the save/load allowance when the step saves and
  loads. The step starts only when the added working set fits in available physical RAM minus the soft RAM floor, the
  added commit fits in the commit headroom minus its soft floor, and the projected job commit stays within the job cap
  fraction; an unreadable value refuses. The baseline (`memory_baseline`) is read after the skirmish baseline window,
  before any harness unit.
- **Calibration (0.1.18, lead 2026-11-27).** run-20261127-142829 refused step 2000 on +1.78 GiB projected against 0.67
  GiB of room, 1.5 GiB of it plan guesses. Measured so far: per unit 0.05-0.156 MiB working set and 0.064-0.195 MiB job
  commit (runs 3 and 4); the whole of run 3 (2,604 units, two save/load cycles) stayed within +0.79 GiB of its baseline
  (process and job lifetime peaks); the lifetime peaks exceeded the highest 0.5 s sample by 0.125 GiB in run 3 and by
  0.34 / 0.43 GiB in run 4 outside its steps. Priors now: 0.25 MiB per unit, factor 1.25, step and save/load allowances
  0.25 GiB each. Once measured they are replaced: a background sampler reads the working set and job commit every 100
  ms (it sees the synchronous save and load calls, which the 0.5 s main-thread samples cannot); the step allowance is the
  largest unsampled excess of an executed step (how far the process or job lifetime peak rose above the sampled step
  peak, outside its save/load cycle; 0 when it did not rise), the save/load allowance the largest cycle transient (the
  highest reading during pause, save, load and resume, or a lifetime peak that rose then, minus the reading right before
  the pause), each times the safety factor and at least `projection_min_overhead_gib` (0.1). Step peaks exclude the
  save/load cycle, which is recorded apart (`save_load_peak_*`, the cycle's `memory`, BZSTAT `topic=s5-save-load-memory`),
  so a cycle does not inflate the per-unit rate. The soft floors (5 GiB RAM, 10 GiB commit, 0.85 of the job cap) and the
  runner's kill floors (4 / 8 GiB) are unchanged. With these rules the run-4 step 2000 readings project +0.58 GiB
  against 0.67 GiB of room and fit (GuardTests).
- **Step-size fallback.** When the planned step does not fit, the driver runs the largest step that does
  (`S5Projection.MaxFitUnits`, each limit being linear in the unit count) if it adds at least `fallback_min_units` (100):
  the step's `capped_target` and `deficit` become the fitted ones, `cap_reason` says "reduced by memory headroom" with the
  planned size and the reason, and `projection_planned`, `projection` (fitted) and `reduced_by_headroom` hold both sets of
  numbers; later steps are still projected. Below `fallback_min_units` the step is not started: status
  `stopped-by-headroom`, its check a required SKIP with every number (also BZSTAT `topic=s5-projection`), and no later
  step starts.
- **`-S5MaxUnits <n>`** (guard `-byz-s5-max-units`, 1-20000, S5 only): only the plan steps at or below n run, with
  their save/load cycles; the others are recorded as `excluded_steps`, not expected and not SKIP. `-S5MaxUnits 2000`
  runs 500 and 2,000 with one save/load cycle; a value below the first step is refused by the runner and the driver.
- **Early stops** (`S5StopRules`; the step ends at once, no later step starts, remaining steps SKIP): available RAM under
  `soft_floor_available_physical_gib` (5), commit headroom under `soft_floor_commit_headroom_gib` (10), job commit at
  `soft_job_commit_fraction` (0.85) of its cap, no OnTick for 20 s while unpaused, one Unity frame over 15 s, or fewer
  than `min_step_seconds` (300) + 45 s left. The runner's preflight refuses a plan whose soft floors are not at least 1 GiB
  above its kill floors. Behind them the runner's native watchdog (4 GiB RAM / 8 GiB commit), job cap, timeout,
  private desktop, lock and restore stay exactly as for S0-S4.
- **Computer lords.** `S5 computer lords' economy observed` (required): any computer lord's gold, popularity, planks,
  stone, iron, bread, meat, fruit, cheese or civilian count changed between the baseline and the end (observation only;
  no production chain or delivery is attributed). `S5 computer lords recruited military units` (optional): a lord's
  non-harness military count rose above its baseline in a census snapshot (route not attributed).
- **Result.** `<run>/s5-result.json` (schema `byz-s5-stress/1`, rewritten after every step, status `running`,
  `completed`, `stopped-early` or `aborted`): inputs and their hashes (recorded, not pinned), map candidates and
  choice, start setup string, slots and lord names, player readback, limits, economy baseline/end, per-step records
  (allocation, spawn, censuses by owner, orders, movement, battle, windows, tick histogram, memory peaks), save/load
  cycles with the identity comparison, run peaks. `summarize.py` adds an S5 table; `S5ResultReader` (GuardTests) and
  `summarize.read_s5_result` read the same schema.
- **Not covered.** Paid recruitment and production by the human slot (the harness spawns; it does not buy), Byzantine
  tagged units (they are placed only through the editor routes), rendering/GPU cost (batch mode), audio, the native
  random seed (set inside the stock route, recorded as not controlled), and whether the engine refuses, recycles or
  corrupts records at the pool ceiling (the cap keeps requests below the engine's own limit; refusals are counted).
  Which of a unit's states the engine treats as a free slot is not established (`AliveState` counts are reported).
  Whether the human slot's tribe-less units engage on their own after the route order is measured (melee kills by
  attacker owner), not assumed; the native meaning of `AttackUnit` beyond SE's wrapper is not read.
- **Resources.** Entry admission (lead, 2026-11-27) is the measured G0 profile plus a margin: 5.5 GiB resident budget
  plus the 4 GiB reserve (= the runtime kill floor), so 9.5 GiB of available physical RAM at the start, and a job
  commit cap of at least 12 GiB sized from the current commit headroom (G0 measured 3.95 GB game working set and 8.33 GB
  peak job commit). Explicit overrides cannot go lower. S5 itself is unmeasured: everything beyond the entry is guarded
  in the run by the projection, the soft floors and the unchanged watchdog. 4 and 7 opponents use the same plan: seven
  distinct lord types, eight-player maps first, a front anchor per player (each army owns at least 548 open tiles within
  30 of its anchor at 7 opponents, against the 109 its share of the ceiling needs; GuardTests), and the projection starts
  from that run's own baseline. Default `-TimeoutSeconds` 2400 (driver deadline 2310 s);
  the plan's worst case (boot, start, baseline, three steps of at most 300 + 45 s, two save/load cycles) stays under the 2310 s driver deadline (a GuardTests case checks it).
  A step now takes about 4 minutes (spawn under 1 s, init wait under 30 s, settle 10 s, move 60 s, battle 120 s, plus
  about 45 s per save/load cycle); the three steps of run-20261127-133339 took 2.2 to 2.6 minutes each with the 60 s battle.
  Disk: two saves into the run folder (size measured per save).

Offline proofs: `GuardTests` (S5 suite: guard activation and refusal, the shipped plan and plan refusals, slots, pool cap,
split, stop rules, `-S5MaxUnits` filtering, the memory projection, histogram, identity comparison, result write/read;
0.1.17: kill/delete phase counting, the init wait, harness accounting, front anchors and tile ownership, the pause-gap
tick gate, slices, and a driver source contract that every event phase goes through `S5EventCounting`),
`test_runner_lib.ps1` (profile, timeout, guard arguments including `-S5MaxUnits`, plan copy and preflight), `test_memory_admission.ps1` (S5 admission boundary), `test_summarize.py` (S5 table).

```powershell
# preflight and plan only (writes nothing, takes no lock, launches nothing)
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S5 -S5Opponents 2 -S5MaxUnits 2000 -DryRun
# a real run after a WORK_LOG.md claim, from a committed harness build: first 500 and 2,000, then the full plan
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S5 -S5Opponents 2 -S5MaxUnits 2000 -WorkLogClaim "<claim text>" -Detach
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S5 -S5Opponents 2 -WorkLogClaim "<claim text>" -Detach
py -3 -I tools\selftest\summarize.py _work\selftest\run-<stamp>
```

### Paid Imperial Garrison probe

`-S5PaidRecruitment Purchase` opts into one native paid Imperial Garrison and one 250-gold Varangian at the stock 2,000-unit
step on The Killing Plains. It requires batch S5, -S5ExtremeTroops, the committed role spec, and at least 1,800 actual military
units at request and receipt. The harness uses the live placement and recruitment owners, compares the SDK reservation to
the Garrison receipt, then reads the actual native carrier and both custom identity stores for the same living unit.

`-S5PaidRecruitment Reload` additionally checks the same saved unit, origin and loadout through the 2,000-step stock save/load
cycle. The runner hashes the committed spec copy and verifies the unique verdict against s5-paid-recruitment-result.json.
Ordinary S5 does not opt into this purchase. The role requires the normal provenance, resource, private-desktop and restore gates.

    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S5 -S5Opponents 2 -S5MaxUnits 2000 -S5ExtremeTroops -S5PaidRecruitment Purchase -DryRun

### S3 stages and the APIShared #170 retained-cargo acceptance (0.1.35, 2026-12-04)

S3 has two stages. `-S3Stage KeepProbe` (the default) is the single diagnostic Keep call described above. `-S3Stage Full`
places the complete fixture and runs the employment probe. Both admit the exact Script Extender builds exact5cb (2.14.3),
904f (2.14.6, the live reference) and e4e4 (2.15.0, the D: rig); the exact5cb-only token observations report "not
qualified on this SE" on 904f and e4e4. Qualify Full on an SE build only after its KeepProbe has a bounded first-call
result. Order for the #170 acceptance (lead, 2026-12-04): KeepProbe, Full on 904f (live); KeepProbe, Full on e4e4 (rig);
then the cargo stages on the rig. If Full reproduces the 2026-10-21 access violation, stop and preserve the logs.

`-S3Stage MakeMap` (0.1.36) generates S3's fixture map instead of running the Free Build route: a new 200 BUILD editor map,
the player-1 Keep through the native editor tool (placeBuildingInteraction, then PlaceMapperItem under threadLock),
the stock editor map save into `<run>\s3-fixture\S3 Free Build Fixture.map` and the stock header readback. Why: live
KeepProbe run-20261204-024743 showed the game's own validator refusing MAPPER_KEEP1 through the ordinary build route, and
no stock Free Build map gives player 1 a Keep at load. The generated map is committed with its SHA-256 and run id and
pinned in S3, whose reuse-existing-Keep path then places only the Hovel, Granary, Armory and Armourer.

Since 0.1.38 `-S3Stage Full` loads that committed map,
`tools/selftest/s3_fixture/S3 Free Build Fixture.map` (provenance in `fixture.json`: run-20261204-030806, harness
0.1.37, sha256 155f9709...a799), copied into `<run>\s3-map\` as a committed run input and loaded by the stock Free Build
route as a user map; the harness pins its SHA-256 and header. KeepProbe keeps Cactus Valley.

`-S3Stage MakeSkirmishMap` (0.1.39) generates the skirmish fixture the retained-cargo stages need: custom weapon-workshop
recipes are active only in APIShared's CustomGame (skirmish) and MapEditor modes, and S3's Free Build route is
StandaloneMission (rig run-20261204-050606: RequestSelection Invalid, empty active catalogue). It makes a flat 200
multiplayer editor map with two estates, an ordinary Keep for editor players 1 (393,393) and 2 (400,320) through the
editor building route (0.1.40; MAPPER_MP_KEEP1/2 placed nothing in 0.1.39's run-20261204-052522), and saves it into
`<run>\s3-fixture\S3 Skirmish Fixture.map`; the header must read back as a 2-player multiplayer map with two estates.
0.1.40 and 0.1.41 started that map as the cargo skirmish. Rig run-20261204-062228 showed that no lord appeared on it
(S5 logs "Byzantine Lord appearance tagged owner=1" on the same rig; this run has no such line) and the game ended by
itself about 20 s after the start. [inferred] Its estates, ordinary Keeps per editor player, start without lords. The map
stays committed but no run uses it.

Since 0.1.43 `-S3RetainedCargo` starts the stock map **The Killing Plains** (8 estates, world 400; SHA-256
`4690e34c...9c37` pinned as `S3EconomicContract.CargoSkirmishMapSha256`, identical on the live and rig installs). It is
read from the game's `StreamingAssets\Maps` (builtin catalog, as S5, which has spawned both lords there on the rig) and
started by S5's stock RestartSkirmishGame route: human slot 1, one computer lord of type 0, peacetime 60, autosave 0,
native estate order. S3 reuses whichever estate Keep the human gets (its site search follows that Keep). The runner
preflights the map's hash. The skirmish wait records every change of its wait state (`s3-skirmish-wait` in
result.jsonl, at most 40). A latched stock game over (`GameData.scenario.gameOverState`, `inGameoverSituationEvents`,
`Director.WasSkirmishModeGame`) fails at once and names the state, so a self-ending skirmish is no longer waited out.

`-S3RetainedCargo` (implies Full; default timeout 2100 s) is the live acceptance of APIShared #170's retained workshop
cargo. It runs on a rig profile that carries the #170 package with ByzantineArmorerUI, ByzantineGoodsIntegration and
(since 0.1.47) LandscapeAnimals parked, never on the live install:

    dotnet build runtime\selftest\ByzantineSelfTest.csproj -c Release
    dotnet build runtime\selftest-s3cargo\ByzantineSelfTest.S3Cargo.csproj -c Release -p:ApiSharedDll=<the rig's APIShared.dll> -p:GameDir=<rig game>
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S3 -S3RetainedCargo -GamePath <rig game> -WorkLogClaim "<claim>" -Detach

- Preflight: the fixture DLL embeds the SHA-256 of the APIShared.dll and harness DLL it compiled against; both must equal
  the rig's `BepInEx\plugins\APIShared_Serp\APIShared.dll` and the harness being installed. ByzantineArmorerUI must be
  absent from `BepInEx\plugins` (an archived copy is fine), and so must ByzantineGoodsIntegration (it depends on ArmorerUI)
  and LandscapeAnimals (its wild animals can kill the fixture worker: a bear spawned when rig run-20261204-074455 lost
  it); the fixture must be built from committed source. The harness fails registration too if LandscapeAnimals loads.
- Wildlife guard (0.1.54): the cargo world removes the map's hostile wild animals (no owner: lions, crocodiles, any
  bear, wolf, boar or burning-animal type) from the skirmish start to the end of the cargo stages (rig
  run-20261204-090856: a stock lion killed the Armourer). Each removal is an `s3-wildlife-removed` record; a census
  before and after the first sweep is `s3-wildlife-census`, and the required check "S3 cargo world: no hostile wild
  animal within 60 tiles of the Keep at the cargo start" runs when the cargo stages begin (0.1.57).
- Worker watch (0.1.47): from the selection on, the fixture worker is sampled every frame (`s3-cargo-worker` on each
  change of alive state, AI state, health, killed-by-projectile flag or 4-tile cell) and the SE's OnUnitDelete,
  OnUnitKilledByMelee and OnUnitKilledByProjectile hooks are filtered to its slot (`s3-cargo-worker-event`, with the
  attacker's identity and owner or the projectile id). A lost worker adds `s3-cargo-worker-loss` (last samples, the
  last hook event, every unit within 16 tiles) and the stop text names the hook event and the last samples.
- No-reload variant (0.1.58, opt-in): `-S3CargoNoReload` (requires `-S3RetainedCargo`, excludes the faded variant) keeps
  the same world running after the removal receipt, with no checkpoint save and no reload, until the credit, then
  takes the final save (seven checks). It separates in-world custody from post-load custody (rig run-20261204-092526
  lost the carrier 13 ticks after the reload).
- Vanilla twin (0.1.61, opt-in): `-S3CargoVanilla` (requires `-S3CargoNoReload`) keeps the stock STORED_METAL_ARMOUR
  recipe (no #170 selection), counts the player's stock metal armour as the Armory credit, demolishes once its worker is
  on the delivery walk (AI 8) 3 tiles out with its target at the Armory, and runs to the credit without a save (six
  checks). It shows whether the
  native removes every homeless carrier, as it removed the #170 carrier in run-20261204-093635.
- Faded-carrier variant (0.1.49, opt-in, after the outside-carrier verdict): `-S3CargoDemolishFaded` demolishes at the
  first phase-Cargo read while the carrier is still faded inside the workshop (AI 109) and watches the worker slot for
  120 ticks. FAIL when the worker returns to IsAlive as a carrier (its global id, still an Armourer, AI 7 or 8: #170
  retired the custody row too early) or the Armory is credited without a live carrier (0.1.53, framework-stack); a
  return in another chimp or AI state is a NOTE; otherwise PASS (the case #170 rules out of scope). No saves.
- The fixture (`runtime/selftest-s3cargo`, plugin byzantine.selftest.s3cargo) is the only code that references APIShared.
  It registers one Armory good, one Armourer option (base 2, 60 work ticks, 1 iron, stored output, delivery after
  workshop removal) and a BuildingRemoval observer, and implements `IS3CargoProbe` (`runtime/selftest/src/S3CargoContract.cs`).
- Stages after the employment PASS, each a required check: registered; selected; a control batch delivered without
  demolition (its Armory credit N is the expected yield); issued (the next batch in phase Cargo); removed by
  the stock demolish with the matching removal receipt, then the stock pause; checkpoint save before any credit; reload
  (S5's stock route; same worker identity, home link kept or cleared, never a new home; same Armory); credited (every
  frame: the Armory gains exactly N, the first credit leaving a remainder; the whole yield between
  samples several ticks apart is SKIP, not PASS); final save with the worker alive. Saves: `<run>\s3-saves\`.
  `<run>\s3-cargo.json` records the identities, both saves' SHA-256 and the credit commits.
- After the game: `py -3 -I tools\selftest\s3cargo_archive.py run <run>` (runner check `S3 cargo archive rows`). The
  checkpoint must name the carrier (phase Cargo) with custody issued by player 1, home removed, not quarantined; the
  final save must have no row for that slot. The check may be SKIP only while the driver's final-save check did not pass.
- Why a control batch: the option's base (2) passes through the worker yield pipeline (SE yield events, the shared
  production-bonus base/fixed/fear rules) and fractional credits stay with the worker (APIShared docs/WEAPON_PRODUCTION.md
  lines 33-39), so 2 is not guaranteed. A control N other than 2 is a NOTE; the retained batch is held to N.

### M1/M2 APIShared #204 mapper start (0.1.51, 2026-12-04, source and offline tests only)

framework-stack's request, lead approval: live acceptance of APIShared #204 (MapperStartEvents, one shared
StartMapperItem hook) with the ByzantineSdk 1.0.0.4 candidate, which observes it instead of its own detour. Rig only:
the #204 RC plus the SDK candidate. Rally flags: M1's `M1 rally flag` check since 0.1.70 (Serpens answered: the
MAPPER_FLAG_TYPE0-8 family, one representative flag).

    dotnet build runtime\selftest\ByzantineSelfTest.csproj -c Release
    dotnet build runtime\selftest-mapperstart\ByzantineSelfTest.MapperStart.csproj -c Release -p:ApiSharedDll=<rig APIShared.dll> -p:SdkDll=<rig ByzantineSdk.dll> -p:GameDir=<rig game>
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario M1 -GamePath <rig game> -WorkLogClaim "<claim>" -Detach
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario M2 -GamePath <rig game> -WorkLogClaim "<claim>" -Detach

- The fixture `runtime/selftest-mapperstart` (plugin byzantine.selftest.mapperstart) is the only code that references
  APIShared and the SDK, through public APIs: one MapperStartEvents observer (order 1000), one
  MapperSelectionCameraEvents policy whose Pre sets SuppressCamera only while the harness asks, and a subscription to
  the SDK's GameMapperAPI.OnStarted. It records every event in arrival order (`IM1MapperProbe`). Preflight: the
  fixture's embedded APIShared, SDK and harness SHA-256 must equal the game's files, and it must be built from
  committed source. Batch only.
- Startup proof (runner, M1 and M2): LogOutput.log has the SDK's "Mapper start: observing APIShared's shared
  StartMapperItem hook (no SDK detour)" line and no detour fallback; on the rig, the hook-chain probe lists no
  ByzantineSdk owner on `EngineInterface.StartMapperItem` (UnitPlacement, HoplitePlacement and test plugins still hook
  it themselves, ISSUES FWP-MAPPERSTART-01).
- M1 (S0 census, then a skirmish on The Killing Plains by the S3 cargo world's stock route, APIShared CustomGame):
  `M1 Garrison mapper start`: the stock build-menu call `EditorDirector.placeBuildingInteraction(MAPPER_BARRACKS_STONE)`
  (what the SDK's GameMapperAPI.BeginPlacement, Garrison's arming route, does; the harness adds the 15 stone) must give
  one starting < camera Pre < camera Post < completed and one SDK OnStarted after the camera Post with the native
  result, and arm placement (action 5). Garrison's own Begin() lives in a closure of StonePreviewPlugin.Start and is not
  reachable, so its "Garrison cursor start" lines are not asserted. `M1 family-building camera`: the stockpile is the
  skirmish's own STRUCT_GOODS_YARD; a granary and an armoury are created first with S3's native CreatePrefab at the
  estate-0 cargo sites (Keep footprint + (0,20), + (20,20); 0.1.57). Since 0.1.60 the view is the native centre the SE
  exposes by name (GameCursorManager.r_ScreenCenterPosX/Y; the Unity view does not move in batch), and the starts
  alternate suppressed / plain over the owned family buildings, so no move-away step is needed. Since 0.1.63 each start
  begins from a centre still for 30 ticks and is measured once the centre is still again (15 s bound), after a 60-tick
  no-start control window that records any drift by itself. Since 0.1.64 each family type runs suppressed, plain, a 3 s
  quiet window (`m1-camera-tail`), suppressed again, and every change of the centre between the call and the settle
  counts (plain starts travel and return to the start point; `m1-camera-view` has the changes, the farthest point and a
  sampled trajectory); PASS when a plain start moved the native centre and no suppressed start changed it at all, FAIL
  when a suppressed start changed it or an invocation's order is wrong, SKIP when no plain start moved it (then the private-desktop graphics startup is the fallback). Every
  started placement is cancelled; nothing is saved. `M1 rally flag` (0.1.70, Serpens's #204 ask of 2026-12-04), after
  the camera stage: MAPPER_FLAG_TYPE0 is selected with the PlaceFlag1 hotkey's own call (KeyManager:
  `IsMapperAvailable(120)`, then `placeBuildingInteraction(MAPPER_FLAG_TYPE0)`), judged by the Garrison start's
  invocation rule, then placed with the in-game mouse path's hover (mouse state 0) and press (state 1) `PlaceMapperItem`
  calls. 0.1.73: a flag needs a castle host (the game's text: "Add flags and banners to your Keep, towers, gates and wall
  crenelations"), so it is clicked on player 1's Keep, edge tiles first, through the game's own cursor path (the
  cursor-tile and over-UI reads hooked to the tile, then `updateLeftMouseStateForEngine(1)`, so the stock
  `preDLLCallActions` makes the hover and press before `DLL_RunTick`), one click per tile until a flag appears. 0.1.74:
  a placed flag is a decoration projectile, not a building (native press branch: host check, then packet 0x45, whose
  handler calls `c_game_projectile_spawn` with type 10, SE `ProjectileType.Flag1`), so 0.1.73's STRUCT_FLAG* search could
  not see it. A click hits when SE's `OnProjectileSpawn` (Post) reports a type-10 spawn for player 1 at the clicked tile
  (polled up to 12 ticks); PASS when, 40 ticks later, that is the only such spawn and exactly one new live type-10
  projectile lies at the tile. Each click is recorded with the tile's logic flags, structure id and edge state, misc
  display word (0x1000: a decoration is there), fly-grid id, `IsPlacementBlocked` and player 1's placement validation,
  build, spawn and flag-spawn events. If no tile takes it, a Well through the same cursor path runs before the FAIL
  (control). The flag (or on failure the Well) is the only committed placement (disposable skirmish, never saved).
- M1 baseline (0.1.74, `-M1Baseline`; the lead's A/B for #204): the rig's own stack without the #204 RC or the SDK
  candidate, and without the fixture (not built against, not copied). `M1 baseline` PASSes when the loaded APIShared
  has no `APIShared.Presentation.MapperStartEvents` and no fixture is loaded or installed; then the same skirmish and
  the same `M1 rally flag` selection, click and readback without the order checks (the selection must leave action 5,
  sub-action 120). Runner lines: the SDK has no "observing" line and the rig hook-chain probe lists a ByzantineSdk
  owner on `StartMapperItem`.

      pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario M1 -M1Baseline -GamePath <rig game> -WorkLogClaim "<claim>" -Detach

- M2 (S0 census, the disposable editor map, one `placeBuildingInteraction(MAPPER_GRANARY)`): `M2 editor mapper start`:
  the in-game order (starting < camera Pre < camera Post < completed, SDK OnStarted after the camera Post, one
  result). APIShared's camera broker notifies in the editor too (it needs only a native world and mission session;
  rig run-20261204-091603), so the camera pair is required there (0.1.57, framework-stack).
- Memory: M1 the cargo world's unmeasured floors (16 GiB commit, 6 resident, 4 reserve), M2 S1's editor profile.
  Timeouts M1 900 s, M2 480 s.

### APIShared data folder: Documents\SHCDE (0.1.69, 2026-12-04)

Gap found 2026-12-04 (rig2's BugfixesAndQoL note; lead approval): APIShared and the Serp mods keep their data outside
the game and user folders, in `Documents\SHCDE` (`APIShared\<mod>_Serp\settings.msgpack`, `APIShared\Inst\<id>\...`).
Every launch created a new `Inst\<id>\RestartPreparation.json.migration.json` (twelve between 2026-12-03 and -04) and
some rewrote a `settings.msgpack`; no runner check saw either, so CONVENTIONS section 10's "nothing written outside the
run folder" did not hold there.

- Right before the launch the runner before-copies every file of that folder up to 64 MB (`<run>\before\shared-data`)
  and saves its recursive listing (`before\shared-launch.json`); `game-exit.json` carries its listing at exit (`shared`).
- Restore step `APIShared data folder (Documents\SHCDE): put back what the run changed`: the attributed restore
  (`Get-RestorePlan`), so only a change inside the game's lifetime is the run's. Run-created files move to
  `<run>\apishared-created`, changed or removed ones come back from their before-copies (the run's version in
  `<run>\apishared-after`). A file the author's own session wrote before the launch or after the exit is never touched.
  Empty folders the run created stay (the runner deletes nothing).
- Runner check `APIShared data folder (Documents\SHCDE) equals its launch state` (outside changes excluded); a NOTE when
  the folder did not exist at the launch.

### H1 / T1 companion self-tests: Crusader DE Handicap and Crusader DE Tweaker (0.1.66, 2026-12-04)

H1 and T1 run a companion mod's own windowless self-test through this runner, so it gets the WORK_LOG claim, the runner
lock, the install lock, memory admission with a job cap, the private desktop and the full restore (ISSUES
SELFTEST-OWNLAUNCH-01 items 3 and 4). Both companions are used unchanged; their `scripts/test_headless.ps1` stay for
their owners to retire or delegate.

    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario H1 [-HandicapDriver <dll>] [-HandicapApiSharedLifecycle] -WorkLogClaim "<claim>" -Detach
    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario T1 [-TweakerOnly economy|pools|engines|engage|unitpatches | -TweakerQuick] -WorkLogClaim "<claim>" -Detach

- H1 tests the INSTALLED Crusader DE Handicap (1.3.6 or later) with its test-only driver plugin
  `CrusaderDEHandicap.SelfTest.dll` (default `<repos>\CrusaderDEHandicap\tests\CrusaderDEHandicap.SelfTest\bin\Release`,
  built by its owner). Preflight (`Get-HandicapProblems`): the Handicap and its config folder are installed, the Crusader
  DE Tweaker is not (the Handicap's own runner refuses it), no second driver folder, the DLL carries `-hc-selftest`;
  AbiCheck `--plugin` on the driver against the installed SE; the driver's source state is recorded, not gated. The driver
  is installed into the test plugin folder and archived with it.
- H1 test configs: `tools/selftest/h1_handicap/*` (verbatim from CrusaderDEHandicap 0024732 `scripts/test_headless.ps1`;
  run inputs, so committed and copied into `<run>\h1-configs`). `-HandicapApiSharedLifecycle` appends
  `UseApiSharedLifecycle = true` as that script does. Runner check `H1 #9 the Upkeep file with a syntax error is not
  rewritten` compares the file's SHA-256 at the end of the run with the one written.
- T1 tests the INSTALLED Crusader DE Tweaker's built-in `-cdt-selftest`; the runner never deploys the Tweaker (the
  preflight names it when absent: it is not installed in the live game as of 2026-12-04). The test values are those of
  crusader-de-tweaker v2.11.3 `scripts/test_headless.ps1`, applied by `Get-TweakerTestEdits` (its Set-TomlKey /
  Add-TomlSection, ported) to its four config files; a missing file or section is a preflight refusal. Since 0.1.67
  `-TweakerOnly speed` (Tweaker 2.11.3+) also writes `[CHIMP_TYPE_ENGINEER] Speed = 8`, as its runner does in that stage
  only. `-TweakerOnly unitpatches` (Tweaker 2.12.0+, `Tests/HeadlessSelfTest.UnitPatches.cs`; 2400 s) and the full run
  write `[CHIMP_TYPE_PIKEMAN] BuildingDamage = 100`, `FortificationDamage = 40`, `WallDamage = 60` (the hits that stage
  measures; game 20 / 4 / 6). Not wrapped: the unreleased `recruit` stage (2.11.12+, branch fwp/tweaker-fixes), which launches the game twice
  (`[Compatibility] GameActionHook` Auto, then Own) and compares the two results' OUTCOME lines.
- Config writes (both): after the before-copies and the launch listings, before the foreign and memory rechecks
  (`Get-CompanionWritePlan` refuses a file without a before-copy; `Write-CompanionConfigs` keeps a copy in
  `<run>\companion-written`). Afterwards `Restore-CompanionWrites` runs whatever happened to the launch: the end state of
  each file goes to `<run>\companion-after`, the author's file comes back from its before-copy with its time stamp, a file
  the runner created moves to `<run>\game-created`. Runner check `<H1|T1> companion test configs written and the author's
  files put back`.
- Launch: `-hc-selftest "<run>\hc-result.txt"` or `-cdt-selftest "<run>\cdt-result.txt"` (plus `-cdt-selftest-only
  <stage>` / `-cdt-selftest-quick`). The harness runs the S0 census, then `ScenarioCompanionSelfTest` only reads the
  result file (`CompanionReport`): check `<H1|T1> <name> self-test verdict` is PASS only for a final result (an `END PASS`
  line) whose first line is PASS, with a PASS check and no FAIL line; the companion's SKIP lines are named in the detail.
  No start signal 120 s after the scenario started (since 0.1.68 the companion's `[SelfTest] START <name>` line in
  LogOutput.log, or its result file: the Tweaker writes its result only at its end), no final result before the run's
  deadline less 45 s, or a companion quit request without a final result is FAIL.
- Quit hold: both drivers end with `Application.Quit()`, which would race the harness's END line. While H1/T1 run the
  harness answers Unity's `Application.wantsToQuit` with false for any quit it did not ask for (`CompanionQuitHold`;
  counted in the verdict detail) and lets its own Finish through.
- Timeouts: H1 1200 s; T1 speed, economy and quick 1200 s; T1 engines and engage 2400 s (engines alone takes about 25
  minutes, tweaker 2026-12-04); T1 pools and skirmish 3690 s, the runner's maximum (driver deadline 3600 s). Memory: unmeasured; since 2026-12-04 (lead, after rig2's
  first T1 was refused at 9.98 of 10.00 GiB) S1's measured profile (12 GiB commit, 5.5 resident, 4 reserve: 9.5 GiB
  available), as for N1 and S3, until their first completed runs record peaks. T1 measured (0.1.69): the full run
  run-20261204-120854 (908 s, pools and engines included) peaked at 4.52 GiB resident and 9.55 GiB commit, H1 measured
  on the live game: run-20261204-124355 (Handicap 1.3.9, OVERALL PASS, 79 s in game) peaked at 3.85 GiB resident and
  6.83 GiB commit; both inside that profile. A runner-only change: the harness DLL and
  its provenance are unchanged.
- T1 full runs once per Tweaker build (lead, 2026-12-04): rig run-20261204-120854 (Tweaker 2.11.13, SE 2.15.2) finished
  by itself in 908 s with pools, engines and economy included, far inside its 3690 s timeout (driver deadline 3600 s), so
  the earlier worry that pools alone could use the hour (its in-test limit is 3000 s) did not hold there. Only a full run
  or the skirmish stage covers Knight, Apothecary healing, Bedouin heal, lobby caps, crossbow guard and ranges
  (crusader-de-tweaker Tests/HeadlessSelfTest.cs:300-390). The stages stay for targeted reruns: speed, economy, quick
  (1200 s), engines, engage (2400 s), pools and, from Tweaker 2.11.14, skirmish (3690 s). The preflight refuses speed
  before Tweaker 2.11.3 and skirmish before 2.11.14: the Tweaker runs its full self-test for an `-Only` value it does not
  know.
- T1 recruit (lead, 2026-12-04; Tweaker 2.11.13+, its APIShared GameAction recruit gate, GitLab #17): a two-launch run,
  `pwsh -NoProfile -File tools\selftest\run_t1_recruit.ps1 -GamePath <game> -WorkLogClaim "<claim>"`. It starts
  `run_headless.ps1 -Scenario T1 -TweakerOnly recruit -TweakerGameActionHook Auto`, then the same with `Own`, each an
  ordinary detached T1 run (the runner writes the Tweaker's values plus `[CHIMP_TYPE_KNIGHT] MaxCount = 5` and the
  launch's `[Compatibility] GameActionHook`, adding the section when missing; crusader-de-tweaker 98e22e1), waits for
  each, and writes `recruit-<stamp>.txt` next to the run folders: PASS when both runs are OVERALL PASS with identical,
  non-empty `OUTCOME` lines, FAIL otherwise, REFUSED (exit 3, retry later) when a launch was refused or aborted by the
  environment. `run_headless.ps1 -TweakerOnly recruit` without `-TweakerGameActionHook` refuses with a pointer to it.

### L1 Landscape Framework editor self-test (0.1.50, 2026-12-04, source and offline tests only)

L1 runs Landscape Framework's own windowless editor self-test (LandscapeFramework.Game EditorSelfTest) through this
runner, replacing LF's own launcher `tools/verify_editor_ingame.ps1`, which has no WORK_LOG claim, ignores the runner
lock and has no commit headroom or job cap (ISSUES SELFTEST-OWNLAUNCH-01).

    pwsh -NoProfile -File tools\selftestun_headless.ps1 -Scenario L1 -GamePath <game> [-L1AcceptedCells] -WorkLogClaim "<claim>" -Detach

- Requires LF 0.3.10+: under `-byz-selftest` it leaves the exit to the harness (0.3.9 and earlier quit the game
  themselves and race the driver's END line). Preflight checks the installed LandscapeFramework.Game.dll for the
  0.3.10 line `LF_TEST stage=refused reason=` or, failing that, a file version of 0.3.10.0 or later.
- The runner adds `--landscape-verify-editor <run>\lf-out`. The driver runs the S0 census at the main menu, then
  `ScenarioL1Landscape`, which creates nothing; LF makes its own 160 editor map and writes `lf-outesult.txt` and
  `result.json`. Check `L1 Landscape Framework editor self-test verdict`: PASS only for LF's success with passes > 0 and
  failures 0 (0.3.8 reported 35/35). No `lf-out` 120 s after L1 started, or no result within LF's 900 s cap, is FAIL.
- After the game, the runner reads LF's lines in the run's LogOutput.log: `LF_TEST stage=refused` is a FAIL reason and
  `LF_TEST stage=scheduled ... exit=runner` must be present. With `-L1AcceptedCells` (the APIShared #203 profile) it also
  requires "Landscape accepted-cell observation ready through APIShared TerrainCellEditBroker; no private patch." and no
  "Accepted-cell site is already modified".
- Default timeout 1200 s. Memory: N1's measured profile (12 GiB commit, 5.5 resident, 4 reserve) until L1 is measured.

### N1 naval movement fixture handoff (2026-12-03, source and offline tests only)

N1 is the compliant launch path for ByzantineNaval's own native movement fixture. It is the acceptance check for
FWP-COINST-01 and APIShared #200: a valid ship order gets the acknowledgment, not refusal speech. Naval's
`runtime/test-headless.ps1` used to start the game itself with a hidden window on the user's desktop, without a private
desktop or the install lock. Since Naval 0.2.9.4 it delegates here (`-Scenario N1 -GamePath <GameDir>`).

- The runner adds `-naval-movement-test -naval-test-result "<run>\naval-result.txt"` (`Get-NavalFixtureArguments`).
  The preflight refuses when the installed `ByzantineNaval.dll` lacks the 0.2.9.4 fixture (`Get-NavalFixtureProblem`:
  no `SPEECH-SHIP-ORDER` user string). The check is by capability, not version: 0.2.9.3 and naval main's 0.2.10 line
  carry the stale fixture.
- The driver runs the S0 census at the main menu, then `ScenarioN1Naval`. It creates no editor map, units or input of its
  own. The fixture creates its disposable editor map and spawns three ships plus two stock speech controls (an Archer and
  a Catapult). It clicks through the real input path and writes its result, trace and disposable save into the run
  folder. Under `-byz-selftest` the fixture leaves the exit to the driver.
- The checks come from the fixture's machine-readable trace lines (`NavalFixtureReport`):
  - `N1 naval movement fixture verdict`: the fixture's PASS or FAIL.
  - `N1 unit speech observable (stock Archer/Catapult controls)`: SKIP when no unit speech reached APIShared's
    UnitVoiceEvents in this launch mode.
  - `N1 valid ship order acknowledged by speech`: SKIP when the speech was unobservable.
  - `N1 move stager input at 0x195F4B on the valid ship order`: the APIShared broker observer. SKIP when not reached.
    SKIP and not required on a stack without the broker (the legacy 0xE2610 route).
  A fixture that never writes a trace within 90 s is FAIL.
- Memory profile (2026-12-04, until N1's own peaks are recorded): S1's measured profile, 12 GiB commit, 5.5 GiB
  resident, 4 GiB reserve (9.5 GiB available). N1's workload (one editor map, seven units) is a subset of S1's; the legacy
  7 GiB reserve (12.5 GiB) refused it on this PC, which idles at 9-11.6 GiB free. The runtime kill floors are unchanged.
  Default timeout 900 s.

    pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario N1 -GamePath "<game>" -DryRun

## Evidence (`_work/selftest/run-<stamp>/`, git-ignored)

| File | Content |
|---|---|
| `overall.txt` | `OVERALL PASS/FAIL/INCOMPLETE` (or `REFUSED` from a detached child's preflight), runner checks (window hits, foreign process, end reason, restore steps and actions, crash dumps, outside changes, hashes, Saves, lock release, load order, Unity exceptions, AbiCheck before/after, peak job memory, duration), then the driver's `result.txt` |
| `result.txt` | first line PASS/FAIL/INCOMPLETE (FAIL until the run ends), header (harness and every Byzantine DLL SHA-256; S2: the target table's SHA-256), PASS/FAIL/SKIP/NOTE/MEASURE lines, `INCOMPLETE ...` (the unmeasured required checks), `END ...` |
| `result.jsonl` | schema `byz-selftest/1`: run, header, dll, declared_plugin, plugin census, placement, window_log, bindings, check (with `required`), measure, end records, S2's s2_area, s2_probe, s2_order, s2_leg, s2_travel, s2_unit and s2_coverage records, and every BZSTAT line as JSON |
| `bzstat.log` | every BZSTAT line (`BZSTAT schema=1 kind=... plugin=byzantine.selftest ver=... sha256=... tick=... utc=... k=v`) |
| `captured-log.txt`, `LogOutput.log`, `unity.log`, `abi-guard.txt`, `unity-exceptions.txt` | the run's logs (the author's own LogOutput.log/Player.log are put back) and the Unity exception blocks with a Byzantine frame |
| `rollover-witness.json` | G0 only: at most 16 recent and 4 following quarter-second value samples around the first matching stock rollover NRE log, plus event-only private scalar fields; emitted once at Finish, at most 16 KiB. |
| `run-state.json`, `runner.log`, `transcript.txt`, `preflight.txt`, `detach-args.json` | the runner's phase record (for `-Recover`), progress log, detached transcript, preflight and plan |
| `before/` | `hashes.json`/`hashes.txt`, `listing-before.json`, `listing-launch.json`, `user-launch.json`, `crashdumps.json` + `crashdumps/` (hard links), `files/` (before-copies), `userdata/`, `saves.txt` |
| `game-exit.json`, `game-after/`, `game-created/`, `userdata-after/`, `crashdumps/`, `hashes-after.txt` | the exit listings, the run's versions of changed files, files the run created, the run's own crash dumps |
| `speed-<unit>.csv`, `s2-speed-targets.json` | S2: every per-tick sample of one unit (header line, then one row per tick and leg); the target table the run read |
| `s5-stress-plan.json`, `s5-result.json`, `s5-saves/` | S5: the plan the run read; the machine-readable result (schema `byz-s5-stress/1`); the saves of its save/load cycles |
| `summary.md` | written by `summarize.py` |

## Every SHCDE suite in one command: `run_all_suites.ps1` (2026-12-10)

TESTING_STANDARD.md (shcde-framework-plan) work item 4: one command on the rig runs every SHCDE repository's
automated tests and writes a dated scorecard. The release gate cites that scorecard.

```powershell
pwsh -NoProfile -File tools\selftest\run_all_suites.ps1 -List          # the suites, their layer and repository
pwsh -NoProfile -File tools\selftest\run_all_suites.ps1                # L1 + L2: no game launch, about 10-15 minutes
pwsh -NoProfile -File tools\selftest\run_all_suites.ps1 -WithL3 -WorkLogClaim "<text of your WORK_LOG.md claim line>"
pwsh -NoProfile -File tools\selftest\run_all_suites.ps1 -Only lf,naval-n1   # suite ids, repositories (apishared, handicap, tweaker,
                                                                           # byzantine, lf, naval, themes) or layers (L1, L2, L3)
```

- **Layers.** L1: unit tests without game files (APIShared Core/Content/PopularityDisplay and its seven harnesses,
  Handicap xunit, Tweaker `Tests/CrusaderDETweaker.UnitTests` when the tested commit has it, Byzantine GuardTests and a
  headless subset of the Python tool tests, Landscape Framework's CI checks, Naval's offline suite and source checks,
  Landscape Themes' Python tests). L2: against the rig's pinned game (APIShared runtime and LobbyModSettingsPreset
  tests, the four native harnesses on `CrusaderDE.dll`, AbiCheck `--native`, AbiTests plugin-graph, Naval's Fish
  Market contract). L3 (`-WithL3`): this runner, one scenario at a time: Byzantine `-ByzantineScenario` (default S1),
  H1 (driver built from the tested Handicap commit), T1, L1 and N1.
- **Committed sources only.** Each L1/L2 suite runs in a fresh detached `git worktree` of its ref (APIShared
  `origin/develop`, fetched; the others `main`; `-Ref repo=ref` overrides) under `%USERPROFILE%\.claude\worktrees\sc-<stamp>`,
  or, for this repository, a `git archive` export of the few paths its tests read. The trees are removed at the end.
  L3 refuses (BLOCKED) when the runner's own files in this checkout are uncommitted.
- **Game.** `-GamePath` defaults to `D:\SHCDE-rig\game` and refuses a Steam install. Every build gets
  `GameDir`/`SHCDE_GAME_DIR` set to it, because several projects default to the live game.
- **Another session's temporary rig state blocks L3** (2026-12-10: S1, T1 and H1 ran on a Tweaker test build that
  another session had installed by receipt, with both locks already released). Before each L3 suite and again right
  before its launch, `rig_foreign_state.py` reads the rig's `BepInEx\byzantine-install-journal.jsonl` (an install
  after the rig's profile composition, `D:\SHCDE-rig\state\active-profile.json` `composedAt`, whose receipt no
  later rollback restored) and `WORK_LOG.md` (an open claim naming `SHCDE-rig` that is not `-WorkLogClaim`: not
  struck through and no `DONE`/`RESULT`/`RELEASED`/`CLOSED`/"closes the claim" row for its ID). Either makes the
  suite BLOCKED with the install's receipt or the claim's ID; nothing waits for it. Open rig claims older than
  `-RigClaimMaxAgeDays` (1) are noted as stale, not blocking. `-AcceptForeignRigState` runs anyway and writes the
  state into every L3 row. Tests: `test_rig_foreign_state.py`.
- **L3 safety.** The runner's `-DryRun` with the claim decides first: any refusal other than RAM, commit, a running
  game, or another live run (its runner lock, install lock, active-run record or installed harness) makes that suite
  BLOCKED with the runner's reasons at once, for example when the rig lacks the plugin build a scenario needs, and
  nothing launches. Otherwise it holds while the author's game runs, available RAM is under `-L3MinAvailableGB`
  (9.8) or the dry run or the detached child's own preflight refuses on those grounds; all L3 suites share one hold
  budget, `-L3HoldMinutes` (45). It closes nothing and never changes the runner's kill floors. With Bugfixes and QoL in the rig profile it sets
  `SpriteSheetMergeMode` Off in its settings for the run and restores the file to its recorded hash. Each run is
  `-Detach`ed and the script waits for its `overall.txt`.
- **Output.** `D:\SHCDE-rig\scorecards\<yyyyMMdd-HHmmss>\SCORECARD.md` (table: suite, layer, repository, commit,
  result, passed/failed/skipped, duration, log), `scorecard.json`, `logs\<suite>.log`; L3 rows point at the run folder.
  Exit 0 all PASS (SKIP with a reason allowed), 1 any FAIL, 2 something BLOCKED or INCOMPLETE, 3 refused.
- **Not automated:** Naval's `runtime/test-fishing-candidate.ps1` (it builds the working tree and copies the DLL into
  the live game, without this runner). Landscape Framework's `tests/Placement.Adapter.Tests` and
  `tests/World.Load.Tests` are outside its documented checks and do not build at main 78a2267.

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
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S2 -WorkLogClaim "<text of your claim line>" -Detach
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S3 -WorkLogClaim "<fresh native employment launch claim>" -Detach
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Scenario S5 -S5Opponents 4 -WorkLogClaim "<claim text>" -Detach
#   watch <run>\runner.log; the run is over when <run>\overall.txt exists
# if a runner died (preflight then refuses every new run and names the folder):
pwsh -NoProfile -File tools\selftest\run_headless.ps1 -Recover _work\selftest\run-<stamp>
py -3 -I tools\selftest\summarize.py _work\selftest\run-<stamp>
```

Preflight refuses a real run when: another runner holds the machine-wide runner lock, or a dead runner's run is
unfinished (see above: `-Recover` it); the runner is not on `WinSta0\Default`; an earlier run is unfinished
(`_work\selftest\ACTIVE_RUN.json`, a leftover `ByzantineSelfTest` folder or a `byz-selftest` lock: use
`-Recover`); the game runs; Steam does not; the BepInEx console is on; the install lock is held; no WORK_LOG.md
claim matches `-WorkLogClaim`; the memory safety parameters are out of range (`Test-SafetyParameters`:
`-RamKillFloorGB`, `-CommitKillFloorGB` and `-CommitMarginGB` at least 2 GB, `-JobMemoryMaxGB` above 0, an explicit
`-JobMemoryCapGB` not above it); at the start, available physical RAM cannot cover the scenario's resident budget
plus its reserve, or the job commit cap is under `-MinJobMemoryGB`. The measured G0/S1/S2/S4 profiles below replace
the former blanket 7 GiB reserve; the unmeasured S0 without graphics retains it (S3 takes S2's 4 GiB reserve since 2026-12-04, below). `-RamFloorGB 0` selects the profile reserve;
a positive value requests a larger author reserve and cannot go below the profile reserve or runtime kill floor.
`-MinWorkingSetGB` and `-MinJobMemoryGB` accept explicit positive budgets; zero selects the profile. Negative and
nonfinite budgets/reserves refuse; S3 explicit overrides still cannot lower its 16 GiB commit / 6 GiB resident
minimums. A drive has less than
`-MinFreeDiskGB` (15) free; baseline `AbiCheck --native` is not PASS; the harness DLL does not link (`AbiCheck
--plugin`) or is not built from committed source; a verdict input (`known_issues.json` always, `s2_speed_targets.json`
for S2) is untracked, modified or only staged (`Test-InputCommitted`; `-AllowUncommittedInputs` turns that into a NOTE,
and each input's SHA-256 and commit state is a runner NOTE in `overall.txt`). The git calls use `--no-optional-locks`
(shared checkout). The job's cap limits COMMITTED memory (JOB_OBJECT_LIMIT_JOB_MEMORY), so it is the system's commit
headroom minus `-CommitMarginGB` (8), at most `-JobMemoryMaxGB` (32), or `-JobMemoryCapGB`. During the run two kill
floors protect the author's desktop: available physical RAM under `-RamKillFloorGB` (4) and system commit headroom
under `-CommitKillFloorGB` (8), checked by a native 100 ms watchdog in `HiddenDesktopProcess` (exit code 123, the
reason in `WatchdogReason`) and again by the runner's poll. A memory-floor kill is an environment abort (the author's
own programs can trigger it): `overall.txt` says INCOMPLETE with a NOTE `environment abort: memory floor (...)`,
unless the runner or the driver had already recorded a real FAIL. R0 (run-20261013-011246) sized the cap from
available physical RAM (6.5 GB) and the game died at it creating the editor map (unity.log:12441).
`PeakJobMemoryUsed` (committed), the game's peak working set and the job-wide peak working set (every process of the
job, the Chromium child included) are reported. Default timeout 480 s for S0
and S1, 900 s for S2/S3, 2400 s for S5 (`-TimeoutSeconds`, 150-3690); the driver gets that minus 90 s as its deadline and the runner ends the process 60 s after the
driver's END line. The lock is taken for the timeout plus 10 minutes. The run-folder inputs are copied after the
run state is saved; a failed copy writes `OVERALL REFUSED` and exits 3.

Immediately before launch, after the before-copies and final foreign-game census, the runner reads physical
RAM and commit headroom again. `<run>/prelaunch-memory.json` records the raw byte values, UTC observation,
resident budget/reserve, selected job cap, commitment margin and kill floors. The existing physical policy must
still fit; admission never raises the cap or lowers a reserve. When the fresh commit headroom no longer holds the
cap selected at preflight plus the margin (run-20261203-164702: 23.71 GiB cap, headroom 0.12 GiB lower at the
recheck), the cap shrinks to fresh headroom minus margin as long as that is at least the scenario minimum; both
caps are recorded (`SelectedJobCapBytes`, `EffectiveJobCapBytes`, `JobCapAdjustment`, a NOTE in overall.txt) and
the job is launched with the shrunk cap. Only when even the minimum plus the margin does not fit is the launch
refused. Low fresh resources
leave the game unlaunched, archive/verify the test-plugin installation through the normal cleanup, and report
an environment INCOMPLETE unless another real failure occurred. Zero/unreadable counters do not establish low
resources: their raw observation is retained, launch is denied, and the result remains a runner failure. Failure
to write this receipt or the refused state also prevents launch and remains a runner failure. The sequential observations do not reserve memory or
attribute later global changes; the native 100 ms physical/commit kill floors remain unchanged.

The preparation listing prunes only simple literal relative directory exclusions ending in `/*` before
descending. Other patterns retain their per-file wildcard matching, and unaffected subtrees retain native
PowerShell recursion; the output keys, order, hashes and length/time signatures follow the same path. A frontier
containing any directory reparse entry uses native recursion for that entire ancestor before emitting files,
preserving the provider's cloud, junction and other tag behavior. Pruning reduces unnecessary archive enumeration
where that conservative fallback is not needed. Its allocation/time effect is measured separately and does
not establish the cause of a historical whole-system RAM or commit change.

The measured listing-only comparison used four fresh PowerShell7.6.9/.NET10.0.14 workers in AB/BA order,
each warming its own path, with two measured observations per variant. All10,607 entries and their ordered
key/value digest matched. Median `Get-ZoneSignatures` time was2427.22825ms before and1553.0564ms after;
maximum sampled measured private bytes were117,125,120 and91,226,112 respectively. Sampling every50ms can
miss transient peaks. The timer excludes warm-up, digesting and forced GC. These figures do not measure
complete preparation, startup or FPS, or identify the cause of a historical system-RAM decrease.

For future preparation diagnosis, the actual runner records its own PID, private bytes and working set
before preflight and immediately before launch. `PreparationEntryRunnerProcess` is available in the
existing run state; `prelaunch-memory.json` adds optional `RunnerProcessMemory.PreparationEntry` and
`.PreLaunch`, each with its own UTC read window. These sequential process observations are separate from
system headroom and game/Job usage. Missing historical fields mean unknown. No host census or polling runs.
Process-wrapper/read/cleanup errors retain partial values, wrapper diagnostics and the original base
exception; a missing, null or zero counter is not manufactured into a successful measurement. Such optional
diagnostic failures do not change the existing admission decision, memory floors or FAIL/INCOMPLETE rules.

Physical admission profiles (GiB; 1 GiB = 2^30 bytes):

| Scenario | Observed game peak resident RAM | Resident budget | Physical reserve | Required available RAM | Commitment budget |
|---|---:|---:|---:|---:|---:|
| G0 (`S0 -GraphicsStartup`) | 3.907 | 4.5 | 4 | 8.5 | 12 |
| S1 | 4.555 | 5.5 | 4 | 9.5 | 12 |
| S2 | 4.562 | 5.5 | 4 | 9.5 | 16 |
| S0 without graphics | unmeasured | 4 | 7 | 11 | 12 |
| S3 (KeepProbe, Full, MakeMap; calibrated 2026-12-04) | 4.80 (Full run-20261204-034850) | 5.5 | 4 | 9.5 | 12 |
| S3 with -S3RetainedCargo | unmeasured | 6 | 4 | 10 | 16 |
| S4 | 4.63 (six runs, 2026-10-21) | 5.5 | 4 | 9.5 | 12 |
| S5 (G0-based entry; larger steps by in-run projection) | G0's 3.907 | 5.5 | 4 | 9.5 | 12 |
| N1 (measured 2026-12-04: nine runs, two full voyages) | 4.82 (run-20261204-025203) | 5.5 | 4 | 9.5 | 12 |

S4 (calibrated 2026-11-27, lead): its 7 GiB reserve was the H0 blanket author reserve (`-RamFloorGB 7`, 8a2d2b6dc,
2026-10-12), kept for the then-unmeasured S4 by 8ee1ab6f8 (2026-10-26); no S4 measurement or S4 incident set it (the
R0 incident of 2026-10-13 was the job cap sized from available RAM, fixed by the commit-headroom cap). Six actual S4
runs of 2026-10-21 (`_work/startup-resume-20261020-1/resume-20261021-2017-1/s4-*-native-*/run-*/run-state.json`) peaked
at 4.48-4.63 GiB resident (job-wide 4.34-4.53) and 9.57-9.63 GiB job commit under the 12 GiB cap, all ending with the
game's own exit; current-cohort S1 runs on 2026-11-27 peak at 4.57-4.75 GiB / 9.93-10.55 GiB. The 5.5 GiB budget is
1.19 x the S4 peak and 1.16 x that S1 peak; the reserve is the 4 GiB kill floor, as for G0/S1/S2/S5.

S3 calibrated (lead, 2026-12-04): S3 Full run-20261204-034850 (fixture map, four placements, natural employment)
peaked at 4.80 GiB game working set and 9.81 GiB job commit; KeepProbe and MakeMap stayed below 3.9 / 7.2 GiB. Plain S3 is
now 12 GiB commit, 5.5 GiB resident (1.15 x the Full peak, as S1's 5.5 is 1.16 x its 4.75) and the 4 GiB reserve: 9.5 GiB
available. `-S3RetainedCargo` (two batches, a save, a reload, a second save) stays on the unmeasured 16 / 6 floors below
until its first runs record peaks. Earlier the same day, before any peaks: S3 had no recorded peaks. It keeps its 16 GiB commit and 6 GiB resident floors (explicit
overrides still cannot lower them) and takes S2's measured 4 GiB reserve, the runtime kill floor, until its own peaks
are recorded: 10 GiB available instead of 13. It loads an ordinary Free Build map, which is comparable in scale to S2's
editor map. This PC idles at 9-12 GiB free with the author's apps open, so the legacy 7 GiB reserve almost never
admitted it. The runtime kill floors are unchanged, so a wrong estimate ends as an environment abort (INCOMPLETE), not
RAM exhaustion. Gate 0 (the first plain S3 on 0.1.34) calibrates it.

The observations are the actual installed I1 runs from 2026-10-22, retained under
`_work/startup-resume-20261020-1/resume-20261021-2017-1/production-gait-layout-native-{g0,s1,s2}-1/CLOSED_NATIVE.json`
(`memory.PeakWs`). Rounded budgets add at least 0.59 / 0.94 / 0.93 GiB to those peaks. They are admission
estimates; new-candidate behavior still requires measurement. Available physical memory already includes reusable
standby pages. Working sets include shared resident pages; commitment is a separate backing requirement, so the
two columns must not be added. The former 13 GiB S2 gate was 7 GiB author reserve plus an unmeasured 6 GiB budget,
not an observed game requirement. No new process is entitled to consume the reserve: the unchanged watchdog
aborts the job if other work pushes available physical RAM below 4 GiB or commit headroom below 8 GiB.

The same production calculator is exercised by `test_memory_admission.ps1` (including exact boundaries,
one-byte deficits, larger author reserves, raised kill floors, invalid inputs and retained S3 safety).

`-Recover <run folder>` refuses while that run's runner is still alive, while a Stronghold process runs, while
another session holds the lock, or while another runner holds the machine-wide runner lock. It continues under the dead runner's lock (or takes a new one), archives the test
plugin, puts back trimmed crash dumps, restores what the run changed (by the exit listing, or, when the runner died
before taking it, by file time inside the game's lifetime, which ended with the runner because the job is
kill-on-close), releases the lock and writes `overall.txt`. Each step is idempotent.

## Files

| File | Role |
|---|---|
| `runtime/selftest/` | the test-only plugin (`ByzantineSelfTest.csproj`, `info.json`, `src/`: `ScenarioS1.cs`, `ScenarioS2.cs`, the native employment probe `ScenarioS3.cs`, the skirmish stress driver `ScenarioS5Stress.cs` and its pure rules `S5StressContract.cs`, the naval fixture handoff `ScenarioN1Naval.cs` and its pure reader `NavalFixtureReport.cs`, the shared editor route `EditorPlacement.cs`, S2's pure rules `S2Analysis.cs`, S1's placement-preview probe `EditorGhostProbe.cs` and its pure verdict `GhostVerdict.cs`) |
| `s5_stress_plan.json` | S5's plan (steps, save/load steps, lords, map candidates, unit mix, military allowlist, windows, soft floors); a verdict input, committed before a real run |
| `s2_speed_targets.json` | S2's target table; eight targets and 10 % tolerance confirmed by the author on 2026-10-16. Future targets remain unconfirmed until his ruling. |
| `known_issues.json` | known Error/Fatal lines of tracked open rows, reported KNOWN and not counted (read by `runtime/selftest/src/KnownIssues.cs`) |
| `run_headless.ps1`, `RunnerLib.ps1` | the runner (preflight, detach, run, recover, verdict) and its file-level helpers |
| `HiddenDesktopProcess.cs` | private desktop + kill-on-close job + memory cap + the runner's own desktop (provenance header: hc/support 56c9488) |
| `s3cargo_archive.py`, `test_s3cargo_archive.py` | 0.1.35 S3 retained cargo: the runner's post-run readback of the two run-folder saves' APIShared #170 Workshop rows (`run <run>`; exit 0 PASS, 1 FAIL, 2 cannot check), and its offline tests on synthetic saves |
| `summarize.py` | run folder -> `summary.md` (verdict, SHA header, FAIL/SKIP and unmeasured checks, PERF-02 line, stall table, batch-mode scope, readback mismatches, profile, S2 section: a warning when no Byzantine unit was measured, probe, area, legs run and keys not measured, the speed table with unit ids and the axis/diagonal split, legs not paced, contradictions of tagged units apart from other S2 FAIL lines, MEASURE lines; Unity exceptions, BZSTAT counts) |
| `GuardTests/`, `BindingCheck/`, `test_runner_lib.ps1`, `test_summarize.py`, `test_recover.ps1` | offline tests (`GuardTests`: the guard and S2's rules on synthetic samples, including a writer fight, stalls, detours, nudges, stepwise motion, dropped ticks, the before/after pair, the coverage checks and Evidence replays of a stock-only and a leg-less run, with the 2026-10-13 review's A1-A13 as regressions, the known-issue matcher against the shipped list and the R0 line, and the placement-preview verdict (`GhostVerdictTests.cs`); `test_summarize.py`: S1, an S2 writer-fight run, an S2 probe-INCOMPLETE run, an S2 PASS run, the review's SA1-SA5 and a known-issue run; `test_recover.ps1`: `-Recover` end to end on a fixture game folder) |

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
- Plugin types: the `[BepInPlugin(guid)]` class of the loaded assembly at `Chainloader.PluginInfos[guid].Location`
  (public BepInEx API; `PluginInfo.TypeName` is internal in BepInEx 5.4.23.5). Never `PluginInfo.Instance == null`:
  that is UnityEngine.Object's operator, and in batch mode every plugin object read as destroyed (run-20261013-011246:
  25 of 25 `instance=0`), which would have left S1/S2 with no Byzantine member bound. S0's "declared plugin is
  loaded" check uses a reference test; Unity's view is a NOTE and the census field `unity_alive`.
- ByzantineCombatAudio: log text `Combat audio swaps bypassed in batch mode.` (batch-mode scope evidence).
- S2 speed writers (read only; 2026-10-13): ByzantineRosterBalance `ByzantineStats.RosterBalancePlugin.runtimes`,
  `ExactUnitStatsRuntime.{speed, saveKey, records, MovementAdjustments}`, `ExactUnitStatsRuntime/Record.{SpeedActive,
  AppliedSpeed, LastMarker}`, config `[Profile] Movement`; ByzantineHopliteBalance 0.3.0 (52242c82...)
  `ByzantineStats.HopliteBalancePlugin.movement`, `HopliteMovementRuntime.SpeedApplications`, config `[Profile] Movement`.
- Assembly-CSharp: `EngineInterface.threadLock`. Compile-time game, SE, BepInEx and Mono.Cecil members link
  (`AbiCheck --plugin` PASS).
- SHCDESE `GameUnit` (Pack=1, size 1168): `r_CurrentSpeed2` 0x346, `r_CurrentSpeed` 0x348, `r_SpeedBonus` 0x2BA,
  `r_AIState` 0x2BC, `r_ContextCurrentPositionTileId` 0x400, `r_CurrentHealth` 0x3C4, `r_MaxHealth` 0x3C8; +0x2B8 is
  the unnamed `N000000AA` (ushort) and +0x408 the unnamed `N000000D4` (uint; S1 reads its low byte, the walk flag
  of the carrier notes art/hoplite/CARRIER_*.md). S2 also reads (named SE fields, offsets checked by BindingCheck):
  `r_AliveState` 0x88, `r_UnitChimp` 0x8A, `r_CurrentWorldPositionX/Y` 0xB2/0xB4, `r_CurrentTilePositionX/Y` 0xC0/0xC2,
  `r_TargetTilePositionX2/Y2` 0xE8/0xEA, `r_PathPlanRelated1` 0xF0, `r_PathPlanStateBitFlags` 0xF2,
  `r_MovementSubstep` 0xF4, `r_CurrentPathPlanIndex` 0xF6, `r_PathPlanLength` 0xF8, `r_TribeId` 0x2D4,
  `r_AliveTicks1` 0x34C, `r_AI_LastIssuedTribeCommand` 0x398. The plugin re-checks the named offsets at run time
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
- The embedded web view writes its own logs outside BepInEx: every `<data>/Plugins/x86_64/VuplexWebViewChromium/**/*.log`
  of at most 64 MB is before-copied and, when the run changed it, put back like `LogOutput.log`, the run's version kept
  in `game-after/` (`Get-GameLogBeforeCopies`; S5 run-20261127-130958 rewrote `debug.log` without a before-copy). The
  change is still detected and listed as a restore action; it is not an allowlist.
- Subfolders of the game's user folder (Vuplex.WebView and others) are not compared or restored, only its
  top-level files and the Saves listing.
- Execution status is per run: use its exact installed hashes, mode, receipts, FAIL/SKIP results and remaining
  coverage. A G0 result grants no acceptance to another installed cohort or to unexecuted batch/gameplay paths.
- **S2 limits.** Movement in the editor is proven by the author's own session, not yet in batch mode: the first S0 run
  (run-20261013-011246) died right after `createNewMap` with its 6.5 GB job memory cap hit, before any editor tick was
  counted; the probe decides per run. The order routes are the SE move APIs, not the mouse: whether the tribe route
  behaves exactly like a right-click (`TribeMoveType.DefaultInSync`, new order) is [unverified], and so is whether
  editor-placed units have a one-unit tribe; the plugin route mirrors the installed plugins (MoveToTile plus AI state
  101 after an accepted route) and is the harness's only unit-field write. Every order's route, tribe, return value
  and the path state before and after are in `result.jsonl` (`s2_order`). "Arrives" is judged only against a
  reference ordered through the same route. Two samples per tick at SE's OnTick point: a writer that sets and
  restores a field inside one native update (Sentinel's +0x408 walk byte and +0x348, SentinelGameplay.OnUpdate; Icon
  Bearer's EnsureSpeed around the native fighter) is invisible, so their fight and pace-vs-fields checks are required
  SKIPs until an OnUnitMovement Pre/Post sampler exists (P-12 EVIDENCE.json L5); OnTick writers (roster, Hoplite) are
  bracketed, and a writer counter that steps outside the bracket is reported per leg. Which value the native movement
  read when a field is re-applied every tick is not observable here (such legs are left out of the pace-vs-fields
  rule). `r_PathPlanLength`'s unit is not established [unverified]: a path longer than the leg is a WARN, the detour
  test uses the observed tiles. A tick number SE skipped is taken as a native tick that did not run (decompile
  Director.cs:407/:426, EngineInterface.cs:6763-6800); whether `mpFrameSkip`/low-FPS compensation ticks
  (Director.cs, `lowFPSCompensationLevel`) still move units is [unverified]. A leg with dropped ticks or with more
  OnTick events than Director sim ticks is left out of the absolute tiles/s (ratios keep it). Without
  `EngineInterface.threadLock` S2 orders, writes and samples nothing (area and probe are required SKIPs). NOT measured by S2 (HARNESS_DESIGN 'S2
  Speed', QUEUE.md R2): the DRAWN gait bank (needs a future drawn-gait census; `r_SpeedBonus` is reported as "speed bonus" only, and
  the R139 Vanguard selector chooses run art from `r_CurrentSpeed`, P-12 EVIDENCE.json:27,29), the repeat after a
  save/load, and the repeat at the fast game speed. Batch-mode ticks run at wall-clock pace; the measure is per native
  tick, so it does not depend on that. Up to four Vanguards realize their shield pages (hundreds of MB each in the
  19:06 log): the memory counters show the cost per placement.

### Private desktop graphics startup (G0)

`run_headless.ps1 -Scenario S0 -GraphicsStartup` is an explicit boot-only mode. It omits
`-batchmode`, forces windowed startup with separate `-screen-fullscreen 0` arguments,
keeps `-nosound`, and uses the same owned private desktop, job, lock,
window watch, resource floors and restoration. The desktop is never switched or activated.
The plugin independently checks the exact run-specific current desktop before arming.
G0 permits background execution in its own process and never skips the intro, opens the
editor, draws UI or sends input.

The raw result separates the exact UU DX11 initialization log, managed frontend readiness
(menu link, required objects/load flags and stopped simulation; `IsMapEditorMode` is diagnostic only),
continued Unity Updates and at least60 later same-thread/swapchain hook callbacks
spanning at least2seconds. The callback is no-draw/atomic-only and becomes a retained
no-op on shutdown to avoid racing UU's unsynchronized callback list. This proves repeated
same-thread/swapchain callback entries on distinct Unity frames, with our callback returning
between counted observations. It does not prove pixels or any native Present completion
(a private desktop may be occluded).

G0 requires an ordinary exit code0 after the driver END. `graphics-capture.json` records
mode, arguments, private desktop, installed harness hash, diagnostic artifacts and report
completion. First-chance report presence is not treated as fatal or used to kill a run;
new reports require review. Existing batch S0/S1/S2 remain separate coverage.

G0 records `rollover-witness.json` at Finish without changing the stock
exception or QA verdict. The revised source uses the public Unity log event
before BepInEx conversion, removes the exact subscribed delegate, and retains
at most three original Unity records plus one converted BepInEx record. Bounded
condition/stack prefixes record original type, lengths, truncation and copied
prefix sanitization; the complete artifact is capped at 16 KiB. Private view-model
string contents are never retained.

It reuses the already-read view model, retains no game objects, and samples at
quarter-second intervals through GraphicsStartup, keeping 16 recent and four
following value records. Cached private scalar fields are read only on the first
matching original Unity rollover NRE log. Missing metadata, unavailable fields,
partial windows, transitions, inconsistent samples, thread/order differences,
unconfirmed listener removal and diagnostic faults are inconclusive. Observations
are non-atomic and post-log; identity hash tags may collide. A complete record
does not establish the NRE cause.

The earlier tap run captured intact callback arguments but reported `no-match`:
Unity supplies `Method () (at <...>:0)` frames while unity.log renders
`at Method () [0x...]` frames. The corrected grammar passes 548 focused checks.
Full committed harness `c58965dd` then captured the exact target once in actual
G0, with private scalars, two pre-samples and four post-samples; delegate removal
was confirmed without diagnostic fault. The artifact remains partial and
inconclusive because the error occurs early and the published identity/HUD state
changes. These observations do not establish the throwing receiver or cause.
Embedded source-order assertions remain distinct from executed Unity coverage.
See the
[current launch record](../../docs/issues/startup-performance-20261012/REPORT.md#successful-field-capture-and-current-launch-result).

G0 requests `SW_SHOWNOACTIVATE` for the game window on that private desktop,
so the launcher's initial `SW_HIDE` does not itself suppress the graphics window.
The desktop remains isolated and is never switched to. Batch startup keeps
`SW_HIDE`; this setting is no proof that the real rendering hook executes.
### Loading and RAM observation

`collect_memory.ps1` observes a separately started maintained runner; it never launches or
controls the game. Start it in an owned process before `run_headless.ps1`, and wait for
`measurement/source-before.json` before starting the runner. Supply the same fresh evidence
root to both. All runner resource, install-lock and private-desktop rules still apply.

```powershell
pwsh -NoProfile -File tools/selftest/collect_memory.ps1 -EvidenceRoot $evidence -Phase before -Ordinal 1 -Mode G0 -ExpectedSeSHA256 $seHash -HarnessPath $harness -ExpectedHarnessSHA256 $harnessHash
```

G0 requires the explicit selected harness path/hash. Its deployed identity, executing hash,
actual launch arguments and mode must agree. Batch mode remains supported; always declare
the expected installed SE hash when measuring another cohort.

Outputs include timestamped process samples, readiness observation intervals, source
bookends and `measurement/MEASUREMENT.json`. Exit2 means incomplete measurements; exit3
means complete measurements with a failed raw QA result. Numeric data never overrides QA.
G0 samples after menu readiness cover bounded graphics startup, not a steady menu hold.
No pixel, native Present completion, audio, input or full-atlas claim follows from this tool.

Focused offline checks use actual extracted helpers and tiny state/file fixtures:

```powershell
pwsh -NoProfile -File tools/selftest/test_collect_memory.ps1 -Collector tools/selftest/collect_memory.ps1 -Out $freshOwnedOutput
```

The optional `-BaselineCollector` runs pinned historical controls; without it those controls
are explicitly skipped. These checks do not execute the full polling loop or launch a game.
### Centered S3 fixture correction, 2026-10-20

The earlier centered six-prefab draft passed 588 managed checks, full builds,
172 bindings and current/staged ABI checks (`061a48d7`), but its nominal-scale
reservation and unique-primary assumptions were subsequently rejected by the
pinned native composite audit. Preserve that held source/build evidence;
offline planner checks did not establish native prefab shape or hiring.

The successor plans five prefabs around the actual grid center (400,400),
with pitch20 and two-tile clearance. Keep uses its complete12x15 reservation,
separate from nominal native scale7; the other four use4x4 reservations.
Every reserved tile is checked for bounds, occupancy, walkability and flatness
before placement, and the next reservation is rechecked after earlier native
creation. Normal native placement validation remains enabled.

S3 hashes the installed native FILE once before planning/native mutation and
requires audited FBCB9319; this does not identify the whole loaded image.
Its capture contract requires the exact nine Keep records (including its
campfire and four stockpile pieces), then one record for each remaining
prefab: five calls,13 expected records,24 captured-record cap. Captured
identities/footprints and an order-independent exact topology set must agree;
missing, duplicate, displaced or extra parts refuse setup. Bounded high-level
and core Pre/Post counters retain rejected-observation counts. The high-level
scalar return is opaque. Both subscriptions are removed independently.

Linked production planner/topology checks use a declared controlled tile
predicate and explicit native-contract data; they do not emulate native
construction. Current/staged metadata witnesses verify the geometry field
layouts. Source review, compilation and eventual guarded native setup/hiring
remain distinct gates. Existing employment timing, public stock setup and
worker identity requirements remain; full Medium production/delivery/retry/
save and author acceptance remain open.


### S4 finite Imperial Garrison editor probe

S4 preserves S1/S2/S3 behavior. After the normal disposable160 BUILD editor startup it qualifies loaded/disk hashes, MVIDs, declared members and actual retained driver closure/current HUD/menu ownership. Garrison b7704ffa (0.5.5.4), persistent-owner SDK ed3b4af6, R3, Noesis, the game assembly, Cecil and native image stay exactly pinned. The [internal reviewed cohort selector](../../runtime/selftest/src/S4GarrisonCohort.cs) accepts the original SE 2.14.6/RedBird 1.5/preloader tuple and the exact official SE 2.15.0/RedBird 1.6/preloader tuple. Mixing individually reviewed files from different tuples is refused.

After any provider update, audit the exact official binaries and member semantics before adding admission data. Tokens are translated only for the selected SE cohort; full declared-member/signature and runtime owner checks remain. Run `pwsh -NoProfile -File tools/selftest/s4_pin_check.ps1` against the installed files. To inspect a staged official bundle without copying a fake game tree, pass `-ExtenderDirectory <staged-000shcdese-directory> -PreloaderPath <staged-preloader.dll>`. The checker compiles the same pure selector and reads target metadata; it does not load target assemblies, execute native code or prove a live placement. It checks hashes/MVIDs and source-named token identities; full-signature/normalized-IL review remains a separate prerequisite. Its original `-Source`/`-Game` route is retained.

The probe invokes the actual ordinary button command, requires a fresh cursor, makes the action5 mouse0 preview/mouse1 commit API calls, reads the ordinary native identity, uses public StopAllPlacement, then invokes the exact Garrison Place handler body and independently reads the new native main/three linked grounds and retained ordinary main/grounds. No Noesis pointer click or desktop input is synthesized. It neither calls direct variant creation nor bypasses a native rejection.

Every side effect reserves its finite phase first. Existing SDK/SE callbacks copy at most128 primitive records per attempt; they add no native hook, mutable event write, hot reflection or logging. Final PASS is withheld until capture is disabled, all five subscriptions are disposed, callbacks are quiescent and final fault/overflow/identity evidence passes. The current S4 admission defaults, job cap, desktop floors and deadlines remain defined by `RunnerLib.ps1` and `run_headless.ps1`; this cohort change does not alter them. Use those maintained defaults; no new resource override is introduced. Existing install locks/watchdogs/full restoration remain unchanged.

S4 covers handler/native API behavior and copied native identities only. Noesis hit testing, appearance, placement ghost, height/flatten behavior and sounds remain author QA; Skirmish affordability/recruitment/rally/network behavior are not established. Pure contract cases classify supplied records and never count as native coverage. S-GARRISON-01 remains open until its actual stages are independently verified.
<!-- ART-FRAME-OCCUPANCY-READER-20261022 -->

### Join recorded art scopes to driver intervals

`art_frame_occupancy.py` reads a closed captured run directory without launching or
controlling the game. Choose a fresh report path:

```powershell
python -I -B tools/selftest/art_frame_occupancy.py $closedRun --out $newReport
```

It binds `run-state.json`, `runner.log`, `LogOutput.log` and `result.jsonl` to the
same captured run/PID/launch arguments, snapshots and hashes the inputs, and
requires raw Stopwatch endpoints with equal positive frequency and matching
managed thread. This is runner-bound evidence, not independent process attestation.
Per driver interval it clips and unions matching art scopes, so nested/overlapping
parent and child durations are never added twice. Output is observed synchronous
scope occupancy and unattributed interval; it does not measure CPU/GPU work or
identify a sole cause. Custom clocks, missing fields, ambiguous identities,
incomplete bounds and mismatched threads/frequencies are flagged or refused.
Legacy runs without the new endpoints cannot produce occupancy rows.

Exit0 means an unflagged analysis, exit1 a flagged partial result, and exit2 a
provenance/input refusal or bounded diagnostic limit. These codes do not replace
the raw runtime QA verdict; raw plugin/check failures are retained. Every consumed
identity/routing/frame field must be unique. Repeated unconsumed metadata is
retained without using it in a join. Input hashes and admitted provenance remain
available on bounded incomplete results.

The small portable fixture suite uses synthetic captured files, not Unity:

```powershell
python -I -B tools/selftest/tests/test_art_frame_occupancy.py
```

The qualified source passed18 fixture groups. An immutable old S1 admitted its
run provenance but reached the1000-flag cap on missing clock/frame fields and
produced no occupancy rows. New-field runtime measurement remains pending.

# Selftest changelog

## 0.1.74 M1: the rally flag is a projectile; the M1 baseline control (2026-12-08)

- 0.1.73 on the rig (run byz-20261208-000140-900ad7, #204 RC b4395da): selection order and result PASS, 49 Keep
  clicks through the cursor path, no STRUCT_FLAG* building and no SE building event for the flag; the Well control
  through the same path built a well. The native DLL (read-only) says why: the MAPPER_FLAG_TYPE0..3 press branch checks
  the tile's host (an owned Keep or tower roof edge, owned gate, tower or crenelation) and the misc display bit 0x1000
  (decoration there), then queues packet 0x45, whose handler calls `c_game_projectile_spawn` (SE's
  BulkProjectileDetours signature) with type mapper - 110: a flag is projectile type 10 (SE `ProjectileType.Flag1`), not
  a building. 0.1.73 could not see a placed flag.
- A click now hits when SE's `ProjectileR3EventHooks.OnProjectileSpawn` (Post) reports a type-10 spawn for player 1 at
  the clicked tile (world position / 8), polled every tick for up to 12 ticks; the readback after 40 ticks needs that
  one spawn and exactly one new live type-10 projectile at the tile (census before the stage).
  `M1Rules.FlagProjectileProblem` replaces `FlagPlacedProblem`. Every click row records the tile's logic flags,
  structure id, edge state, misc display word, fly-grid id and height. The CreatePrefab diagnostic is gone (it is the
  building route); the Well control stays.
- `-M1Baseline` (runner) / `-byz-m1-baseline` (guard; batch M1 only, once): the lead's A/B control on the rig's own
  stack. No #204 fixture is requested, built against or copied; `M1 baseline` checks the loaded APIShared has no
  `MapperStartEvents`; then the skirmish and the rally flag without order checks. Runner lines check the SDK owns its
  own StartMapperItem hook. GuardTests 1676 PASS (flag projectile rule, baseline guard); runner lib 420 PASS. #204
  fixture 0.1.20 (rebuild only).

## 0.1.73 M1: the rally flag on the Keep (2026-12-07)

- 0.1.70-0.1.72 on the rig (runs byz-20261207-150910-1b9111, -154752-fb3910, -160021-3e7ef8) clicked open ground near
  the Keep in 7 attempts, direct calls and the game's own cursor path, and built nothing. The flag's build-menu text in
  the game (`Assets/Text/crusader.txt`) says why: "Add flags and banners to your Keep, towers, gates and wall
  crenelations to give them a personal touch." A flag needs a castle host.
- The flag is now clicked on player 1's Keep through the game's own cursor path only: every footprint tile (up to
  225, a 15x15 Keep), the edge (crenelation) ring first, then inward (`M1Rules.FootprintRings`), re-selected with the PlaceFlag1 call per tile,
  4 ticks per click, until a STRUCT_FLAG* appears; then it is read again after 40 ticks. The direct-call attempts are
  gone.
- New buildings count in `NeedsInit` or `IsAlive` (a fresh placement starts `NeedsInit`; 0.1.70-0.1.72 counted only
  `IsAlive`), and each row names its state. `M1Rules.FlagPlacedProblem` takes the host: one new flag of player 1 on the
  Keep's footprint or one tile beside it, the clicked tile naming the flag or the Keep.
- When no Keep tile takes the flag, two diagnostics run before the FAIL, neither counted as a pass: the Script
  Extender's `CreatePrefab` of the same flag (free) on the first 3 Keep tiles, and a Well through the same cursor path
  on open ground (does the path place anything at all?). New rows: `m1-flag-host`, `m1-flag-click`,
  `m1-flag-control-prefab`, `m1-flag-control-well`. GuardTests: 15 new flag and ring cases. #204 fixture 0.1.19
  (rebuild only).

## 0.1.72 M1: the rally flag through the game's own cursor path (2026-12-07)

- 0.1.71 on the rig (run byz-20261207-154752-fb3910): three direct attempts built no flag; `IsPlacementBlocked` stayed
  false after every hover and press and player 1 raised no placement-validation, build or spawn event.
- In the game the hover and press `PlaceMapperItem` calls are made by `EditorDirector.preDLLCallActions` on the
  simulation thread right before `DLL_RunTick`, which receives the cursor tile as its mouse-over; direct calls from
  the main thread leave RunTick with the windowless game's own cursor. The first attempt now drives that stock path:
  while armed, `MainControls.getMouseMapTilePosition` reports the flag tile (tilemap coordinates checked against
  `GameMapTile.gameMapX/Y`) and `FatControler.overNoesisGUI` reports "not over the UI" (MonoMod hooks, removed
  after the stage); after 3 ticks of stock hovering the harness makes `EditorDirector.Update`'s left-button-down
  call `updateLeftMouseStateForEngine(1)` and the stock code makes the press. The 0.1.71 direct attempts follow if it
  builds nothing. The event record now also counts all players' events, to show the SE events are live.
  #204 fixture 0.1.18 (rebuild only).

## 0.1.71 M1: rally flag attempts with the Script Extender's placement evidence (2026-12-07)

- 0.1.70 on the rig (run byz-20261207-150910-1b9111, #204 RC 817308b, SDK 1.0.0.4): the PlaceFlag1 selection gave
  the full order (start < camera Pre < camera Post < SDK OnStarted < completed) and native result 120 with action 5,
  but one hover and press in the same frame built nothing (no new building, tile empty, gold unchanged after 40
  ticks), and the run could not say why.
- The same stock calls now run as up to three attempts, stopping at the first flag: hover and press in one frame;
  hovers on 3 separate engine ticks, then the press (a real cursor hovers every tick); a second free tile the same
  way. Each attempt re-selects the flag with the PlaceFlag1 call. The placement stays armed (action 5) through the
  40-tick settle, as a player's cursor would, and is cancelled after it.
- Evidence per attempt in `m1-flag-place` and `m1-flag-readback`: `TileManager.IsPlacementBlocked` right after the
  hover and after the press, and player 1's `OnPlacementValidation`, `OnBuildStructure` and `OnBuildingSpawn`
  events (phase, mapper or struct, tile, tick), all named Script Extender members. #204 fixture 0.1.17 (rebuild only).

## 0.1.70 M1: the rally flag through the stock player route (2026-12-07)

- APIShared #204, Serpens (2026-12-04): "One representative flag [MAPPER_FLAG_TYPE0..8] through the normal player
  selection and placement path is enough for this shared wrapper. Please confirm the agreed callback order, the
  original result, and that the flag can actually be placed." Lead: finish and merge #204 (2026-12-07).
- New required M1 check `M1 rally flag: MAPPER_FLAG_TYPE0 selected and placed through the stock player route`, after
  the camera stage (so the camera measurement is unchanged). Selection: the PlaceFlag1 hotkey's own call (KeyManager:
  not paused, `EngineInterface.IsMapperAvailable(120)`, not `FreezeMainControls`, then
  `EditorDirector.placeBuildingInteraction(MAPPER_FLAG_TYPE0)`), judged by the same invocation rule as the Garrison
  start (starting < camera Pre < camera Post < completed, SDK OnStarted after the camera Post, one result, action 5).
  Placement: the in-game mouse path of EditorDirector for action 5 on a free 3x3 patch 10 to 18 tiles from the Keep
  centre: hover `PlaceMapperItem(sub, x, y, 0, ActivePlayerID, true, true, 0)`, press
  `PlaceMapperItem(sub, x, y, 0, ActivePlayerID, true, false, 1)`, `clearMouseStateForEngine()`. Proof after 40 ticks
  (`M1Rules.FlagPlacedProblem`): exactly one new live STRUCT_FLAG* building of player 1 covers the tile and
  `GameTileManagerAPI.GetTileBuildingId` names it; gold before and after recorded. Evidence rows `m1-flag-select`,
  `m1-flag-place`, `m1-flag-readback`. A flag the hotkey could not select, or no free patch, is a required SKIP.
- The flag is the only placement M1 commits, in the disposable skirmish; nothing is saved.
- #204 fixture 0.1.16 rebuilt against this harness (no behaviour change).
- Offline: GuardTests 1663 (+7 flag readback cases).

## 0.1.69 Runner: APIShared's data folder (Documents\SHCDE) listed, restored and checked (2026-12-04)

- Gap (rig2's BugfixesAndQoL note, lead approval): APIShared and the Serp mods write `Documents\SHCDE` at every launch
  (a new `APIShared\Inst\<id>\RestartPreparation.json.migration.json`, twelve since 2026-12-03; rewritten
  `<mod>_Serp\settings.msgpack`), outside every folder the runner listed or restored.
- Right before the launch: before-copies of its files up to 64 MB and its recursive listing; at exit its listing in
  `game-exit.json`. Afterwards the attributed restore moves run-created files to `<run>\apishared-created` and puts
  changed ones back; anything written outside the game's lifetime (the author's own sessions) is left alone; empty
  folders stay. Runner check `APIShared data folder (Documents\SHCDE) equals its launch state`.
- Announced as 0.1.68; renumbered after the start-signal fix took that number (never landed or installed as 0.1.68).
- T1 memory measured: the full run run-20261204-120854 (Tweaker 2.11.13 on the rig, 908 s) peaked at 4.52 GiB resident and
  9.55 GiB commit, inside the S1 profile T1 already uses (12 / 5.5 / 4); its basis now says measured.
- T1 full is run again, once per Tweaker build (lead): that run finished by itself in 908 s, pools and engines included;
  the stages and skirmish (2.11.14+) stay for targeted reruns (tools/selftest/README.md).
- H1 live: run-20261204-124355 (Handicap 1.3.9, driver from CrusaderDEHandicap, harness 0.1.68) OVERALL PASS: 34 PASS, 0 FAIL,
  1 SKIP (no APIShared adapter before 1.3.10), #9 PASS, configs put back, the driver's quit held once; 79 s in game,
  peaks 3.85 GiB resident and 6.83 GiB commit, so H1's basis now says measured (S1 profile kept).
- H1 #9 is a NOTE, not a FAIL, when the game never launched: run-20261204-123705 was a pre-launch admission abort
  (9.42 of 9.50 GiB) whose OVERALL became FAIL only through that line; the configs were written and put back (PASS).
- Fixtures rebuilt against this harness (#170 0.1.61, #204 0.1.15; no behaviour change).
- Offline: GuardTests 1656, test_runner_lib 405 (+6).
## 0.1.68 H1/T1: the companion's start line is the start signal (2026-12-04)

- Rig run-20261204-114621 (T1 -TweakerOnly engines, Tweaker 2.11.13, SE 2.15.2; rig2): FAIL "no cdt-result.txt 120 s
  after T1 started", while the Tweaker had logged "[SelfTest] START Crusader DE Tweaker 2.11.13 ... (only: engines)",
  two PASS lines and its first engine phase; the harness then ended the run. The Tweaker writes its result file only at
  its end (Handicap writes a provisional one at its start), so the file was the wrong start signal. T1 speed
  (run-20261204-113940, PASS 7/0, quit held once) and economy (run-20261204-114215) were not affected.
- The start signal is now the companion's own `[SelfTest] START <name>` line in BepInEx\LogOutput.log
  (`CompanionReport.IsStartLine`; read incrementally) or its result file; the 120 s grace and the rest are unchanged.
- Renumbered: the Documents\SHCDE runner change announced as 0.1.68 (committed, never landed or installed) becomes
  0.1.69.
- Fixtures rebuilt against this harness (#170 0.1.60, #204 0.1.14; no behaviour change).
- Offline: GuardTests 1656 (+3).

## 0.1.67 T1: the Tweaker's speed stage (2026-12-04)

- tweaker: since c5886d1 the Tweaker's runner has `-Only speed` (2.11.3, 98fc9fe): in that stage only it also writes
  `[CHIMP_TYPE_ENGINEER] Speed = 8` (HeadlessSelfTest.EngineerSpeed). `-TweakerOnly speed` now does the same
  (`Get-TweakerTestEdits` / `Get-TweakerTestConfigs` take the stage; a Units file without the Engineer section is a
  preflight refusal for that stage). Everything else matches v2.11.3. The unreleased `recruit` stage (two launches with
  GameActionHook Auto and Own, OUTCOME lines compared) is not wrapped.
- Fixtures rebuilt against this harness (#170 0.1.59, #204 0.1.13; no behaviour change).
- Offline: GuardTests 1653, test_runner_lib 399 (+2).

## 0.1.66 Scenarios H1 and T1: the Handicap and Tweaker self-tests through the runner (2026-12-04)

Lead's request (ISSUES SELFTEST-OWNLAUNCH-01 items 3 and 4): CrusaderDEHandicap and crusader-de-tweaker launch the game
from their own `scripts/test_headless.ps1`, without the WORK_LOG claim, the runner lock, memory floors or a job cap (the
Tweaker's also without the install lock and the Saves check). Both self-tests now run through this runner, unchanged.

- H1: the installed Crusader DE Handicap (1.3.6+) with its test-only driver `CrusaderDEHandicap.SelfTest.dll`, installed
  into the test plugin folder and archived with it; AbiCheck `--plugin` on the driver; the Tweaker must not be installed.
  Its three test configs are pinned in `tools/selftest/h1_handicap` (verbatim from CrusaderDEHandicap 0024732; run
  inputs); `-HandicapApiSharedLifecycle` adds the 1.3.10 switch. Runner check `H1 #9 the Upkeep file with a syntax error
  is not rewritten`.
- T1: the installed Crusader DE Tweaker's `-cdt-selftest` (`-TweakerOnly <stage>`, `-TweakerQuick`), with the test
  values of crusader-de-tweaker c5886d1 applied to its four config files (`Get-TweakerTestEdits`). The runner never
  deploys the Tweaker; it is not installed in the live game today, so T1's live run waits for it.
- Config writes after the before-copies and the launch listings; `Restore-CompanionWrites` puts the author's files back
  whatever happened to the launch (end states kept in `<run>\companion-after`).
- Harness: `ScenarioCompanionSelfTest` after the S0 census reads the companion's result (`CompanionReport`: PASS only for
  a final END PASS with a PASS check and no FAIL line) and holds the companion's own `Application.Quit` through Unity's
  `Application.wantsToQuit` (`CompanionQuitHold`) until the harness has written its END line.
- Timeouts H1 1200 s, T1 stage 1200 s, full T1 3690 s; memory unmeasured (16 / 6 / 4 GiB).
- Fixtures rebuilt against this harness (#170 0.1.58, #204 0.1.12; no behaviour change).
- Offline: GuardTests 1653 (+29 CompanionReportTests), test_runner_lib 397 (+25), test_recover 24, test_memory_admission 109.

## 0.1.65 M1 camera: the trajectory sampler takes samples (2026-12-04)

- Rig run-20261204-100408 (M1 on 0.1.64): OVERALL PASS, the family-building camera check included. The six suppressed
  starts (two each for 52, 80, 81) never changed the native centre; the plain starts changed it 169, 162 and 150 times,
  farthest at 68,89, 45,101 and 63,120 (262, 250 and 231 from 45,351), and settled back at 45,351 after 201, 193 and
  181 ticks; the 3 s tail windows (119 ticks) and the 60-tick control had no change.
- Bug: the `trajectory` field of `m1-camera-view` and `m1-camera-tail` was always empty. 0.1.64 started the last sample
  tick at int.MinValue, so the difference overflowed and no sample was ever due. The decision is now
  `M1Rules.TrajectorySampleDue` (first sample at once, then every 8 ticks, at most 40). The verdict did not use it.
- Fixtures rebuilt against this harness (#170 0.1.57, #204 0.1.11; no behaviour change).
- Offline: GuardTests 1624.

## 0.1.64 M1 camera: judged by the excursion, with a tail window (2026-12-04)

- Rig run-20261204-095646 (M1 on 0.1.63, INCOMPLETE, camera SKIP): every start began and settled at native 45,351, so
  the net displacement showed nothing, but the number of distinct centre values between the call and the settle was 1
  for all three suppressed starts (52, 80, 81) and 171, 163 and 151 for the plain ones: the centre travelled for 150+
  ticks and returned to exactly the start point. The Unity tile centre (405,558) never changed and the 60-tick control
  did not drift. The Garrison start PASSed again.
- Each start now counts every change of the native centre between the call and the settle and keeps the farthest value
  (`M1CameraStep.Changes`, `FarX/FarY`); a start with any change counts as moved. `m1-camera-view` records the changes,
  the farthest point, the ticks to settle and a trajectory sampled every 8 ticks (at most 40 points).
- framework-stack's spec: per family type the starts run suppressed, plain, a 3 s quiet window without a start that
  records any tail (`m1-camera-tail`, noted in the verdict when the centre changes), then suppressed again.
- PASS when a plain start moved the centre and no suppressed start changed it at all; FAIL when one did.
- Fixtures rebuilt against this harness (#170 0.1.56, #204 0.1.10; no behaviour change).
- Offline: GuardTests 1621.

## 0.1.63 M1 camera: stable-to-stable measurement and a drift control (2026-12-04)

- Rig run-20261204-095048 (M1 on 0.1.61, FAIL): the granary and armoury now existed (CreatePrefab 1, all three family
  buildings owned) and the Garrison start PASSed again. The native centre (X 45-46) moved in Y after every start except
  the very first, suppressed or not: 52 S 351 -> 351, 52 P 351 -> 132, 80 S 132 -> 179, 80 P 179 -> 144, 81 S 144 -> 191,
  81 P 191 -> 163; never at the call itself, always during the 0.75 s settle window, and the Unity tile centre moved the
  same way (405,558 -> 292,444 -> 316,469 -> 298,451 -> 322,475 -> 308,461). The fixed window cannot separate a centring
  caused by the start from a glide still running from the previous one.
- Each start now begins from a native centre that has not changed for 30 ticks and is measured once it has not changed
  for 30 ticks again (15 s bound each; a centre that never settles stops the check with that reason). Before the first
  start a 60-tick window without any start records drift by itself (`m1-camera-control`). Each step records the number of
  distinct values after the start and the Unity tile centre before and after.
- Fixtures rebuilt against this harness (#170 0.1.55, #204 0.1.9; no behaviour change).
- Offline: GuardTests 1617.

## 0.1.62 S3 cargo: the native un-employment is named (2026-12-04)

- Vanilla twin run-20261204-094633 (0.1.61): the stock-recipe carrier, demolished-behind on its delivery walk, went
  AliveState 4 with link 0 at walk timer 49 (the #170 runs' signature), and one tick later the same slot and global id
  981 was CHIMP_TYPE_PEASANT (2500 HP), linked to building 5, walking to 274,418; the armour was not credited. The
  native un-employs any carrier whose workshop is gone; #170's deliver-after-removal has no native basis (framework-stack
  posted the result on #170 for Serpens; the #170 cargo runs are parked until he picks).
- framework-stack: that transition is now classified as "un-employed (converted to <chimp>, home <link>)"
  (`S3CargoRules.IsUnemployment`, `DescribeUnemployment`), not "new home" or "not alive", both in the worker check and in
  the delivery loss watch.
- Fixtures rebuilt against this harness (#170 0.1.54, #204 0.1.8; no behaviour change).
- Offline: GuardTests 1617 (+1).

## 0.1.61 S3 cargo: the vanilla twin (-S3CargoVanilla) (2026-12-04)

- Rig run-20261204-093635 (-S3CargoNoReload on 0.1.58): the #170 carrier was lost in the same world, no save or reload:
  alive with link 24 at t5250 (after the removal receipt), then at t5262 AliveState 4, link 0, full health, same tile,
  no hook, no credit. So the loss is in-world, about 40 ticks after the removal (framework-stack: #170 holds no carrier
  through a native check during the walk).
- framework-stack's vanilla twin, approved by the lead's decision table: `-S3CargoVanilla` (guard token
  BYZ_SELFTEST_S3_CARGO_VANILLA_RUN, requires the no-reload token) skips the #170 selection, keeps the stock
  STORED_METAL_ARMOUR recipe, counts the player's stock metal armour (GamePlayerManagerAPI.GetGoodAmount) as the Armory
  credit, demolishes when the worker is on the delivery walk (AI 8) 3 tiles from the workshop with its target at the
  Armory (within 2 tiles of its footprint; TryGetWorkerBatch has no observation of vanilla-only workers, by contract),
  and runs to the credit without a save; six checks (`S3CargoRules.VanillaChecks`). Every demolish now records the
  Armory count right before the DeleteBuilding call (`s3-cargo-armory-before-demolish`) and stops if it already moved. A stock carrier that vanishes the same way means every
  homeless carrier is removed natively.
- Fixtures rebuilt against this harness (#170 0.1.53, #204 0.1.7; no behaviour change).
- Offline: GuardTests 1616 (+3), test_runner_lib 372 (+1).

## 0.1.60 M1 camera on the native view centre; #170 delivery loss watch and arrival records (2026-12-04)

- M1 camera (framework-stack, lead): measured on the native view centre the SE exposes by name,
  GamePlayerManagerAPI.GetCursorManager() -> GameCursorManager.r_ScreenCenterPosX/Y, read before the start, right after
  the call and after settling. #204's bridge skips only the native family-building camera function, and in batch the
  Unity view does not move (rig run-20261204-092926). The starts alternate suppressed / plain over the owned family
  buildings (S(b0), P(b0), S(b1), P(b1), ...), so each suppressed start begins away from its own building; no move-away.
  `M1Rules.NativeCameraVerdict`: PASS when a plain start moved the centre and no suppressed start did, FAIL when a
  suppressed start moved it, SKIP when no plain start moved it (then the graphics startup is the lead's fallback).
- #170 delivery (framework-stack, lead): a worker that leaves IsAlive during the credit stage is watched unpaused for
  120 ticks, sampled every frame, before the stop (`s3-cargo-loss-watch` with stage Credit); every Armory credit records
  the carrier's AI state, tile and the delta (`s3-cargo-credit-commit`).
- Fixtures rebuilt against this harness (#170 0.1.52, #204 0.1.6; no behaviour change).
- Offline: GuardTests 1613 (+4).

## 0.1.59 M1: scan the family buildings after they initialize (2026-12-04)

- Rig run-20261204-092926 (M1 on 0.1.57, INCOMPLETE): startup proof, fixture, skirmish and the Garrison start PASS
  again; the granary and armoury CreatePrefab calls returned 5 (accepted) but the owned-building scan ran in the same
  frame, before they were IsAlive, so only the stockpile counted. M1 now waits 0.75 s and 30 ticks after placing them
  before the scan. The same run showed that in batch GameMap's view centre does not follow even the stock
  setMapRotation (asked 276,370, read 290,409), so the camera stage still SKIPs headless; measuring it needs the
  private-desktop graphics startup (pending the lead's decision).
- Fixtures rebuilt against this harness (#170 0.1.51, #204 0.1.5; no behaviour change).

## 0.1.58 S3 cargo: the no-reload variant (-S3CargoNoReload) (2026-12-04)

- Rig run-20261204-092526 (0.1.57) got furthest yet: wildlife clear (6 lions removed), control batch (credited 3),
  issued with the carrier outside (314,413, AI 8), stock demolish with the worker alive and its home link retained,
  checkpoint save, reload (world 1/4 -> 2/8, same worker, link 24/1004, Armory 3). The checkpoint's #170 record,
  decoded offline, holds the carrier row (slot 1, gid 981, home 24/1004, phase Cargo) and custody (player 1,
  home_removed, not quarantined). 13 ticks after the unpause the worker read AliveState 4 with link 0, full health, on
  the same tile, worker state timer 50 (39 before the save); no delete or kill hook, no APIShared line, no credit.
- Whether the native removes a homeless delivering carrier at that timer in any world, or only after the load, is not
  separable from that run (the world paused at the receipt). `-S3CargoNoReload` (opt-in; guard token
  BYZ_SELFTEST_S3_CARGO_NORELOAD_RUN, requires the cargo token, excludes the faded variant) keeps the world running after
  the receipt straight to the credit and the final save; seven checks (`S3CargoRules.NoReloadChecks`).
- Fixtures rebuilt against this harness (#170 0.1.50, #204 0.1.4; no behaviour change).
- Offline: GuardTests 1609 (+3), test_runner_lib 371 (+1).

## 0.1.57 Wildlife census and check; M2 requires the editor camera pair; M1 family buildings (2026-12-04)

- Wildlife (lead): the guard records a census before and after its first sweep (`s3-wildlife-census`: hostile wild
  animals on the map and within 60 tiles of the human Keep), and the cargo world has a new required check, "S3 cargo
  world: no hostile wild animal within 60 tiles of the Keep at the cargo start", run when the cargo stages begin. The
  continuous map-wide removal of 0.1.54 stays.
- M2 (framework-stack): the editor now requires the in-game order, camera pair included (#204 never promised an editor
  skip; the broker bypasses only non-Unity calls and calls without a native world or mission session). An editor start
  without camera Pre/Post fails.
- M1 camera (lead, framework-stack): a fresh skirmish owns only the stockpile (STRUCT_GOODS_YARD, matched since
  0.1.55). M1 now creates a granary and an armoury with S3's native GameBuildingManagerAPI.CreatePrefab at the estate-0
  cargo sites (Keep footprint + (0,20) and + (20,20), as in run-20261204-090856) before the camera plan, so all three
  family mappers are measured (`m1-family-prefab` records).
- #204 fixture 0.1.3 (framework-stack): the identity names the BepInPlugin versions of APIShared and ByzantineSdk too
  (the SDK's assembly version stays 1.0.0.0). #170 fixture 0.1.49 rebuilt (no behaviour change).
- Offline: GuardTests 1606.

## 0.1.56 M2: the camera broker notifies in the editor (2026-12-04)

- Rig run-20261204-091603 (M2 on 0.1.54): startup proof PASS, fixture PASS; "M2 editor mapper start" FAILed on my
  rule only: the editor start gave start < camera Pre < camera Post < SDK OnStarted < completed for MAPPER_GRANARY
  (result 80), but 0.1.51 expected no camera events in the editor. APIShared #204's broker notifies whenever a native
  world and mission session exist (MapperSelectionCameraEvents.cs at ba0caa58: calls outside a current native
  world/mission bypass notifications), which the editor map has; "missionless" starts are the ones it skips.
- `M1Rules.CheckInvocation` (editor): a camera Pre/Post pair, when present, is held to the in-game order and flags;
  without it, start < completed, start < SDK and equal results as before. On 091603's events this passes.
- Fixtures rebuilt against this harness (#170 0.1.48, #204 0.1.2; no behaviour change).
- Offline: GuardTests 1606 (+1).

## 0.1.55 M1 camera: the stockpile is STRUCT_GOODS_YARD (2026-12-04)

- Rig run-20261204-091258 (M1 on 0.1.52, OVERALL INCOMPLETE): startup proof PASS (SDK observing line; StartMapperItem
  owners APIShared, dynamic, ByzantinePreview, ByzantineUnits, ByzantineNaval, HospitallerTest, MamelukVoiceTest, no
  ByzantineSdk), fixture PASS, skirmish PASS (estate order 0,1), Garrison mapper start PASS (MAPPER_BARRACKS_STONE
  result 87, action 5; start < camera Pre < camera Post < SDK OnStarted < completed). The camera check was SKIP: the
  owned-building scan matched the stockpile by STOCKPILE/STORES, but its SE type is STRUCT_GOODS_YARD, and a fresh
  skirmish has no granary or armoury.
- The stockpile candidate (MAPPER_STORES) now matches STRUCT_GOODS_YARD; m1-camera-plan lists the owned types.
- Fixtures rebuilt against this harness (#170 0.1.47, #204 0.1.1; no behaviour change).

## 0.1.54 S3 cargo world: wildlife guard (2026-12-04)

- Rig run-20261204-090856 (0.1.52): the estate pin worked (Keep 273,407); setup, employment, registration, selection and
  the control batch (credited 3) PASS. During WaitCargo the SE's OnUnitKilledByMelee hook fired for the worker: the
  attacker was CHIMP_TYPE_LION 95/1121, owner 0, at 294,426, on the worker's walk to the stockpile (last sample hp
  200/5000). The loss census found two lions at the base. LandscapeAnimals was parked, so these are The Killing Plains'
  own animals. The 074455 loss (a bear spawned at the same moment) was most likely the same [inferred].
- `S3WildlifeGuard` (cargo world only): from the skirmish start to the end of the cargo stages, at most every 0.5 s,
  every hostile wild animal (no owner; `S3EconomicContract.IsHostileWildAnimal`: lion, crocodile, any bear, wolf, boar
  or burning-animal type) is removed with GameUnitManagerAPI.DeleteUnitSafe under the engine lock. Each removal is
  recorded (`s3-wildlife-removed`, at most 200) and the total noted at the end. No other unit is touched.
- The #170 fixture plugin goes to 0.1.46 (rebuilt against this harness; no behaviour change).
- Offline: GuardTests 1605 (+1).

## 0.1.53 S3 cargo faded-carrier verdict refined (2026-12-04)

framework-stack's rule for the opt-in -S3CargoDemolishFaded variant (0.1.49):

- FAIL "custody retired too early" only when the worker is IsAlive again with its global id, still CHIMP_TYPE_ARMOURER,
  in AI 7 (stored-output search) or 8 (delivery walk): those native states run only with stored cargo
  (`S3CargoRules.ReturnLooksLikeCarrier`, `FadedVerdict`).
- The same global id IsAlive again as another chimp or in another AI state is a NOTE ("returned without carrier
  state"; #170 retiring that row is correct) and the check PASSes.
- The Armory fixture good is recorded at the receipt, on every change and at the end. A credit above the baseline
  without a carrier return is a FAIL: a credit without a live carrier. No return and no credit is PASS.
- The #170 fixture plugin goes to 0.1.45 (rebuilt against this harness; no behaviour change).
- Offline: GuardTests 1604 (+4).

## 0.1.52 S3 cargo and M1 skirmish: the human's estate is pinned (2026-12-04)

- Rig run-20261204-085440 (0.1.48): the skirmish started, but the native setup failed: CreatePrefab MAPPER_ARMOURER
  returned -4 with no accepted spawn; the native validator's blocked getter turned 1 at validation for that site, which
  the harness's tile checks (inside the map, valid, free, walkable, one height) had accepted. The human had the Keep at
  388,526 this time; in run-20261204-084155 it was at 273,407, where all four placements and the cargo stages ran.
  The native estate order was left at its default (-10, random).
- Mapping the two Keeps to the header's radar keep locations with the transform measured on the world-200 fixture
  (radar x = tx - ty + 98, radar y = tx + ty - c) gives estate 0 (31,41) for 084155 and estate 3 (29,158) for 085440.
  `S3EconomicContract.SkirmishKeepOrder` = 0,1,-10,... now sets MultiplayerSetupData.start_keep_location_order before
  the stock start (S3 cargo world and M1): the human on estate 0, the AI on estate 1, the rest native. The identity
  entries mean the same whether the array maps estate -> player (getKeepShield) or the reverse. The start record
  carries `keepOrder`, and s3-native-baseline the Keep position, so a different estate shows at once.
- Why the native validator blocks a site the tile checks accept is not known [unverified]; the harness still places
  only once per building (no alternate site after a native refusal).
- Offline: GuardTests 1600 (+1).

## 0.1.51 Scenarios M1/M2: APIShared #204 mapper start (2026-12-04)

framework-stack's request, lead approval (rally flags wait for Serpens): live acceptance of #204's MapperStartEvents
with the ByzantineSdk 1.0.0.4 candidate. Rig only (#204 RC ba0caa58, SDK candidate 87dc889a3).

- New test-only fixture plugin `runtime/selftest-mapperstart` (byzantine.selftest.mapperstart 0.1.0; references
  APIShared #204 and the SDK candidate, public APIs only): MapperStartEvents observer, MapperSelectionCameraEvents
  policy (SuppressCamera on request), SDK GameMapperAPI.OnStarted subscription; events in arrival order through
  `IM1MapperProbe` (`runtime/selftest/src/M1MapperContract.cs`, with the pure `M1Rules` GuardTests compile).
- `ScenarioM1MapperStart`: M1 = skirmish on The Killing Plains (the S3 cargo world's route), Garrison mapper start
  (stock placeBuildingInteraction(MAPPER_BARRACKS_STONE), the SDK BeginPlacement route; one OnStarted after the camera
  scope with the native result, action 5), family-building camera (stockpile/granary/armoury owned: view moved away,
  start without and with SuppressCamera, view centre compared; SKIP when nothing centres in batch). M2 = one editor
  start (starting < completed, SDK OnStarted, no camera events). Every started placement is cancelled.
- Runner: ValidateSet M1/M2 (batch only), `-MapperFixture`, preflight of the fixture's three embedded references
  against the game's APIShared, ByzantineSdk and this harness, provenance, the pinned stock map for M1, install and
  archive with the test plugin folder, and post-run startup proof (`Get-MapperStartupFindings`: the SDK's
  "observing APIShared's shared StartMapperItem hook" line, no detour fallback, no ByzantineSdk owner on
  StartMapperItem in the rig hook-chain probe).
- Offline: GuardTests 1599 (+22 M1MapperTests), test_runner_lib 370 (+9).

## 0.1.50 Scenario L1: Landscape Framework's editor self-test through the runner (2026-12-04)

framework-stack's request, lead approval (written as the local 0.1.42, then 0.1.44 and 0.1.46, none landed or installed; renumbered after 0.1.49): LF's own launcher (lf tools/verify_editor_ingame.ps1) does not meet
CONVENTIONS section 10 (no claim, no runner lock, no commit headroom or job cap; ISSUES SELFTEST-OWNLAUNCH-01).

- New scenario L1 (guard: batch only, like N1). The runner adds `--landscape-verify-editor <run>\lf-out`; the driver
  runs the S0 census, then `ScenarioL1Landscape` reads `lf-outesult.json` (schema 1) and `result.txt` and maps them
  to `L1 Landscape Framework editor self-test verdict` (`L1Report`: PASS only for success with passes > 0 and failures
  0). It waits up to 3 s for the screenshots result.json names. No lf-out after 120 s or no result after LF's 900 s cap
  is FAIL. Needs LF 0.3.10+, which leaves the exit to the harness under -byz-selftest (framework-stack staged it, commit
  aa7e9e1); preflight accepts its `LF_TEST stage=refused reason=` line (UTF-16) or a file version of 0.3.10.0 or later.
- Runner: ValidateSet L1, timeout 1200 s, memory as N1 until measured; post-run LogOutput.log checks (no LF refusal,
  scheduled with exit=runner) and, with `-L1AcceptedCells` for the #203 profile, the APIShared TerrainCellEditBroker
  line and no already-modified accepted-cell site (`Get-LandscapeLogFindings`).
- Offline: GuardTests 1577 (+18 L1ReportTests); test_runner_lib 361 (+9).

## 0.1.49 S3 cargo: the faded-carrier variant (-S3CargoDemolishFaded) (2026-12-04)

framework-stack and the lead: #170 rules a carrier still at its workshop at removal out of scope only once a run shows
that its worker (AliveState 4 in run-20261204-084155) does not return to IsAlive; a return would mean #170 retires the
custody row too early (it retires within 8 ticks of a worker leaving IsAlive). Opt-in, run after the outside-carrier
run's verdict.

- Runner `-S3CargoDemolishFaded` (requires `-S3RetainedCargo`) sets `BYZ_SELFTEST_S3_CARGO_FADED_RUN` to the exact run
  id; the guard admits it only with the cargo token (Decision.S3CargoDemolishFaded).
- The variant expects six checks (`S3CargoRules.FadedChecks`): registered, selected, control batch, "faded carrier:
  phase Cargo while faded inside the workshop" (the demolish fires at the first phase-Cargo read with AI 109; a carrier
  already out of the fade state is a FAIL, window missed), removed (terminal receipt), and "faded carrier: no return to
  IsAlive within the watch after the removal": the world stays unpaused for 120 ticks while the slot is sampled every
  frame (s3-cargo-worker, s3-cargo-faded-watch: global, chimp, AliveState and value, AI, link, tile, Armory). PASS if
  the worker never returns to IsAlive with its global id; FAIL if it does (custody retired too early). No saves; the
  runner notes that the archive rows are not read.
- The #170 fixture plugin goes to 0.1.44 (rebuilt against this harness; no behaviour change).
- Offline: GuardTests 1559 (+7), test_runner_lib 352 (+1).

## 0.1.48 S3 cargo: demolish only once the carrier has left the workshop (2026-12-04)

- Rig run-20261204-084155 (0.1.47, animals parked): the control batch PASS (credited 3, not the base 2: the worker yield
  pipeline applies) and "issued" PASS, then the stock demolish took the worker: at tick 5195, one tick after the
  DeleteBuilding call, its AliveState was outside the SE enum ("Unknown"), death ticker 11, home link 0, full health;
  no SE delete or kill hook fired for its slot; the removal receipt arrived (object 24/1004, originalReturned).
  The trail shows why: "issued" passed at phase Cargo while the carrier still stood on the workshop entrance tile
  (447,282, AI 109), and the harness demolished 11 ticks later with the worker still at the building. In the control
  batch the same worker left the entrance 11 ticks after phase Cargo (AI 7 then 8, walking to the Armory).
- "Issued" now also requires the carrier to be outside (framework-stack's reading of the trail: AI state 109 = 0x6D is
  the native fade state, the worker inside its building; 7 = the Armourer's stored-output search, 8 = its delivery
  walk): `S3CargoRules.CarrierOutside` = AI not 109, AI 7 or 8, and `CarrierClearTiles` (3) tiles from the workshop
  footprint (`DistanceToFootprint`, Chebyshev). WaitCargo polls every frame; the first phase-Cargo sighting is
  recorded (`s3-cargo-phase-seen`) and the PASS names the carrier tile, its distance and the ticks since phase Cargo.
  The retained-cargo contract is the carrier outside the removed workshop; whether #170 should also keep a carrier
  still at the building is framework-stack's question, not this harness's.
- Post-removal watch (lead, framework-stack): a worker that is not IsAlive when the removal receipt arrives (the
  value 4 seen in 084155 is outside the SE enum) is no longer stopped at once. The world stays unpaused for 120 ticks
  while the worker slot is sampled every frame, whatever it then holds (global id, chimp, alive value, AI and resume AI,
  home link, tile, batch read) (`s3-cargo-loss-watch` records start and verdict); a return to IsAlive with
  the same identity continues the stages, otherwise the ordinary worker stop follows with the post-removal trail.
  WaitReceipt polls every frame. (The walk to the Armory took about 500 ticks in the control batch, so 120 ticks
  cannot reach the first credit from 3 tiles out.) The worker field r_TimeSinceDeathTicker is recorded as `stateTimer`
  (framework-stack: a workshop state timer for living workers, not a death clock); the in-memory trail keeps 24 samples.
- The #170 fixture plugin goes to 0.1.43 (rebuilt against this harness; no behaviour change).
- Offline: GuardTests 1552 (+6 carrier distance and outside rule).

## 0.1.47 S3 cargo: worker watch (samples, kill/delete hooks, loss census); LandscapeAnimals parked (2026-12-04)

0.1.46 is scenario L1 (branch l1-wip, not landed); it takes the next free number when it lands.

- Rig run-20261204-074455 (0.1.45): the cargo world worked through setup, natural Armourer employment (worker 1/981),
  #170 registration and selection (RequestSelection Submitted, next=True after 0.3 s), then the control batch stopped:
  "the worker 1/981 is not alive during the control batch (state MarkedForDeletion)" about 31 s after the selection.
  The log names no cause (SE AliveState has no separate dying state; a killed and a deleted unit look alike).
- Every read of the worker now samples it. A change of alive state, AI state, health or 4-tile cell is recorded as
  `s3-cargo-worker` (tick, stage, AI and resume-AI state, health, tile, target tile, death ticker, attack target, chimp,
  home link; at most 300). A lost worker (unreadable, gone, not alive) adds `s3-cargo-worker-loss`: the last 8 samples
  and every unit within 16 tiles of its last live tile (owner, chimp, state, health, AI state, attack target; at most
  24), and the stop text carries the last 4 samples. So the next run shows whether it was killed (health falling, an
  attacker or animal near) or deleted at full health.
- From the selection on the worker is sampled every frame (the stages poll at 0.25 s), including r_IsKilledByProjectile.
  The SE's UnitR3EventHooks OnUnitDelete, OnUnitKilledByMelee and OnUnitKilledByProjectile (as ByzantineNaval uses
  them) are filtered to the worker's slot: `s3-cargo-worker-event` with phase, tick, stage, health and the attacker's
  slot, global, chimp, owner and tile (melee) or the projectile id; the latest event is in the loss record and the stop
  text. Subscriptions end with the cargo stages. (framework-stack and the lead: tells an outside kill from a #170
  completion-site effect; framework-stack's source read finds no #170 write to a unit's AliveState, link or home.)
- Each sample also carries the public #170 reads through the fixture probe (WeaponProduction.TryGetWorkerBatch: batch
  phase Manufacturing/LocalProduct/Cargo and fixture option; TryGetSelection: next/current), so a loss shows the batch
  phase at that moment. The carried good at APIShared's internal NativeStorageDeliveryEngine.CargoOffset is not read
  (another plugin's private member, AGENTS rule 4).
- Runner: in a cargo run an APIShared "Weapon production adapter failed" or WorkerProductionWorldSafety line in
  LogOutput.log is a FAIL reason (`Get-ApiSharedProductionFaults`), else a PASS line.
- LandscapeAnimals is parked in the #170 profile (lead): the runner's cargo preflight refuses an installed
  LandscapeAnimals.dll and the harness fails registration if it is loaded (a bear spawned at 07:46:50, just before
  the worker loss in run-20261204-074455; unverified as the cause).
- The #170 fixture plugin goes to 0.1.42 (rebuilt against this harness; no behaviour change).
- Offline: GuardTests 1546, test_runner_lib 351 (+2: LandscapeAnimals refusal, production fault scan).

## 0.1.45 S3 setup: world size of the cargo map (2026-12-04)

0.1.44 is scenario L1 (branch l1-wip, not landed yet); this fix lands first.

- Rig run-20261204-071039 (0.1.43): the cargo skirmish started on The Killing Plains (PASS "S3 ordinary economic map
  initialized": both lords alive, briefing resumed once), then ScenarioS3's native setup refused it: "Native loaded
  world size differs from the pinned map header". PrepareBaseline still compared the native map size with Cactus
  Valley's and the Free Build fixture's 200. It now expects `S3EconomicContract.ExpectedWorldSize(retainedCargo)`
  (400 in the cargo skirmish) and names both sizes when they differ.
- Rest of the native setup checked for the 200 fixture: none of it depends on that layout. The Keep is the player's own
  (`r_KeepId`, any STRUCT_KEEP* of main footprint 7 in the cargo run). The site search seeds at that Keep's
  footprint and moves the four new buildings by the 20-tile lattice; the native tile checks (inside the map diamond,
  valid, free, walkable, one height) decide. The 800-tile reservation bound is a coordinate sanity limit, not the map.
  The s3-native-baseline record now carries the map size and the reused Keep's type and footprint.
- The #170 fixture plugin goes to 0.1.41, rebuilt against this harness (it pins the harness hash; no behaviour change).
- Offline: GuardTests 1546 (+1).

## 0.1.43 S3 cargo world on the stock map The Killing Plains; game-over and wait diagnostics; S5 Naval census switch (2026-12-04)

0.1.42 was a local build only (scenario L1, not landed, never installed); that number is retired and L1 follows later.

- Rig run-20261204-062228 (0.1.41, cargo rerun) FAIL: the generated skirmish fixture started (SE start-skirmish
  handler, APIShared mode CustomGame, sim running), but no lord appeared (no "Byzantine Lord appearance tagged" line;
  S5 run-20261204-043553 on the same rig has one) and about 20 s later the simulation had stopped with
  SkirmishModeGame cleared, as the stock game-over path (Scenarios.ManageGameOver, stopSimThread, EndMultiplayer)
  leaves it. [inferred] The fixture's estates, ordinary MAPPER_KEEP1 per editor player, start without lords; its
  player 2 estate (radar 178,14) is also outside the range every stock world-200 map uses.
- The cargo world is now The Killing Plains from the game's StreamingAssets\Maps (builtin catalog folder 1, as S5),
  sha256 4690e34c...9c37 pinned in `S3EconomicContract.CargoSkirmishMapSha256`; header must read builtin multiplayer,
  8 players, world 400. Same stock route, one computer lord of type 0, peacetime 60, autosave 0, native estate order.
  The runner preflights the installed map against the pin (`Get-S3CargoMapPin`, `Get-S3CargoMapProblem`) and no longer
  copies the generated fixture into the run folder (it stays committed, marked superseded in skirmish-fixture.json).
- Diagnostics: `s3-skirmish-wait` records every change of the skirmish wait state (at most 40); a latched stock game
  over (`GameData.scenario.gameOverState` / `inGameoverSituationEvents`, `Director.WasSkirmishModeGame`) fails at once
  and names the state (`S3EconomicContract.GameOverProblem`), also during the fixture and cargo stages; the 120 s
  timeout now carries the full wait detail; each briefing Resume is noted.
- Briefing (framework-stack's comparison with S5): the skirmish briefing Resume is pressed only once the simulation runs,
  at most every 0.25 s and three times in all, as S5 does (0.1.41 pressed it on consecutive frames without the sim gate);
  the wait detail carries briefingShown and briefingResumes.
- The #170 fixture plugin is rebuilt against this harness (it pins the harness hash).
- Runner, S5 (naval-broker, lead approval): `-NavalReachabilityCensus` (default off, batch S5 only) appends
  `-naval-reachability-census` for ByzantineNaval 0.2.9.11's test-only reachability census. After the game
  `Get-NavalCensusVerdict` copies the last `REACHABILITY-CENSUS` summary with the control and route lines: PASS when
  outside > 0, outside_changed 0 and control_seen 3/3, otherwise a NOTE.
- Offline: GuardTests 1545; test_runner_lib 349 (stock map pin, preflight and both installed copies; census switch).

## 0.1.41 S3 skirmish fixture pinned (2026-12-04)

- `tools/selftest/s3_fixture/S3 Skirmish Fixture.map` (3443094 bytes, sha256 627f56a3...4acb), generated headless by
  0.1.40's `-S3Stage MakeSkirmishMap` in run-20261204-061013 (OVERALL PASS 11/0/0; user Maps and Saves folders
  untouched): a flat 200 multiplayer map whose two estates are the ordinary Keeps of editor players 1 (390,390) and 2
  (397,317); header mapType 1, maxPlayers 2, estates 1:98,80 2:178,14. Provenance in `skirmish-fixture.json`. This
  confirms the 0.1.40 reading: an estate is an editor player's Keep in a multiplayer map.
- `S3EconomicContract.FixtureSkirmishMapSha256` pins it, so `-S3RetainedCargo` now starts it as a skirmish (APIShared
  CustomGame) by S5's stock route instead of refusing.
- Offline: GuardTests (pin), test_runner_lib +1 (file, pin and manifest agree).

## 0.1.40 S3 cargo world: a skirmish; estates as player Keeps (2026-12-04)

- 0.1.39's MakeSkirmishMap (run-20261204-052522) made the multiplayer editor map (header mapType 1) but placed no
  estate: placeBuildingInteraction(MAPPER_MP_KEEP1/2) armed action 5 (subs 240/241), and the mouse-press call left the
  tiles empty; the saved header names 0 estates, maxPlayers 0. Reading [unverified]: those mappers are not the editor's
  estate tool; in a multiplayer map an estate is an editor player's ordinary Keep. `S3SkirmishMapMaker` now switches the
  editor player (SetEditorPlayerID 1, then 2) and places MAPPER_KEEP1 for each, verified by that player's native Keep
  slot, then the saved header (two estates, maxPlayers 2).
- `-S3RetainedCargo` now starts its world as a skirmish (APIShared CustomGame, where custom recipes are active):
  `S3EconomicFixture.BeginSkirmish` uses S5's stock route (`FRONTMultiplayer.RestartSkirmishGame`) on the committed
  skirmish fixture copied into `<run>\s3-map\` (a committed run input), the human in slot 1 and one computer lord
  (lord type 0), the native setup defaults with autosave 0 and peacetime 60. A lone human is avoided because the native
  game-over check might end a skirmish without an opponent [unverified]. Readiness is S5's (`S5Readiness.Problem`,
  `Admission` with one opponent, the briefing resumed by its own handler), then the S3 fixture reuses the estate Keep (any
  Keep type in the skirmish, size 7) and the cargo stages follow; the cargo reload checks the same skirmish readiness.
- The skirmish fixture pin (`S3EconomicContract.FixtureSkirmishMapSha256`) is empty in this version, so a cargo run
  refuses before any game call until the generated map is committed and pinned (next version). Plain S3 Full is
  unchanged (Free Build).
- Offline: GuardTests +8; test_runner_lib +1.

## 0.1.39 S3 cargo: selection-refusal inputs and the GoodsIntegration park (2026-12-04)

First rig cargo run-20261204-050606 (SE 2.15, APIShared RC 8354e2fd): S3 setup, employment and the fixture registration
PASSed; `WeaponProduction.RequestSelection(13, 13, byzantine.selftest.s3cargo/s3-cargo-armour)` returned Invalid "The
workshop or recipe is not selectable by this player"; the seven later stages SKIP. Also two runner FAILs: with only
ByzantineArmorerUI parked, BepInEx refused ByzantineGoodsIntegration (ByzantineMediumGoods 0.1.3 depends on it).

- Fixture (ByzantineSelfTest.S3Cargo 0.1.39): an Invalid selection now lists every input of the selection rule a public
  API exposes (PlayerPerspectiveAPI controlled / viewed / raw native view player, EditorDirector.ActivePlayerID,
  lastGameState, whether WeaponProduction.GetOptions(ARMOURERS) holds the option, the registration status), so the
  next refusal names its condition. Selection behaviour is unchanged. The harness has no code change; it is rebuilt as 0.1.39 because this entry
  changes runtime/selftest (build provenance), and the fixture is rebuilt against that DLL.
- Runner: the cargo preflight also refuses an installed ByzantineGoodsIntegration ("park it too").
- Cause of the refusal (framework-stack from #170 d331c2f, confirmed in the logs): custom weapon-workshop recipes are
  active only when APIShared's mission mode is CustomGame (a skirmish) or MapEditor (WorkerProductionRuntime.cs:427);
  S3's Free Build route logs "mode":"StandaloneMission" (run 050606), S5's skirmish "mode":"CustomGame" (run 043553). The
  retained-cargo world therefore becomes a skirmish (next version). This version adds its map generator:
  `-S3Stage MakeSkirmishMap` (child token `BYZ_SELFTEST_S3_MAKE_SKIRMISH_MAP_RUN`, excludes Full, MakeMap and the cargo
  flag): `S3SkirmishMapMaker` makes a new flat 200 multiplayer editor map (createNewMap(200, BUILD, false, multiPlayerMap
  true)), places estates MAPPER_MP_KEEP1 at 393,393 and MAPPER_MP_KEEP2 at 400,320 through the editor building route,
  pauses, saves with the stock editor map save into `<run>\s3-fixture\S3 Skirmish Fixture.map` and requires the stock
  header readback to be a 2-player multiplayer map of world 200 with two estates. Plain S3 Full stays on Free Build.
- Offline: GuardTests +5 (make-skirmish-map guard); test_runner_lib +1.

## 0.1.38 S3 Full loads the committed fixture map (2026-12-04)

- `tools/selftest/s3_fixture/S3 Free Build Fixture.map` (3440462 bytes, sha256 155f9709...a799), generated headless by
  0.1.37's `-S3Stage MakeMap` in run-20261204-030806 (byz-20261204-030811-359061, OVERALL PASS; user Maps and Saves folder
  checks PASS): a new 200 BUILD editor map with only the player-1 Keep (slot 1, footprint 390,390 size 7). Provenance in
  `fixture.json`; `.gitattributes` there keeps it binary.
- `-S3Stage Full` (and so `-S3RetainedCargo`) copies it into `<run>\s3-map\` as a committed run input (refused when
  uncommitted) and loads it through the stock Free Build route as a user map (catalog folder 0). The harness pins its
  SHA-256 (`S3EconomicContract.FixtureMapSha256`) and checks the header (`HeaderProblem`: -2, BUILD, mode 3, unlocked,
  world 200, user map). S3's existing reuse-existing-Keep path then places only Hovel, Granary, Armory and Armourer.
  KeepProbe keeps Cactus Valley and its single Keep call.

## 0.1.37 S3 MakeMap: the editor's building route (2026-12-04)

- 0.1.36's first live MakeMap (run-20261204-030335) made the 200 BUILD editor map (PASS) and then refused at its own arm
  check: `placeBuildingInteraction(MAPPER_KEEP1)` armed MainControls action 5, sub 60, and the check expected the troop
  action 7 (the decompiled editor: `placeBuilding` sets action 5, `placeEditorTroop` action 7). No Keep call was made;
  the runner's Saves and user Maps folder checks PASSed. `S3FixtureMapMaker` now expects action 5 and makes exactly the
  call the editor's mouse press makes for action 5 (`preDLLCallActions`, mouse state 1): `PlaceMapperItem(CurrentSubAction,
  x, y, 0, ActivePlayerID, !IsMapEditorMode, constructingOnly false, 1)`, then `clearMouseStateForEngine()`, under
  threadLock. Nothing else changes.

## 0.1.36 S3 fixture map generator (2026-12-04)

Lead decision (option a, no editor GUI, nothing written outside the run folder) after live S3 KeepProbe
run-20261204-024743: the game's own placement validator refuses MAPPER_KEEP1 through the ordinary build route on Cactus
Valley, and no stock Free Build map gives player 1 a Keep at load (offline header census of all 257 builtin maps: the
23 Free Build maps have no estates; WORK_LOG 8f80c39b4).

- Runner `-S3Stage MakeMap` (batch S3 only, excludes `-S3RetainedCargo`; child token `BYZ_SELFTEST_S3_MAKE_MAP_RUN`;
  the guard refuses it together with the Full token). Instead of the Free Build route, `S3FixtureMapMaker` makes a new
  200 BUILD editor map (the harness's existing editor route), places the player-1 Keep through the native editor tool as
  S1/S2 place stock items (placeBuildingInteraction, then PlaceMapperItem under threadLock), verifies it in the native
  player record, pauses, and saves with the stock editor map save (GameAction Set_AI_Patrolling, SaveSaveGameOrMap with
  mapSave) into `<run>\s3-fixture\S3 Free Build Fixture.map`, then reads the header back with the stock parser.
  Three required checks. The map is then committed with its SHA-256 and the run id and pinned in S3 (next version).
- Runner (lead): the author's user Maps folder (persistentDataPath\Maps, where the stock editor map save writes) is
  listed before the launch (`before\maps.txt`) and compared after: FAIL `The game's user Maps folder is untouched` on
  any difference, next to the existing Saves check (`Get-UserSubfolderListing`). A run started by an older runner gets
  a NOTE instead.
- Offline: GuardTests +7 (make-map guard); test_runner_lib +5 (wiring, user subfolder listing).

## 0.1.35 S3: full setup stage and the APIShared #170 retained-cargo acceptance (2026-12-04)

Lead go 2026-12-04 on framework-stack's proposal (APIShared #170 needs live evidence: a stored Armourer batch whose worker
already carries cargo survives demolition of its workshop and a save/reload, is credited to the Armory, and its worker
row retires). Default S3 is unchanged: without the new flags it still makes the single diagnostic Keep call.

- S3 admits SE 2.14.6 (904f735a, the live reference) and SE 2.15.0 (e4e4694d, the D: rig, where the #170 acceptance
  runs; lead 2026-12-04) besides exact5cb (2.14.3), each by exact sha. Before this, plain S3 on the live game stopped in
  its input check before loading the map: S3EconomicContract.cs:43 (0.1.34) refuses any SE but 5cb1c33b with "Script
  Extender differs from the proposed exact5cb diagnostic contract", called from S3EconomicFixture.cs:90 before the map
  load; and S3EconomicContract.cs:32 PrefabDiagnosticSingleCall = true limits S3 to one Keep call even on 5cb (gate 0,
  recorded from source instead of a launch, lead). The exact5cb-only token observations (mirror field, target cell) now
  report "not qualified on this SE" on 904f and e4e4 instead of reading by token.
- Runner `-S3Stage KeepProbe|Full` (batch S3 only; default KeepProbe = the single diagnostic Keep call). Full sets the
  child token `BYZ_SELFTEST_S3_FULL_RUN` = run id, and S3 then places the complete Keep/Hovel/Granary/Armory/Armourer
  fixture and runs the employment probe. Live order (lead): KeepProbe then Full on 904f (live), then KeepProbe then Full on e4e4 (rig), then the cargo
  stages on the rig; each only after the previous passes. If Full reproduces the 2026-10-21 access violation, stop,
  preserve the logs (FAILED_CHANGE_REVIEW.md) and report.
- Runner `-S3RetainedCargo` (batch S3 only, implies Full, child token `BYZ_SELFTEST_S3_CARGO_RUN`; default timeout
  2100 s). It is for the rig profile only. The preflight refuses unless the fixture DLL names the installed
  `APIShared_Serp\APIShared.dll` and this harness by SHA-256. It also refuses when ByzantineArmorerUI is installed (the
  live install fails both on purpose) and when the fixture is not built from committed source.
  - New test-only assembly `runtime/selftest-s3cargo` (ByzantineSelfTest.S3Cargo.dll, plugin
    byzantine.selftest.s3cargo). It is the only code that references APIShared; the harness never does, so a missing
    #170 type cannot break another scenario. It is staged in the test plugin folder only with the flag and archived
    with it. At LibraryLoaded it registers one Armory good and one Armourer option (STORED_METAL_ARMOUR template, base 2,
    60 work ticks, 1 iron, WithStoredOutput, WithDeliveryAfterWorkshopRemoval) and a BuildingRemoval observer, then
    hands the harness an `IS3CargoProbe` (`S3CargoContract.cs`).
  - Stages after S3's employment PASS, each a required check (`ScenarioS3Cargo`): registered; option selected
    (`RequestSelection`); a control batch delivered without demolition, whose Armory credit N is the expected yield
    (framework-stack/lead: base 2 passes through SE yield events, the shared production-bonus base/fixed/fear rules and
    fractional credits kept by the worker, so it is not guaranteed; a control N other than 2 is a NOTE); cargo issued (`TryGetWorkerBatch` phase Cargo); stock demolish (`EngineInterface.DeleteBuilding`,
    the demolish tool's call) proven by the matching `WorldMutationEvents` removal receipt, then the stock pause;
    checkpoint save before the first credit; reload by S5's stock route (fresh world, same worker, no new home);
    credits (Armory quantity of the registered good every frame: exactly N, with the first credit leaving a remainder);
    final save with the worker alive. Saves go to `<run>\s3-saves\`, never the game's Saves folder, so no
    profile isolation is needed (the held private-profile route stays held).
  - A dead worker, a new home, a missed demolish window, a missing receipt, a failed save or load, or a timeout is a
    bounded FAIL of its stage, and the later stages are SKIP. Intermediate carry is a NOTE only: #170 has no public
    read once the home is destroyed (framework-stack: option (b), the public surface stays).
  - After the game exits the runner checks both saves' Workshop rows with `tools/selftest/s3cargo_archive.py`. The
    checkpoint must name the carrier with home-removed custody and the final save must have no row for that slot. The
    decoder is Codex's reviewed reader (checkpoints.py, sha256 c38d68ef), and the record format is unchanged between
    81f3959 and the RC head d331c2f.
- Runner fail-fast for a modal dialog (lead, from N1 run A run-20261204-015313: SE 2.15's compatibility check found
  BugfixesAndQoL needing APIShared 0.86.0 and showed a '#32770' "Script Extender" dialog on the private desktop; the
  game waited until "killed: timeout after 900 s"). The watch loop now ends the run after 20 s of a visible `#32770`
  dialog owned by the run's processes, as FAIL "blocked by a modal dialog: '<title>': <static text>"
  (`HiddenDesktopProcess.VisibleDialogsOfRun` / `DialogText` by WM_GETTEXT with a 500 ms timeout,
  `Update-ModalDialogWatch`, `<run>\modal-dialog.json`), and restores as usual. Every
  `[PrepareAllAndCheckCompatibility] ... unmet dependency` line in the run's LogOutput.log is a runner FAIL line
  (`Get-SeUnmetDependencies`).
- Offline: GuardTests 1510 PASS (+56 S3CargoTests); test_runner_lib 322 PASS (+34); test_s3cargo_archive 14 PASS;
  test_memory_admission 106. The fixture compiled against Codex's local #170 build (APIShared sha256 9a7c87fa). The rig
  run needs it rebuilt against framework-stack's exact RC bytes. No game run of S3 Full or cargo yet.

## 0.1.34 N1: ByzantineNaval movement fixture handoff (2026-12-03)

- New scenario N1 (naval-broker, FWP-COINST-01 / APIShared #200 acceptance). ByzantineNaval's native movement fixture
  now runs only through this runner, with the private desktop, install lock, runner lock, memory floors and restore.
  Naval 0.2.9.4's `test-headless.ps1` delegates to `-Scenario N1 -GamePath <GameDir>`, and its old direct launch broke
  CONVENTIONS.md section 10.
- Runner: `N1` in the ValidateSet. `Get-NavalFixtureArguments` adds `-naval-movement-test -naval-test-result
  "<run>\naval-result.txt"`. `Get-NavalFixtureProblem` is a preflight that refuses an installed ByzantineNaval.dll without
  the 0.2.9.4 fixture (capability marker `SPEECH-SHIP-ORDER`). Timeout 900 s. Memory: unmeasured, 12/5.5 GiB, 7 GiB
  reserve.
- Driver: S0 census, then `ScenarioN1Naval` at the main menu (no harness editor map). It reads `<run>\naval-result.txt`
  and its `.trace`, and maps the fixture verdict and its SPEECH-/BROKER- lines into four checks
  (`NavalFixtureReport`). Unobservable speech or an unreached 0x195F4B is SKIP (INCOMPLETE), never PASS. A fixture
  that never starts is FAIL after 90 s.
- Guard: `N1` accepted (batch only; S5 and graphics options refused).
- Review (stress-harness): the preflight searches the DLL bytes directly (`Test-ByteSequence`, no 3x hex string); a
  malformed `-naval-test-result` value fails `N1 naval movement fixture verdict` with its reason instead of throwing
  out of the Census stage. First-run check to make: the fixture's save stays in the run folder (the runner FAILs any
  change to the game's Saves folder).
- Offline: GuardTests 1443 PASS (+6 guard cases, +24 NavalFixtureReport cases); test_runner_lib 286 PASS (+12 N1 cases).
  No game run yet.
- S5 save/load diagnostic follow-up (se215's review of 0.1.33, diagnostics only): the census after the battle counts
  deletions from the BEFORE-SAVE read, not from after the load, so a record already MarkedForDeletion at the save and
  deleted while the game was paused (run-20261203-214536 step 10000, deleted_while_paused 1) reads "deleted (OnUnitDelete
  observed since the save read)" instead of "gone without an observed delete event" (`S5NonAliveDiagnostic.FollowAll`).
  Read any "gone without an observed delete event" note from a 0.1.33 run with that caveat. GuardTests +3.

## 0.1.33 S5 save/load: non-IsAlive records listed and followed (diagnostics only) (2026-12-03)

- se215, from rig run-20261203-214536 (SE 2.15 cohort) step 10000: "missing global 393545 owner 2 CHIMP_TYPE_PEASANT,
  unexplained 1" was a record still occupied after the load in AliveState 4 (SE "Unknown"); before the save one record
  read MarkedForDeletion. The IsAlive-only comparison could not say so. Now TakeCensus keeps every occupied record that
  is not IsAlive (global, owner, chimp, r_AliveState); both save/load reads write them (`before_non_alive`,
  `after_non_alive`: count, by state, first 50); each global missing from the IsAlive records after the load is
  classified (`missing_after_load_state`), and one still occupied in a non-IsAlive state N gets its own NOTE ("present
  after load in non-IsAlive state N ... still counted missing/unexplained") and a BZSTAT `topic=s5-load-non-alive` row.
  Those globals (non-IsAlive at either read, or absent after the load) are followed to the census after the battle:
  IsAlive again, still not IsAlive (state), deleted with an observed OnUnitDelete, or gone without one
  (`non_alive_follow`, one NOTE). The conservation verdict and every PASS/FAIL rule are unchanged.
- GuardTests 1413 -> 1421 (the run's counts reproduced: global 393545 classified as present in state 4, verdict still
  Mismatch with unexplained 1; follow outcomes; state names; driver wiring).

## 0.1.32 S4/S5 re-pinned to Garrison 0.5.5.5 and Units 0.1.77.11; S3 prepare cohort refreshed (2026-12-03)

- Garrison (StrongholdStaticPreview) 0.5.5.5, sha256 6b9de1b4..., MVID eeb8bc75-e6b2-4f2f-8129-1a23c4cab9e4 (receipt
  runtime/abi/receipts/20261203-220043.json), in S4GarrisonBindings and S5PaidRecruitmentOwners. Every Garrison token the
  harness binds (18 in S4, 55 in S5) was resolved by declaring type + member name in the archived 0.5.5.4 and the
  installed 0.5.5.5 metadata and agrees with the lead's token map (`_work/garrison-0555/stage-landed-dda8af163/
  token-map-0554-to-0555.txt`): closure type 0x02000035->36; StoneDriver.tick 0x040000ad->ac; closure fields identities
  0x04000109->0a, garrisonButton 0d->0e, placementAction 0e->0f; closure methods IsGarrison 0x0600010a->0c, b__7 0b->0d,
  b__8 0c->0e, b__9 0d->0f; StonePreviewPlugin CanPlay 0x060000d4->d5; and, beyond the summary, GarrisonRecruitment+Entry
  fields Key/Carrier/Gold/Goods/Offer 0x040000e0/e2/e4/e5/e6 -> df/e1/e3/e4/e5 and get_UsesMedium 0x060000df->e0 (used
  only by the paid S5 probe). The other bound Garrison members keep their tokens.
- The paid S5 probe's Units pin (still 0.1.77.7, 85bdccda) moves to the installed 0.1.77.11 (6b064b9a, MVID
  f32c552d-0e33-4b1f-8942-111d354fc6a9, receipt 20261203-184655); its ten UnitBinding tokens re-resolved by name the same
  way (UnitsPlugin placement/garrisonReceipts, UnitPlacement engineLock/saveRegistered/TryReadTag, GarrisonReceiptBridge
  placement/active, UnitVariant get_Key/get_Chimp/get_Loadout).
- tools/selftest/s3_prepare_cohort.txt: six rows to the installed bytes, each equal to its install receipt: Garrison
  0.5.5.5 6b9de1b4 (220043), Units 0.1.77.11 6b064b9a and CataphractTest 0.1.1.12 3db60705 (184655), Preview 0.1.18.13
  16a82cc4 (190420), GoodsIntegration 0.1.4 35067aee and ArmorerUI 0.2.7 c1c5b483 (174550).

## 0.1.31 S5 spawn accounting refuses repeated global identities; preserved Codex harness commits reviewed (2026-12-03)

- From the preserved Codex commit c843b47cf (refs/preserve/codex/a20261130/s5-unique-spawn-private-commit-1; manifest
  shcde-framework-plan/evidence/CODEX_PRESERVATION_2026-12-03.md): a spawn call whose returned record carries a global id
  this harness already confirmed is a spawn contradiction, and `S5HarnessAccount` counts a repeated global identity once
  (`duplicate_identity_entries`; `holds` false), so one native record can no longer earn credit for two spawned units
  and the step check FAILs naming it. Cherry-picked without conflicts; GuardTests +3 account cases (and the focused
  `S5_ACCOUNT_ONLY=true` entry).
- Reviewed and not landed: the private-profile/D-rig runner family waits on the author's decision on isolated test
  profiles (Codex audit workstream 7, step 5): 242bcf609 (S5 0.1.29 bound to the private Windows profile and recovery
  path, D first-500 extras trial), 2b7fa5489 (S5 Steam profile launch bound to the c843 package; builds on 242bcf609),
  603834c22 and 5411469f7 (isolated D first-500 extras role, profile verification before D rig startup), 113faee89,
  f662ba13b, ca091196b (first-500 D runner isolation and Steam-session admission) and db7bef774 (the second "0.1.29":
  private D bounded stock wave). They stay preserved under refs/preserve/codex/; anything landed from them later gets
  0.1.32 or higher. Retired: db7bef774's own copy of the paid Garrison probe and provider pinning, superseded by the
  reviewed ec9cfb4e6/b4d3cad42 already in 0.1.30.

## 0.1.30 Harness lines reconciled: main 0.1.27 plus Codex's 0.1.25-0.1.29 line (2026-12-03)

- Version collision (Codex audit, 2026-12-03): harness versions 0.1.25-0.1.29 exist twice. On main, 0.1.25-0.1.27 are
  the PERF-02/cold-run updates below (c0f20ff20, 1dba6134c, aec5401c2). On the local branch
  codex/s5-0129-plan-admission-20261203 (head 2659ef1b8, base 057c0c73e), Codex built 0.1.25-0.1.29 with different
  content: the opt-in paid S5 Garrison probe and its SE 2.15 provider tuple (ec9cfb4e6, b4d3cad42), presized S5
  save/reload identity indexes (30b29df52), reused sorted S5 battle targets (fde65674d), refusal of ambiguous S5
  save/reload identity comparisons with duplicate global records (fe8e2830d, fe0e5db18) and the S5 launch bound to the
  admitted plan bytes (2659ef1b8). Codex's live S5 results on that line (First500 20/0/0, First2000 23/0/0 with
  save/reload, Extreme Troops) were taken with those builds. A different 0.1.29 in a D: scratch repository (db7bef77,
  5411469f7) and the .local commits 242bcf6, c843b47 and 2b7fa548 are not in this version (they wait for the
  preservation import; anything taken from them gets 0.1.31 or higher).
- 0.1.30 = main 0.1.27 plus all seven Codex commits, cherry-picked in order; the only conflict was the assembly version.
  No harness build carries a number from either line again: the Codex headings below are marked "Codex line".
  Default S1/S5 behaviour is main 0.1.27 plus Codex's S5 changes: the paid probe stays opt-in
  (`-S5PaidRecruitment`, batch S5 with `-S5ExtremeTroops` and a committed spec only).

## 0.1.27 S1 PERF-02: rule (3) amendment with startup-perf's definition of our rows' time (2026-12-03)

- startup-perf's exact definition (`runtime/units/recipes/0.1.77.9-engine-reads/README.md` "PERF-02 rule (3) amended",
  reference dry run commit 97bfbbfb) replaces 0.1.26's literal sum of every row: our rows' time in a frame is the
  top-level Units/Preview phases (driver-panel, driver-refresh, driver-late, driver-menu, tab-click, place-call), plus
  hook-covered (its `outside_ms` from Units 0.1.77.9 / Preview 0.1.18.10 when present, else all of it, an upper
  bound), plus the `parent_id=0` art rows of CataphractTest and IconBearerController; not engine-wait/hold,
  alloc-frame, nested phases (place-native, tab-native) or other art rows, which lie inside those. Which rows make a
  frame hold "our rows" is unchanged. Byzantine placement-window frames stay as before (lead, 2026-12-03); their
  our-rows time is recorded (`OurMs`) for reference. Art rows' `parent_id` and hook-covered `outside_ms` are parsed.
- Vectors reproduced (fixtures regenerated with art `parent_id`; new perf02-gc-155841.json): run-20261203-165549
  frame 5779 reported (6.3 ms ours, 167.7 without; GC rule PASS). run-20261203-155841: #34 518.3 ms ours 1025.9, #37
  248.3/490.6, #40 519.0/1029.1, #43 296.8/580.1, #46 290.0/571.7 FAIL (3); #42 FAIL (1); frame 6090 FAIL (3)
  (472.6 ours); frame 5620 reported (5.3, 217.6 without); frame 6344 reported (none of ours); FAIL. Changed against
  0.1.26: 163333 frame 5641 our rows 34.9 ms (was 67.9; 143.9 without), still FAIL (3); 165549 frame 5779 6.3 ms
  (was 12.5), still reported; a frame whose only rows are engine-wait/hold or non-phaseless art rows is now reported.
- GuardTests 1379 -> 1390.

## 0.1.26 S1 PERF-02: rule (3) beyond the windows counts only frames our rows push over (2026-12-03)

- Lead amendment after run-20261203-165549, whose only FAIL was frame 5779 (the stock Bedouin tab click between
  windows, 174.0 ms, our rows Units hook-covered 6.3 + engine-wait 6.2): a placement-phase frame over 150 ms outside
  the Byzantine windows counts against us only when frame time minus the sum of our rows' elapsed_ms is under 150 ms
  or our rows are at least half of the frame; otherwise it is reported with both numbers. Art rows' elapsed_ms is now
  parsed; an art row without one keeps the frame counted (missing evidence never passes). The sum is literal (nested
  rows, such as an upload inside a first-use step, add up), so it can only overstate our share. Byzantine
  placement-window frames, (1), (2a) and (2b) are unchanged.
- Fixture verdicts: run-20261203-165549 frame 5779 reported (12.5 ms ours, 161.4 without): the GC rule PASSes, so
  that run's S1 PERF-02 would PASS. run-20261127-172740 frame 5627 reported (8.9 ms ours, 234.2 without); the run
  stays FAIL on #49 (1). run-20261127-163333 frame 5641 stays FAIL (3) (67.9 ms ours, 110.8 without).
  run-20261127-153351 unchanged. Fixtures regenerated with art elapsed_ms and the engine-lock stages (same frames,
  placements and phase rows); new fixture perf02-gc-165549.json.
- GuardTests 1366 -> 1379.

## 0.1.25 S1 PERF-02: Units 0.1.77.8 engine-lock and slow-paint rows; runner cold-run options (2026-12-03)

- Lead and startup-perf (record `runtime/units/recipes/0.1.77.8-cold/README.md`): `engine-wait` and `engine-hold` (the
  Unity thread's per-frame wait for and hold of EngineInterface.threadLock, written at the next FrameBegin and matched
  by their `lock_frame=`) and `hook-slow` (a Units paint of 50 ms or more, by `frame=`) are our work for rule (3) and
  attribution. Only `hook-slow` disqualifies a GC frame from GC-only: a full collection stops every managed thread, so
  a lock wait or hold spanning it is inflated by the pause; such a frame is named "(GC-only: engine-lock rows only)".
  The accepted rule is unchanged; runs without these rows give the same verdicts.
- MEASURE `S1 PERF-02 engine lock (engine-wait vs engine-hold)`: per run the totals, frame counts and maxima of both
  stages per plugin, the largest single wait and hold, the wait share, per Byzantine window the largest rows, and the
  hook-slow count; BZSTAT `topic=perf02-engine`, `perf02-engine-window` per window, `perf02-hook-slow` per row. Rows
  exist only at 2 ms or more per frame, so totals are lower bounds. Measurement only.
- Runner (tools/selftest, same update): `-S1ColdReadDelayMs N` (1-2000, batch S1 only) sets
  `BYZ_SELFTEST_READ_DELAY_MS` for the game child only, with the loader's `event=read-delay` acknowledgement as a NOTE
  (a gate=on row without a request FAILs); S1/S5 record system uptime and the Byzantine page files' last-access age
  before the before-state hash (`page-cache-state.json`, NOTE in overall.txt). See tools/selftest/README.md.
- GuardTests 1355 -> 1366 (engine rows: parse, lock_frame attribution, GC-only kept with engine rows only and lost
  with hook-slow, (3) beyond the windows, the summary); test_runner_lib 250 -> 269.

## Unreleased: reviewed S4 SE 2.15 cohort (2026-12-01)

- Add exact official SE 2.15.0 / RedBird 1.6 / KillSwitch-preloader diagnostic admission while retaining the original 2.14.6 tuple. Mixed or unknown provider hashes/MVIDs refuse. Translate only audited SE tokens; keep full declared-member, loaded/disk, empty-Patch, managed serialization, native and live-owner checks.
- Share the pure internal cohort selector with the existing offline pin checker and S4 contract tests. The checker retains its default installed route and adds explicit staged extender/preloader inputs; it loads no target assembly. No SDK/Garrison rebuild, configuration change, new hook or resource-contract change.
- Offline pair review found all 44 checked signatures/layout/constants and normalized method bodies equivalent; both official Patch bodies are a single ret. This is metadata evidence, not installed startup, native coexistence or editor-placement acceptance.

## Codex line 0.1.29 (branch codex/s5-0129-plan-admission-20261203, Codex; never built on main, number shared with main): S5 save and reload identity validation (2026-12-03)

- Fail the identity check when either snapshot repeats a global unit ID. Report duplicate records before save and after load, and omit missing, extra, changed and unexplained counts when the snapshots cannot support a comparison.
- Preserve the existing comparison for unique identities, including event explanations, and keep the ordinary and opt-in paid S5 routes. Offline GuardTests and save/load summary replay passed. Live save/load and near-cap validation remain pending.

## Codex line 0.1.28 (branch codex/s5-0129-plan-admission-20261203, Codex; never built on main, number shared with main): S5 battle order preparation (2026-12-02)

- Reuse the sorted live order list to prepare each owner group before the existing battle commands. The captured native slot order and next-opponent target selection are preserved.
- Twelve paired managed two-wave fixtures preserved the selected targets and reduced setup allocations by 42 to 56 percent. The largest cases were synthetic and do not establish a live unit ceiling.

## Codex line 0.1.27 (branch codex/s5-0129-plan-admission-20261203, Codex; never built on main, number shared with main): S5 save and reload identity comparison (2026-12-02)

- Size the two unit identity dictionaries from the captured snapshot lengths. Existing verdicts, callback order, diagnostics and role admission remain the same.
- The managed fixture preserved exact outputs and reduced per-comparison allocations by 56 to 70 percent across 500 to 10,000 synthetic records.

## Codex line 0.1.26 (branch codex/s5-0129-plan-admission-20261203, Codex; never built on main, number shared with main): S5 paid recruitment provider compatibility (2026-12-02)

- Admit the exact reviewed Script Extender 2.14.6 and official 2.15.0 provider cohorts for the opt-in S5 paid Garrison probe. The binder checks the loaded provider identities, paired RedBird and KillSwitch identities, and R3. Mixed or unknown assemblies fail before placement or purchase.
- The offline cohort checks and the staged 2.15.0 harness compile passed. The normal stock S5 route, paid role requirements and resource limits retain their existing behavior. Live purchase and reload verification remain pending.

## Codex line 0.1.25 (branch codex/s5-0129-plan-admission-20261203, Codex; never built on main, number shared with main): S5 paid Garrison recruitment probe (2026-12-02)

- Add an explicit batch S5 probe for one normally paid Imperial Garrison and one gold-only Varangian at the stock 2,000-unit step. Verify current pressure, the native 250-gold receipt, and both custom identity stores. An optional stock save/load cycle checks the same unit, origin and loadout.
- Bind the exact installed Garrison, SDK, Units and game cohort. A mismatched owner, missing provider or footprint, ambiguous receipt, or failed identity read fails the requested probe. Ordinary S5 retains its stock route.
- The private net481 build and offline C: Steam ABI checks passed. Live placement, purchase, conversion and reload remain pending.

## 0.1.24 S5 move check: the direct-route probe pooled across steps (2026-11-28)

- Lead request after run-20261128-123321 (7 lords, 2,533 live units, 0 FAIL, ended INCOMPLETE only on this check):
  the direct-route move probe had 6, 9 and 18 unengaged units at steps 500, 2,000 and 10,000, all progressed, each
  under the 20-unit minimum, so `S5 mass move orders moved units` SKIPped. Now the steps' direct-route probes are pooled
  in order from the first step with accepted orders (`S5MovePool`): the check is decided at the first step where the
  pooled unengaged count reaches 20, by the pass fraction (0.5) over the pooled set; a first step with 20 or more
  decides alone, as before; fewer than 20 pooled over the whole run stays SKIP. Reported per step and pooled: the check
  detail, MEASURE `S5 step N move pool`, and `move_pool` in the step record of s5-result.json.
- GuardTests 1322 -> 1331: S5StressTests +9, reproducing run-20261128-123321 from its own s5-result.json (fixture
  `s5-move-probe-123321.json`): each step SKIP alone, pooled 33 of 33 -> PASS, decided at step 10000.

## 0.1.23 S1 PERF-02 tab-click baseline, measurement only (2026-11-27)

- Lead/startup-perf request after run-20261127-172740 (frame 5627, the first Byzantine tab click, 243.1 ms with a GC
  and the Mameluk voice probe, 8.9 ms of our rows): before the first Byzantine placement S1 now clicks the first
  visible stock troop tab of HUD_Main BottomTabs1 (the setup page), then the stock Bedouin tab (`RadioButtonMEBedouin`,
  the stock tab whose native page, build screen 20, the Byzantine tab also uses) through its own Click route (toggle,
  Click event: the game's handler and the Units stock-tab handler, bound Command), the setup tab again, and the
  Byzantine tab through `EditorPanel.OnByzantineClick` as before; after the ghost probe it clicks the setup tab and the
  Byzantine tab a second time (the voice probe runs only on the first open). Each measured click starts from the same
  page (pre-state compared and named when different) and between placement windows; the first Byzantine placement
  waits 1.2 s after the click so its frames are not in the click's.
- Per click: the click frame's record (taken whatever its length; `SelfTestDriver.WatchFrames`), the longest of the
  next 10 frames, the GC row of the next frame, Units 0.1.77.7 `tab-click` (by `tab=stock|byzantine`) and `tab-native`
  rows with `alloc_bytes`, our share (tab-click minus tab-native) for Byzantine clicks, and our other rows by the
  existing matching (work rows, alloc-frame, art-phase). BZSTAT `topic=perf02-tab-click which=stock|byzantine-first|
  byzantine-second` per click and the MEASURE line `S1 PERF-02 tab-click baseline`. Never a gate; rule (3) still
  judges these frames in the placement phase. Without Units 0.1.77.7 (or under 2 ms) the tab rows are reported absent.
- GuardTests Perf02GcTests 69 -> 83 (frame 5627 of the 172740 fixture reproduces the reference: 243.1 ms, GC, our rows
  Preview driver-menu 4.5 and hook-covered 4.4, tab rows absent), DriverIntervalTests +3 (watched frames).

## 0.1.22 S1 PERF-02: backstop beyond the windows, (2b) on blocking collections (2026-11-27)

- Amendment b5b5a5c5 (lead): backstop (3) also covers every other frame of the placement phase (stock windows and
  between windows) over 150 ms that holds any of our rows: work rows of its interval, ByzantineUnits alloc-frame rows
  (frame F reports growth during F-1) and Byzantine* art-phase rows whose utc lies inside the frame; such a frame
  without our rows is reported (`topic=perf02-frame-reported`), not counted. Long-frame records now carry their utc
  into the rule; art rows are parsed from the capture.
- Amendment c1bc06060 (lead, after run-20261127-172740's collector-mode row read `mode=Enabled incremental=true`):
  (2b) counts only blocking collections, GC rows matched to a long-frame record (over 50 ms), each in that record's
  window; the all-collection rates are reported for reference. Units 0.1.77.7 `tab-click`/`tab-native` rows are work.
- GuardTests Perf02GcTests 43 -> 69, reproducing the amended reference dry run on run-20261127-153351 (2.31x FAIL),
  -163333 (#42 FAIL (2b) at 3.85x; frame 5641 between windows FAIL (3)) and -172740 (cost 52.5 ms; 1.54x PASS; #49 FAIL
  (1); frame 5627 between windows FAIL (3)); fixtures regenerated with frame utc, alloc-frame and art rows. All 1305
  GuardTests PASS.

## 0.1.21 S1 PERF-02: the accepted frame rule with GC attribution (2026-11-27)

- The lead accepted the PERF-02 rule proposed in `runtime/units/recipes/0.1.77.6-perf02e/README.md` (commit
  4718166d): (1) a Byzantine window frame without a collection at most 100 ms; (2) a frame holding one passes when
  (a) it is at most 100 ms after the run's GC cost and (b) the Byzantine window GC rate is at most 2x stock; (3) no
  frame over 150 ms. New pure `Perf02GcAcceptance.cs` implements the exact definitions handed over by startup-perf;
  `ScenarioS1.Perf02` now judges window frames by it, while the placement call limit and the stock-baseline rules
  stay as they were. Missing GC evidence never passes.
- Long-frame records carry `UnityFrame` (Time.frameCount), emitted as `unity_frame`; GC rows are matched by it instead
  of assuming the harness frame equals Time.frameCount (it does in current runs).
- GuardTests: new Perf02GcTests (43 cases) reproduce the reference dry run on the inputs of run-20261127-153351 (#50
  INCOMPLETE (2a), #67 FAIL (1), (2b) 1.108/s vs 0.166/s, 6.67x) and run-20261127-163333 (GC cost 89.2 ms from
  frame 8309; #42 146.1 -> 56.9 ms, FAIL (2b) at 0.852/s vs 0.166/s, 5.13x), plus every rule branch;
  DriverIntervalTests 45 (Time.frameCount recorded). All 1279 PASS.

## Runner: S4 admission from measured S4 peaks (2026-11-27; harness DLL still 0.1.20)

- S4 kept refusing ("S4 profile: available 8.9 GiB; requires 11.00 GiB = resident budget 4.00 + reserve 7.00") while
  S1/S5 need 9.5. The 7 GiB was the H0 blanket author reserve (8a2d2b6dc), retained for the then-unmeasured S4 by
  8ee1ab6f8; no S4 peak or incident set it. Six actual S4 runs (2026-10-21) peaked at 4.48-4.63 GiB resident and
  9.57-9.63 GiB job commit; current-cohort S1 peaks at 4.75 GiB / 10.55 GiB. S4 now: 5.5 GiB resident budget + 4 GiB
  reserve = 9.5 GiB available, 12 GiB commitment (unchanged); kill floors 4 GiB RAM / 8 GiB commit unchanged.
  test_memory_admission 40 -> 45, test_runner_lib S4 profile case updated.

## 0.1.20 S5 movement judged by an early probe on the harness's own order route (2026-11-27)

- Run 6 (`_work/selftest/run-20261127-153650`, 0.1.19, 4 lords, 23 PASS / 2 FAIL): both save/load cycles PASS (one
  unit named "killed before the save"); "S5 mass move orders moved units" FAILed: 8 of 125 unengaged units moved at
  step 500, 42 of 412 at 2000, 182 of 897 at 10000, and 0 unengaged units arrived in any step while engaged units made
  every arrival (30 / 50 / 138). The 0.1.19 split selected non-movers: with the meeting points beside the battle, a
  unit that walks there fights, so "unengaged" meant mostly "never walked". The run records no per-route or per-unit
  order state, so which units ignored the orders, and why, is not in its evidence.
- Movement is now judged by an early probe (`move_probe_seconds` 10, `move_probe_tiles` 2), before most units reach
  the fight, on the direct route the harness drives itself (`MoveToTile` + `r_AIState` 101 on units without a tribe),
  unengaged units only. The computer lords' tribes are reported per route with each non-mover's reason (tribe
  objective re-tasked, attack or follow target, no path plan, farther than at the order, refused or unordered tribe),
  the tribes' stances and the direct non-movers' AI states, so the next run shows whether a lord re-tasks its tribes.
- tick_interval_outside_windows in run 6 named the 201 / 275 ms maxima of steps 2000 / 10000: phase `PostLoad`, the
  first ticks of the loaded game between the resume and the post-load window.
- GuardTests S5 248 -> 254 (all 1235 PASS).

## 0.1.19 S5 save/load differences named, movement judged on unengaged units (2026-11-27)

- Run 5 (`_work/selftest/run-20261127-150053`, 0.1.18, 23 PASS / 2 FAIL):
  - "S5 load after step 2000: unit identities conserved" FAILed on one missing unit: global 96023, owner 2, chimp 22
    (`CHIMP_TYPE_ARCHER`, SE 2.14.6 `Interop/Enums.cs` `eChimps`), a harness unit (player 2's harness count 630 -> 629,
    its non-harness military 25 -> 25), IsAlive at the pre-save read, 0 kill events between the reads. The run's
    step-2000 account lists all 9 of that step's deletions without a kill event and 96023 is not among them, and none
    of its units is missing, so a kill event named 96023 and its record was deleted; with 0 kill events between the
    reads, the kill came before the pre-save read. The settle window right before the pause ran 10.6 kills/s. So the
    unit was already killed in game terms while its record still read IsAlive; the save did not carry it. Not a save
    loss and not mod-specific: every missing unit of both cycles (1 and 4) was a front-line harness unit, no computer
    lord's own unit went missing. New classified comparison (`S5Conservation.Compare` with explanations): killed before
    the save (kill event already raised, or 0 health, with the record IsAlive), killed or deleted without a kill event
    during the ticks the stock load route runs before the read, created then (id above every pre-save id), recruited
    from a peasant then; anything else FAILs. `missing_detail` and `before_read_dying` record the evidence per cycle.
  - "S5 mass move orders moved units" FAILed at step 500 (100 of 366, 27 %): the armies start in contact range and
    fighting units do not walk. Movement is now judged on the units not engaged in combat (no melee/projectile damage
    dealt or taken since the move orders, `S5MoveJudge`, pass fraction 0.5, at least 20 units or SKIP); engaged units
    are reported apart.
  - The step-2000 OnTick maximum of 302 ms lay outside every window (windows at most 170 ms, the spawn window 26 ms
    for 1,642 spawn calls in 0.06 s, so not the spawn burst) and outside the excluded save/load pause. Out-of-window
    intervals are now kept per driver phase (`tick_interval_outside_windows`) so the next run names it.
- GuardTests S5 231 -> 248 (all 1229 PASS), including the run-5 regression.

## Runner: one runner per PC, foreign check right before the launch (2026-11-27; harness DLL still 0.1.18)

- The 14:16 rig and live runs killed each other (`shcde-framework-plan/evidence/RIG_COINSTALL_2026-11-27.md` finding
  4): `run_headless.ps1` locked only the `-GamePath` game (the rig's `D:\SHCDE-rig\game`), `ACTIVE_RUN.json` lives
  under `-EvidenceRoot`, and the last foreign-process check came about 70 s before the launch.
- New machine-wide runner lock (RunnerLib `Enter-RunnerLock` / `Exit-RunnerLock` / `Test-RunnerLock`): an exclusive
  handle on `%ProgramData%\ByzantineSelfTest\runner.lock`, taken by a real run (also a detached child) and by
  `-Recover` before every other preflight check and released after the restore and the verdict; a second runner is
  REFUSED before touching anything, whatever its `-GamePath` or `-EvidenceRoot`. The OS frees the handle of a dead
  runner; its holder record `runner.lock.json` keeps every other runner out until that run is finished (`Phase`
  `done` in its `run-state.json`; only its own `-Recover` may take the lock). Dry runs and `-Detach` parents probe only.
  The install lock for the target game is unchanged.
- The foreign Stronghold check is repeated right before `HiddenDesktopProcess.Start`, after the launch listings
  (`Get-PreLaunchForeignProblem`); a process found then stops the run unlaunched and names its PID.
- Tests: `test_runner_lib.ps1` 182 -> 211 (two runners in two processes with different game and evidence roots, the
  refused one touching nothing; a runner killed in preflight, mid-run (blocks with the `-Recover` command), with a
  finished run, with an unreadable state; the -Recover of that run versus another; the dry-run probe; the fixture
  override guard; AST checks that the lock is taken before every preflight check, released after the restore and
  verdict, that its path has no parameter override, and that the foreign recheck sits right before the launch);
  `test_recover.ps1` 21 -> 24 (its -Recover holds and releases a fixture runner lock, never the machine-wide record;
  the fixture override is refused for the real game folder).

## 0.1.18 S5 projection calibrated from measured data; step-size fallback (2026-11-27)

- Run 4 (`_work/selftest/run-20261127-142829`, 0.1.17, 19 PASS / 0 FAIL): step 500 fought (231 melee + 77 projectile
  kills, every harness unit accounted for), but step 2000 was stopped-by-headroom: +1.78 GiB projected working set
  against 0.67 GiB of room (5.67 GiB free, 5 GiB soft floor), of which 1.5 GiB were plan allowances (step 0.5, save/load
  1.0) and the 1.5x factor; the measured growth was 0.108 MiB working set / 0.195 MiB commit per unit.
- Plan priors recalibrated from runs 3 and 4: `projection_prior_mib_per_unit` 0.5 -> 0.25 (every measured rate is
  0.05-0.195), `projection_safety_factor` 1.5 -> 1.25, `projection_step_overhead_gib` 0.5 -> 0.25 and
  `projection_save_load_overhead_gib` 1.0 -> 0.25 (run 3 stayed within +0.79 GiB of its baseline over 2,604 units and
  two cycles; its lifetime peaks exceeded the highest 0.5 s sample by 0.125 GiB). New `projection_min_overhead_gib` 0.1
  and `fallback_min_units` 100. Soft floors and the runner kill floors unchanged.
- Measured allowances replace the priors once data exists: a background sampler (100 ms, working set + job commit)
  sees the synchronous save and load calls; the step allowance is the largest unsampled excess of an executed step
  (`S5StepMemory.UnsampledExcess`: the process/job lifetime peak's rise above the sampled step peak outside the cycle),
  the save/load allowance the largest cycle transient (`S5CycleMemory.Transient`), each x the factor, at least the
  floor. Step peaks no longer include the save/load cycle (recorded as `save_load_peak_*` and the cycle's `memory`), so a
  cycle cannot inflate the per-unit rate.
- Step-size fallback: when the planned step does not fit, the largest fitting step (`S5Projection.MaxFitUnits`) runs if
  it adds at least `fallback_min_units`; `cap_reason` "reduced by memory headroom", `projection_planned`,
  `reduced_by_headroom` and the MEASURE line carry both sizes. Smaller: stopped-by-headroom as before.
- With these rules the run-4 step 2000 readings project +0.58 GiB against 0.67 GiB of room and fit. GuardTests S5 202 ->
  231 cases (all 1212 PASS), including the run-4 regression, the fallback boundaries (fits, one unit more does not; job
  cap bound; below the minimum; unreadable), measured allowances, and army tile capacity at 2, 4 and 7 opponents.

## 0.1.17 S5 spawn counts hold, front battle, kills counted, pause gap separated (2026-11-27)

- Run 3 (`_work/selftest/run-20261127-133339`, 0.1.15, END INCOMPLETE 19 PASS / 0 FAIL) read 464 / 1481 / 562
  confirmed spawns against 200 / 437 / 2276 harness units alive with 0 kills. Its `s5-result.json` explains both:
  - Nothing removed the spawned units. The step census ran right after the spawn calls, when `by_alive_state` held
    264 / 1481 / 162 records in `AliveState` 1 NeedsInit, which the census does not count as alive; the settle census
    ten seconds later had 464 / 1918 / 2438 harness units alive, every confirmed spawn (the 2276 included the earlier
    steps' survivors). New phase `SpawnInit`: the step is judged once no unit it spawned is NeedsInit
    (`spawn_init_seconds` 30, `S5SpawnInit`), with `census_after_init` and `harness_account_after_init`.
  - The later losses (464 -> 437, 1918 -> 1876, 2438 -> 2319 by the battle end, with 63 / 89 / 191 deletions of any unit in the
    windows) could not be attributed: S5 counted kill events at Post, and SE 2.14.6 `BulkUnitDetours` raises
    `OnUnitKilledByMelee`/`OnUnitKilledByProjectile` from context hooks at Pre only. Kills are now counted at Pre
    (`S5EventCounting`), with the victim's global id and owner (attacker owner for melee).
  - New required check `S5 harness units accounted for ...` (`S5HarnessAccount`): by global id, alive, NeedsInit,
    deleted after a melee kill / after a projectile kill / without a kill event (`OnUnitDelete` read at Pre, counted at
    Post), another record state, or gone without a delete event (FAIL). A step FAILs on units still NeedsInit at the
    timeout or gone without a delete; it PASSes when every confirmed unit is alive or deleted with an observed event.
- No battle in run 3: the armies spawned around their lords and only 20 of 438 ordered units reached the meeting
  points in 60 s. Plan `spawn_anchor` `front` (shipped): each army around one anchor on a ring of `front_radius_tiles`
  16 around the rally point at its meeting point's angle, on tiles at least 3 nearer its own anchor (`S5Anchors`).
  Battle orders add `SetStance(Aggressive)` per tribe; a tribe-less unit (the human slot's) is routed to its target's
  tile. `battle_seconds` 60 -> 120; the move and battle windows record `battle_slice_seconds` 10 slices (kills per
  second, deletions, OnTick p50/p99/max) and kills by victim owner, melee kills by attacker owner, harness units killed
  and deleted; the step's `battle` record and MEASURE line carry the battle window's kills per second, peak slice and
  OnTick timing.
- The step OnTick maxima of run 3 (1815 and 2839 ms) were the save/load pause, not spawning: they occur only in the
  two steps with a save/load and in no window (every window maximum, spawn included, was at most 164 ms, the order
  bursts); 0.5 s quiet wait + save 1319 ms + load 936 ms + resume fits 2839 ms with no OnTick during that load, and the
  first load's one OnTick split its gap. `S5TickGate` now leaves the pause out of the step and window histograms and
  reports it per cycle as `ontick_gap_ms` (with `ontick_events_while_paused`, `deleted_while_paused`, BZSTAT
  `topic=s5-pause-gap`).
- `S5ResultReader` and `summarize.py` read `census_after_init` when present, the step harness account, battle kills per
  second and the pause gap. GuardTests S5 suite 152 -> 202 cases (all 1183 PASS), including a driver source contract
  that every event phase goes through `S5EventCounting`.

## 0.1.16 S4 re-pinned to the installed cohort (2026-11-27)

- `S4GarrisonBindings` pinned Garrison 6e40723b, SE 5cb1c33b and the KillSwitch preloader 7ad7e656, so S4 refused the
  current install. Re-pinned to Garrison 0.5.5.4 (StrongholdStaticPreview b7704ffa / MVID 5f07fb85, the ABI rebuild of
  6e40723b against SE 2.14.6, receipt `runtime/abi/receipts/20261127-130300.json`), SHCDESE 2.14.6 (904f735a / cb76e769)
  and SHCDESE.KillSwitch.Preloader (6f205a39 / 6dfcf87e; `Patch` 0x0600007c is still the single-`ret` public static
  method). SDK ed3b4af6, R3, RedBird.Core, Noesis, Mono.Cecil, Assembly-CSharp bc8b6a39 and native fbcb9319 are unchanged.
- Tokens re-derived from the installed metadata by declaring type + member name: 18 Garrison tokens moved (same names,
  same parameter counts; the closure is still `StonePreviewPlugin+<>c__DisplayClass4_0`, now 0x02000035, callback
  `<Start>b__9` 0x0600010d) and 13 SE tokens moved (GameBuildingManagerAPI, GameTileManagerAPI, EventHookBase.get_Phase,
  BuildingR3EventHooks fields, BuildStructureEventArgs.get_Unknown1); GameBuilding fields and all SDK tokens unchanged.
- New read-only `tools/selftest/s4_pin_check.ps1`: every Pin hash/MVID and every pinned token must resolve, by token,
  to the member the source names in the installed assemblies: 52 PASS / 0 FAIL (the previous source: 7 PASS / 42 FAIL).
  The runtime S4 checks (signatures, access, live ownership) are unchanged and decide in game.

## 0.1.15 S5 process memory from the Windows API; ceiling step (2026-11-27)

- S5 run 2 (`_work/selftest/run-20261127-131804`, 0.1.14): skirmish admitted (2 computer lords at OnTick 97), limits
  recorded (`PlayState.chimps_limit` 2999, SE span 9999), AI economy observed, but step 500 was `stopped-by-headroom:
  a memory reading is unavailable (0)`. Its `s5-result.json` shows `working_set_gib` 0 in the baseline, the
  projection and the run peak (process peak empty), while job commit 8.98 GiB, available RAM 9.35 GiB, commit
  headroom 17.82 GiB and the job cap 18.45 GiB were read: `System.Diagnostics.Process.WorkingSet64`/`PeakWorkingSet64`
  return 0 in the game's Mono.
- Fix: the working set, its peak and private bytes come from `K32GetProcessMemoryInfo` (psapi fallback), the managed
  value only when that fails (`S5MemoryReading.Pick`); the source is recorded as `working_set_source`. GuardTests
  replay run 2's readings (refused with 0, admitted with a readable working set).
- Plan: steps 500 / 2,000 / 10,000, where 10,000 is the engine-ceiling step (capped at chimps_limit minus occupied
  records and the 400 reserve, reported as capped); 5,000 removed. Save/load stays after 2,000 and after the largest step.

## 0.1.14 S5 waits for the lords before admission (2026-11-27)

- First live S5 run (`_work/selftest/run-20261127-130958`, `-S5Opponents 2 -S5MaxUnits 2000`, The Killing Plains)
  started the skirmish and resumed the briefing, then failed at OnTick 19: "player 1 is not alive; player 2 is not
  alive; player 3 is not alive". Its `s5-result.json` readback shows the slots were right (players 2 and 3 computer
  lords, player 1 human, keeps 1/10/19) but every `r_LordUnitId` was 0; SE 2.14.6 `GetAlivePlayerIds` counts a player
  only when `r_IsPaused == 0`, no win/loss state and `r_LordUnitId != 0` (`PlayerResourcePredicates.IsAlive`).
  The check ran about half a game second after the start, before any lord existed.
- Fix: `S5Readiness.Admission` waits while any expected player has no lord unit and fails only after
  `start_seconds` (90), naming the missing lords or the slot mismatch; `s5-result.json` records `admission` (first
  poll tick and text, admitted tick). GuardTests replay that run's readback (wait, not fail) and the timeout cases.

## 0.1.13 S3 prepare-only cohort pin refreshed (2026-11-27)

- `tools/selftest/s3_prepare_cohort.txt` regenerated read-only from the installed game with its original method
  (every `BepInEx/plugins/**/*.dll` except the temporary `ByzantineSelfTest` folder; `sha256  relative/path`, ordinal
  sort), after the installed journal's last change (ByzantineNaval 0.2.9, 2026-11-27 12:18). 108 -> 110 rows:
  added `APIShared_Serp/APIShared.Content.dll`, `ByzantineCataphractTest/ByzantineCataphractTest.dll`,
  `MamelukVoiceTest/MamelukVoiceTest.dll`; removed the retired `ByzantineBorderRiderActions/ByzantineBorderRiderActions.dll`;
  changed 15 (SE 2.14.6 `SHCDESE.dll` and `SHCDESE.NativeCrashHandler.dll`, APIShared, ByzantineCombatAudio,
  ByzantineHopliteBalance, ByzantineNaval, ByzantinePreview, ByzantineRosterBalance, ByzantineTeamHeraldry,
  ByzantineUnits, CrusaderDEHandicap, HospitallerTest, LandscapeAnimals, LandscapeFramework Core and Game). 92 unchanged.
- `S3PreparedIdentityPolicy.ExpectedCohortFiles` 108 -> 110 and the PlacementIdentityChecks actual-cohort count follow.
  Unchanged and still stale for the S3 paths: the audited native/SE contract pins (`S3EconomicContract` SE
  5cb1c33b..., installed SE is now 904f735a...) are qualification records, not a cohort list, and need their own review.
  S5 has no pinned cohort (it records hashes only).

## 0.1.12 S5 admission from measured G0, per-step memory projection, -S5MaxUnits (2026-11-27, source candidate)

- Lead direction 2026-11-27: S5 entry admission is the measured G0 profile plus a margin (5.5 GiB resident + 4 GiB
  reserve = 9.5 GiB available physical RAM; job commit cap at least 12 GiB from the current headroom), replacing the
  unmeasured 15 GiB / 20 GiB estimate that this PC (usually 10-12 GiB free) could never meet.
- Every step is admitted in the run only by its projected memory (S5Projection: growth since the baseline per added
  unit record, largest over executed steps, x1.5, plus 0.5 GiB per step and 1.0 GiB for a save/load cycle; the plan's
  0.5 MiB/unit prior before a measured step). A step that does not fit above the soft floors or within the job cap
  fraction is not started (`stopped-by-headroom`, required SKIP with the numbers); no later step starts. The S5 soft
  RAM floor is now 5 GiB (runtime kill floor 4 GiB + 1); commit 10 GiB; runtime kill floors and watchdog unchanged.
- `-S5MaxUnits <n>` (guard `-byz-s5-max-units`, 1-20000) runs only the plan steps at or below n.
- Offline only: harness build 0/0; GuardTests 1120 PASS / 0 FAIL (S5 139); test_runner_lib 177/0; test_memory_admission
  40/0; test_summarize 0 FAIL; test_recover 17/0. No live run yet.

## 0.1.11 S5 skirmish AI/unit stress (2026-11-26, source candidate)

- New batch scenario S5 (`-byz-scenario S5 -byz-s5-opponents <1-7>`, runner `-Scenario S5 -S5Opponents <n>`): an
  ordinary skirmish against N computer lords through the stock in-game Restart skirmish entry, staged military spawns
  (500 / 2,000 / 5,000 / 10,000 in total, each capped at the engine's own unit limit and the SE record span), mass move
  and attack orders, save + load into the run folder with a unit identity comparison, OnTick interval histograms, the
  game's own per-tick calculation time, memory peaks and early stops on soft memory floors, stalls and the time budget.
  Plan `tools/selftest/s5_stress_plan.json`; result `<run>/s5-result.json` (schema `byz-s5-stress/1`). README "S5".
- Guard: `-byz-s5-opponents` is required exactly once for S5 and refused with any other scenario; S5 is batch only.
- Offline only: harness net481 build 0 warnings/0 errors against installed SE 2.14.6 and Assembly-CSharp bc8b6a39;
  GuardTests S5 suite 108 PASS / 0 FAIL (whole run 1088 PASS / 2 FAIL, the 2 being the pre-existing shipped
  known-issue-list cases after its 2026-11-26 emptying in 3d7a79197); test_runner_lib S5 cases PASS; test_memory_admission
  40 PASS; test_summarize 0 FAIL. No live run yet: the skirmish start, briefing resume, spawn returns, tribe orders,
  save/load route and every measured number are unverified until the first S5 run.

## 0.1.10 known-log occurrence accounting (2026-11-12, source candidate)

- Preserve real repeated Error/Fatal budget overruns. Matching disk/listener text without shared occurrence identity now yields required INCOMPLETE; definite errors still FAIL. Capture, hooks, scheduling and known-issue rules are unchanged.
- Original GuardTests actual RED970PASS/12expectedFAIL; candidate982PASS/0FAIL, including30 new production-seam evaluations. Failed capture/console-decoding wrappers and raw RED remain preserved; no baseline replay. See [the incident report](KNOWN_OCCURRENCE_20261112.md).
- Committed original-project net481 build passed with 0 warnings/errors; maintained BindingCheck172 targets and managed AbiCheck1 candidate/0 errors/0 warnings passed on installed SE2.14.3 as an outdated control. Failed archive/hash observers remain preserved with separate revalidation. Installed Mono/log integration and dependency currency remain pending; static fixtures do not establish transport identity or game acceptance.

## 0.1.9 clock/frame interval diagnostics (2026-10-22, source candidate)

- Record the preceding driver Update interval and its raw Stopwatch endpoints/thread IDs, plus the available prior LateUpdate endpoint, in existing S1 and outside-window records. The driver counter is distinct from Unity frameCount; simulation-tick timing is unchanged.
- Private linked-source qualification: ArtEvidence98 PASS;908 unchanged Guard
  checks carried from the preserved full-run fixture failure; targeted driver44
  PASS after its shared-reader correction. Overlapping earlier checks are not
  added. Two Guard assembly-resolver warnings remain.
- Maintained tests now embed both consumer sources; that portability adaptation
  needs a later focused build/run. Original-project builds, static ABI, guarded
  installation and installed S1 measurement remain pending. Diagnostic overhead,
  actual Unity callback ordering and a cause of slow frames are not established.


## 0.1.8 (2026-10-22)

- Add a separate run-scoped S0 storage snapshot opt-in, mutually exclusive with
  the existing prepare-only mode, which retains zero scalar reads.
- Hold a reference-counted FROM_ADDRESS module lease while validating the exact
  FBCB identity, fixed .data range and every mapped aligned field before reading
  seven signed Int32 cells once. Attempt exactly one balancing FreeLibrary in
  finally; failed validation, post-check or release discards values and fails.
- Emit receiver, ordered offsets/read addresses and release status. These are
  sequential raw cells, without world validity, coherence, writer exclusion or
  placement authority. No SDK API, Original/helper call, capture or Enable.
- Add focused actual-source flag/phase/lease/descriptor/failure fixtures; OS and
  native memory operations are explicit boundary doubles in the offline suite.

## 0.1.7 (2026-10-22)

- Extend the opt-in prepared-only S0 probe with the public cached tile-manager
  address, pinned PE section extents and seven bounded OS mapping descriptors.
  Public singleton access may initialize its managed cache/configuration.
- Record the exact expected static RVA/image join separately from observations.
  No placement scalar, helper, Original, Enable, capture or map action is added;
  collected descriptors do not establish lifetime or permission to read fields.
- Add 19 focused checks of the actual descriptor policy, including partial
  section overlap, virtual data beyond raw bytes and mapping/range refusals.

## 0.1.6 (2026-10-22)

- Qualify the cached Original through the pinned RedBird factory/cache path and
  a fresh typed conversion of the public native entry, requiring exact delegate
  type, one invocation, public delegate/method equality and target reference
  identity. Keep prepared state, cache identity, cohort, native entry/trampoline,
  full target preimage and no-call guards unchanged.
- Treat reverse Marshal pointers as observations; do not claim they extract the
  native trampoline. Rename the positive result to factory-delegate identity.
- Add 17 focused actual-policy cases to the portable checks, carrying the old
  40 cases once in normal mode. No test invokes its managed callbacks.

The actual 0.1.5 Mono probe recorded equal cached/fresh Marshal wrapper pointers
that differed from the native entry; identical public names did not establish
Delegate.Equals. Actual Mono public semantic equality and the remaining native
mapping/relocation/coexistence/forwarding stages require guarded runtime evidence.


## 0.1.5 (2026-10-22)

- Preserve the failed prepare-only pointer assertion and add one bounded record
  before it: expected native/trampoline, cached/fresh Marshal entry pointers,
  reference equality and public delegate/method/target-type identities.
- Permit only one pointer diagnostic attempt per owner, including failure; cap
  each metadata description at 1024 characters. Do not invoke or scan either
  delegate or any unknown pointer and do not alter prepared lifetime.

The actual 0.1.4 Mono run reached prepared state but failed pointer equality;
its exception-only evidence cannot establish which address differs or whether
Mono created a wrapper. The gate stays fail-closed. Native identity, mapping,
relocation/coexistence and live forwarding remain unqualified.


## 0.1.4 (2026-10-22)

- Add an explicit default-off, batch-S0 prepare-only identity probe. It finishes
  at census before any editor/map transition and admits only the exact expected
  plugin cohort, native target preimage and public prepared-detour relations.
- Keep its rejecting scalar source and hard-false lifetime predicate separate
  from the unqualified live observer path. No getter/snapshot, Original/helper
  call or Enable is part of this mode; prepared roots remain process-held.
- Preserve canonical ScenarioS3. Add 40 durable focused BCL checks and portable
  source links. Private offline checks and original-project/static ABI results
  do not substitute for a committed build or actual Mono preparation evidence.

Actual prepared identity, pointer roundtrip, executable trampoline mapping,
relocation and coexistence remain pending native qualification. This is a
test-only plugin, never a production dependency update.


## 0.1.3 (2026-10-22)

- Add separate default-OFF S1 factory phase profiling. The metadata-only and
  factory-profile switches are mutually exclusive; ordinary runs construct no
  profile state or Hooks. Each profile process reruns the exact current six-owner
  and eleven-body gate, then passes its opaque six-method result directly to the
  fixed two-owner/six-Hook probe. No duplicate Core token/path acquisition remains.
- Preserve original forwarding, fixed 160 records/640 record lines/four terminal
  lines, and process-held disabled/passthrough Hooks through process exit. Publish
  once at Finish, after placement windows close, to checked bounded sidecars.
  Require clean setup counters and independent Units/Preview counter coverage;
  late flush/close/status failures prevent the required profile check from PASS.
- Correct the S1 batch scope description: private batch presentation does not
  establish that rendering or GPU upload costs are absent.

This private source candidate is unpromoted and uncompiled. New activation,
integration, counter/finalization and file fixtures are prepared but unrun.
Actual Hook setup/application/original forwarding and profiling remain unproven.
The earlier 0.1.2 metadata-only Mono PASS does not substitute for a new profile
process's full gate. Samples cover these two owners' observed factory calls,
exclude Heraldry, and do not establish GPU completion, exclusive CPU cost,
whole pre-SE Upload coverage or an exact placement-frame clock join.

## 0.1.2 (2026-10-22)

- Qualify the one loader-rewritten Unity CoreModule owner using its canonical
  disk bytes, unique loaded identity/module/MVID/scope and the exact installed
  Preloader/Cecil/config route. Report the bounded raw Location, CodeBase and
  module diagnostics separately; a Harmony-shimmed Location is not physical
  origin evidence. The other five target owners retain strict file-path checks.
- Bind only the two Texture2D methods to the fixed serialized tokens and raw
  IL contracts produced by the qualified Application static-constructor
  insertion. Preserve all eleven decoded-signature, IL/header/local/raw local
  signature/EH and ManualApply predicates, with no token fallback or runtime
  byte normalization. Record the canonical and expected runtime token pair.

The private offline metadata model preserves the CoreModule MVID and changes
only MethodDef operands inside the selected Raw/Apply bodies. It is not a hash
of the loaded image or proof of byte-identical runtime ReflectionImporter
output. Original-project compilation and changed offline fixture qualification
are pending for this unpromoted source candidate. The actual eleven-body Mono
opt-in gate, Hook viability, target execution and profiling remain unqualified.
No factory instrumentation or production owner activation is part of this
correction; the metadata-only opt-in and default-OFF contract are unchanged.

## 0.1.1 (2026-10-22)

- Add default-OFF `-S1DdsBodyPreflight` for batch S1. The runner sets an exact
  run-bound child token only for opt-in and removes inherited tokens otherwise.
- At post-Census, before the S1 editor map, qualify six already-loaded owners
  and eleven managed body contracts without loading owners, invoking targets or
  constructing/applying entry-added Hooks. Refusal records required FAIL and
  finishes before map setup. Later ordinary S1 probes remain separate.
- Use decoded runtime method types/order/modifiers/convention/attributes;
  raw MethodDef blobs remain static provenance, not a runtime claim. Terminals
  explicitly report `method_signature_mode=decoded-runtime-types-and-modifiers`
  and `raw_methoddef_blob_checked=false`. Existing IL/header/local/raw
  StandAloneSig/EH/ManualApply contracts remain.

Private [V3 offline qualification](../../_work/startup-resume-20261020-1/resume-20261021-2017-1/perf02-dds-mono-preflight-offline-source-3/CLOSED_QUALIFICATION.json)
SHA256 `d657f4600ac00f1645373c5b839886a1564c74a9c67e3916c38c04c7a038b5df`
passed28 guard/entry/signature groups and six bounded jobs, Binding172 and
candidate ABI1/0/0. Evidence/Run stubs in the desktop entry fixture do not prove
actual Mono readiness, lifecycle or persisted native evidence. Private077a is
not installable. This source promotion still requires the committed original
net481 build and separate native default-OFF/opt-in admissions; Hook viability,
DDS execution, GPU/pixels and performance remain unqualified. No production
owner DLL or shared configuration is changed by this source release.

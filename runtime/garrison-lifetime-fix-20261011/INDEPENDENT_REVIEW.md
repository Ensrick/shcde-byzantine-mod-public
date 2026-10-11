# Independent frozen SDK 1.0.0.3 candidate review — 2026-10-11

Result: **PASS**

Reviewer: `/root/lifetime_release_review`, with separate frozen owner/guard source review by `/root/lifetime_release_review/frozen_owner_guard`. PASS applies to the focused source/IL and controlled-boundary lifecycle review below. It is not deployment permission, Unity/native acceptance, or an in-game fix verdict.

## Frozen inputs and independently verified identity

- Source commit: `5f2c7498293f185c435f32cbae77f5f54cc5dfff`.
- Frozen release: `../release-5f2c749829/plan.json`.
- Shipping `bundle/ByzantineSdk.dll`, plugin version 1.0.0.3: SHA256 `ed3b4af6f37c7325a32d5561d0310a3136ae7827da0e9c077894d78175d95bd0`.
- Captured SDK 1.0.0.2 baseline `before.dll`: SHA256 `c0c1fa7b4e082640d6390629e4df2bcc7194b9a235cf586908e3363143b729a9`.
- Frozen `LifecycleReplay.exe`: SHA256 `5bdeefe5abc566e6ecd2dc74d07d976ac5dbf6a93830aca3d0dab238417e5de5`.
- Nondeployable baseline fixture: SHA256 `8d08c4879385af3ad6cadbf7c1d2819aeed7e6190806978ec8ac2ad9b8eb2299`.
- Nondeployable candidate fixture: SHA256 `1dfa48e4eb095da958aa95ea5722d2578e3f02f9d9adc25d467d3b913b1fd574`.
- Compiled owner input: SHA256 `67b4d527fe531c89ecff7e9c8baff3d1a7ff7593fb27ef8ab0e1d0eb8679aeed`.

All 15 frozen source bindings were independently compared to exact `git show <commit>:<path>` blob hashes and exported file hashes recorded in the plan. The shipping candidate, helper, replay executable, fixtures and verifier were hashed before and after replay; no input drift was found. `replay-review.json` records every input and command. No production build was repeated.

## Findings and retained behavior

No blocking finding in the reviewed delta. The independently rerun frozen verifier inspected actual shipping IL and reported 265 preserved methods, original layouts/resources/dependency references/static initializers/flag stores preserved, no added hooks, and unchanged placement API bodies. Direct Cecil inspection of the actual shipping assembly is preserved in `candidate-lifecycle.il.txt`.

Actual `SdkPlugin.Awake` IL keeps logger/diagnostic/contract verification first, establishes the owner, then calls the original `ManagedHooks.Install` immediately and adds the original library callback. It does not delay startup or fabricate readiness. The actual helper constructs an independent `ByzantineSdk.Owner` GameObject, sets `HideAndDontSave`, calls `DontDestroyOnLoad`, and adds its owner component. The original registered shell's `OnDestroy` records shell destruction and forwards to `ShellDestroyed`, which retains resources while the durable owner is active.

The original `OnLibraryLoaded` body is retained as `InitializeLibrary`, including native constructor catch, recruitment/barracks initializer order, readiness reporting and existing error behavior. The original `OnDestroy` body is retained as `ShutdownResources`; only its diagnostic marker becomes `owner-cleanup` and callback references identify the guarded wrapper. Its ordered removal of `LibraryLoaded`, `ManagedHooks.Uninstall`, and the existing `NativeHooks.Dispose` call remains intact. The native/API implementations are unchanged, including original forwarding, map/save paths, registration/rally detours and subscriptions.

The actual Awake and library wrappers have catch/rethrow plus enclosing finally handlers. A failed guarded startup/callback calls `StartupFailed` and rethrows the original exception; `ExitCallback` runs on both normal and exceptional exit. `EnterCallback` acquires the monitor only for an active, nonstopping owner. Stop state suppresses late callbacks and duplicate startup, preventing resurrection. Shutdown serializes with another thread's callback; reentrant owner loss marks stopping and defers cleanup until the final guarded callback exits. Cleanup clears its delegate before invoking it, preventing double cleanup; helper logging/cleanup errors are contained. Contract failure before owner startup retains the original shell cleanup fallback. Allocation/activation loss happens before new hook installation and fails closed.

The source guard reviewer raised a possible SE event-lock inversion for checking. The exact supported SE library IL has `add_LibraryLoaded` release `_sync` at IL003c before delegate invocation at IL0047, and `RaiseLibraryLoaded` release `_sync` at IL0055 before invocation at IL0060 (`../actual-library.il.txt`; supported SE SHA256 `b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780`). Therefore its dispatch does not hold that lock while waiting on the new owner monitor. This source/IL check supplements the replay, whose delayed delegate dispatch is fixture-controlled.

## Independently rerun regression

| Frozen execution | Actual exit | Observed output |
| --- | --- | --- |
| Shipping IL `ProbeTool.dll verify` | 0 | `PASS exact durable owner delta: 265 other methods...` |
| `LifecycleReplay.exe` on `baseline-fixture.dll` | 1 | `BASELINE_RED TRANSIENT_SHELL_DESTROYED_SDK_HOOKS availability=0 callbacks-removed=1 native-dispose=1` |
| Same executable on `candidate-fixture.dll` | 0 | `CANDIDATE_GREEN 43 actual CLR lifecycle assertions` |

Candidate assertions cover immediate/delayed library readiness, destroyed startup shell, original cleanup dispatch once, host allocation/partial loss and activation failure, duplicate/no resurrection, logger/native cleanup failure, initialization exception/finally, reentrant loss during guarded work and concurrent shutdown. Exact output is in `scope.log`, `baseline.log` and `candidate.log`; `replay-review.json` pins those logs.

## Coverage limits and deployment state

The replay retains actual SDK owner/lifecycle/guard/cleanup dispatch and SE event bodies. It explicitly stubs Unity host allocation/dispatched lifecycle callbacks, managed detour construction, native initialization and native transaction disposal. Passing CLR assertions do not demonstrate actual Unity survival, Mono behavior, native hook construction/detachment, native shutdown ordering, save/load, live placement or author acceptance. No game launch, process attachment, desktop input, production source edit or game-file write occurred in this review.

The pre-existing cleanup is a partial process-lifetime contract: the instance NativeHooks transaction owns only finder clone/formation context hooks; four static native registration/rally detours, eight static R3 subscriptions, recruitment OnTick subscription, native delegates/module/readiness and client state remain outside its original normal cleanup. This reviewed change preserves that limitation; it adds no complete static API teardown, repeat-initialize, hot reload or external native-library unload contract. Prior exact evidence is `../../garrison-unavailable-20261011-1737/independent/AUDIT.md` and its `unity/STATIC_RESOURCE_SCOPE.md`.

At handoff root reports another chat's shared install lock and a running game process. Installation remains blocked until that owner closes the game and releases the lock. The release plan's ABI/consumer results describe its captured temporary CDT stack (84 managed modules, 30 ABI assemblies, six existing warnings); root must refresh current dependency currency, consumer graph and native/whole-install ABI against the eventual promotion environment and regenerate/review a stage if required. This report proves the frozen candidate/source/replay result and does not claim those future gates have passed. The original issue and corrected live acceptance remain pending.

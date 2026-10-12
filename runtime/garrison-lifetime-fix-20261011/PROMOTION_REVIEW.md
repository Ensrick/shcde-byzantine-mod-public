# Independent fresh SDK 1.0.0.3 promotion review — 2026-10-12

Result: **PASS**

Reviewer: `/root/garrison_promotion_20261012`, with independent source-binding comparison by `/root/garrison_promotion_20261012/bindings`. PASS covers the exact frozen candidate and current offline promotion gates below. Author in-game acceptance remains pending. Root owns dependency/preflight refresh, install lock, installation, receipt, rollback and final post-install ABI gate.

## Frozen source and candidate

- Source commit: `5f2c7498293f185c435f32cbae77f5f54cc5dfff`.
- Fresh plan: `_work/garrison-lifetime-fix-20261011/release-5f2c749829-20261012/plan.json`.
- Shipping SDK plugin version 1.0.0.3 SHA256: `ed3b4af6f37c7325a32d5561d0310a3136ae7827da0e9c077894d78175d95bd0`.
- Captured/installed SDK plugin version 1.0.0.2 SHA256 at review: `c0c1fa7b4e082640d6390629e4df2bcc7194b9a235cf586908e3363143b729a9`.
- All 15 exported source bindings match their exact committed Git blobs and Git archive exports; fresh exports and shipping SDK/baseline are byte-identical to the October11 reviewed stage. Evidence: `bindings.json`.
- The frozen shipping verifier independently passes: 265 other methods, original stores/static initializers/layouts/resources/references and cleanup operations preserved; placement API bodies unchanged and no added hooks. The lifecycle-only scope and prior source/IL audit in `runtime/garrison-lifetime-fix-20261011/INDEPENDENT_REVIEW.md` remain applicable to this identical shipping DLL.

## Independently rerun current gates

| Gate | Exact observed result |
| --- | --- |
| Frozen shipping `ProbeTool.dll verify` | Exit0, exact durable-owner delta PASS |
| Fresh frozen `LifecycleReplay.exe`, baseline fixture | Exit1, `BASELINE_RED TRANSIENT_SHELL_DESTROYED_SDK_HOOKS availability=0 callbacks-removed=1 native-dispose=1` |
| Same executable, candidate fixture | Exit0, `CANDIDATE_GREEN 43 actual CLR lifecycle assertions` |
| Current installed SDK consumers | PASS: 82 managed modules, 2 consumers, zero embedded exact prior SDK hashes |
| Whole installed stack, updated scanner | PASS: 28 assemblies, 8 existing warnings; 370/370 SE patterns located; 79 native sites |
| Whole installed stack binding against candidate | Same PASS: 28 assemblies, 8 warnings; 370/370 patterns; 79 native sites |
| Actual candidate as explicit ABI/native target | PASS: 1 assembly, zero errors/warnings; 10 candidate SDK native sites |

The whole-stack `--env` gate binds both actual SDK consumers to the candidate DLL: ByzantineNaval0.2.8 hash `a8cde536cf27a16ab5069377c603e3226cf35830236b93abebe61130e12b5673` and StrongholdStaticPreview0.5.5 hash `6e40723b1347a3d8a3f44c87157c63c25ed350a3cb07607060ebeb3b4f8b567c`. Their assembly reference remains SDK1.0.0.0 (assembly identity distinct from plugin version); no SDK minimum-version/hash pin blocks this replacement. Independent consumer audit equals the fresh stage audit exactly. Computed hashes or unindexed external data remain outside that audit.

`--env` changes resolution without replacing default installed analysis targets; consequently the direct candidate target was additionally checked and its report explicitly pins the shipping hash above. Current and candidate whole-stack warning logs are identical: shared native sites in CombatAudio, MountedHybrid, Naval, Preview, Units and LandscapeThemes. No newly BROKEN assembly or candidate warning was found.

The used AbiCheck DLL SHA256 is `6174b068ebecfef0e5d0fef15753e575033f18f937237af953cb66eb9e7673a9`, current committed scanner changes `f287147f`/`c5f98e91` (FWP-ABI-01). Its 79-site coverage supersedes the older scanner's56 sites. The documented constant-flow and16-byte native-window limits remain; this result does not prove runtime hook coexistence.

Installed SE2.14.1.0 SHA256 remains `b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780`; fresh build currency receipt checked the official release authority at `2026-10-12T06:20:34.8893660+00:00` and reports CURRENT/passed. Native CrusaderDE.dll SHA256 is `fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2`. The frozen verifier also enforces unchanged managed game, BepInEx and UnityCore recipe hashes before its scope check. Root must retain the required final immediate pre-install currency/environment checks; release currency is separate from package authenticity and runtime coexistence.

`replay-review.json` records exact commands, expected exit codes and hashes before/after replay for the shipping SDK, baseline, frozen fixtures, helper, replay executable, verifier and ABI scanner. No input drift was observed. `scope.json`, `consumer-audit.json`, `abi-before.json`, `abi-candidate.json`, `abi-candidate-direct.json` and the corresponding logs retain the exact independent outputs. No production build was repeated.

## Preserved limitations and live state

The original cleanup remains partial: four static native registration/rally detours, eight static R3 subscriptions, recruitment OnTick subscription, native delegates/module/readiness and client state remain outside the original instance cleanup. The exact shipping candidate preserves that process-lifetime limitation; it does not add hot reload, complete static API teardown, repeat initialization or external native-library unload support.

The43-assertion replay retains actual SDK lifecycle, owner, callback guard/cleanup dispatch and SE library event bodies, but stubs Unity host allocation/dispatched callbacks, managed detour construction, native initialization and native transaction disposal. It cannot establish real Unity survival, Mono behavior, native detachment, save/load, live Garrison placement or the author's verdict. Visible/gameplay issue acceptance stays pending until the corrected installed version is reviewed in game by the author.

No production source edit, game-file write, launch, process attachment or UI/game input occurred in this review. Only ignored review evidence was written. No blocking finding in this focused refresh.

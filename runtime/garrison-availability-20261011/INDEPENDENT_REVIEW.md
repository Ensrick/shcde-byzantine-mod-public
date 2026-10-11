# Independent review of SDK 1.0.0.2 lifetime diagnostic

Reviewer: `/root/tab_state_audit`, 2026-10-11. Technical verdict: **PASS for the bounded diagnostic candidate**, not a placement fix or live acceptance.

## Reviewed inputs

Baseline SDK: `33093fe2cf8e5544123a384778d7bd9d27c93a15143daacdc3cd55f21691e9e2`.

Candidate SDK: `c0c1fa7b4e082640d6390629e4df2bcc7194b9a235cf586908e3363143b729a9`.

Source hashes at review:

- `Program.cs`: `a1bf791db838296271c6d17ce5dcfdbf1287e0ed58a9ea2bc60c0b5be0f67511`.
- `LifetimeTrace.cs`: `fcc13c5ad077c48584dfe54ec9bac538215b8088509839993389844f720b15a4`.
- `recipe.json`: `056932b65cbb83727d3a02d3063a9b831817cb5716ecbdb41d0859afb6e73745`.
- Compiled helper: `9b6f12c2fd3c20951ee51d0c4865d162eaebe21e22d57df30ddd4c0d545d438b`.

This review does not authorize deployment of the non-deployable fixture DLLs or the standalone helper DLL. The promoted SDK contains the cloned helper and must pass the owner's committed-export/install gates.

## Exact delta and forwarding

The four changed original methods are `GameMapperAPI.set_IsAvailable`, `GameMapperAPI.BeginPlacement`, `SdkPlugin.Awake`, and `SdkPlugin.OnDestroy`. The other 260 methods are canonically unchanged, including the existing mapper/start/placement/uninstall diagnostic paths. Original field/type layouts, assembly identity, reference identities, resources, event declarations and the readiness getter are preserved. Only the BepInPlugin version changes to 1.0.0.2; no public contract, native hook or readiness override is added.

The setter retains its original argument-to-static-field store before calling `Written`. It still stores exactly the supplied Boolean. Awake retains its existing logger assignment first, then binds the helper's Action delegate and records identity before continuing the original contracts/install/library subscription. OnDestroy records identity before its original library unsubscribe and cleanup; the original dependency failure still propagates before cleanup. Begin inserts a mapper-87 identity record before the existing diagnostic/gates and leaves their returned values and dispatch path intact.

The four helper methods touch only their own logger/counter, metadata, thread information and the public BepInEx managed registry getters. They do not read the GameMapperAPI availability/event fields or explicitly run its static constructor, and contain no Unity equality, Unity instance-ID or native call. Registry null checks use managed object identity; destroyed Unity shells remain distinguishable as managed objects. The helper introduces no direct file operations or Update-loop logging. Existing BepInEx logging remains bounded; standalone tests initialize BepInEx configuration only in an ignored fixture directory.

## Static initializer and reference cloning

`cctor-raw-il.json` independently compares the captured and candidate initializer. Its 21-byte code length, operation order, two R3 constructor targets, two event-field stores, BeforeFieldInit/type/method attributes, zero locals and zero exception handlers remain equivalent. The raw IL bytes differ only because Cecil remaps the two constructor MemberRef tokens from 0x0A000106/107 to 107/108. This is semantic initializer preservation, **not literal byte equality**. No new early availability/event field read is introduced by the helper.

The helper cloning remaps its own methods/fields/type to the destination SDK and normalizes each external assembly reference to the pre-existing SDK identity before importing. Verification rejects dependency inventory changes and compares the cloned helper's IL/metadata against the expected guarded merge. It does not leave a dependency on LifetimeTrace.dll. The inserted Action constructor/delegate binding was executed in the actual CLR lifecycle test rather than accepted from disassembly alone.

BepInEx is pinned by complete DLL SHA256 `8255b28902886085c578b9e427d3073c97002db85176d2090cdeda90ef14ce70`. Independently inspected public getters are pure field reads:

- PluginInfo.get_Instance body `ae6e3815f618f5e547fafce75b12d964b96675f99f78a36b11db70a42b201604`.
- Chainloader.get_PluginInfos body `89530a7adfca6a95b3511a6d82e5335d4366ad74f96a83abd83579205d57c1b8`.

## Bounds and failure containment

The lifetime counter is independent of the installed mapper trace counter/activation. It can observe a flag write or teardown before the first Garrison click. Interlocked bounds output to 64 records, with the final permitted record explicitly marking exhaustion. Ordinary native Barracks calls do not consume this lifetime budget. Writer stack collection runs only while the lifetime logger/budget is available; its displayed origin is capped at four non-helper frames (StackTrace itself captures the current stack). Mark/Written/Registry contain normal metadata, stack and logger failures; the original flag store and lifecycle forwarding continue. Missing registry/instance is reported as unknown/pending rather than mistaken for matching identity.

Assembly/component hashes are correlation values, not unique GUIDs. The logged same-assembly/same-component values use direct ReferenceEquals comparisons and do not depend on hash uniqueness. Stack origin can be abbreviated by JIT inlining or unavailable frame metadata; a missing frame is not proof that its caller did not run.

## Independently rerun checks

- Exact scope verification and six rejection controls (foreign method, owned store, helper, layout, initializer and version), plus rejection of the silent baseline: PASS. Evidence `candidate-scope.json`, `scope-tests.log`.
- Actual CLR availability replay on captured baseline and candidate: PASS. Baseline pre-first-click cleanup observability is RED; candidate captures the actual private setter write and Uninstall origin before mapper activation. Missing/throwing lifetime sinks preserve true/false stores and cleanup; the 64/200 cap/marker passes. Evidence `replay-baseline.log`, `replay-candidate.log`.
- Actual CLR Awake/OnDestroy fixture on baseline and candidate: PASS. It executes original logger assignment, Contracts.Verify, real SE managed library event add/remove and actual Uninstall with null hooks. It validates the inserted delegate, registered/caller assembly/component positive and negative controls, throwing logger containment and original library-failure ordering. Evidence `lifecycle-baseline.log`, `lifecycle-candidate.log`.

The lifecycle fixture substitutes only ManagedHooks.Install with controlled readiness writes; it does not construct hooks, SDK/Unity plugin objects or the native library. CrusaderLibrary is an uninitialized managed fixture with a test-supplied Lazy. SDK/native plugin constructors, actual Unity lifetime destruction and live detour construction are not tested by these replays. The duplicate-load tests use the standalone .NET CLR, not the game's Mono loader.

## Remaining limits

The live cause of the false flag remains unresolved. This candidate observes writers/lifetime; it does not restore availability or prove recruitment/placement works. Author-side live evidence is still required.

Both the installed Identity/Emit probe and this new probe add Interlocked, metadata, stack and logging boundaries. They can affect timing and publication even though they do not assign a different game/SDK state. These tests do not establish the absence of concurrency effects or exact Mono static-initializer timing. If the author no longer observes the no-op, distinguish that result from a demonstrated causal fix and inspect the recorded thread/identity/write sequence.

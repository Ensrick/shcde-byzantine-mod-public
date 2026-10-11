# Garrison placement: startup shell teardown

Author retry: **“Doesn't work”**. SDK1.0.0.2 remains FAILED live review.
Investigator: Sol (ChatGPT Codex); independent review is recorded separately.
No icons, game launch/input, unrelated plugins, audio or shared source rebuild.

Frozen session captured22:38:52UTC on2026-10-11, five files stable. SDK hash
`c0c1fa7b4e082640d6390629e4df2bcc7194b9a235cf586908e3363143b729a9`;
log hash `f474f7c3deb8564144e70ce24ba2ea923c6777cd793b49038c7ea743d9674cfc`.
Exact current dependencies are pinned in recipe.json; fresh official SE currency
was checked22:42UTC, installed/published2.14.1. Promotion checks again.

Observed causal chain: startup availability=true; immediately after Chainloader
completion, line1047 records OnDestroy of the same registered SDK component
1139501480/assembly929997408/thread1. Line1048 records false written by
Uninstall from SdkPlugin.OnDestroy. All three subsequent clicks use that same
assembly and fail at sdk-available=0 before native dispatch. The destroying
engine/host operation is not identified; it is not needed to infer the traced
destructive callback. Independent live control: Animals0.2.1 loses its shell
in the same phase, its separate hidden persistent driver ticks/initializes and
later cleans on application quit.

Actual stored availability is a pure Boolean, written by Install/Uninstall;
its static initializer only creates events. No duplicate-loader inference is
needed. The prior tests bypassed actual transient-shell cleanup ownership.

The candidate establishes a durable owner before installing hooks. Original
initialization and cleanup bodies remain callable on the retained ordinary
managed shell target, without Unity getters/equality. Startup exceptions retain
their original exception and stop the owner. The private monitor serializes
startup and library callbacks against quit/loss; same-thread reentrant stop
marks stopping immediately and defers cleanup until the last callback exits.
Stopped callbacks cannot reinitialize, and cleanup runs at most once.

| Contract | Evidence / remaining limit |
|---|---|
| Startup shell loss preserves mapper/library state | Actual captured baseline RED; candidate CLR GREEN; live author pending |
| Immediate/delayed library startup remains immediate | Actual Awake and installed SE event bodies; native initializer stubbed |
| Quit/owner loss invokes prior cleanup once | Actual cleanup dispatch, native-dispose boundary, duplicate/later callback tests |
| Allocation/startup/logger/initializer failure | Focused actual CLR failure/reentrancy regressions |
| Native forwarding, cost/editor/map/save/audio/consumers | Exact untouched method/data scope, mapper replay, whole native ABI and protected deployment; live behavior pending |
| Deployment/rollback | Root-owned closed-game committed export, guarded install/receipt/rollback; pending |

Explicit prior cleanup limits: NativeHooks.Dispose owns finder/formation only.
Original cleanup leaves four static barracks registration/rally detours,
recruitment delegates, map/tick subscriptions and some capability state active.
This correction transfers that existing instance cleanup; it does not claim
complete SDK deactivation or support hot reload. The exact SE exposes only a
one-shot LibraryLoaded event and explicitly LoadLibraryA pins the DLL, with no
FreeLibrary caller or application-quit module unload. Map unload continues its
existing reset behavior; unsupported external library unload is not handled.

An injected failure resolving the library before original Uninstall preserves
that prior short-circuit ordering: ready flags may remain true, but owner is
stopped and no new initializer runs. In the supported successful-Awake path,
the same Lazy has already resolved and event removal only edits its pending
delegate under lock; no normal teardown failure was observed. Native disposal
errors after Uninstall are logged once. These controls do not prove a complete
cleanup under arbitrary library corruption, process abort or real native error.

Fixtures replace only Unity host allocation, managed detour construction,
native initialization and transaction disposal. SDK lifecycle/owner/cleanup
dispatch and real SE event add/remove run in the standalone CLR. Static
initializers are compared by semantic instructions/targets, not raw Cecil token
bytes. Engine Mono dispatch, final placement, save/load and author acceptance
remain pending; builds and diagnostics do not close the issue.

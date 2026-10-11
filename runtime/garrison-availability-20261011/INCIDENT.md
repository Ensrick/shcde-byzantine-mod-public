# SDK available at startup, unavailable at the Garrison click

Author's October11 editor failure remains OPEN. The diagnostic install1.0.0.1
narrows all five saved attempts to a false SDK availability gate before dispatch.
Icons are explicitly STOPPED. No evidence currently justifies a behavior fix.

Captured session:231194bytes, SHA256
`2e33d5406dc76ebae57e0edfd6ff6a141e87b3b4a5a8941e633c31647cdc4e7b`.
SDK1.0.0.1 SHA256
`33093fe2cf8e5544123a384778d7bd9d27c93a15143daacdc3cd55f21691e9e2`;
Garrison0.5.5.3 `6e40723b1347a3d8a3f44c87157c63c25ed350a3cb07607060ebeb3b4f8b567c`;
SE2.14.1 `b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780`.
Actual managed-game hash remains
`bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789`.
The frozen capture is ignored `_work/garrison-availability-20261011/capture`.
Other owners have since updated Units/Landscape; release gates use the current
assembled stack and preserve those bytes rather than the stale earlier stage.

Facts: the production getter is one ldsfld/ret, setter stores its Boolean, and
the static initializer constructs only two R3 events. Install sets availability
from both mapper Hook.IsApplied values; Uninstall clears it and undoes hooks.
SDK OnDestroy is its sole discovered direct cleanup caller. Startup ready uses
that same getter. The failing SDK emits through its own non-null LogHelper.Source,
assigned by Awake: an untouched, un-Awakened duplicate alone would be silent.

Independent actual installed-code lifecycle audit found no teardown origin:
BepInEx makes a persistent manager and attaches SDK to it. Ordinary scene unload
does not explain cleanup. Game/SE destruction targets their own pools, render
resources and duplicate singleton shells; the Goods/Landscape drivers own
separate hosts.103 plugin DLLs reveal no external SDK availability writer or
reflection/message teardown route. BepInEx LoadFile resolution reuses loaded
matching assemblies; SE exposes no additional SDK assembly-loading route.
These scans do not prove that runtime reflection/native activity is absent.
Identical MVID does not establish identical Assembly object identity.

Actual CLR conditional causal replay reproduces the failure: true setter state
survives event access; actual Uninstall with null hook objects clears it; actual
BeginPlacement then records false availability and returns before Unity/native
dispatch. Baseline cleanup before first click is silent. This proves the effect
of cleanup, not that OnDestroy ran in the game or why. The missing writer/lifetime
evidence is why the startup/hook/forwarding tests did not explain the live failure.

Candidate scope: four methods only; no forced flag, forced cursor, retry, costs,
native writes, new hooks or audio changes. Setter diagnostics occur after the
original store, preserving event initializer timing.260 other original methods
and all original layouts/references/resources are protected by strict expected
transformation comparison. The original static initializer is semantically
identical; method/member tokens may be renumbered by Cecil, so literal bytes are
not asserted identical. Lifetime logging has an independent64 limit and catches
its own failures. The old mapper logging retains its own activation/counter.

Tests execute the actual CLR setter/Begin rejection/Uninstall/helper,64/200 cap,
missing/throwing logger, same-MVID independent-state negative control, and actual
CLR Awake/OnDestroy through an explicitly non-deployable fixture. Fixture Install
replaces detour construction with readiness writes; plugin/Unity/library
constructors do not run. Actual managed SE event add/remove and SDK contracts
run on uninitialized test shells; the library Lazy factory is supplied by the
harness. Actual injected Awake delegate binding/metadata output, registry matching
and mismatch, caller origin, original error propagation and cleanup are checked.
A test-only config path under the ignored fixture directory lets the managed
BepInEx registry initialize; live game/config files are untouched. No live Mono
loader or actual Unity destruction event is established. Six scope corruptions
and the silent baseline are rejected; SDK/consumer/full ABI gates remain required.

Acceptance: a complete new session must identify the actual flag writer and
registered/caller identity before any causal gameplay correction is promoted.
Placement, native preview, stone rejection, skirmish/editor routing and recruitment
remain separate author checks after a justified correction. A diagnostic record,
build, ABI pass or general ready line must not close the issue.

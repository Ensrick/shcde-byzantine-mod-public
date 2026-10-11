# Independent Vanguard ammunition / Arsenal technical review

Reviewed October 11, 2026 by the delegated Codex technical reviewer
`vanguard_ammo_safety_review`. This is independent of the parent author's
implementation/self-review. **The present candidate is not safe to activate as
the required finite-ammunition feature. No installation approval or author
acceptance is established.**

Scope: read-only review of `runtime/ordnance-depot`, `runtime/vanguard`, frozen
installed Units 0.1.66 and SDK, installed Script Extender 2.14.1, the pinned native
Skirmisher decompile and existing checks. No game launch, desktop action,
native/live write, runtime source edit, process termination or new worker. Only
this report is written. The parent owns incident tracking and corrections.

## Baseline and actual production route

Failed installed Units SHA256:
`eb57a0a55fd6ca439e6d5da5d1b00a1ed98fac2d1422ff390f6a1f35c90f223c`.
Frozen evidence is `C:/CodexArtWork/vanguard-r139-audit-20261011/installed`.
The preserved log is a later, incomplete startup, not a proved capture of the
author's failed play session. Its lack of ammunition callbacks is not evidence
that an otherwise installed adapter failed to initialize.

The actual .66 type inventory contains no Supply/Ammo/Ordnance class. Its
decompiled `UnitsPlugin.Start`, `UnitPlacement` and `UnitSprites` do not read an
ammunition ledger. The .66 art route selects the native carrier's kit/slot, then
Vanguard appearance/idle/melee overrides. No zero/one/two/three count reaches
that route. Therefore the installed release cannot satisfy finite inventory or
count-based appearance; source-only ledger tests do not change this fact.

The proposed Arsenal route is:

1. BepInEx dependency resolution and `OrdnancePlugin.Awake` enabled config.
2. One `LibraryLoaded` callback constructs `OrdnanceRuntime`.
3. Constructor requires mapper/UI, private exact-tag bridge, cooldown ABI and
   Units Supply API **plus an already initialized Fire backend**.
4. It registers supply/save/mapper/projectile/state/move/tick observers and UI.
5. Tick observes exact soldiers at zero; an explicit same-owner arrival refills.
6. Projectile Pre checks stock; verified Post spends one and records global ID.
7. Tick writes the native cooldown when empty/held. State-change observer tries
   to replace proposed ranged states with state 11.
8. Counts/depot tags save, load enters reconciliation, unload clears them.

Several independent breaks occur before or within that route.

## Ranked findings

### A1 — BLOCKER: wrong hard dependency GUID

`runtime/ordnance-depot/src/OrdnancePlugin.cs:13` declares
`[BepInDependency("ByzantineSdk")]`. The frozen installed SDK decompiles to
`[BepInPlugin("byzantine.sdk", "Byzantine SDK", "1.0.0")]`; its source constant
is `runtime/sdk/src/SdkPlugin.cs:21`. BepInEx dependency IDs are plugin GUIDs,
not assembly names. An enabled config cannot repair this missing hard dependency.

**Confidence:** exact source/installed metadata mismatch, high. Correct the GUID
and add plugin-metadata/dependency-resolution regression. Then test actual Awake
and subscribed callback ordering, rather than directly constructing controllers.

### A2 — BLOCKER: installed bridge absent; Vanguard unnecessarily coupled to Fire

`OrdnanceRuntime.cs:49-55` requires `ByzantineSupplyApi` v1 and
`FireBackendAvailable=true` before installing *any* Vanguard logistics. The API
is absent from the failed .66. `prepare_units_bridge.py:28-53` only modifies
FireCombat/Range; it does not connect a Vanguard count to drawing or readiness.
The constructor checks capability once; `OrdnancePlugin.cs:22-33` has no retry
or distinct later Fire readiness transition.

**Confidence:** reproduced source/compiled inventory, high. Expose Vanguard
inventory independently of optional Fire fuel readiness. A Fire error must report
Fire fuel unavailable while preserving the Vanguard limiter and Arsenal's
javelin service. Do not enable fuel over an unverified stream backend or rework
the other owner's Fire implementation during the Vanguard correction.

### A3 — BLOCKER: one native javelin release type bypasses the guard

`OrdnanceRuntime.cs:217,228` filters only `ProjectileType.BedouinLance` (`0x26`).
The pinned native `FUN_180178350`, RVA `0x178350`, state 6 has two actual branches:
a target-unit release emits `0x26`; a negative/no-unit target emits `0x27`, then
both converge on release and write cooldown 400. Installed SE names `0x27`
`UnkJavelin39`. Thus an exact Vanguard's ground/no-unit release can pass without
empty/hold suppression or decrement in this prototype.

**Confidence:** explicit pinned native branches plus installed enum, high for
route coverage; this is not a claimed observed live occurrence. Guard/count both
proved javelin types, with exact live source/projectile identity. Execute both
native release routes through the actual SE wrapper and actual ammo adapter,
including zero/held/full/cancelled/failed allocation and ordinary Skirmisher.

### A4 — HIGH: readiness observer is not installed merely by subscribing

`OrdnanceRuntime.cs:70,202-208` subscribes to `OnUnitAIStateChange` but never calls
`RegisterAIStateTracker`. Installed SE's `BulkUnitDetours` creates state clone
hooks only for types already in `GameUnitManagerAPI.IsAIStateTracked` during
native initialization. A callback subscription alone does not add a tracker.
Registering during a later `LibraryLoaded` callback can also be too late: the
SE bootstrap's earlier handler applies native detours before dependent handlers.
The candidate therefore relies on another mod having installed the right
tracker. No such production capability is proved.

**Confidence:** installed SE code and candidate source, high; actual presence
in the author's later session remains unknown. Choose one explicit supported
readiness owner; register before native detour creation and verify its actual
route, or use a separately guarded owned hook. Preserve original native
forwarding and return values for stock carriers and rejected identities.

### A5 — HIGH: cooldown write contract is necessary but not sufficient

`CooldownContract.cs:10-20` correctly guards **UInt16** `N00000206`, offset
`0x44C`, body SHA
`444E03D05172FEE00BCEB2D5A6E857604B09AECE689EAA69E5DBEF33C4A32E33`.
The old UInt32 note in `runtime/vanguard/AMMO_DEPOT_ROUTE.md:11-13` is superseded
and must not be used. `Block` writes 2 only when below 2. Native update decrements
positive cooldown before acquisition, but an already-entered state-6 release
does not consult that cooldown. Tick-time writing cannot by itself stop a
committed throw. `OnTick` ordering and actual carrier updater/current context
are not executed by the existing fixture.

**Confidence:** source/native facts high; adequacy under assembled hooks unknown.
Prove registered production entry ordering, effective-state/readiness gate and
final release guard, including saved state-6 units and load/hold transitions.
Do not introduce a detour or write merely because setting the field in a private
fixture passed. Require fresh exact game/interop pins and assembled current
SDK/SE hook composition.

### A6 — HIGH: provider/controller failure restores unlimited behavior

`ByzantineSupplyApi.cs:12-17,34-38` removes the provider on Dispose and treats
missing provider as unlimited. Existing checks *assert this restoration*.
`OrdnancePlugin.cs:35` disposes the complete runtime on a UI error;
`OrdnanceRuntime.Enabled` then becomes false and projectile callbacks immediately
return. That is reasonable compatibility behavior for an optional experiment,
but contradicts the now-required exact Vanguard finite-ammo contract. Loss of
the panel, driver or provider must not silently remove the limiter.

**Confidence:** direct source, high. Separate the authoritative exact Vanguard
limiter from disposable UI/Fire services. When its count/service is unavailable,
deny custom ranged readiness/release and log a bounded capability reason, while
forwarding ordinary carriers exactly once. Do not disable all Skirmishers.

### A7 — HIGH: Pre/Post accounting is not a complete transaction

`OrdnanceRuntime.cs:29,214-230` stores one Pre witness per source slot. Every Pre
removes it, including unrelated projectile types. Nested/reentrant same-source
spawns can replace/erase the outer witness. The actual SE wrapper only emits
Post after original execution, and its Post args use the original call's source,
even if subscribers changed the Pre source. The candidate has no invocation
stack/sequence or reserved release authorization.

`SupplyLedger.CommitJavelin` (`SupplyLedger.cs:100-110`) also rechecks current
Hold/count after a successful native release. I reproduced this missing case
on the existing compiled production core: refill to 3, observe allowed Pre,
set Hold=true, then present a verified successful release. Commit returns false
and count stays 3, rather than spending the released round. In the adapter that
throws **after a projectile already exists**. This is a controlled race/ordering
case, not evidence that the author's game followed it.

Use a bounded invocation/reservation witness keyed by exact epoch/source global
and invocation, pair nested calls, and commit each successfully observed native
release exactly once even if a later Hold command changes authorization for the
*next* release. Denied/failed/foreign releases consume nothing. Receipt identity
must include the proved projectile slot/global/source owner/type, not slot alone.

### A8 — HIGH: actual save/load readiness and teardown remain unproved

`SupplyIdentityBridge.cs:29` Ready means `UnitPlacement.IsReady`, which the
frozen .66 defines as save-handler registration, not restored identity epoch.
`OrdnanceRuntime.cs:62,255-260` loads then reconciles on the first tick with no
explicit proof that all tag/native inventories are fully restored. A premature
empty scan prunes saved counts/depots. Core parsing is atomic and rejects
truncated data, but actual engine load ordering, missing/invalid payload and
map-change epochs are not tested. `ResetTransient` also does not clear
`uncertainPayments`; a prior fuel-payment failure can permanently poison that
owner in later maps.

`OrdnancePlugin` has no `OnDestroy` unsubscribe/Dispose for its library callback
and persistent driver. `OrdnanceRuntime.Dispose` unwinds without per-operation
protection; one throwing UI/subscription disposal can skip later cleanup.

**Confidence:** readiness/cleanup omissions reproduced, live consequences
conditional. Add load-start/suspend, explicit exact-identity-restored epoch,
complete native reconciliation, map-unload reset and deterministic teardown.
Test destroyed Unity shells with managed state, late readiness, disabled mode,
invalid/missing data, capture/death/recycled slots, and partial init/dispose faults.

### A9 — HIGH: native military placement/menu contract is not implemented

`ArsenalUi.cs:48-55,69` adds a 150x24 text overlay at fixed BuildMenuGrid margin
`(360,82)`. It does not resize military icons or insert a native menu icon as
the author requested. Native Oil Smelter mapper/tagging preserves preview/payment
behavior, but custom castle-area eligibility, worker/oil-production suppression,
paid placement/cancellation/footprint semantics and editor persistence are not
proved. One `MainViewModel.instance` private field is reflected without the
current private-ABI test required by AGENTS. Existing UI can fail independently
of ammo enforcement and must not tear it down.

**Confidence:** exact source scope, high. Make the placeholder a native military
menu item with explicit reversible layout ownership; preserve neighboring
actions, selection/hover/placement, and ordinary Oil Smelters. Verify only one
unique newly created matching building is tagged; preview/cancel/failure never
creates a depot or charges/refills incorrectly. Current manual access-tile
refills are useful candidate groundwork, not full automatic wall/tower return
or AI arming (both remain open S-DEPOT requirements).

### A10 — MEDIUM/HIGH: count-to-current-appearance bridge missing

Neither Ordnance nor the proposed Units bridge feeds inventory to
`UnitSprites`/`VanguardAnimation`. Native cooldown is not ammo. Selecting kit by
cooldown alone makes full/held/last-shot poses misleading and may draw legacy
throw/model banks. Need a direct exact-ID read of saved count plus a bounded
last-release kit witness so the third throw completes before switching to sword.
No ordinary Skirmisher must receive these count/kit decisions. Current .66
normal/alternate frame paths and all eight facings must both be exercised.

## Verification actually done here

- Inspected actual frozen SDK metadata and Units .66 type inventory/decompiled
  route; inspected installed SE state-tracker/bootstrap/projectile wrapper and
  projectile enum via ILSpy. Local SE source excerpts were cross-checked against
  installed decompilation for the critical tracker/bootstrap facts.
- Read pinned native Skirmisher update's cooldown/acquisition/state-6 branches.
- Ran the existing compiled `runtime/ordnance-depot/checks/bin/Release/net9.0/Checks.dll`:
  **151 production-core checks PASS**. Its SHA is
  `2E91FF3378F97FEACB8C0AA74BC5A1EB7328D805763CD2D539FD62595308F369`.
  Current `SupplyLedger.cs` SHA is
  `188EF6A9FD24F8BE9CA0C22CF8E760D13DD2D0E005CDF8E2DB794274690E47BD`.
  The existing source-linked core was built October 9; no new candidate was built.
- Executed the controlled Hold-between-Pre-and-Post core case described in A7:
  PreAllowed=true, successful-release commit=false, count=3, required count=2.
  A first PowerShell harness attempt used an invalid zero-argument StockView
  constructor and failed; the corrected explicit constructor run produced those
  results. No native projectile or game process was created.
- Existing 28-case native fixture receipt explicitly substitutes core callbacks
  for OrdnanceRuntime refill/payment/UI and clears Fire burst completion itself.
  It proves narrower Fire wrapper/private identity/field-layout cases, not the
  actual Vanguard adapter initialization, both javelin releases, menu/building,
  full lifecycle, native update order or live hook coexistence.

## Bounded next correction recommended

Do **not** just set Enabled=true or deploy the old bridge script over .66.
Do not make additional raw native writes until A4/A5 ordering/coexistence and
cleanup concerns have a reviewed production fixture.

Prepare one isolated Vanguard inventory candidate against exact .66, preserving
Sentinel R80, all other compiled methods, Greek dialogue, bow/hurt filters and
withdrawn SFX. Put the authoritative zero/count/save state alongside the existing
exact `UnitPlacement` identity owner, or expose a versioned public exact-ID/count
service with tested private-bridge compatibility during transition. Keep it
independent of Fire and disposable UI. New editor and paid recruit tags initialize
at zero; unavailable/in-reconciliation count denies only exact Vanguard ranged
release. Wire both proved javelin types, complete transaction accounting and
count-aware current-appearance selection before offering any refill.

First regression slice should run actual plugin startup/dependency resolution,
identity tagging, registered SE release route and output selector with native
boundary substitutions explicitly named. Cover both types, 0/1/2/3 counts,
cancelled allocation, nested/reentrant callbacks, Hold transitions, death/capture/
recycled IDs, delayed/missing services, driver/provider errors and load epochs.
Baseline .66 must fail the specified zero/finite/count-aware behavior. Ordinary
Skirmisher and other exact unit behavior must pass unchanged.

Then complete the placeholder's native military icon layout/unique paid placement
and same-owner stopped-arrival refill as a separately reviewable slice. Use its
real witness, never a test/refill cheat, to grant exactly capacity three. Fuel
activates only when the separate Fire backend's production gates pass; report
that capability independently. Automatic wall-post return and AI remain explicit
unfinished requirements until implemented, not silently dropped.

A final committed candidate still needs complete official dependency currency,
assembled initialization/coexistence, current-candidate whole native ABI,
compiled nonowned/sound preservation, closed-game shared lock/receipt/rollback,
byte readback and author review. This independent review identifies concrete
required repairs; it does not approve the present prototype for installation.

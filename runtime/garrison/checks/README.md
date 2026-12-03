These managed checks compile the actual Garrison placement, capture and carrier-storage sources together with the actual GameMapperAPI source. HostBindings supplies the external managed boundaries; no production method or SDK implementation is copied.

From the repository root, run:

```powershell
dotnet run --project runtime/garrison/checks/GarrisonChecks.csproj --configuration Release
```

The project requires a .NET 9 SDK and defaults ByzantineSdkSourceRoot to runtime/sdk/src. Set that MSBuild property explicitly when the maintained SDK sources are elsewhere. The project reports a missing Api/GameMapperAPI.cs instead of substituting an implementation.

The current source selects 43 named default cases; this portable integration awaits qualification. Its original 19 cases cover fresh placement admission, callback and click ownership, capture completion and expiry, carrier keys and sprite/flatten values, and two warmed allocation loops. Each allocation loop measures 10,000 actual calls after warmup with fixed dictionary capacity; these counters measure the managed host and are not an in-game benchmark.

HostBindings suppresses only the five diagnostic-output leaves referenced by the physical GameMapperAPI and supplies the external MainControls.CurrentSubAction field. MapperTrace.Gate returns its input unchanged; these leaves do not set SDK availability, callback results, cursor state or mapper acceptance. The actual mapper remains compiled and exercised. Active diagnostic budgets, module identities, registry observations, log delivery and logging failure isolation are outside this host's coverage.

The fixture uses synchronous event delivery, controlled editor callbacks and queries, and pinned local records. Those records do not assert native ABI layout. Rendering and detour calls throw. Native callbacks, R3 delivery, rendering, game startup, frame timing and gameplay require separate verification. The production net481 build and complete emitted metadata/body review are separate from this suite.

## Optional stockpile-pitch and receipt contract checks

The default mode includes twenty placement/capture/carrier cases, five Ruins cases and eighteen Garrison identity cases. To include twelve recruitment/payment checks and four receipt-observer checks, run from the repository root:

```powershell
dotnet run --project runtime/garrison/checks/GarrisonChecks.csproj --configuration Release -p:PitchContractChecks=true
```

With the five Ruins cases, this mode currently selects 41 cases; the Garrison identity extension is default-only because Pitch retains its narrow recruitment identity double. This new optional composition has not been run. The historical 35-case results below remain unchanged. `PitchProductionRoot` defaults to the repository's `runtime` directory; the existing `ByzantineSdkSourceRoot` default remains `runtime/sdk/src`. These properties can select a separately reviewed source tree. The project fails if a required source is absent; it does not replace production implementations.

The additional links compile the actual Garrison recruitment offer, Units equipment matcher, SDK recruitment Bill/CanRecruit/Query and SDK scratch-cost adapter. The cases distinguish raw stockpile pitch 7 from refined pitch 8, preserve 350 gold and the other seven offers, reject insufficient/wrong/extra payment, and check scratch restoration on success and exception. Controlled external stock and native query/purchase boundaries supply observations and scalar callback results; billing and matcher logic are not duplicated. The panel label change requires its production build and visual verification separately.

Both allocation loops remain managed 10,000-call checks at fixed capacity. This suite does not accept native stockpile debit, R3 delivery, real purchase recovery, native layout, plugin startup, UI, installation or fee policy. A preserved private baseline/candidate run established the five old resource-identity failures and all 31 candidate passes. After source admission in `d8f486776f4989c86edfbfa33e4e3038509f161c`, the portable maintained project was built and run on 2026-10-19 with `PitchContractChecks=true` and its default source roots: both commands returned zero and all 31 named cases passed. This is the maintained project's own execution evidence. SourceLink remains first-postbuild evidence without a before-Csc consumed-byte claim; in-game/frame performance remains unmeasured.

## Optional inbound receipt observer checks

This separate mode defaults to false and cannot be combined with
`PitchContractChecks=true`. From the repository root, run:

```powershell
dotnet run --project runtime/garrison/checks/GarrisonChecks.csproj --configuration Release -p:ReceiptObserverChecks=true
```

It links the actual maintained Garrison identity store, recruitment consumer and
provider, and the actual SDK recruitment receipt/cost sources. The four existing
publisher cases remain in Pitch mode; two additional cases are compiled only in
Receipt mode. They bind actual OnReserved to check that a throwing diagnostic sink
cannot interrupt committed identity publication or the next observer, and that a
refused Medium consumption propagates before identity publication or notification.
The receipt host supplies controlled logging and a false-only Medium leaf. It does
not model successful consumption, stock accounting, native purchase, compensation,
startup, later native conversion or game identity qualification.

Current source expectations are 43 default cases, 41 Pitch cases, or six separate
Receipt cases. This portable integration has not yet been built or run; the dated
qualification results below remain historical. The receipt runner returns failure
when a selected case fails; its success condition does not depend on a fixed count.

## Receipt ownership and current verification scope

The four receipt cases call the actual GarrisonRecruitmentEvents.Publish method. They check scalar values and subscription order, mutation by an earlier observer, retained payload/dictionary aliases across observers after publication, and a mutating observer that throws. The optional fixture error sink records that deliberate exception and is restored in finally; unexpected logging still throws by default.

Production receipt fields, properties and event signatures are unchanged. Notification now supplies an independent mutable receipt and GoodsPaid dictionary to each observer, so editing or retaining one no longer changes another observer's evidence. This deliberately changes the old shared-mutation behavior; unknown external consumers may have depended on it. Intended purchase decisions need a separately qualified prepayment decision API. Production notification remains synchronous under GameSimulationAPI.SyncRoot after verified payment/reservation, while native conversion can remain pending; it is neither a veto/refund nor a settled-unit or UI notification.

On 2026-11-12 the focused physical-source qualification ran the twelve Pitch cases and these four receipt cases: the original publisher produced thirteen passes and the three expected receipt failures; the isolated-payload candidate produced sixteen passes and no failures, with unchanged public shape. That focused qualification did not include the maintained nineteen-case placement suite. The dated 2026-10-19 thirty-one-case evidence above remains historical.

The maintained physical GarrisonChecks project was then built and run in both modes on 2026-11-12: default passed all 19 cases, and Pitch passed all 35 cases. Both builds and runs returned zero; both builds reported zero warnings and errors. The original nineteen assertions remained unchanged. In each mode, the two warmed 10,000-call allocation observations were still zero bytes.

Actual Csc captures joined the emitted and executed managed-test DLLs to 8 default /15 Pitch physical manual sources, two generated sources per mode, 164 references and no resources. Before/after hashes matched for 188 default /195 Pitch unique compiler-input files; intermediate and final DLL bytes matched, and each run revalidated its exact prior build, captures and artifacts. The default test DLL is 49,152 bytes, SHA-256 `066135e2816efa0f2b2ea8a3fa39ec957f317df69681b604b093a1687f8dcbaf`; the Pitch test DLL is 85,504 bytes, SHA-256 `fd2d4a6f596160533cf1665eb2c1caf35fec02db9aea2a4ebf66d628102ad813`. Retained qualification receipts are named `garrison-maintained-{default-build,default-run,pitch-build,pitch-run}-20261112`; the reviewed guard was `0180166a37a23f7c2352695751f4d0c0550762ff80bac7459a2a7371127e2e19`.

These are source-level managed-boundary results from the captured working-tree inputs. They are not a production plugin or a committed-export/net481 build. Native purchase, identity/admission/save behavior, GUI, active diagnostics, installation, visual and audio acceptance remain separate open gates.

## Ruins V1 history codec regressions

Five codec cases originally extended the default suite to 24 cases, or 40 with the
existing optional Pitch cases. The Garrison extension and prior-owner regression now bring the source expectation to 43. They exercise the linked production store through
legacy V1 records, 4,001 accumulated identities, invalid-load state preservation,
invalid/idempotent additions and the declared 8 MiB record boundary. The boundary
input is one constructed wire blob passed to Load; it does not perform a million
production Add calls. No dictionary fields or copied production codec are used.

The six-step managed run completed in 13.14 seconds: baseline 22/24, candidate 24/24.
Only baseline RuinsCodec.HistoryBeyondLiveBuildingLimit and RuinsCodec.ByteBudgetBoundary failed.
Both builds had zero warnings/errors and matched 11 PDB documents plus CodeView identity.
Both original 10,000-call allocation observations stayed zero; optional Pitch 40 remains unrun.
Original assertions and historical evidence remain; native/plugin/protected-archive acceptance is separate.

The candidate retains the V1 magic, version and ID/variant meanings. It admits
1,048,574 fixed rows (8,388,604 bytes) within 8 MiB. Older readers still reject
histories above 4,000; unsupported larger records are refused without trimming.
Malformed loads preserve previous in-memory state. This does not prove previous
archive preservation, safe native pre-effect capacity, installed behavior or a
complete issue68 fix. Direct SE handler exceptions do not supply a save veto;
protected versioned enrollment and native save ownership need separate migration
and qualification before any production cutover.
## Garrison V1/V2 history codec regressions

Eighteen default-only cases compile the actual GarrisonIdentityStore alongside the
retained Ruins store. They cover 4,001 buildings, 100,001 recruited units, the old
largest readable V2 record, exact UTF8 keys/origins and encoder fallback, malformed
load preservation, and mixed-row 8 MiB capacity. Synthetic wire inputs exercise
Load/Save directly; no private collection injection or multi-million Add loop is used.
V1 loading reserves four extra bytes for its next V2 unit-count header.

The combined twelve-step Garrison/Units qualification on 2026-11-26 took 36.719
seconds at 243,941,376-byte peak Job commit. Garrison baseline passed 38/42, failing
only Building4001RoundTrip, Unit100001RoundTrip, ExactV2ByteBudgetCountsBothRowKinds
and LegacyV1PromotionRetainsHeaderDebt; candidate passed 42/42. Units baseline
passed all sixteen original checks and three of five new checks; candidate passed
21/21. All four builds had zero warnings/errors. Both original 10,000-call allocation
observations remained zero. Independent compiler/PDB joins are not claimed for this
run, optional Pitch remains unrun, and these results imply no game/FPS improvement.

The unchanged V2 writer/V1+V2 reader fields use one 8 MiB inner-state budget. Add
now refuses a new over-budget identity before store mutation; identical retries
remain legal at capacity. Load validates privately before replacing live collections.
Existing readable V1/V2 inputs remain supported, but older readers still reject
more than 4,000 buildings or 100,000 units. No history is pruned. These are store
semantics, not native pre-effect admission or an outer archive veto: the direct SE
callback can continue after a consumer error. Protected registration, bounded
legacy/chunk migration, full-plugin/native/archive acceptance and installation
remain separate gates. Issue #68 remains open.

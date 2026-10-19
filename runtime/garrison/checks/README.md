These managed checks compile the actual Garrison placement, capture and carrier-storage sources together with the actual GameMapperAPI source. HostBindings supplies the external managed boundaries; no production method or SDK implementation is copied.

From the repository root, run:

```powershell
dotnet run --project runtime/garrison/checks/GarrisonChecks.csproj --configuration Release
```

The project requires a .NET 9 SDK and defaults ByzantineSdkSourceRoot to runtime/sdk/src. Set that MSBuild property explicitly when the maintained SDK sources are elsewhere. The project reports a missing Api/GameMapperAPI.cs instead of substituting an implementation.

A passing run prints all 19 named cases and returns zero. The cases cover fresh placement admission, callback and click ownership, capture completion and expiry, carrier keys and sprite/flatten values, and two warmed allocation loops. Each allocation loop measures 10,000 actual calls after warmup with fixed dictionary capacity; these counters measure the managed host and are not an in-game benchmark.

The fixture uses synchronous event delivery, controlled editor callbacks and queries, and pinned local records. Those records do not assert native ABI layout. Rendering and detour calls throw. Native callbacks, R3 delivery, rendering, game startup, frame timing and gameplay require separate verification. The production net481 build and complete emitted metadata/body review are separate from this suite.

## Optional stockpile-pitch contract checks

The default `PitchContractChecks=false` keeps the original 19-case placement/capture/carrier suite. To include twelve recruitment/payment checks, run from the repository root:

```powershell
dotnet run --project runtime/garrison/checks/GarrisonChecks.csproj --configuration Release -p:PitchContractChecks=true
```

This mode runs all 31 cases with the same assertions and returns zero only when every case passes. `PitchProductionRoot` defaults to the repository's `runtime` directory; the existing `ByzantineSdkSourceRoot` default remains `runtime/sdk/src`. These properties can select a separately reviewed source tree. The project fails if a required source is absent; it does not replace production implementations.

The additional links compile the actual Garrison recruitment offer, Units equipment matcher, SDK recruitment Bill/CanRecruit/Query and SDK scratch-cost adapter. The cases distinguish raw stockpile pitch 7 from refined pitch 8, preserve 350 gold and the other seven offers, reject insufficient/wrong/extra payment, and check scratch restoration on success and exception. Controlled external stock and native query/purchase boundaries supply observations and scalar callback results; billing and matcher logic are not duplicated. The panel label change requires its production build and visual verification separately.

Both allocation loops remain managed 10,000-call checks at fixed capacity. This suite does not accept native stockpile debit, R3 delivery, real purchase recovery, native layout, plugin startup, UI, installation or fee policy. A preserved private baseline/candidate run established the five old resource-identity failures and all 31 candidate passes. After source admission in `d8f486776f4989c86edfbfa33e4e3038509f161c`, the portable maintained project was built and run on 2026-10-19 with `PitchContractChecks=true` and its default source roots: both commands returned zero and all 31 named cases passed. This is the maintained project's own execution evidence. SourceLink remains first-postbuild evidence without a before-Csc consumed-byte claim; in-game/frame performance remains unmeasured.

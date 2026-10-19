These managed checks compile the actual Garrison placement, capture and carrier-storage sources together with the actual GameMapperAPI source. HostBindings supplies the external managed boundaries; no production method or SDK implementation is copied.

From the repository root, run:

```powershell
dotnet run --project runtime/garrison/checks/GarrisonChecks.csproj --configuration Release
```

The project requires a .NET 9 SDK and defaults ByzantineSdkSourceRoot to runtime/sdk/src. Set that MSBuild property explicitly when the maintained SDK sources are elsewhere. The project reports a missing Api/GameMapperAPI.cs instead of substituting an implementation.

A passing run prints all 19 named cases and returns zero. The cases cover fresh placement admission, callback and click ownership, capture completion and expiry, carrier keys and sprite/flatten values, and two warmed allocation loops. Each allocation loop measures 10,000 actual calls after warmup with fixed dictionary capacity; these counters measure the managed host and are not an in-game benchmark.

The fixture uses synchronous event delivery, controlled editor callbacks and queries, and pinned local records. Those records do not assert native ABI layout. Rendering and detour calls throw. Native callbacks, R3 delivery, rendering, game startup, frame timing and gameplay require separate verification. The production net481 build and complete emitted metadata/body review are separate from this suite.

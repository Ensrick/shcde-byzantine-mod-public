# Medium shared-storage controller checks

Offline checks for ByzantineArmorerUI's shared mode (stage B2b of
[SHARED_STORAGE_DUAL_PATH.md](../armorer-ui/SHARED_STORAGE_DUAL_PATH.md)). They compile the production
`MediumSharedStore`, `MediumState`, `MediumArchive`, `MediumOwnerPolicy` and `SharedStoreContracts`
sources unchanged and run them against an APIShared pair with NativeStorage (develop d2c9e9f, 0.76.0).
The assembly is named `APISharedTests`, APIShared's friend-test identity, so it can drive APIShared's real
internal engines:

- `NativeStorageState` (rows, ledger, occupancy, `Reconcile` loss maintenance, `TryImport`),
- `NativeStorageExchangeEngine` (single-store exchange with its retained-receipt probe, batch exchange
  with the signed gold delta) and `NativeStorageBatch`,
- `VersionedSaveDataRegistry` with the production record registration and LegacyReader, the critical
  participant (`RequiresNativeStorage`), the joined NativeStorage critical source, an ordinary
  `RequireAtomicWrite` owner, the critical writer frame and `VersionedSaveRecordCodec`,
- `MissionLifecycleState` for the current mission.

Doubled (Boundary.cs, Records.cs): Armory probes (slot, GlobalId, owner, native occupancy), eight gold
cells, the engine monitor object and the Script Extender transport. `IMediumStorageApi` is implemented
over the real engines in the order `NativeStorageRuntime` uses them; the production adapter
(`ApiSharedMediumStorage`) and `MediumSharedBoot` registration, native hooks, startup admission and the
game are not exercised here.

Cases: legacy -> shared -> legacy byte-equal (export, import, deposits, recruitment debit, trades against
a private twin, protected save, downgrade restore, flag-off passive, protected reload); new world;
destroyed and captured Armories; failed export stays passive (the real critical writer then refuses the
save); an unprotected shared record is not trusted; exact retry returns AlreadyApplied; checkpoint
refusals; the envelope reader against APIShared's codec.

Build and run with the machine .NET 9 SDK, child-only environment, one process at a time:

    dotnet build MediumControllerChecks.csproj -c Release -p:ApiSharedDir=<APIShared NativeStorage pair>
    dotnet bin/Release/net9.0/APISharedTests.dll

`runtime/economy/armorer-ui/stage.py --apishared-dir <pair>` builds and runs it from the staged commit.

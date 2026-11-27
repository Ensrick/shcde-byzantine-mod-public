# identity-checks: APIShared exact troop identities route (Units 0.1.77.2, Preview 0.1.18.3)

```text
dotnet build IdentityChecks.csproj -c Release
bin/Release/net481/IdentityChecks.exe --old <APIShared 0.73.4 DLL> --new <APIShared develop DLL> \
    --units <built ByzantineUnits 0.1.77.2 DLL> --game "<game folder>"
```

Compiles `../ApiSharedUnitIdentities.cs` as shipped. Reads the game folder only for reference assemblies; no Unity
call, no game write.

1. Binding, one child process per APIShared DLL: 0.73.4 refuses (no `ModApiClient.UnitIdentities`); develop binds
   every member for both owners; the ready callback, called off the captured "Unity" context, posts exactly one
   registration, which then runs the real `ApiShared.ForMod -> UnitIdentities -> TryRegisterVariant` path
   (APIShared refuses offline, outside its Unity thread; the refusal stays inside the route) and `TryMark` on an
   unregistered variant returns false.
2. The ten variant IDs pass APIShared's own `UnitIdentityRegistry.ValidText` and register once each in a fresh
   registry; a duplicate is refused; the Units IDs equal `UnitCatalog.Variants` mapped through the built DLL's
   `UnitPlacement.SharedVariantId`.
3. `SharedIdentityPublisher` with fakes: idle tick, new marks and multiplayer skip, readiness wait, 16-per-tick
   pacing, variant/global per mark, engine lock held, refusals counted, unload cancel, restart on a new load,
   multiplayer stop noted once, units gone before their mark skipped, and the 0.5 ms per-tick budget.
4. Cost: APIShared's real registry `Mark` at growing mark counts, the idle tick and the reflection call shape.

Result 2026-11-27 (develop `d2c9e9f` built as 0.76.0, installed 0.73.4): `checks-output.txt`, 21/21 PASS.

# Vanguard ammunition core (source only)

`VanguardAmmoLedger.cs` implements the count and identity rules in
`AMMO_DEPOT_ROUTE.md`. It is **not compiled into ByzantineUnits**, connected to
the Script Extender, or installed. Every exact Vanguard starts with zero
javelins, can receive up to three at a verified same-owner Munitions Depot,
and can hold fire without losing rounds. One confirmed javelin projectile
global ID spends one round, even if that projectile misses. Duplicate spawn
callbacks cannot spend another round while that projectile is active. Saved
receipts preserve the original shooter global ID when a unit-array slot is
recycled while a projectile flies. A verified `OnProjectileDelete(Pre)` witness
may be passed to `RemoveProjectile` only from `OnProjectileDelete(Post)` after
native deletion completes. This prunes old receipts in long matches; Post by
itself supplies only a slot ID and cannot prove which projectile was deleted.

The adapter must read a live unit and projectile under `EngineInterface.threadLock`.
It must verify the Vanguard's saved exact-global-ID tag, current global ID,
Skirmisher carrier, alive state and owner before constructing `UnitWitness`.
For `AccountPostSpawn`, it must capture the source global ID before native
spawn and then verify a successful Post spawn against the live projectile's
global ID, source unit slot, source owner and actual javelin type. The Script
Extender exposes `ProjectileR3EventHooks.OnProjectileSpawn`,
`GameProjectile.r_GlobalId`, `r_SourceUnitId` and `r_PlayerSourceId`, but the
return-value-to-projectile mapping and which javelin enum the native
Skirmisher emits still require a live trace. Offline disassembly suggests
Post `ReturnValue` is a projectile slot, normal allocation uses slots at least
25, `r_GlobalId` lies at projectile offset `0x44`, and one branch emits type
`0x26` (`BedouinLance`); these observations are not a live contract. The
adapter must not infer a javelin merely from an attack animation or accept a
reused source slot.

For refill, the adapter must establish an exact saved Depot identity and
same-owner arrival; a boolean supplied without those engine checks is not
proof. After loading, ammo methods fail closed until the owning plugin has
restored its exact unit tags and passes the complete live Vanguard inventory
to `ReconcileLoaded`. That step prunes dead records and rebinds surviving
global identities to current unit slots. A newly tagged exact Vanguard not in
the saved ledger starts with zero ammunition. The adapter must then pass the
complete verified live javelin projectile inventory to `ReconcileLoadedProjectiles`;
only matching saved in-flight receipts survive. Both stages must finish before
ammo or damage attribution is enabled. A map unload calls `Clear`.

This class does not control the Skirmisher's native 400-tick cooldown, cancel
no-ammo Pre spawns, choose the 0/1/2/3-javelin art kit, implement the Depot
building or AI return-to-post orders. Those need separate live evidence and
integration before this feature can be activated. An unexpected Post spawn
while empty or held is reported by `AccountResult`, but the projectile has
already spawned; the adapter must enforce the no-throw condition earlier.

Offline verification, without touching the game:

```powershell
dotnet build runtime/vanguard/VanguardAmmoCandidate.csproj -c Release
dotnet run --project runtime/vanguard/checks/VanguardAmmoChecks.csproj -c Release
```

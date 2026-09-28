# Vanguard live-slice probe

`VanguardLiveSliceProbe.cs` is a compile-checked, opt-in **read-only** BepInEx
diagnostic. It does not enforce ammunition. Its config
switch defaults to `false`. When deliberately built and enabled in a matching
single-player game, it logs only units that the owning ByzantineUnits plugin
identifies as saved exact `byzantine:vanguard` tags. It records Skirmisher AI
state changes and projectile Pre/Post events, including the native cooldown,
source global ID, native return slot, projectile global ID, owner and type. It
never writes a unit, projectile, event argument, save entry or native detour.
Stock Skirmishers and mixed groups keep their ordinary behavior.

The 0.1.0 DLL is currently installed in the game plugin root with the trace
enabled for the author's next Vanguard test. A windowless startup check on
2026-09-27 confirmed its guarded Skirmisher body/vtable check and read-only
subscriptions initialized. No unit was placed in that check, so the
projectile/cooldown ordering still needs a normal playtest.

`install_probe.ps1 -EnableTrace` builds the DLL, copies it to the root of
`BepInEx/plugins`, enables `[Diagnostic] Enabled = true` and preserves an
older DLL/config if present. It never launches the game. The next manual test
is to launch normally and place one Vanguard through the Byzantine editor
button and one ordinary
Skirmisher through the stock tile; then let both acquire a target and throw.
Only the tagged Vanguard should produce `Vanguard create`, `Vanguard state`,
and `Vanguard spawn Pre/Post` log lines. A paid Garrison Vanguard may instead
first appear as `Vanguard transition Post`. The Post line must report a stable
source global ID and `exactJavelin=True` with a nonzero projectile global ID.
The create/transition notification can precede tagging, so the first later
state or projectile event can be the first exact-tag evidence. This is a
diagnostic test; the units retain native unlimited Skirmisher throws.

Build without installing or launching the game:

```powershell
dotnet build runtime/vanguard/live-slice/VanguardLiveSliceProbe.csproj -c Release
```

The candidate binds the currently installed private `UnitPlacement.TryReadTag`
method only after checking its exact signature, `UnitVariant.Key`, the live
Skirmisher carrier, alive state, owner and global ID under
`EngineInterface.threadLock`. This is a diagnostic bridge, **not a public
identity ABI**. The installed ByzantineUnits DLL reports 0.1.23 while the
repository source reports 0.1.26, and neither publishes an exact-tag resolver
for another plugin. The probe fails closed if the private ABI differs.

The probe also verifies the currently installed `CrusaderDE.dll` Skirmisher
update function before subscribing: its RVA is `0x178350`, length `0x2236`,
SHA-256 is
`444E03D05172FEE00BCEB2D5A6E857604B09AECE689EAA69E5DBEF33C4A32E33`,
and entry 82 of the unit update table at RVA `0x321CB0` points to module
base + `0x178350`. The installed DLL's complete SHA-256 is
`FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`.
The first 24 function bytes are
`48895C241855565741544155415641574883EC504C630559`. These values were
checked offline on the installed binary; a new game build requires a new audit.
The diagnostic checks the function hash and live vtable pointer at runtime.
A future native detour must additionally check the full on-disk DLL hash,
unmodified entry bytes, a nonzero current-context unit address, and the
interop field layout before creating a hook. A mismatched guard must leave
the native function untouched.

## Why finite ammunition is still gated

The existing `VanguardAmmoLedger` has correct source-only transitions for zero
on spawn, a three-round refill, hold fire, confirmed Post-spawn spending,
projectile receipts and save/load reconciliation. A boolean `DepotWitness`
cannot be fabricated for a diagnostic refill: there is no saved, exact
Munitions Depot identity or same-owner arrival check. This probe therefore has
no refill command.

The extender's `UnitFunctionsVTable.BedouinSkirmisherUpdate` declaration is
`delegate* unmanaged[Cdecl]<long>` and points to the audited entry above. The
native update reads the current unit slot from
`GameGlobalsManager.CurrentContextUnitIdVA`; the extender exposes that value
through `GameUnitManagerAPI.GetCurrentContextUnitId()`. A future guarded entry
detour could resolve `(slot, global ID, owner, exact Vanguard tag)` and set
`GameUnit.N00000206` positive **before** calling the native update when ammo is
zero or hold fire is set. It must always call the original once, preserve its
`long` return value, and leave ordinary Skirmishers untouched. The lock order,
context-slot timing and hook composition with the extender still need a live
read-only trace. A positive cooldown does not prove it can stop a unit already
in throw state 6; the release path may ignore it. Projectile Pre cancellation
would only be a final guard and can leave a visible empty throw. Neither
write is enabled here.

Before enforcing rounds, the owner needs a supported exact-tag API; save and
load callbacks ordered after the tag owner restores identities; an exact
Depot witness for refill; and an entry-hook trace proving cooldown and
projectile event order for armed, empty, held and interrupted throws. Then the
adapter can register each exact spawn at zero, reconcile complete live unit
and projectile inventories after load, hold the cooldown positive at the
native update entry, and call `AccountPostSpawn` only for a verified live
`BedouinLance` whose source global ID was captured in Pre. Test 0/1/2/3
rounds, source-slot reuse, save/load mid-flight, and ordinary Skirmishers
before activating the feature.

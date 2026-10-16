# Exact-attacker outgoing projectile damage (source-only candidate)

**2026-10-02 implementation:** the historical exceptions below are superseded
by the approved [roster balance runtime](../roster-balance/README.md). Sentinel
uses the 75% general-damage fallback with Crossbow/Heavy Camel bonuses only;
Border Rider uses 75% bow damage; Vanguard uses 120% javelin damage for all
targets. Native ammunition remains until a depot/ammo route exists. Both
ground/unit-target bow projectiles and native entry-hook hit IDs are used.

`ExactAttackerProjectileRuntime.cs` and `ExactProjectileRules.cs` are source files for an
owning Byzantine plugin to compile. `ExactProjectileCandidate.csproj` checks compatibility
with the installed Script Extender but does not install a plugin. Nothing in this folder
is wired into the game yet. Do not use a carrier-wide arrow or javelin table setter:
that would change stock Archers, Horse Archers or Skirmishers.

## Native/Script Extender evidence

The installed `CrusaderDE.dll` SHA-256 is
`FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`.
In its `c_game_projectile_spawn` at RVA `0x9B2B0`, RVA `0x9BA14` returns the
allocated projectile slot in EAX (`mov eax, ebx`). The current Script Extender's
`BulkProjectileDetours.cs` passes that native result to `OnProjectileSpawn` Post
as `ReturnValue`. At RVA `0x9B742`, the native function writes the shooter's unit
slot to projectile+`0xB6`. For ordinary projectile slots 25 and above, RVA
`0x9B6EF` writes a monotonically incremented projectile global ID to +`0x44`;
the lower reserved slots receive zero. The candidate refuses zero global IDs.
The extender's projectile damage event exposes `AttackingUnitId`, `ProjectileId`
and writable final `Damage` before health is subtracted.

At spawn Post, the candidate first clears any receipt for that slot. It then
accepts only a live unit whose saved exact tag matches both its native carrier
and **current unit global ID**, and a projectile whose slot, global ID, source
slot and type match the native object. At damage Pre it checks the saved
projectile global ID against the live projectile again, as well as event and
native source slots and type. The shooter may have died or had its unit slot
recycled; the spawn-time global ID remains the source identity. If the same
shooter still exists, its exact tag is rechecked. An ordinary projectile spawn,
native projectile deletion, or map/load/save transition removes receipts.
Only slots 1–5999 can be recorded, so missed delete callbacks cannot grow the
map beyond native projectile capacity. An unverified delete clears its slot
conservatively and increments `UnverifiedDeletes` for QA.

## Targets and composition

The first-playtest factors mirror `runtime/BYZANTINE_BALANCE_CANDIDATE.md`:

| Exact shooter | Projectile | Defender carrier | Multiplier on final live hit |
| --- | --- | --- | ---: |
| Sentinel (Archer) | ArcherArrow | Crossbowman | 5/2 |
| Sentinel | ArcherArrow | Arabian Horse Archer | 8/5 |
| Sentinel | ArcherArrow | Maceman | 7/5 |
| Sentinel | ArcherArrow | Camel Lancer | 32/25 |
| Sentinel | ArcherArrow | Heavy Camel | 14/5 |
| Vanguard (Bedouin Skirmisher) | BedouinLance | Arabian Horse Archer or Camel Lancer | 3/2 |
| Vanguard | BedouinLance | Heavy Camel or Knight/Cataphract carrier | 6 |
| Border Rider (Horse Archer) | ArcherArrow | all | unchanged |

Every other defender remains at native damage. `OnUnitTakeProjectileDamageEx`
contains damage after the native row, owner modifier and projectile special
cases. Multiplying that event value composes with a Tweaker ranged multiplier
in either subscriber order, with possible one-point integer-rounding
differences. The live arrow/javelin row must also be positive; an immune row
cannot be turned into a damaging one. This candidate does not change bow
cadence or missile art. The Border Rider is tracked under its own exact tag but
has no damage exception yet.

## Integration contract

The owner must pass a `resolveExact(slot, expectedGlobal)` callback that returns
only its own saved exact tag. For the Units plugin, call
`UnitPlacement.TryReadTag(slot, out global, out variant, ...)`, compare `global`
with `expectedGlobal`, then return `variant.Key`; for the preview Border Rider,
call `BorderRiderPlacement.ReadIdentity(slot, out global, out tagged)` and return
`byzantine:border_rider` only when `tagged && global == expectedGlobal`. Those
methods already check the live carrier and saved identity. Do not infer a tag
from `r_UnitChimp` alone. Install once per owning plugin, pass a `canMutate`
callback, and dispose the subscription on plugin teardown. The runtime itself
refuses multiplayer. If both plugins compile a copy, each resolver must claim
only its own units.

The Vanguard bonus has an additional **required** callback:
`verifyVanguardAmmoReceipt(projectileSlot, projectileGlobal, sourceSlot,
sourceGlobal, sourceOwner)`. It runs at impact to avoid spawn-observer ordering
issues. Build a `ProjectileWitness` from the verified live projectile and call
`VanguardAmmoLedger.TryResolveProjectile`; return true only when it finds an
`AccountPostSpawn == Accepted` receipt whose returned `SourceGlobal` and
`SourceOwner` equal the callback values. The owner is read from the projectile's
native `r_PlayerSourceId` and must be checked against the ledger's receipt.
If this callback is absent or rejects the shot, the Vanguard receives **no**
bonus, even if the unit has an exact Vanguard tag. This prevents a depleted or
hold-fire Vanguard's unintended native Skirmisher throw from receiving bonus
damage. The ammo ledger must retain accepted in-flight receipts through the
damage event and remove them after native projectile deletion. Resolve the
projectile global ID after loading a save according to the ledger's
reconciliation rules; the outgoing-damage candidate itself clears its own
receipts on load, so arrows already in flight in a loaded save keep native
damage.

## Verification and current limits

Run `dotnet build runtime/stats/ExactProjectileCandidate.csproj -c Release`
and `dotnet run --project runtime/stats/projectile-checks/ExactProjectileChecks.csproj -c Release`.
The checks cover global-ID and source-slot mismatches, projectile slot reuse,
deletion, map clearing, native capacity, all exception factors, and overflow.
These are source/pure checks; they do not prove in-game event order or damage.

Before deployment, integrate with the exact placement and ammo-ledger owners,
then inspect spawn/adjusted-hit/unverified-delete counters in a single-player
game. Verify one Sentinel arrow per listed defender and compare to a stock
Archer under the same Tweaker config; test a Vanguard with ammo, empty ammo and
hold fire, including a shooter that dies before its missile lands. Confirm a
stock Archer, Horse Archer and Skirmisher retain their original damage. Native
ground-target Skirmisher projectile type `0x27`, flaming arrows, and in-flight
projectiles loaded from a save receive no custom bonus. Do not deploy on an
unverified game build: the field offsets and RVAs above are specific to the
hashed DLL and current extender.

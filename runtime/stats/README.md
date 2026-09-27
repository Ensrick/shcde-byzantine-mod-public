# Exact Byzantine stats: source-only candidate

This directory holds a **compile-checked, uninstalled candidate** for per-unit
combat stats. `runtime/shared/ExactUnitStatsRuntime.cs` is not included in either
plugin project and no plugin bootstrap calls it yet. The Imperial Garrison's
eight provisional gold prices are separately installed in its structure add-on;
that does not activate the health, speed, damage or armour values here.

## Boundary

The runtime accepts a key only from the owning plugin's saved, exact-global-ID
identity route. It rechecks live global ID, carrier type and alive state under
`EngineInterface.threadLock` on each application. It never calls any
`SetDefaultHealth`, `SetDefaultSpeed`, `SetMeleeDamageFromTo`,
`SetRanged*DamageTo`, gold setter, or other native carrier-table mutator. It
refuses multiplayer sessions. A normal Pikeman, Archer, Knight, Horse Archer,
Swordsman, Skirmisher, Healer or Fire Thrower cannot acquire a profile merely
because it shares a carrier type or sprite sheet.

HP is scaled once from the live configured carrier maximum using the proposal's
normal-game ratio; existing wounds retain their fraction. A separate versioned
save record prevents that ratio from applying twice after save/load. If a record
is missing but a unit's maximum already differs from the live carrier default,
the runtime leaves its HP untouched. A paid Garrison peasant reservation is
tagged before conversion but cannot receive a profile until it becomes the
expected carrier. Movement uses an exact-instance delay on the native moving
states, preserving the live carrier speed and terrain contribution. This is an
integer-tier prototype, not a proven fractional speed adjustment.

For melee, the candidate changes only a verified active melee hit whose Pre
argument is zero (the native/default matrix path). It resolves the live carrier
row against the actual defender and scales that row by the profile's light or
heavy ratio. A positive explicit argument is left alone. This avoids a second
managed pre-dispatch detour that could bypass the Ranger's existing incoming
melee handling. It also means a Tweaker global multiplier that runs *before*
this observer and turns zero into positive damage can suppress this exact-unit
melee adjustment. Hook order and the native melee AI-state predicate still need
live evidence before this feature is enabled. The projectile Pre hook handles
only native Archer Arrow and Crossbow Bolt hits on exact tagged victims; it
scales the already computed positive damage, so Tweaker's global multiplication
composes regardless of subscriber order (up to integer rounding).

## Activation after the editor/Garrison baseline is approved

Both plugins must explicitly compile the shared source (`../shared/ExactUnitStatsRuntime.cs`
relative to their project directories). Each assembly gets its own internal
copy and its own distinct save key. Construct only after that plugin's identity
route has installed, then install and dispose the stats runtime with the plugin.
The resolver must verify the exact live tag, and return `null` for every other
unit:

```csharp
// ByzantinePreview owns only these two tags. ReadIdentity verifies global ID and carrier.
string ResolvePreview(int id)
{
    if (hoplites != null) {
        hoplites.ReadIdentity(id, out _, out bool exact);
        if (exact) return "byzantine:hoplite";
    }
    if (borderRiders != null) {
        borderRiders.ReadIdentity(id, out _, out bool exact);
        if (exact) return "byzantine:border_rider";
    }
    return null;
}
// new ExactUnitStatsRuntime(log, ResolvePreview, () => true,
//     "ByzantinePreview.ExactStats", hp:true, speed:true,
//     melee:true, arrowsAndBolts:true).Install();

// ByzantineUnits owns the six other identities, including three Varangian loadouts.
string ResolveUnits(int id)
{
    if (placement == null || !placement.TryReadTag(id, out _, out UnitVariant variant,
        out _, out _)) return null;
    return variant.Key + (variant.Loadout == null ? "" : ":" + variant.Loadout);
}
// new ExactUnitStatsRuntime(log, ResolveUnits, () => placement != null,
//     "ByzantineUnits.ExactStats", hp:true, speed:true,
//     melee:true, arrowsAndBolts:true).Install();
```

These are integration examples, **not** current plugin code. The first live
version should allow each feature to be disabled independently, start with HP
and arrow/bolt resistance, and use development logging/counters for the first
few exact hits. In particular, keep melee off with a non-1 Tweaker multiplier
until hook-order compatibility is established. The proposed movement tier
leaves Hoplite at the Pikeman's 2 and Border Rider at Horse Archer's 1; their
requested in-between/faster speeds still need measured timing work.

## Offline check and in-game QA gate

Run `dotnet build runtime/stats/ExactStatsCandidate.csproj -c Release`. This
compiles the exact source against this machine's installed game and Script
Extender without installing or launching anything. The candidate was compiled
successfully on 2026-09-26 with zero warnings/errors.

Before activating, test ordinary carrier controls beside all eight exact units
and three Varangian loadouts; wounded save/load and map switches; new editor
placement and verified paid Garrison transition; melee versus light and heavy
targets with Tweaker damage multiplier 1 and non-1; arrow and crossbow bolt
hits; and movement over equal flat distances. Compare measured hits/travel time
to `runtime/BYZANTINE_BALANCE_CANDIDATE.md` and inspect the candidate's
`HealthApplications`, `MovementAdjustments`, `DefaultMeleeAdjustments`,
`ArrowResistanceHits`, and `BoltResistanceHits`. Confirm that every ordinary
carrier remains at its previously configured stats.

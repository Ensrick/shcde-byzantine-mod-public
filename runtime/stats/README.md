# Exact Byzantine stats: Hoplite installed, remaining candidates staged

**2026-10-01:** the [separate Hoplite balance plugin](../hoplite-balance/README.md)
now compiles this shared runtime and is installed/enabled for exact Hoplites:
20,000 HP, full live Spearman melee, 1,100/1,450 arrow/bolt damage taken and a
separate ordinary-walking 3/2 cadence trial. Its saved identity comes from
ByzantinePreview without modifying that plugin or the parallel ladder work.
Offline runtime/matrix checks passed; activation and live playtest remain for
the user's next game start. Vanguard also has its separate installed slice.

This directory retains the **compile-checked candidates** for other units.
`runtime/shared/ExactUnitStatsRuntime.cs` is not included directly in Preview or
ByzantineUnits; the standalone balance plugins own their respective copies.
The Imperial Garrison's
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
argument is zero (the native/default matrix path). The Hoplite resolves the
**live Spearman attacker row against the actual defender**, rather than using
the Pikeman carrier row or a light/heavy approximation. This matters against
Arab Slingers (30 versus the Pikeman's 40) and Trebuchets (6 versus 12) in the
current local matrix. Other profiles retain their proposed carrier-row ratios.
A positive explicit argument is left alone. This avoids a second managed
pre-dispatch detour that could bypass the Ranger's existing incoming melee
handling. It also means a Tweaker global multiplier that runs *before* this
observer and turns zero into positive damage can suppress the Hoplite's exact
Spearman-row substitution. Hook order and the native melee AI-state predicate
still need live evidence before melee is enabled.

The Hoplite's installed playtest profile is **20,000 HP, 1,100 damage per
arrow, and 1,450 per bolt**. Varangian, Sentinel, Border Rider and Cataphract
profiles also reflect the first-test numbers in
`runtime/BYZANTINE_BALANCE_CANDIDATE.md`. For every exact tagged defender, the
projectile Pre hook divides the already computed positive damage by its
**live carrier arrow or bolt row**, then multiplies by the proposed target.
Thus a configured carrier-row change does not silently alter that target,
while a global ranged multiplier composes on either side of the observer,
within integer rounding. Only Archer Arrow and Crossbow Bolt hits are
handled; a zero native row fails closed.

The source-only melee selector can multiply a **live** donor row. Hoplite uses
the full Spearman row at 1:1; Varangian loadouts scale the Swordsman column;
Cataphract scales the Knight column to 80% with three defender exceptions;
Border Rider has three defender exceptions. The current runtime still has no
exact-attacker arrow bonuses or per-unit bow rate; Sentinel and Border Rider
cannot meet their full ranged brief yet. The saved Cataphract spear/mace kits
share one stat identity and need a separate weapon-specific audio route. Speed
is dependent on the saved HP identity record in this candidate, and movement
remains disabled until the trace and save/load checks pass.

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
leaves Hoplite at the Pikeman's 2 and Border Rider at Horse Archer's 1. The
installed Hoplite plugin therefore uses its own marker-gated 3/2 scheduler
instead of this integer movement code. Its solo/group speed and transitions
still need measured in-game evidence; Border Rider's speed remains pending.

## Offline check and in-game QA gate

Run `dotnet build runtime/stats/ExactStatsCandidate.csproj -c Release`. This
compiles the exact source against this machine's installed game and Script
Extender without installing or launching anything. For the 80-row installed
MeleeDamage CSV check and projectile-ratio cases, run:

```powershell
dotnet run --project runtime/stats/checks/ExactStatsChecks.csproj -c Release -- `
  'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\config\CrusaderDETweaker\DamageMatrices\CrusaderDETweaker_MeleeDamage.csv'
```

Both checks passed on 2026-09-27 without installing or launching the game.

Before activating, test ordinary carrier controls beside all eight exact units
and three Varangian loadouts; wounded save/load and map switches; new editor
placement and verified paid Garrison transition; melee versus light and heavy
targets with Tweaker damage multiplier 1 and non-1; arrow and crossbow bolt
hits; and movement over equal flat distances. Compare measured hits/travel time
to `runtime/BYZANTINE_BALANCE_CANDIDATE.md` and inspect the candidate's
`HealthApplications`, `MovementAdjustments`, `DefaultMeleeAdjustments`,
`ArrowResistanceHits`, and `BoltResistanceHits`. Confirm that every ordinary
carrier remains at its previously configured stats.

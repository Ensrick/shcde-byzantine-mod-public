# Installed exact Byzantine HP and combat

The author approved the revised HP baseline and damage-taken/given matrices on
2026-10-02. [ByzantineRosterBalance](../roster-balance/README.md) is installed
for eight exact identities / ten kits. See its receipt for binaries and the
[full balance document](../BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md) for values.

Hoplite 12,500 / Vanguard 18,000 / Fire Siphoner 16,000 replace the larger
proposed pools. Sentinel is 15,000, Border Rider 14,000, Cataphract 18,000,
Varangians 30,000 and Icon Bearer 25,000. Those are baseline HP; the separate
incoming/outgoing matrices supply protection and counters.

## Ownership and implementation

`../shared/ExactUnitStatsRuntime.cs` contains profiles, the combined melee
policy and HP/movement/defender projectile runtime. The roster compiles it;
Preview and Units remain exact identity/art owners. Their binaries/configs
were not changed. The old Hoplite plugin now owns only its existing 3/2 walk
schedule, while old Vanguard combat is disabled. The roster loads their
original HP save keys and migrates known old maxima once, preserving wounds.
Unknown modified maxima and malformed records do not trigger blind rescaling.

The shared resolver substitutes one donor-attacker/reference-defender melee
cell, then applies the two matrix factors once. Native Crusader Sword/Knight
bonuses do not apply merely because a custom defender shares that carrier.
Explicit positive melee hits are retained. All mutations require a live exact
saved global-ID/carrier match and singleplayer; no native shared table is edited.

`ExactAttackerProjectileRuntime.cs` and `ExactProjectileRules.cs` are now
compiled into the roster: Sentinel/Border Rider use the approved 75% lower-
damage fallback at native cadence; Sentinel only has Crossbow/Heavy Camel
bonuses; Vanguard javelins are 120% native. Spawn receipts protect projectile
identity across shooter death and slot reuse. Native entry-hook hit IDs supply
the frame for Ex damage hooks. Ground-target bow/bolt forms are covered too.
Loaded in-flight shots retain native outgoing damage without a spawn receipt.

## Mechanics and live validation still separate

This combat deployment does not change recruitment gold/goods, medium armour,
Rouncy stables, finite ammo/depot, Icon aura/healing behaviour or the final fire
attack. Existing Icon aura remains; its modifiers compose with resistance.
Icon's Healer carrier needs a separate combat AI route before the assigned melee
profile establishes its intended fighter role. Vanguard retains native ammo;
Fire Siphoner retains its current attack pending the requested later tuning.

The historical files and JSON under this directory remain prototype records;
[the roster](../roster-balance/README.md) is the active numerical source. Native
cadence, narrow duel outcomes, movement and wounded save/load need the author's
in-game checks. A Tweaker/global melee subscriber that turns the zero default
argument positive before this runtime can suppress matrix substitution, so
non-default hook ordering needs separate compatibility validation.

## Offline checks

Build the roster and Hoplite projects. Run `../roster-balance/checks/Checks.csproj`
against the installed native melee CSV, `../hoplite-balance/checks/Checks.csproj`,
and `projectile-checks/ExactProjectileChecks.csproj`. The roster checks cover all
80 native defender rows, approved profiles, ordinary matrix controls, combined
custom combat, actual simulated runtime health/movement/projectiles, legacy
wound migration, map/reuse/multiplayer isolation and reflected identity ABI.
The older `checks/ExactStatsChecks.csproj` includes historical candidate-only
numbers; it is not the validation target for the installed roster.

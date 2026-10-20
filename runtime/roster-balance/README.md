# Revised Byzantine combat profiles

## v0.1.6 source correction: PROPOSED (2026-10-20)

The measured current installation still runs both Vanguard shield variants at
**1.500x Crossbowman pace**. This source candidate targets the author's
Crossbowman pace and default walk through the Skirmisher's native update; it
has not been installed or measured in native travel. P-12 remains open.

`VanguardMovementRuntime` owns one typed Skirmisher entry detour under the
existing Roster lifetime and engine lock. `VanguardMovementController` scopes
the walk byte to one guarded native call, restores its owned byte afterward,
and keeps the native-derived ordinary speed bonus. Identity, alive/carrier,
path, ordinary-bonus and live Crossbowman threshold checks exclude stock units,
special movement and faster edited profiles. Shared profiles/save formats and
the separate Hoplite movement owner are unchanged. Failed detach keeps the
callback owner and original delegate rooted; startup cleanup attempts all owners.

Offline qualification of the reviewed v0.1.5 private bytes passed **320 actual
controller assertions**, with 0 B allocated across 10,000 warmed .NET wrapper
calls (4,120 B positive control). That check uses the actual SDK record layout
and controlled SDK access/native continuation; it does not simulate movement.
Its build retained two MSB3277 transitive framework conflicts. The ordinary full
net481 Roster compile passed with zero warnings/errors. The v0.1.6 successor
changes only the three version declarations from that qualified code.

The exact committed-source v0.1.6 package now builds with zero warnings/errors
and passes static ABI checks against installed SE 2.14.2 and staged SE 2.14.3.
It remains uninstalled. Real hook installation/removal/coexistence, both-shield
same-route travel, faster-edit/stock controls and silent launch of the exact
installed candidate remain required before author testing. Existing held
v0.1.5 packages are unchanged; see the P-12 package record below.
See [P-12](../../docs/issues/unit-speed-20261012/REPORT.md) for the current evidence.

Implements the author's approved 2026-10-02 HP baseline and damage-taken/given
matrices from [the balance proposal](../BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md).
The current [installation receipt](installed.json) records **v0.1.4** on
2026-10-08, including **17,000 Sentinel HP**, matching the current
[profile source](../shared/ExactUnitStatsRuntime.cs). This updates the
Sentinel entry below; final in-game combat and movement QA remain open.
v0.1.3 established the author's clarified 2026-10-04 Hoplite role:
Hoplite has **Maceman HP and base melee durability**, with **45 damage taken
from Maceman hits**, **Spearman outgoing damage and
speed**, and stronger arrow/bolt protection. This supersedes v0.1.2's HP-only
reduction. The previous 30% melee factor and Maceman-hit override of 20 are
replaced; the live Maceman defender row supplies incoming melee, with the
author's 45-damage Maceman exception (40% below its normal 75-damage hit).
The installer receipt records deployment; in-game duels and travel remain to be
validated by the author. Before a runtime handoff, agents must verify a silent
launch of the exact installed candidate under CONVENTIONS.md section 10.

v0.1.2 was installed on 2026-10-04 with `-RosterOnly`. v0.1.3 builds with zero
warnings/errors and passes 3,154 roster checks plus the Hoplite runtime checks.
The revised 45-damage version was installed on 2026-10-04 at 16:49 with the game
closed. The current [installed.json](installed.json) records v0.1.4; the
earlier installation history above is retained.
The roster-only installer preserves the Hoplite movement DLL/receipt and all
configuration files by hash. No live duel outcome is claimed from offline checks.

| Exact unit | HP | Arrow / bolt damage taken |
| --- | ---: | ---: |
| Hoplite | 15,000 | 500 / 1,000 |
| Sentinel | 17,000 | 1,000 / 3,000 |
| Vanguard | 18,000 | 400 / 1,200 |
| Border Rider | 14,000 | 700 / 4,500 |
| Cataphract | 18,000 | 250 / 2,250 |
| Varangian sword/shield | 30,000 | 500 / 5,000 |
| Varangian axe/shield | 30,000 | 550 / 5,000 |
| Varangian two-handed | 30,000 | 750 / 6,000 |
| Icon Bearer | 25,000 | 450 / 2,500 |
| Fire Siphoner | 16,000 | 400 / 1,400 |

In the installed native snapshot, Maceman has 15,000 HP and takes 1,000 per
arrow / 5,000 per bolt. The revised Hoplite takes 30 ordinary arrows or 15 bolts
to kill, versus the Maceman's 15 arrows / 3 bolts. Standard Maceman hits deal
45 to the revised Hoplite; Hoplite uses Spearman's 20 against Maceman. With
identical hit cadence, those budgets give the Maceman a win at about 56% HP.
This is arithmetic from the measured table, not an in-game timing result.

## Runtime ownership

`ByzantineRosterBalance` owns combat for all eight exact identities / ten kits.
It reads saved tags from Preview and Units, rechecks the native unit's global
ID, alive state and carrier, and refuses multiplayer. Ordinary carriers never
receive profiles or shared table writes. Unknown/replaced identity interfaces
fail closed.

The runtime, config entries and log source are retained statically, like the
existing plugins. SHCDE destroys startup Unity components after Chainloader
completes; component destruction must not dispose native event/save handlers.
v0.1.1 fixes the premature-detach lifecycle issue observed in an existing
game-start log. No new game launch was used to obtain that evidence.

The combined melee resolver reads one live matrix cell: the exact attacker's
donor against the exact defender's reference armour. It applies the outgoing
factor and incoming factor once. Native Sword/Knight counter bonuses do not
leak onto a Byzantine merely sharing their carriers. Explicit nonzero melee
arguments from native special hits/other mods are retained; default melee
requires native active melee state 106 and the matching victim. A global
Tweaker modifier that replaces zero before this observer can suppress matrix
substitution, so such hook ordering still needs live compatibility testing.

HP and ordinary movement use three save handlers: the original Hoplite and
Vanguard keys, plus a new key for the remaining roster. Version-1 H/V records
migrate to the new maximum once while preserving wounds. Version 2 records
retain the original carrier maximum and applied profile HP. A maximum changed
by an unknown modifier or lacking a matching balance record is preserved.
The 12,500-HP and 10,000-HP version-2 Hoplite records also migrate once to
15,000 HP while preserving the wound percentage. For example, 5,000/12,500 or
4,000/10,000 becomes 6,000/15,000.
Reloading the revised save does not rescale again; a living 1-HP unit remains
alive. This is covered by the actual runtime fixture.

Hoplite's separate plugin owns only its existing ordinary-state-101 walking
route. Its Health/Melee/ArrowBoltResistance config values are false; the
legacy Vanguard plugin is disabled. The roster refuses an active legacy combat
owner. Preview's ladder routes, diagnostics, art and voices are untouched.

Other infantry use the existing instance movement scheduler at Crossbowman
pace; Border Rider and Cataphract keep their native mounted pace. No speed
table is changed, and ladder state 104 is excluded.

## Ranged damage

The approved lower-damage fallback is used at native cadence:

- Sentinel: 75% ordinary bow damage, 187.5% against native Crossbowmen and
  240% against Heavy Camels. No extra Horse Archer/Maceman/Camel Lancer bonus.
- Border Rider: 75% ordinary Horse Archer bow damage.
- Vanguard: 120% native Skirmisher javelin damage against every target.

Spawn-time projectile/global source receipts survive shooter death and reject
slot reuse. A loaded save's already-flying shots have no new spawn receipt and
retain native outgoing damage. Defender resistance still applies. Native
entry-hook victim/projectile IDs are used instead of Ex's stack-derived IDs.
Both unit-target and ground-target bow/bolt projectile forms are covered.
Existing Icon aura modifiers compose multiplicatively, with integer rounding.

This deployment covers numerical combat profiles. It does not implement or
retune recruitment prices/supplies, medium-armour production, Rouncy stables,
finite ammunition/depot, Icon aura/healing behaviour or the final Fire Siphoner
attack. Those remain separate mechanics. Vanguard currently retains native
ammunition behaviour; the 120% value does not imply that three-shot ammo exists.
Assigning an Icon melee matrix does not implement a new combat AI for its Healer
carrier. Fire Siphoner retains its existing fire attack, as final output was
explicitly left for later tuning.

## Build, checks and installation

```powershell
dotnet build runtime/roster-balance/ByzantineRosterBalance.csproj -c Release
dotnet build runtime/hoplite-balance/ByzantineHopliteBalance.csproj -c Release
dotnet run --project runtime/roster-balance/checks/Checks.csproj -c Release -- '<installed MeleeDamage.csv>'
dotnet run --project runtime/hoplite-balance/checks/Checks.csproj -c Release
dotnet run --project runtime/stats/projectile-checks/ExactProjectileChecks.csproj -c Release
& runtime/roster-balance/install.ps1 -DryRun
& runtime/roster-balance/install.ps1
```

Installation requires a closed game, the supported native DLL, installed
identity dependencies and a matching prior Hoplite receipt. It backs up both
DLLs/configuration and receipts, enables the roster, preserves Hoplite movement,
and disables old Vanguard combat. All other plugin/config files, including
Preview/ladder, Units, art, audio and Tweaker, are inventoried before/after by
SHA256. Failure restores this install's explicit targets only.

For an existing, correctly configured roster installation, use
`install.ps1 -RosterOnly -DryRun`, then `install.ps1 -RosterOnly` with the game
closed. This updates only the roster DLL and manifest, verifies existing combat
ownership, and preserves the Hoplite movement DLL/receipt and every config file.
Dry runs are read-only and may run while the game is open. The `installed.json`
receipt distinguishes a prepared candidate from an installed update.

Offline checks exercise the actual runtime against a controlled engine boundary,
using the installed native melee snapshot. They cover the approved cells, native
controls, custom-vs-custom composition, HP/wounds/save migration, projectile
reuse/shooter death/map transitions, owner reflection and multiplayer isolation.
They do not measure native attack cadence or guarantee duel results.

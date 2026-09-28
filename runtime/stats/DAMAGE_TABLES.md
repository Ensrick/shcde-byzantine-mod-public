# Exact-identity damage table proposal

**Source-only, not installed.** `data/damage_policy_v1.json` retains the
original Hoplite-only QA policy and `data/damage_policy_playtest_v1.json` is the
editable first-playtest proposal for the wider Byzantine roster. Their matching
`byzantine_damage_tables_*.json` files are reproducible, read-only snapshots
combined with this machine's Tweaker matrices. None is consumed by the current
game plugins. `build_damage_tables.py` reads the three Tweaker CSVs and writes
only inside `runtime/stats`; it does not edit their values, install a plugin,
or start the game.

The Tweaker format is **rows = defender `eChimps`; columns = melee attacker
`eChimps`, projectile, or `Fire`**. The generated JSON keeps each direction
separate:

| JSON member | Selector | Matrix source |
| --- | --- | --- |
| `stockBaseline.meleeGiven` | Native carrier attacker | Carrier column, each defender row |
| `stockBaseline.meleeTaken` | Native carrier defender | Carrier row, each melee attacker column |
| `stockBaseline.rangedGiven` | Chosen stock projectile, if any | Projectile column, each defender row |
| `stockBaseline.rangedTaken` | Native carrier defender | Carrier row, each projectile column |
| `stockBaseline.fireTaken` | Native carrier defender | Carrier row, `Fire` column |
| `proposal.damageGiven` | **Exact tagged attacker only** | Configured live-reference attacker column, every defender |
| `proposal.rangedDamageGiven` | **Exact tagged shooter only**, if configured | Projectile column, every defender, with optional target-specific cells |
| `proposal.damageTaken.{melee,ranged,fire}` | **Exact tagged defender only** | Configured reference rows and explicit overrides |

The table covers all 80 locally listed defender rows, 36 melee attacker
columns, four projectile columns, and one fire column. Tweaker filters
non-combatant melee attacker columns, so “complete attacker coverage” refers to
the columns actually present in its generated melee matrix. The snapshot
records byte SHA-256 hashes for Tweaker CSVs and a normalized-JSON SHA-256 for
the editable policy, so Git's Windows line endings do not make a fresh
checkout look stale. If the player changes a Tweaker CSV,
regenerate the snapshot before comparing values; these numbers are **not** a
portable vanilla guarantee.

The first Hoplite QA policy is 20,000 HP. Outgoing melee uses the **live
Spearman column for each actual defender**, which matters because six local
defenders differ from the common 20-damage cell. Incoming melee keeps the
live Pikeman row. Arrow and bolt damage received are provisionally 1,100 and
1,450 per hit. Slinger and javelin stay at the live Pikeman values (500 and
1,500 in this local snapshot). Fire has a captured Pikeman baseline (100)
and `proposedDamage: null`: its resistance is pending, not zero damage.

The playtest policy covers Hoplite, Sentinel, Vanguard, Border Rider,
Cataphract, three Varangian loadouts, Icon Bearer, and Fire Siphoner. The last
two remain deliberately unproposed. Its melee policy can scale each *live*
donor attacker cell with `meleeGivenDefaultRatio`, use a separate
`meleeGivenArmoredRatio` for listed defenders, and set exact target cells with
`meleeGivenOverrides`. Each output cell records both the live donor `damage`
and `proposedDamage`; a ratio or override is an exact-attacker proposal, never
a write to the shared carrier matrix. The Cataphract's spear and mace kits
share one stat identity, while the three Varangian loadouts have separate keys.

`rangedGivenOverrides` proposes exact-shooter target cells and
`rangedCadenceTarget` is a positive attack-interval multiplier relative to a
native attacker. A value of 1.15 means 15% more time between attacks, not 15%
more shots. These outgoing projectile and cadence values still require a
verified runtime route. Incoming fire resistance remains `proposedDamage:
null` for every unit: the local Tweaker fire column does not establish an
exact-defender hook. Null means pending, never immunity. Vanguard ammunition,
the Munitions Depot, and Lamellar are separate implementation work.

## Reproduce and verify

From the repository root, in PowerShell:

```powershell
$matrixDir = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\config\CrusaderDETweaker\DamageMatrices'
$argsForTables = @(
  'runtime/stats/build_damage_tables.py',
  '--melee', (Join-Path $matrixDir 'CrusaderDETweaker_MeleeDamage.csv'),
  '--ranged', (Join-Path $matrixDir 'CrusaderDETweaker_RangedDamage.csv'),
  '--fire', (Join-Path $matrixDir 'CrusaderDETweaker_UnitFireDamage.csv')
)
py -3 @argsForTables --check
py -3 @argsForTables --policy runtime/stats/data/damage_policy_playtest_v1.json --out runtime/stats/data/byzantine_damage_tables_playtest_v1.json --check
py -3 -m unittest discover -s runtime/stats/tests -v
```

Remove `--check` from the relevant command to regenerate its versioned output
after an intentional policy or Tweaker CSV change. The generator rejects
duplicate headers, missing cells, mismatched defender sets, incomplete targets,
non-positive overrides, carrier-wide selectors, and output paths outside
`runtime/stats`. The tests
also check that all three CSV byte streams remain unchanged. Commit only the
policy and generated JSON after reviewing the diff.

Runtime code must independently recheck saved exact global ID and live carrier
for **both** attack and defense events. For Hoplite melee, it should query the
live Spearman-to-actual-defender value; copying the generated snapshot's 20s
into a static scalar would break target-specific damage and Tweaker
composition. Do not write Hoplite values into a Pikeman, Spearman, Archer,
Swordsman, or any other native shared matrix.

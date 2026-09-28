# Exact-identity damage table proposal

**Source-only, not installed.** `data/damage_policy_v1.json` is the editable
policy. `data/byzantine_damage_tables_v1.json` is a reproducible, read-only
snapshot of that policy combined with this machine's Tweaker matrices. Neither
file is consumed by the current game plugins. `build_damage_tables.py` reads
the three Tweaker CSVs and writes only inside `runtime/stats`; it does not edit
their values, install a plugin, or start the game.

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

The three Varangian loadouts have distinct stable identity keys and
`proposal: null`. Sentinel also has `proposal: null`, with a read-only Archer
baseline including its bow's per-defender damage. The editable policy supports
future exact-attacker `rangedGivenReferenceProjectile`,
`rangedGivenOverrides` keyed by defender `eChimps`, and
`rangedCadenceTarget` as a positive interval multiplier relative to a native
attacker. It also supports per-identity `fireOverrides`. None of these
pending values are implemented by this table alone. Projectile-owner
verification and a safe fire-damage hook must be proven separately.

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
py -3 -m unittest discover -s runtime/stats/tests -v
```

Remove `--check` to regenerate the versioned output after an intentional
policy or Tweaker CSV change. The generator rejects duplicate headers, missing
cells, mismatched defender sets, incomplete targets, non-positive overrides,
carrier-wide selectors, and output paths outside `runtime/stats`. The tests
also check that all three CSV byte streams remain unchanged. Commit only the
policy and generated JSON after reviewing the diff.

Runtime code must independently recheck saved exact global ID and live carrier
for **both** attack and defense events. For Hoplite melee, it should query the
live Spearman-to-actual-defender value; copying the generated snapshot's 20s
into a static scalar would break target-specific damage and Tweaker
composition. Do not write Hoplite values into a Pikeman, Spearman, Archer,
Swordsman, or any other native shared matrix.

# Byzantine unit balance candidate (not active)

**Status, 2026-09-27:** a first-playtest proposal. The separate Imperial Garrison
now has the eight proposed gold prices (16/24/35/32/55/95/65/120) in the author's
requested editor/Barracks order. Its existing goods rules remain as documented in
`DESIGN.md`. The HP, movement, projectile and melee targets below are **not active**
in the current unit plugins; they still need exact-ID runtime integration and live
QA. The prices remain provisional until recruitment is tested in Skirmish.

The comparison data came from the installed game's generated
`BepInEx/config/CrusaderDETweaker/CrusaderDETweaker_Units.toml` and the two
`DamageMatrices/CrusaderDETweaker_{Melee,Ranged}Damage.csv` snapshots on this
machine. All relevant health, speed, gold and range TOML values were `-1`
(leave the game's default in place); the global health, melee and ranged
multipliers were `1`. Thus the `# Default:` values and CSV numbers are a
**local baseline snapshot**, not a claim that every player's configured game
has these values. Another mod or new game build can change them.

| Stock comparison | HP | Speed tier (lower=faster) | Arrow damage taken | Bolt damage taken | Gold and goods |
| --- | ---: | ---: | ---: | ---: | --- |
| Spearman | 10,000 | 1 | 3,500 | 15,000 | 8 + spear |
| Archer | 10,000 | 1 | 2,000 | 15,000 | 12 + bow |
| Crossbowman | 15,000 | 2 | 1,500 | 5,000 | 20 + crossbow + leather |
| Maceman | 15,000 | 1 | 1,000 | 5,000 | 20 + mace + leather |
| Pikeman | 50,000 | 2 | 1,000 | 3,000 | 20 + pike + metal armour |
| Swordsman | 25,000 | 4 | 150 | 2,200 | 40 + sword + metal armour |
| Knight | 20,000 | 1, plus mounted run bonus | 150 | 2,500 | 40 + sword + metal armour + stable horse |
| Horse Archer | 10,000 | 1, plus mounted run bonus | 1,250 | 8,000 | 80 gold |
| Skirmisher | 15,000 | 1 | 2,500 | 12,000 | 25 gold |
| Fire Thrower | 7,000 | 2 | 1,250 | 8,000 | 100 gold |
| Bedouin Healer | 14,000 | 1 | 6,000 | 6,000 | 100 gold |

The matrix's melee numbers are **per damage application**, not a measured
attack-per-second rate. Against a light target / Swordsman or Knight, stock
Pikeman is 20/20, Archer 10/10, Skirmisher 15/15, Swordsman 100/50,
Knight 80/50, Horse Archer 20/20, Fire Thrower 15/15 and Healer 10/10.
An HP-to-hit estimate is `ceil(HP / damage)` and deliberately ignores attack
cadence, terrain, player modifiers, critical mechanics and retreat. A later
game test must measure real kills and travel time.

## First playable profile

The numbers are targets for **exact Byzantine global IDs only**, not changes
to native carrier rows. An arrow/bolt value is damage taken by that unit from
one stock projectile before any player/global modifier; smaller means more
resistant. Attack figures describe melee damage against a typical light target
and against Swordsman/Knight. Where a skill or variant needs new behavior,
the table does not pretend that behavior is already available.

| Editor order | Unit | Suggested gold **plus author-approved goods** | HP | Arrow / bolt taken | Melee light / heavy | Movement target | Reason for first test |
| ---: | --- | --- | ---: | ---: | ---: | --- | --- |
| 1 | Hoplite | 16 + spear + leather armour | 20,000 | 1,100 / 1,450 | Full live Spearman melee column | 2.5 native updates per step on level ground, averaging alternate 3/2 intervals; faster than Crossbowman, slower than Maceman | 19 arrow hits versus Maceman's 15; 14 bolt hits versus Swordsman's 12. Retain Pikeman's 500 slinger / 1,500 javelin damage taken. |
| 2 | Sentinel | 24 + bow | 18,000 | 900 / 4,500 | 25 / 15 | Tier 2 | About 20 arrow hits versus the Archer's 5; hand axe helps only when caught in melee. Bow damage and range initially stay at the live Archer values. |
| 3 | Vanguard | 35 + sword | 22,000 | 700 / 4,000 | 80 / 30 | Tier 2 | Shield/lamellar makes a durable frontliner. The proposed sword hit sits near Maceman against light targets. Its three limited, anti-cavalry javelins need a separate, validated ammo/depot and projectile-owner route. |
| 4 | Border Rider | 32 + spear + bow; no armour or stable horse | 12,000 | 1,250 / 7,000 | 45 / 25 | About 10–15% faster than Horse Archer, measured in tiles/second | About 10 arrow hits versus Horse Archer's 8; meaningful lance melee, but still light cavalry. Bow initially retains Horse Archer range/damage. |
| 5 | Cataphract | 55 + mace + heavy armour + stable horse | 26,000 | 150 / 2,500 | 95 / 65 | Knight mounted speed | About 174 arrow hits versus Knight's 134; more damaging heavy cavalry that also ties up the expensive stable horse. |
| 6 | Varangian | 95 gold only | 32,000 | By loadout (below) | By loadout (below) | Tier 3 | Faster than a Swordsman (tier 4), but each loadout is balanced around the absence of an armoury cost. Recruit loadout rotation remains a separate behavior. |
| 7 | Icon Bearer | 65 + sword | 16,000 | 1,200 / 4,500 | 45 / 25 | Tier 2 | About 14 arrow hits versus native Healer's 3; should survive near the line, but the planned support aura needs its own exact-ID rule and should not be priced as active before it exists. |
| 8 | Fire Siphoner | 120 + pitch | 12,000 | 1,300 / 5,000 | Native Fire Thrower 15 / 15 | Tier 3 | About 10 arrow hits versus native Fire Thrower's 6; this is the highest proposed gold price, with short-range fire still dangerous to deploy. Its line-of-sight and pitch payment need independent proof. |

Varangian's three visual/loadout identities need separate exact-ID profiles:

| Loadout | Arrow / bolt taken | Melee light / heavy | Intended role |
| --- | ---: | ---: | --- |
| Danish axe, shield on back | 500 / 4,500 | 130 / 80 | Hardest hit, least projectile cover. |
| Sword + shield | 250 / 3,500 | 100 / 50 | Defensive generalist; stock Swordsman damage. |
| One-handed axe + shield | 325 / 4,000 | 110 / 60 | Middle ground. An attack-rate distinction would require another measured runtime route. |

For the Hoplite, "Spearman damage" means the **entire current Spearman
attacker column against the actual defender**, rather than a fixed 20-damage
hit or a change to the shared Pikeman column. In this machine's melee CSV,
74 of 80 defender rows are 20. The exceptions are Arab Slave 40, Arab
Slinger 30, Bedouin Eunuch 30, Bedouin Healer 50, Ladderman 100, and
Trebuchet 6. Read the live row at the hit so a configured Spearman matrix
remains authoritative.

| Nominal one-hit comparison | Damage per hit | HP | Hits to kill (`ceil(HP / damage)`) |
| --- | ---: | ---: | ---: |
| Arrow into Maceman | 1,000 | 15,000 | 15 |
| Arrow into Hoplite | 1,100 | 20,000 | 19 |
| Bolt into Swordsman | 2,200 | 25,000 | 12 |
| Bolt into Hoplite | 1,450 | 20,000 | 14 |
| Maceman melee into Hoplite | 75 | 20,000 | 267 |
| Hoplite melee into Maceman | 20 | 15,000 | 750 |

The bolt hit does about 32% more raw damage than the arrow hit to a Hoplite.
The Maceman has a strong per-hit duel advantage despite the Hoplite's higher
HP. These counts are **not** measured time to kill: attack cadence, projectile
timing, armour or player modifiers, terrain, and other scripted effects need
live testing. Fourteen bolt hits also makes this candidate slightly *more*
resistant to bolts than the twelve-hit Swordsman in the local snapshot; tune
after the author compares them in game.

The stock Skirmisher has speed tier 1, the same as the Maceman; it is not a
speed setting between Maceman (1) and Crossbowman (2). The Hoplite's 2.5-update
target is the nominal level-ground average from alternating native 3- and
2-update step intervals under an exact-ID scheduler, as described in
`preview/HOPLITE_JOG_SPEED_ROUTE.md`. It is an unproven runtime target, not a
static speed tier or a claim about group movement or rough terrain. The
Hoplite's jog sprite timing must be validated separately from actual travel.

**Cost arithmetic:** the equipment goods are a production bottleneck as well
as gold; a 32-gold Border Rider requiring both spear and bow is not equivalent
to a 32-gold mercenary. The local market buy prices used in the earlier Ranger
balance audit were 100 for a spear, 125 for leather and 155 for a bow, with
290 each for sword, mace and metal armour. Those prices are configurable, so
we should test recruitment timing and actual trade rather than sum the market
values as a universal price. The author's confirmed item requirements are in
`DESIGN.md`; this document proposes gold add-ons, not changes to them.

## Safe application route and current limits

The Script Extender's native `GetDefaultHealth`, default speed, melee damage
matrix, ranged damage matrix and gold/goods setters address an `eChimps`
**carrier type**. Editing those shared tables for Hoplite/Pikeman, Border
Rider/Horse Archer, etc. changes ordinary troops and is not acceptable.
CrusaderDETweaker's normal TOML/CSV files have the same carrier-wide scope.
Its `ModdedUnitConfigApi` can store provider settings by stable string ID, but
does not apply them; the Byzantine provider must implement the effects.

The present unit mods *do* save exact global IDs: `ByzantinePreview` owns
Hoplite and Border Rider; `ByzantineUnits` owns the other six and Varangian's
three loadouts. An exact-ID stats service must:

1. Resolve live unit ID to current global ID, native carrier and Byzantine
   variant under the game's engine lock. Reject a recycled slot, wrong carrier,
   dead unit, missing tag or multiplayer session. Read identity from the
   existing owning route; do not infer it from the carrier type or sprite.
2. On an editor placement or **verified paid** Garrison transition, set HP
   once to a ratio of the *live configured* carrier maximum, preserving the
   current-health fraction and recording that the global ID was adjusted.
   Check save/load and wounded units so the ratio never compounds or heals.
3. In `OnUnitTakeMeleeDamage` **Pre**, use exact attacker/victim identity to
   resolve an intended live source row or profile against the actual defender,
   then let existing Script Extender subscribers/Tweaker's global multiplier
   act once. Do not set zero damage as a shortcut: Tweaker documents a native
   fallback for zero. Preserve special scripted damage and avoid double scaling.
4. In `OnUnitTakeProjectileDamageEx` **Pre**, use exact victim identity for
   projectile resistance, applying the ratio of the chosen target value to
   the live native carrier value. Shooter-specific bow/javelin changes need
   proof that `AttackingUnitId` still identifies the shooter when a missile
   lands after that unit dies; if not, maintain verified projectile attribution.
5. For movement, `GameUnitManagerAPI.SetSpeed` writes the unit's current
   integer tier. Test whether the native FSM overwrites it at each step and
   use a narrow exact-ID scheduler only if needed. A tier between 1 and 2 or
   10–15% mounted bonus cannot be expressed by a static integer tier. Measure
   actual tiles/second and keep animation cadence synchronized separately.
6. Apply gold, equipment, pitch and horses only inside a transaction owned by
   an **exact Imperial Garrison identity**, including native affordability
   query, payment and the resulting unit receipt. Missing resources must not
   create a troop or charge partially. The planned native Bedouin recruitment
   panel is display only; its stock buttons must not silently hire stock units.

The separate `stronghold-static-preview/src/GarrisonRecruitment.cs` has the
narrow engine-locked native purchase and receipt verification needed for a
first version. Its provider registry now gates affordability, request and
execution on an exact ready key/carrier, and its eight slots follow the
author's order. `ByzantinePreview` consumes Hoplite and Border Rider receipts;
`ByzantineUnits` 0.1.10 consumes the other six and preserves Varangian loadout
order. This **source-level route is not yet a live-game proof**: the building
remains experimental, gold values are placeholders, and payment, transform,
save/load and coexistence must pass in a real game session before recruitment
can be described as complete. None of this applies the stats proposed here.

The SE event arguments provide `AttackingUnitId`, `DamagedUnitId`, `Damage`
for melee and `AttackingUnitId`, `AttackedUnitId`, `ProjectileId`, `Damage`
for projectile damage. These are a viable *interface* for exact-ID handling,
not an in-game proof of hook order or projectile ownership. SE source:
`shcde-script-extender/src/SHCDESE.BepInEx/EventAPI/Units/UnitTakeDamageByMeleeEventArgs.cs`,
`UnitTakeDamageByProjectileExEventArgs.cs`, and `API/GameUnitManagerAPI.cs`.

Before calling this profile active, an in-game QA pass needs ordinary
Pikeman/Archer/Knight/Horse Archer control groups, each Byzantine counterpart,
save/load of wounded troops, global Tweaker health/damage multipliers at 1 and
non-1, melee light/heavy defenders, arrows and bolts, movement over equal flat
distance, missing-resource recruitment, and repeated/bulk purchases. For the
Hoplite, also compare the requested medium jog against the native Pikeman's
movement rather than equating sprite animation speed with unit travel speed.

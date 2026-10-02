# Byzantine unit balance candidate (not active)

**Hoplite update, 2026-10-01:** its first-playtest profile is now installed and
enabled through [ByzantineHopliteBalance](hoplite-balance/README.md), separately
from the preview/ladder chat: 20,000 HP, full live Spearman melee column,
1,100/1,450 arrow/bolt damage taken, and an ordinary-walking 3/2 cadence trial.
Offline checks pass; new units, wounded saves, duels, projectiles, mixed groups
and ladder transitions await the author's next in-game test. This supersedes
the Hoplite's inactive status below. Other unit statuses are unchanged.

**Status, 2026-09-27:** a first-playtest proposal. The separate Imperial Garrison
now has the eight proposed gold prices (16/24/35/32/55/95/65/120) in the author's
requested editor/Barracks order. Its existing goods rules remain as documented in
`DESIGN.md`. The separate `ByzantineVanguardBalance` 0.1.0 plugin now supplies
the Vanguard's HP, movement, arrow/bolt resistance and melee candidate to
exact tagged instances only; a headless startup check passed, but no live unit
or duel QA has run. Its finite ammunition, outgoing javelin bonuses and every
other unit's balance below remain **not active**. The prices remain provisional
until recruitment is tested in Skirmish.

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
| 2 | Sentinel | 24 + bow | 18,000 | 1,500 / 4,500 | 22 against Spearman/light / 15 against heavy (heavy pending) | Tier 2 | About 12 arrow hits versus Crossbowman's 10, and 4 bolt hits versus its 3. Bow fires more slowly than stock Archer; selected target bonuses below. |
| 3 | Vanguard | 35 + sword; future lamellar cost under review | 19,200 | 350 / 8,500 | 90% of Arabian Swordsman's live melee column, except 100 against Arabian Swordsmen | Tier 2, same as Varangian | Slightly weaker than an Arabian Swordsman without javelins. Starts with zero; a Munitions Depot must supply three throws. Javelin damage starts at the live Skirmisher column with cavalry-specific bonuses. |
| 4 | Border Rider | 32 + spear + bow; no armour or stable horse | 12,000 | 750 / 7,000 | 45 / 25 default, with target-specific melee below | Horse Archer mounted speed | Bow fires more slowly than Horse Archer; the lower incoming arrow damage is needed for a ranged duel with at least 25% HP left. Cannot mount walls. |
| 5 | Cataphract | 55 + mace + heavy armour + stable horse | 16,000 | 150 / 2,500 | 80% of live Knight melee row, except armored-target bonuses below | Knight mounted speed | Spear and mace kits share combat numbers; their melee sounds differ. At 80% of Knight HP, they take about 107 arrow or 7 bolt hits to defeat. |
| 6 | Varangian | 95 gold only, cost under review | 32,000 | By loadout (below) | By loadout (below) | Tier 2, same as Crossbowman | Faster than a Swordsman (tier 4). The shielded kits resist arrows better than the two-handed axe kit. Recruit loadout rotation remains a separate behavior. |
| 7 | Icon Bearer | 65 + sword | 16,000 | 1,200 / 4,500 | 45 / 25 | Tier 2 | About 14 arrow hits versus native Healer's 3; should survive near the line, but the planned support aura needs its own exact-ID rule and should not be priced as active before it exists. |
| 8 | Fire Siphoner | 120 + pitch | 12,000 | 1,300 / 5,000 | Native Fire Thrower 15 / 15 | Tier 3 | About 10 arrow hits versus native Fire Thrower's 6; this is the highest proposed gold price, with short-range fire still dangerous to deploy. Its line-of-sight and pitch payment need independent proof. |

Varangian's three visual/loadout identities need separate exact-ID profiles:

| Loadout | Arrow / bolt taken | Melee light / heavy | Intended role |
| --- | ---: | ---: | --- |
| Danish axe, shield on back | 420 / 3,150 | 175 / 110 | Strongest hit, least projectile cover; about 77 arrow or 11 bolt hits to defeat. |
| Sword + shield | 320 / 2,700 | 130 / 70 | Best against lightly armoured targets; about 100 arrow or 12 bolt hits to defeat. |
| One-handed axe + shield | 360 / 2,850 | 125 / 80 | Better against armoured targets than the sword kit; about 89 arrow or 12 bolt hits to defeat. |

The local stock Swordsman deals 100 damage per ordinary/light melee hit and 50
against Swordsmen or Knights. The shielded Varangians therefore exceed its
damage on both classes, while the two-handed axe is roughly 1.75 times its
light-target damage and more than double its armoured-target damage. This is a
**per-hit** target, not a claim about attack cadence. The live Swordsman
attacker column has other values too; a full implementation must derive each
defender's value from that live column and classify armoured defenders, rather
than replacing the whole matrix with 130/125/175. Against an equally timed
stock Swordsman, simple hit arithmetic leaves 44%/51%/64% HP for the sword,
one-handed axe and Danish axe kits respectively. A sweep of 22 ordinary
roster matchups leaves more than half HP in this same simplified model. Special
abilities and attack timing can change the real result, so live duels remain
required.

For ranged comparison, local stock Swordsmen require about 167 arrows or 12
bolts to defeat and Arabian Swordsmen about 67 arrows or 3 bolts. The proposed
Varangian arrow durability lies between them, including the Danish axe kit;
the shielded kits take about the same number of bolts as stock Swordsmen and
the Danish axe kit slightly fewer. The existing 95-gold-only Garrison price
does not yet establish them as the *most expensive melee unit*: at least one
stock melee hire costs 100 gold, and equipment plus a stable horse makes
Knights much costlier in materials. Revisit price after a recruitment test.

The requested Byzantine fire advantage is **pending an exact-identity fire
damage hook**. The installed fire table is native-carrier-wide; changing its
Swordsman row would also change stock Swordsmen. No fire resistance is active
or included in the duel arithmetic above.

## Ranged specialists and Cataphract

The **Vanguard** has a first-test melee profile at 90% of the live Arabian
Swordsman attacker column, except 100 damage against an Arabian Swordsman.
With 19,200 HP and the Skirmisher carrier's 100 incoming damage from an
Arabian Swordsman, equal-cadence per-hit arithmetic leaves the enemy on about
800 HP when the Vanguard dies. Three ordinary Skirmisher-strength javelins
deal 300 each to that target in the local matrix, turning that close loss into
a narrow win **if all three hit before melee**. This is the intended weak/strong
split, not a measured fight. The Vanguard starts with **zero** javelins; a
Munitions Depot trip provides **three**. The native Skirmisher has a cooldown,
not a finite ammo count, so an exact-ID saved three-shot state and a guarded
throw decision are required. Proposed cavalry-specific javelin hits are 4,500
against Arabian Horse Archers and Camel Lancers, 1,800 against Heavy Camels,
and 1,200 against Knights and their Cataphract carrier. In the local Tweaker
matrix the matching Skirmisher cells are 3,000, 3,000, 300 and 200, so these
are 1.5×/1.5×/6×/6× bonuses. Civilian Camels and Trader Horses are not combat
cavalry targets. All other defenders keep the live Skirmisher javelin column.
Projectile ownership, cavalry target
priority, hold-fire UI, automatic wall/tower depot return, and AI resupply
remain separate unimplemented routes. Lamellar is a new proposed economic
good, not yet available to charge at recruitment.

The **Sentinel** should use the live Archer arrow column against most targets,
while firing more slowly than a stock Archer. Its first-test exceptions in the
local baseline are Crossbowman 3,750 damage/arrow (4 hits), Arabian Horse Archer
2,000 (5 hits), Maceman 1,400 (11 hits), Camel Lancer 1,600 (8 hits), and Heavy
Camel 700 (16 hits). Those values are proposals for exact tagged Sentinel
arrows only; a runtime must preserve the same ratios against the *live* Archer
column if the player's damage CSV differs. With 18,000 HP, 1,500 incoming arrow
damage and 4,500 incoming bolt damage, it survives about 12 arrows or 4 bolts,
slightly ahead of Crossbowman's 10 or 3. A 22-damage melee hit into a Spearman
leaves about 49% Sentinel HP in equal-cadence arithmetic. The Crossbowman duel
cannot be called a win until the slower Sentinel and stock Crossbowman firing
cadences are measured together.

The **Border Rider** keeps Horse Archer mounted speed and ordinary bow
damage, but aims for **80% of its bow firing rate**. In a same-range bow duel,
the Horse Archer needs 8 hits to fall; if it returns as many as 12 arrows, the
12,000-HP Border Rider at 750 damage/arrow retains 25% HP. Its default lance
proposal is 45/25 against ordinary light/heavy targets, with exact-target
values of 95 against Macemen, 90 against Camel Lancers, and 100 against Heavy
Camels. Equal-cadence melee arithmetic leaves roughly 1% HP after a Maceman
duel and 11% after a Camel Lancer duel, so both margins need live checks. A
32-gold price is higher than Maceman's 20-gold *recruitment gold*, but its
spear + bow costs less than mace + leather at this machine's market prices;
the intended "slightly more expensive" total economy is not yet established.
The rider must remain unable to mount walls.

The **Cataphract** spear and mace kits share one exact-unit combat profile;
only their melee sound set differs. It has 16,000 HP, exactly 80% of the local
Knight's 20,000. Against each defender its default melee damage is 80% of the
*live Knight attacker column*, rounded to an integer. The first-test exceptions
are 85 against Swordsmen, 85 against Arabian Swordsmen, and 60 against Knights.
At equal hit timing this beats the Swordsman with about 8% Cataphract HP and
the Arabian Swordsman with 26%, but loses to a Knight that has about 4% HP
left. Each proposed Varangian loadout also defeats it. Mounted charge and
different attack timing can change these results, so they are not yet an
in-game guarantee. Native Knight audio does not distinguish our saved spear
and mace kits; variant-specific attack and kill sounds require an exact-ID
audio route.

The outgoing arrow exceptions and slower shooting need a projectile-owner
record keyed by **projectile global ID and shooter global ID**. Unit slot IDs
can be recycled while arrows are in flight. The installed Script Extender has
mutable projectile-hit damage but no per-unit bow cadence setter. Slowing the
Archer carrier's aim globally would change stock Archers, so Sentinel and
Border Rider cadence remain unimplemented until a compatible exact-unit
post-attack update route is proven. The fire route is documented separately in
`stats/FIRE_RESISTANCE_ROUTE.md`.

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

# Animation tracker

One place to see which animations every Byzantine unit needs, which exist, and which are missing.
Each unit must fill the animation slots of the stock unit it runs on (its "carrier", DESIGN.md
"Behaviour bases"). Measured carrier tables live next to this file (`hoplite/CARRIER_PIKEMAN.md`
and siblings); a carrier that is not measured yet is marked `?`.

**Status:** `DONE` built and in an assembled actions file · `PART` started or needs rework ·
`TODO` needed, not built · `N/A` the carrier has no such state · `?` carrier not measured yet.
Update this file in the same commit as the animation work.

## 1. Shared motions (build once, recycle for every unit)

Legs, hips and torso come from one shared clip; each unit adds its own upper-body layer for what
it holds (section 3). Frame counts come from the carriers and can differ per unit.

| Shared motion | Source | Status | Notes |
|---|---|---|---|
| Walk (16 phases + 16 in-betweens) | UAL1 `Walk_Loop` | DONE (Hoplite) | Feet locked; reuse with a new carry pose per weapon |
| Run | UAL1 `Jog_Fwd_Loop` / `Sprint_Loop` | TODO | Pikeman has none; the Archer carrier has run (16 phases) |
| Idle (breathing) | UAL2 `Idle_Shield_Loop` | DONE (Hoplite) | Front facing only on the measured carriers |
| Sit, rest, stand up | UAL2 `LayToIdle` + breathing | DONE (Hoplite) | Props set down / held per unit |
| Celebrate / cheer | Posed by hand | DONE (Hoplite) | Weapon raise + second variant per unit |
| Dig and fill moat | UAL2 `Farm_Harvest` + authored throw | DONE (Hoplite) | Shovel; unit's own weapon grounded beside him |
| Climb ladder up / down | No free clip yet (UAL2 `ClimbUp_1m` is a ledge climb; UAL1 Pro has a Climb set [unverified]) | TODO | Only for carriers that climb; Pikeman does not |
| Death, backward fall | UAL1 `Death01` | DONE (Hoplite) | Prop release per unit |
| Death, backward + arrow + blood | Same + arrow, blood pool | DONE (Hoplite) | |
| Death, forward fall + blood | Kneel + authored topple | DONE (Hoplite) | |
| Fall from height | None | TODO | Archer carrier state 112 |

## 2. Per unit

| Animation | Hoplite | Vanguard | Sentinel | Cataphract | Border Rider | Icon Bearer | Varangian | Fire Siphoner | Lord |
|---|---|---|---|---|---|---|---|---|---|
| Carrier | Pikeman | Skirmisher | Archer | Knight | Horse Archer | Bedouin healer | Swordsman | Fire Thrower | Lord |
| Carrier measured | yes | yes | yes | ? | yes | yes | yes | yes | yes |
| Walk | DONE | TODO (2 kits x 16 + 16 x) | TODO (16 + 16 x) | ? | TODO (16 + 16 x, 2 layers) | TODO (16 + 16 x) | TODO (16 + 16 x) | TODO (16 + 16 x) | TODO (calm + armed, 16 + 16 x each) |
| Run | N/A | TODO (2 kits x 16 + 16 x, default gait) | TODO (16 + 16 x) | ? | N/A (the ride moves at run speed) | TODO (16 + 16 x, default gait) | N/A | N/A | N/A |
| Idle | DONE | TODO (2 kits x 2 loops x 16, 8 facings) | TODO (2 idles) | ? | TODO (32 phases, 24 used, 8 facings) | TODO (32 phases, 8 facings) | TODO (24 phases, 4 facing pairs) | TODO (40 front frames, 2 idles) | N/A (stands on armed-walk phase 5) |
| Sit / rest | DONE | N/A | TODO | ? | N/A | N/A | N/A | N/A | N/A (goes inside the keep) |
| Celebrate | DONE | N/A (replays idle loop A) | TODO (12 phases, 4 facings) | ? | N/A | N/A | TODO (16 phases, 4 facing pairs) | N/A | N/A |
| Main attack | DONE (thrust + overhead, 3 heights) | TODO (javelin throw, 32 phases, release at 20) | TODO (draw, aim, release, up/down shots) | ? | TODO (shot: rider 32 phases over the standing horse) | N/A | TODO (12-pose melee) | TODO (pot throw, 32 phases, release at 19) | TODO (3 chained swings, 70 phases) |
| Second attack / melee | (in main) | TODO (2 x 16-phase attacks) | TODO (axe, 2 variants) | ? | TODO (18-phase melee) | N/A | TODO (lunge, 12 phases) | TODO (32-phase melee) | (in main) |
| Special | (building attack uses melee) | N/A (building attack uses melee) | | ? | TODO (shoot while riding: horse gait 16 + 16 x) | TODO (heal / blessing, 32 phases, 8 facings) | | N/A (spray is our code on the throw) | TODO (greet 48 phases, inspect 30 phases) |
| Dig / fill moat | DONE | TODO (15 phases) | TODO (16 phases) | N/A | N/A | N/A | N/A | N/A | N/A |
| Climb ladder | N/A | TODO (12 phases, up and down) | TODO (12 phases, up and down) | N/A | N/A | N/A | N/A | N/A | N/A |
| Deaths | DONE (3) | TODO (3 x 24 + ladder fall 8) | TODO (3 + fall) | ? | TODO (2 x 24, one with arrow) | TODO (3 x 24, one with arrow) | TODO (3 x 24, one with arrow) | TODO (3 x 24, one with arrow) | TODO (1 defeat death, 28 phases) |
| Horse layer | | | | ? | TODO (horse file, rider on a second layer) | | | | |
| Projectile art | | TODO (javelin, 16 directions x 9 pitches) | TODO (arrow) | ? | TODO (arrow, as the Sentinel's) | | | TODO (fire pot, needs a projectile remap) | |

Hoplite details: `hoplite/actions/README.md`; all states in `hoplite/actions/Hoplite_B2_Actions.blend`
(skirt fix not yet baked in). Sprites are on hold by the author's decision (2026-09-26).

## 3. Upper-body variants (what changes per unit on the shared motions)

| Unit | Holds (DESIGN.md) | Carry and grip classes to author |
|---|---|---|
| Hoplite | Spear + large shield | `shaft_1h` spear, shield strap (done) |
| Vanguard | 3 javelins + sword + teardrop kite shield, lamellar (2026-09-26) | javelin in the throwing hand while any are ready, spares in the shield hand; sword in hand at 0. Every javelin-holding state is rendered **4 times (3 / 2 / 1 / 0 javelins)**; javelin throw; melee always with the sword (author). Working assumption: in melee the remaining javelins sit in the shield hand, so melee also needs the 4 count variants |
| Sentinel | Bow + hand axe (small shield undecided) | `bow` draw and carry, `shaft_1h` axe |
| Cataphract | Mace + heavy armour, no bow (lance variant open) | rider: mace, lance |
| Border Rider | Bow + lance + small shield | rider: `bow`, lance, small shield |
| Icon Bearer | Sword + icon | icon held (left), sword (right) |
| Varangian | Two-handed axe (+ shield) | `shaft_2h` axe, shield slung when fighting |
| Fire Siphoner | Hand siphon | `siphon` two-handed aim |
| Lord | Custom Lord model (open) | ? |

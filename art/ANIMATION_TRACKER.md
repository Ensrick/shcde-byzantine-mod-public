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
| Carrier | Pikeman | Skirmisher | Archer | Horse Archer | Horse Archer | Bedouin healer | Swordsman | Fire Thrower | Lord |
| Carrier measured | yes | ? | mostly | ? | ? | ? | melee only | ? | ? |
| Walk | DONE | ? | TODO | ? | ? | ? | ? | ? | ? |
| Run | N/A | ? | TODO | ? | ? | ? | ? | ? | ? |
| Idle | DONE | ? | TODO (2 idles) | ? | ? | ? | ? | ? | ? |
| Sit / rest | DONE | ? | TODO | ? | ? | ? | ? | ? | ? |
| Celebrate | DONE | ? | ? | ? | ? | ? | ? | ? | ? |
| Main attack | DONE (thrust + overhead, 3 heights) | ? (javelin throw) | TODO (draw, aim, release, up/down shots) | ? | ? | ? | TODO (12-pose melee) | ? | ? |
| Second attack / melee | (in main) | ? (spear melee) | TODO (axe, 2 variants) | ? | ? | ? | ? | ? | ? |
| Special | (building attack uses melee) | ? | | ? | ? | ? (blessing / buff) | | ? (siphon spray) | ? |
| Dig / fill moat | DONE | ? | ? (untraced block) | N/A | N/A | ? | ? | ? | ? |
| Climb ladder | N/A | ? | ? (untraced block) | N/A | N/A | ? | ? | ? | ? |
| Deaths | DONE (3) | ? | TODO (3 + fall) | ? | ? | ? | ? | ? | ? |
| Horse layer | | | | ? | ? | | | | |
| Projectile art | | TODO (javelin) | TODO (arrow) | ? | ? | | | ? (fire) | |

Hoplite details: `hoplite/actions/README.md`; all states in `hoplite/actions/Hoplite_B2_Actions.blend`
(skirt fix not yet baked in). Sprites are on hold by the author's decision (2026-09-26).

## 3. Upper-body variants (what changes per unit on the shared motions)

| Unit | Holds (DESIGN.md) | Carry and grip classes to author |
|---|---|---|
| Hoplite | Spear + large shield | `shaft_1h` spear, shield strap (done) |
| Vanguard | 3 javelins + sword + shield (kite or round, open), lamellar (2026-09-26) | javelin in the throwing hand while any are ready, spares in the shield hand; sword in hand at 0. Every javelin-holding state is rendered **4 times (3 / 2 / 1 / 0 javelins)**; javelin throw; melee always with the sword (author). Working assumption: in melee the remaining javelins sit in the shield hand, so melee also needs the 4 count variants |
| Sentinel | Bow + hand axe (small shield undecided) | `bow` draw and carry, `shaft_1h` axe |
| Cataphract | Bow + mace (lance variant open) | rider: `bow`, mace, lance |
| Border Rider | Bow + lance + small shield | rider: `bow`, lance, small shield |
| Icon Bearer | Sword + icon | icon held (left), sword (right) |
| Varangian | Two-handed axe (+ shield) | `shaft_2h` axe, shield slung when fighting |
| Fire Siphoner | Hand siphon | `siphon` two-handed aim |
| Lord | Custom Lord model (open) | ? |

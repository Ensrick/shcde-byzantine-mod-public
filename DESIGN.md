# Byzantine mod for Stronghold Crusader: Definitive Edition - design

Status: **ideas stage** (started 2026-09-24). Nothing built yet.

An entirely original mod: 7 Byzantine troops, a custom Lord model, 4 Byzantine-themed AI lords and a
caltrop trap. All art, models and audio are original or from clearly licensed sources, so no Firefly
assets are used (unlike CrusaderDE-Expansion-mod, which Firefly declined on 2026-09-24).

## Naming rules

- Simple English names that players recognise.
- Must not clash with an existing in-game unit. Taken (from the game's `eChimps` list): Spearman,
  Pikeman, Archer, Crossbowman, Maceman, Swordsman, Knight, Horse Archer, Slinger, Assassin, Slave,
  Fire Thrower (Arabian grenadier, already throws fire pots), Camel Lancer, Ambusher, Skirmisher,
  Sapper, Demolisher, Healer, Eunuch.
- Unconfirmed: whether the Arabian archer displays as "Arabian Archer" or "Arabian Bowman". Check in
  game before using "Bowman".

## Units

### Decided

| Tier | Name | Role | Notes |
|---|---|---|---|
| Highest | **Varangian Guard** | Elite axeman | Norse/Anglo-Saxon imperial bodyguard, two-handed Dane axe. Strongest infantry. |
| Top | **Cataphract** | Heavy cavalry, **the author's cavalry of choice** | Rider and horse fully armoured; slower than a Knight, very arrow-resistant. Recruitment requires **metal armour + a mace** from the armoury (as the Knight requires a sword). Horse requirement (Knights also need a horse from the stables): open. Visual variant: most spawn with a mace, some with a lance, mirroring how Knights randomly appear with a sword or lance (author's in-game observation, 2026-09-24). |
| Special | **Fire Siphon** (or Siphoneer) | One-man Greek fire sprayer | Historical *cheirosiphon* (hand siphon, Leo VI's *Tactica*). Short-range flame spray. Most expensive and risky unit: bursts into flames when killed, burning nearby friends. Must be one man, not a crew. Recruitment requires **a lot of gold + pitch** (author, 2026-09-24; leather armour probably dropped). See the Fire Siphon section. |

### Fire Siphon detail

Decided: one man; recruitment costs **a lot of gold + pitch** (stockpile). Leather armour was
considered and is now probably dropped (author, 2026-09-24).

Proposed, not yet decided:
- **Role:** close-range area denial; strongest on walls against ladders, siege towers, rams and packed
  infantry; weak in open field battles.
- **Attack:** 2-3 tile cone; sets units on fire (damage continues after the spray, like burning
  pitch); can ignite buildings and siege engines.
- **Fuel:** limited sprays, then refill (see open questions).
- **Risk:** friendly fire in the spray; bursts into flames when killed; light armour, weak in melee.
- **Counters:** archers and crossbowmen at range; the game's existing fire-fighting (wells, water pots).

Open questions:
1. Refill from the stockpile's pitch, or fixed fuel for the unit's life?
2. Recruited at the Barracks or somewhere special (e.g. Engineer's Guild)?
3. Can it fight once out of fuel (e.g. dagger)?

Technical note: native recruitment draws weapons/armour from the armoury; taking pitch from the
stockpile at recruitment is new code (a check plus a stockpile deduction around the purchase).
Proven route: Serp's UnitCosts mod adds material costs to recruitment (human players only): it hooks
the make-troop action to refuse when goods are short, deducts with the SE call
`GamePlayerManagerAPI.Instance.RemoveGood(player, good, amount)` on successful recruit
(`UnitCostsRuntime.cs:1079`), and updates the recruit tooltip and card availability. Unlicensed, so
use it as a reference and write our own; AI lords need separate handling.

### Candidates for the remaining four slots

| Name | Role | New mechanic? | Notes |
|---|---|---|---|
| Shieldman | Line infantry, big oval shield + spear | No | Historical *skoutatos*. Very tough against arrows. Good pilot unit. |
| Spear Guard | Heavy anti-cavalry spear | No | Historical *menavlatos* (menavlion spear). |
| Dart Archer | Rapid volleys of short darts | Light (archer numbers) | Historical *solenarion* arrow-guide firing "mice" darts. Less damage per hit, many more hits. |
| Standard Bearer | Aura unit buffing nearby troops | Yes, cheap (radius check per tick) | Speed, attack or fear resistance. No aura units exist in Stronghold. |
| Plumbatarius (Dart Thrower) | Throws weighted darts, then melee | Yes, costly (weapon switching) | Late Roman / early Byzantine *plumbatae*. |
| Border Rider | Fast light cavalry raider | No | Historical *akritai* frontier guards. Bow and lance; raids farms. |
| Immortals | Elite heavy cavalry | No | John Tzimiskes' *Athanatoi*. Overlaps with Cataphract; likely dropped now the Cataphract is the chosen cavalry. |
| Excubitor | Palace guard, protects the Lord | Maybe | Defensive heavy infantry. |
| **Javelineer** | Cheap skirmisher: a few javelins, then weak melee | No | Historical *psiloi* / *akontistai*. **Author: good, for the tier 2 slot of the seven** (2026-09-24). No javelin unit exists in game. |

### Conscript (lowest tier, chosen name, 2026-09-24)

The author's pick for the lowest tier: between the Slave and the Spearman, and not quite useless.
Players do not associate conscripts with Crusaders, so it reads as Byzantine. **The name is now
reserved for this mod**; the Stronghold Crusader 2 Conscript planned for CrusaderDE-Expansion-mod is
abandoned.

Goal: costs little or no gold, but has an economic cost, plus one unique use (as Slaves can burn
buildings; Spearmen have almost nothing).

Cost ideas:
1. **Unpopular draft:** each living Conscript lowers popularity slightly, like taxes. **Problem
   (author):** needs its own entry in the popularity overview or players cannot see why popularity
   drops; adding a panel line is extra UI work. Likely dropped in favour of visible costs.
2. **Taken from the workforce:** each is a peasant pulled from the campfire.
3. **Sent home:** disbanding returns him as a peasant; a temporary army for a siege.
4. **Food upkeep** while under arms.

Unique-use ideas:
1. **Lay caltrops in the field** (ties to the Caltrops building): the only way to place them mid-battle.
2. **Strength in numbers:** fights harder with more Conscripts nearby.
3. **Tear down wooden defences** (palisades, wooden walls) faster than other troops.
4. **Dig field defences:** ditches or sharpened anti-cavalry stakes (Roman marching-camp *sudes*).
5. **Clear traps:** walk ahead and disarm killing pits and caltrops, losing men doing it.
6. **Push siege engines:** rams and siege towers move faster with Conscripts pushing.
7. **Pick up fallen weapons:** walking over a dead soldier's weapon turns him into that unit (most
   novel, most complex).
8. **Human screen:** absorbs some arrows aimed at adjacent archers.

Name note (author, 2026-09-24): "Conscript" fits the Romans better than "Levy" (Levy is the more
feudal word; Conscript reads as state-enforced, i.e. Roman).

**Exploit to prevent (author):** a free unit lets players raise an army almost instantly at no expense
and throw it away (arrow sponges, moat filling, trap triggering). The workforce cost alone does not
stop this, because dead peasants are replaced while popularity holds. Throttles:
1. **Small gold cost** (cheap, not free).
2. **Population cap:** Conscripts limited to a share of population (e.g. 1 per 5 people).
3. **Muster delay:** they gather before becoming soldiers, so no instant mid-siege armies.
4. **Draft cooldown** between batches (cruder).
Suggested: 1 + 2.

Suggested combination: taken from the workforce + sent home as the cost (both visible without new
UI; food upkeep optional); laying caltrops as the unique use.

**Other lowest-tier options considered** (close to a Levy or Militiaman):
- **Levy:** poorly armed local recruit (club or farm tool), cheaper and weaker than the Spearman.
- **Militiaman:** the *thematic* part-time soldier-farmers.
- **Irregular:** loosely organised local fighters.
- **Call-to-arms twist (mechanic idea):** thematic militia defending their home; peasants take up
  arms when enemies come near, instead of being recruited normally.

One suggested seven (before Javelineer): Varangian Guard, Cataphract, Fire Siphon, Dart Archer, Standard Bearer,
Plumbatarius, Shieldman.

### Lord

A custom Byzantine Lord model (the 8th model). Details open.

## Buildings

### Caltrops (decided, in)

A one-tile ground trap, placed in fields like killing pits.

- **Effect:** light damage each tick an enemy stands on it, plus a heavy slow (about half speed) on
  the tile and briefly after leaving. Holds enemies under archer fire; not a killer on its own.
- **Affects:** enemies only.
- **Visibility:** visible to everyone (unlike killing pits), so it shapes enemy paths.
- **Cost:** cheap (small iron or gold cost), to be tuned.
- **Counterplay ideas:** cavalry takes more damage, heavy armour less. Optional wear-out after enough
  crossings, needing re-laying.
- **Build route:** carry it on an existing trap (likely the killing pit), with new art and behaviour.
  The effect itself is a per-tick check of enemies on caltrop tiles; the Expansion mod already
  writes unit HP and speed per tick, so that part is proven.

## Naval (idea, feasibility unknown)

The author is considering naval units and buildings (2026-09-24). Byzantium was a sea power
(dromons, Greek fire at sea), so it fits the theme. Feasibility is the question: Stronghold Crusader
has no boats or water movement; water and moats are obstacles to land units [confirm for DE]. True
naval units would mean water pathfinding and movement the engine does not have, far beyond any
other item here. Cheaper directions, **kept as ideas by the author (2026-09-24)**:
- Coastal buildings that work on land: a harbour or fishing wharf as an economic building.
- Naval-flavoured decoration or scenery: moored dromons as map objects.
- A shore-bound siege piece (e.g. a coastal Greek fire siphon emplacement).

## AI lords

Four Byzantine-themed AI lords, loosely based on history. Names and personalities open. Built with
the game's official Castle and CPU Lord editor; portraits from image generation; voices from
ElevenLabs; lord media can be shared via Nexus (Firefly announcement, 2026-02-10).

## Production approach

- **Bodies and animation:** start from a free-licence rigged and animated low-poly base (for example
  Quaternius CC0 packs), not from-scratch anatomy or hand-keyed cycles. Verify every licence before
  use and record it in a credits file.
- **Gear:** armour, shields and weapons modelled in Blender by script, parented to the rig's bones.
- **Textures:** the author (image generation + Photoshop).
- **Custom animations:** only where needed (menavlion brace, siphon spray, dart throw).
- **Render pipeline:** reuse the Expansion mod's Blender -> 8-direction sprite sheet -> atlas
  pipeline, Barracks card, portrait, save/load and identity code (the author's own code).
- **Pilot:** build one unit end to end first (Shieldman: simplest infantry) before committing to all
  eight models.

## Difficulty, hardest first

1. Fire Siphon (flame effect, custom spray animation).
2. Cataphract and any cavalry (rider + horse animation, horse armour).
3. New-mechanic units (Plumbatarius weapon switch, Standard Bearer aura).
4. Standard infantry and the Lord.
5. AI lords (officially supported editor).

## Open questions

- Final four unit picks.
- Lord model concept.
- The four AI lords: which historical figures or archetypes.
- Costs, stats and which Barracks the units recruit from.
- Whether "Bowman" is free (see Naming rules).

# Alexios: economy and army policy

These are controller/AIC requirements for a **very-hard, paid** lord. They are
not a native `.lordjson` or an installed AI. Native AIC fields must be filled
from a real editor export or inspected base, not from invented JSON keys.

## Economic priorities

1. Protect food, peasants and construction: first secure wood, housing,
   granary and map-appropriate farms. Keep a food reserve before taxing or
   selling. Use bread once the wheat/mill/bakery chain is sustainable; dairy
   can feed both cheese production and tanners, but cattle loss may slow cheese.
2. Build one paid Imperial Garrison and a functional Armory without exhausting
   the stockpile on outer walls. Reserve gold for its actual current quote and
   for replacement workers. Buy shortfalls via native market rules only when
   workshops cannot meet a near-term order; do not mint goods.
3. Run poleturners and tanners for Hoplite spears/leather, fletchers for
   Sentinel bows and any effective Border Rider bow charge, then blacksmiths
   and Armorers for sword/mace/Medium needs. **Query the live effective unit
   costs**, including Tweaker configuration: Border Rider bow/horse policy is
   still unsettled in the author design.
4. Add horse capacity for Cataphracts after the gate lane and basic army are
   working. A horse is a paid, reservable stock item; no mounted troop appears
   from an unverified or empty stable.
5. Build the Munitions Depot when its service exists. Vanguards start without
   javelins and refill only there. Fire Siphoners stay gated on actual fuel,
   burst and refill mechanics. Never treat visual ammo as usable ammunition.
6. Keep a protected emergency reserve of food, wood, stone, gold and critical
   equipment. Suspend optional towers, ornament and late troop orders when
   rebuilding the gate/food chain or replacing the Garrison takes priority.

## Recruit and deploy

The existing [`alexios.json`](../profiles/alexios.json) is the sole current
numerical target source. It requests twelve Hoplite and twelve Sentinel home
defenders first, then eight Border Riders, eight Varangians, eight Cataphracts,
six Vanguards, two Icon Bearers and two Fire Siphoners. These are **provisional
living targets**, not one-time free spawns or approved wave sizes. The planner
counts exact owned identities and queued purchases; the runtime controller
still has to make and acknowledge paid transactions.

| Stage | Force and purpose | Minimum gate to advance |
| --- | --- | --- |
| Opening | Hoplite gate reserve + Sentinel ranged posts | Living defenders in place; food and Garrison viable. |
| Developed | Border Rider economic raids; Varangian infantry reserve; Cataphract mounted strike | Ground gate route, verified horses/Medium, paid gear and recovery stock. |
| Advanced | Vanguard javelin screen, Icon Bearer support, Fire Siphoner fire lane, combined main attack | Depot/fuel services and safe refill routes verified; home line still held. |

An attack should threaten supply lines first, then stage a siege with actual
siege support and a protected infantry push. Alexios retreats/rebuilds if a
field army breaks, rather than consuming his last home defenders. He does not
attack with Siphoners alone or strand Icon Bearers ahead of the line. A siege
controller must be added: the current offline planner proposes recruitment
only and cannot issue raids, formation orders or timed attacks.

The proposed **field formation** puts Hoplites at the front, Vanguards behind
them against cavalry, Sentinels in ranged cover, Varangians at the assault
point, Cataphracts on a clear flank, one Icon Bearer behind the infantry, and
Fire Siphoners behind a protected firing lane. Border Riders harass exposed
farms and workers ahead of the main force and withdraw before the siege. A
native siege engine group must make the wall breach; the Fire Siphoner is not a
replacement for a working siege. Give Vanguards and Siphoners hold-fire/refill
orders that reflect their actual finite stock.

Counter responses are tactical priorities, not invented damage modifiers:
Hoplites and shielded troops screen enemy arrows/bolts; Vanguards aim their
limited javelins at cavalry; Sentinels contest enemy ranged positions;
Varangians meet heavy melee; Cataphracts punish exposed armored infantry;
Siphoners attack clustered troops or flammable buildings only when their
special mechanics and friendly-fire rules are verified. The runtime controller
must preserve route clearance and home-defense floors before committing any
of these groups.

## Failure/compatibility rules

- If any of the eight troop providers or special mechanics is unavailable,
  pause that exact target and report why. A released Alexios must demonstrate
  recruitment of all eight; a partial roster is a test state, not completion.
- Do not substitute native carrier troops for Byzantine units or reinterpret
  native AIC enum fields as new unit IDs. Native support/siege troops may be
  deliberately included only with separate identity and budget accounting.
- The AI owner pays and consumes the same effective costs as the player. No
  fixed price in this policy overrides mod configs. Failed/duplicate requests
  refund or preserve reservations exactly once; load restores pending orders.
- When castle terrain blocks the selected AIV or Garrison anchor, choose an
  exported, verified fallback layout. Never place an unverified building on
  occupied tiles or grant free equipment to hide an economic deadlock.

Review scenarios: normal starting stock, low iron, low pasture/horse supply,
lost dairy/food court, blocked Garrison site, gate destroyed, no Depot,
save/load with pending recruitment, and two Alexios players in the same match.

# Alexios: layered Roman fortress

**Design source, not native AIV.** The AIV editor/export must supply actual
tiles, construction frames, defensive markers and orientations. Do not invent
an `.aivjson` from this text or relabel a vanilla castle as Alexios's.
The [capture and preview workflow](CASTLE_CAPTURE_AND_PREVIEW.md) also allows an
author-built Free Build castle to serve as the visual and spatial reference.

## Shape

The intended castle has an outer fighting line and a compact inner court around
the Keep. A single main gate forms a straight, wide ground exit for mounted
troops; a second protected pedestrian/service opening is optional only if
native pathing proves it safe. Two flanking towers cover the gate and outer
approaches. Ranged posts face outward, with stairs that remain accessible even
after the economy court fills. The inner court keeps the Lord, a reserve of
Hoplites and Varangians, and the Armory close to the Garrison. The castle
should read as disciplined and expensive, with useful empty space, rather
than an oversized wall maze.

Schematic only (not tile coordinates):

```text
                   enemy approach
             tower -- main gate -- tower
           /          outer line          \
   ranged posts                       ranged posts
     workshops   [inner court / Keep]   cavalry lane
     stockpile     Garrison + Armory      ground rally
     food court    reserve infantry       horse access
           \  protected Depot + fire posts /
```

## Construction order

| Phase | Build intent | Reason and acceptance |
| --- | --- | --- |
| Foundation | Keep, stockpile, granary and housing as fixed AIV steps; map-appropriate food and wood industries via the lord configuration | Continues to feed workers at normal starting resources; does not buy stone before food and wood are viable. |
| Workshop court | Armory, poleturner, fletcher, tanner and market when useful; dairy farms via the lord configuration | Supports Spear/Leather Hoplites and Bow/Gold Sentinels. Dairy access is not cut off by walls. |
| Garrison and gate | Paid 5×5 Imperial Garrison at a reserved inner-court site; initial gate and short curtain | The exact building global ID, owner and AIV layout checksum are recorded. Units leave through the gate without crossing the Lord's post. |
| Defended ring | Complete outer curtain, two ranged towers, stairs, gate reserve posts | At least twelve Hoplite and twelve Sentinel living home defenders can reach their posts; pending recruits are not counted as defenders. |
| Cavalry access | Ground rally beside the main exit, clear horse route from stable/supply | Border Riders and Cataphracts never receive wall posts or path through blocked workshops. |
| Elite industry | Blacksmith/Armorer, Medium-armor production, stables, reserve storage | Supplies mace/Medium/horse Cataphracts and sword/Medium Icon Bearers at paid effective prices. |
| Fire support | Paid Munitions Depot and reachable wall/ground refill positions | Vanguards can acquire javelins; Fire Siphoners get verified fuel and a safe firing lane. No speculative free ammunition. |

The native lord configuration places resource-dependent farms, woodcutters and
mines separately from the fixed AIV steps. The finished package must identify
which structures are explicit AIV frames, which are native economy rules, and
which require our custom building service. In every case the reserved 5×5
Garrison area must
remain empty until its paid placement succeeds. If the native builder fills
that site, revise the layout or use a verified exact carrier-build hook.

## Troop geography and behavior

- **Home:** Hoplites hold the gate and inner court. Sentinels occupy accessible
  towers/walls. A small Varangian bodyguard remains near the Lord.
- **Harass:** Border Riders form outside the gate, hit farms/workshops and
  retreat through the same clear lane. Do not send them into wall-defense slots.
- **Assault:** Cataphracts form on ground, Vanguards and Varangians advance
  behind Hoplites, Sentinels cover, Icon Bearers stay behind the line, and
  Fire Siphoners fire from protected positions with an actual supply route.
- **Recovery:** The army does not depart until the living home-defense floor
  is met. Replacements and refill orders use paid resources and acknowledge
  exact custom identities.

## Native export ledger to fill after editor authoring

| Required datum | Status |
| --- | --- |
| Source editor file, native `.aivjson`, decoder round-trip | **Pending** |
| Exact SHA-256 and layout ID | **Pending** |
| 100×100 layout origin and supported rotations | **Pending** |
| Garrison 5×5 top-left tile and legal fallback | **Pending** |
| Main gate, ground cavalry rally and exit route | **Pending** |
| Wall/tower post tiles and capacities | **Pending** |
| Depot position, Vanguard return post, fire-safe lanes | **Pending** |
| Normal-resource build/rebuild, blocked-site and save/load tests | **Pending** |

No position should be installed from a schematic. The mod must reject an AIV
checksum/orientation mismatch rather than guess where to place a building.

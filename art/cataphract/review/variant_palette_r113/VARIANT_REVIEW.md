# Cataphract appearance selection review

2026-10-14. **Read-only production-source audit and proposed integration rules.**
No runtime code, installed assembly, sprite bank or game state was changed.

The intended Cataphract has independently combinable shield, horse coat, weapon,
armor style and armor finish. Team color follows its owner; it is not randomly
selected. Rider and horse use matching lamellar or scale armor. Gold shield
stripes/emblems do not imply a gilded armor recruit. Lance and mace retain the
same intended stats; shield/style/finish are cosmetic appearance choices.

| Axis | Art available | Audited selection state |
|---|---|---|
| Shield | 9 teardrop + 7 small round + 7 retained triangular designs; no large Hoplite shield | No shield field in CataphractVariantState; 16 current mounted designs and retained triangle fitting/export remain distinct stages |
| Horse coat | Bay, Black, Iron Grey, Chestnut, Palomino, White | Four entries currently coded: Bay/Black/IronGrey/Chestnut; the extra two require integration |
| Weapon | Mace or lance | Both stored and balanced |
| Armor style | Lamellar or full original scale; matching horse barding | No armor-style field; the enum named CataphractLamellar actually means Steel/Gold finish |
| Armor finish | Regular steel or fire-gilded | Steel/Gold stored; exactly one gold per aligned seven-recruit group |

## Author's rule to preserve

The first choice is random. Draw from the remaining pool until all choices have
been used, then refill and shuffle again. Each appearance option has its own
selection history, so a particular shield does not force a particular weapon,
horse or armor. The weighted finish pool contains six steel entries and one
gold entry, rather than treating steel and gold as equally common choices.
Balance combined coat/weapon/gold outcomes as well as their separate totals.
Store the appearance on the exact unit identity and keep it through save/load.

For shields, a flat bag of all 23 appearances means each design appears once per
23 draws; it does not mean each of the three shapes appears one-third of the time
(there are 9/7/7 designs). This is the direct per-variant pool interpretation,
not a new demand for equal shape probability. No rejected blank or large Hoplite
shield should enter the pool.

Independent bags by themselves guarantee their own marginal counts, not equal
counts of every complete shield/horse/weapon/style/finish combination. Preserve
the existing coat/weapon/gold balancing explicitly when adding the other axes;
do not claim full joint balancing merely because several shuffled bags exist.

## What the existing production source guarantees

runtime/shared/CataphractVariantState.cs has a per-player 56-entry cycle for
four horse coats, two weapons and a weighted 6:1 steel/gold finish. It saves
both exact-unit appearances and each player's remaining cycle. Duplicate
assignment of the same identity consumes no extra entry. Removing a dead unit
does not rewind the recruitment cycle. A valid saved partial cycle resumes;
malformed loads are refused before replacing state.

| Within a complete 56-recruit cycle | Count |
|---|---:|
| Each of four horse coats | 14 |
| Maces / lances | 28 / 28 |
| Steel / fire-gilded | 48 / 8 |
| Each horse + weapon combination | 7: six steel, one gilded |

Thus the eight gold units include two of each horse color: one mace and one lance.
Aligned pairs contain both weapons; aligned four-entry groups contain every
coat; aligned eight-entry groups contain every coat/weapon combination. These
are groups counted from the cycle's start, not arbitrary sliding windows.

There is one difference from a freshly shuffled weighted bag at every refill:
the current code randomizes the gold position once for the whole 56-cycle,
then repeats that position every seven recruits. A future implementation of the
author's fresh-shuffle rule must change that ordering while still maintaining
the combined quotas. This review identifies the difference; it does not silently
change the algorithm.

The isolated harness compiled copies of the exact production .cs files with
warnings treated as errors. Original checks passed for 16 seeds/two cycles,
player separation, duplicate assignment, partial save/load, legacy coat-state
migration, corrupt-load refusal and cleanup. [recruitment_trace.json](recruitment_trace.json)
is an actual 56-recruit trace from that code, seed 1701. It contains 48 steel,
8 gold, 28 of each weapon, 14 of each coat and one gold for each coat/weapon pair.
Those results prove the pure state class, not controller activation, installed
art routing, native identities, multiplayer behavior or live save hooks.

## Work still needed for the full art set

1. Add separate saved shield appearance and lamellar/scale style fields; do not
   overload the existing finish enum. Apply style consistently to rider and horse.
2. Integrate the approved extra Palomino/White art if six coats remain the intended
   full set. The old four-coat 56-entry quotas cannot simply be reused for six:
   the equivalent coat/weapon/gold cycle has 84 entries and 12 gold, one for each
   of the 12 coat/weapon combinations. This task leaves the current pool untouched.
3. Implement fresh remaining-pool reshuffles for the new axes and revised weighted
   finish ordering, with explicit combined-quota/save/duplicate/recycled-ID tests.
   Preserve existing units when migrating an older save.
4. Fit retained triangles on the current actor and verify current loadout/actions,
   including the approved corrected shield forearm carrier and weapon-specific
   death drops. Static design sheets do not certify these combinations.
5. Export whole native actions/facings/team masks from frozen approved inputs,
   map all assignments to the correct atlases, then obtain the author's in-game
   verdict. Until those stages pass, do not describe every preview as live in game.

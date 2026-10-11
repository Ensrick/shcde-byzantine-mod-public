# Livestock, Rawhide, and food balance — working contract

State: design and isolated policy prototype. No game integration or author QA is claimed.
The food-balance experiment is deliberately later work. The current priority is
pig/sheep pastures, a Butcher, and a shared Rawhide route for Butchers, Hunters,
and Tanners.

## Author decisions, 2026-10-11

- Crusader pasture: pigs. Arabian pasture: sheep. Both are new animal sets;
  existing goats are not a substitute. The correct culture choice for a
  Byzantine-controlled pasture remains a presentation decision.
- Butchers and direct-slaughter Tanners choose an eligible mature pasture animal
  before a dairy cow. If no pasture animal is eligible, the Tanner may take a
  dairy cow by default; the Butcher may do so only when the owner enables
  **Use dairy cattle**. This setting must save per player or building and be
  visible beside the Butcher's current source.
- While the owner has a completed Butcher, the Tanner sources Rawhide from the
  Stockpile and waits when it is unavailable. It does not concurrently hunt live
  animals. Without a Butcher, the Tanner uses stored Rawhide first, then direct
  pasture animals, then dairy cows. A paused Butcher still counts as present;
  pausing it cannot silently authorize dairy slaughter by the Tanner.
- A Butcher turns one animal into Meat for the Granary and Rawhide for the
  Stockpile. The animal is reserved once before work and retired once; meat and
  hide cannot be awarded on separate, replayable callbacks. Meat production
  is paced by butcher work and herd replenishment, not a free periodic spawn.
- Hunters also produce Rawhide from each harvested animal. After delivering
  Meat to the Granary they carry its Rawhide to the Stockpile. This is one hide
  award per actual carcass, **not** per meat pickup or delivery; save/load,
  interrupted routes and multiple meat trips must not duplicate it.
- The Tanner consumes Rawhide to make existing Leather Armour. The Butcher
  route doubles the potential leather per animal relative to direct Tanner
  slaughter. This is a yield advantage, not an instant doubling of Tanner
  production speed. Hunters' hide yield is a separate balance parameter.

## Provisional accounting units, for a controlled first implementation

The official Crusader manual says one directly slaughtered cow yields three
Leather Armour. Use that as the anchor, not an unverified native `STORED_COW_HIDES`
capacity. A simple *test candidate* is one Rawhide unit per potential suit:

| Animal | Direct Tanner potential | Butcher Meat | Butcher Rawhide potential |
| --- | ---: | --- | ---: |
| Dairy cow | 3 suits (native anchor) | To be measured | 6 suits |
| Pig | 1 suit, candidate | To be measured | 2 suits, candidate |
| Sheep | 1 suit, candidate | To be measured | 2 suits, candidate |
| Deer hunted | No direct Tanner path | Native hunter output | 1 suit, candidate |

The pig/sheep/deer numbers are **not approved balance**. They deliberately
make larger cattle more valuable per hide while preserving the requested
twofold Butcher advantage for pasture animals. Test replenishment, meat yield,
and Leather Armour demand before adjusting these integers. Animal types can
still share one Rawhide good because the butcher/hunter deposits the correct
number of units at slaughter. Do not claim that every species provides equally
durable armour; museum conservation guidance distinguishes their skins.

## Production and safety rules

1. Reserve an eligible animal by stable owner and identity before slaughter.
   Prefer mature pasture animals that can be taken without destroying the
   breeding herd. The definition of eligible needs a measured herd rule; no
   fixed breeding-floor number is assumed here.
2. Butcher cattle fallback is based on lack of eligible pasture animals, not
   low Granary Meat. The owner can disable it at any time. Once an animal is
   reserved, finish or cancel that specific job exactly once.
3. Do not slaughter before both Meat and Rawhide can be delivered or held in a
   bounded, saved worker cargo. Full Granary or Stockpile must pause work, not
   discard a coproduct or duplicate it on retry.
4. A Tanner with a Butcher present takes only owner-owned Rawhide from the
   Stockpile. It reserves and deducts input once, completes one native-length
   production cycle per suit, then deposits Leather Armour in the Armoury.
   Full Armoury, path failure, Tanner death, captured stores and save/load
   preserve or refund the reservation exactly once.
5. Hunters carry a hide entitlement linked to the actual prey/carcass through
   their Meat delivery. After Meat is deposited, they make a Stockpile trip.
   If there is no safe cargo and trip extension, the feature remains disabled
   until the native hunter lifecycle is audited; `OnHunterDropOffMeat` alone
   identifies only a delivery, not a unique animal.
6. On Butcher demolition, let Tanners drain already stored Rawhide before
   returning to direct slaughter. Construction, pause, destruction and owner
   changes must not split the two sourcing policies mid-job.

## Required implementation work, in order

1. Audit the official Script Extender and current game build for livestock
   lifecycle, pasture placement, hunter prey/carcass identity, Tanner state
   transitions, Stockpile good capacity, worker routing, save, and native UI.
   The existing Tanner store/produce/dropoff and Hunter meat pickup/dropoff
   notifications are downstream observations, not sufficient proof of a
   cancellable slaughter or a once-per-carcass hide award.
2. Build pig and sheep model/animation sets with explicit source licences,
   native-size eight-facing sprites, shadows and carcass/death handling. Keep
   their world identities separate from existing cows/deer and from each other.
3. Add culture-selected pasture building, herd growth, animal eligibility,
   worker/pathing behavior, native construction UI and save ownership.
4. Add Butcher building/worker/visuals, source priority, cow toggle, and atomic
   Meat + Rawhide jobs. Wire Meat to the existing Granary category.
5. Add Rawhide as a distinct saved Stockpile resource, its visible pile/count,
   capacity, routing, trade/scenario rules and owner-safe persistence. Do not
   append an enum past the game's fixed native goods arrays or borrow an
   undocumented field. Use the Medium-armour ledger as precedent, not proof
   that native Rawhide is integrated.
6. Switch Tanners between Rawhide-only and direct sourcing; extend Hunters
   with the post-Meat hide trip. Test one source at a time before combining.
7. AI must build/staff pastures and Butchers, maintain stock, and avoid
   accidental dairy depletion. Cross-mod Fish and new Food UI are separate.

## Later food-balance experiment

Do not tune production from intuition. On matched maps and populations, record
food/minute, startup time, workers, fertile tiles, walking distance, gold spent,
taxes supported, popularity, sustained Leather Armour/minute, herd recovery and
shortage periods. Run abundant/limited/no farmland, coastal/inland,
wildlife-rich/depleted and market-on/off scenarios. Include imported grain to
bread and hops to ale, and test buy/process/sell arbitrage. Rich land should
support attractive mixed higher rations; poor land should make ale and imported
ingredients useful without making them universally superior. Apples, Cheese,
Meat, Bread and Fish should earn a diversity bonus only when sustainably eaten;
pig, sheep, cow and hunted Meat are one food category. Adding Fish should not
raise the current maximum variety bonus without a separate author decision.

The official manual describes broad roles but gives no measured throughput,
and it does not confirm an apple-orchard spacing bonus. Test that claim by
holding travel distance and worker count constant across adjacent/spaced
orchards. Fish remains non-edible in the current naval installation, so its
food-balance runs wait for N-12 integration.

## Sources and local contracts

- Firefly, [Stronghold Crusader: Definitive Edition manual](https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/3024040/manuals/2483eddbccb05eec2676d6c8e80b7f7c5b0bb3e1/Stronghold_Crusader_Definitive_Edition_Manual_-_English_v1.01.pdf?t=1766160682): food/ration/ale descriptions and one cow to three leather suits.
- [U.S. National Park Service Museum Handbook, Appendix S](https://www.nps.gov/museum/publications/MHI/Appendix%20S.pdf): material distinctions among cow, pig and sheep skins; no in-game yield is inferred from it.
- Script Extender `BulkUnitDetours.cs`: Tanner store/produce/dropoff and Hunter meat pickup/dropoff events; these do not by themselves establish unique-animal custody.
- `runtime/economy/ADDING_GOODS.md`: virtual goods, market, save and native-array constraints.
- `runtime/livestock/README.md`: isolated policy prototype and its offline tests.
- `art/livestock/README.md`: inspected CC0 pig/sheep animation donors; no final art approval.
- `shcde-naval-mod/docs/COASTAL_STRUCTURES_AND_FISH.md`: Fish fifth-food integration remains a separate unproven requirement.

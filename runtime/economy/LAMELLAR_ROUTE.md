# Lamellar as a Byzantine good (architecture, not installed)

**Balance review, 2026-10-02:** the author is reconsidering production timing.
The [new proposal](../BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md) recommends two
suits from one iron in 1.5 Heavy Armour work cycles, with 30/15 per-piece
buy/sell prices. Those are proposed values, not installed or approved changes.
The one-cycle route below records the earlier architecture target.

The author wants Armorers to choose **Heavy Armour** or **Lamellar**, like a
bow/crossbow production choice. One iron ingot and one current Heavy Armour
production cycle should yield two Lamellar. The preferred later variant
delivers one Lamellar each half-cycle while consuming only one iron for both.
Lamellar must have its own armory stock/icon, buy/sell trade entry, AI purchase
behavior, Vanguard recruitment cost, and a carried Armorer sprite in every
facing. Ordinary Heavy Armour production must stay unchanged.

The current Script Extender `eGoods`/`eGoods32` ends at native `Count` after
`STORED_METAL_ARMOUR` (`shcde-script-extender/src/SHCDESE.BepInEx/Interop/Enums.cs`).
The game and extender index stockpile, trade, AI and production arrays by
those native goods. Adding an enum member alone does **not** expand those
arrays, UI slots, save data or network protocol. Do not pass a fabricated
Lamellar `eGoods` into native array APIs or re-label Metal Armour globally.

The extender already exposes `UnitR3EventHooks.OnArmourerPickUpIron`,
`OnArmourerDropOffIron`, `OnArmourerProduce`, `OnArmourerStoreProduce`,
`OnArmourerPickUpProduce`, and `OnArmourerDropOffProduce`. The last event is
attached to the worker's native drop-off instruction, so it supplies the
**Armourer unit ID** that the generic `OnGoodsyardAddGood` event lacks. These
are useful exact-worker trace points for one-iron/one-cycle accounting. In
the current extender they are pre-instruction *context observations*;
`BulkUnitDetours` raises them without honoring `SkipOriginalFunction` or
offering a mutable output. They do not by themselves safely replace the
native Heavy Armour deposit. `BuildingR3EventHooks.OnSwitchProductionGood`
observes native production selection, but its `eGoods` parameter cannot be
set to a nonexistent Lamellar slot.

The [installed-binary deposit audit](DEPOSIT_HOOK_AUDIT.md) narrows this further:
the Armourer calls `AddGood` at RVA `0x13DA12`, while the worker-aware
`OnArmourerDropOffProduce` observation comes at `0x13DA1E`, after the addition.
The generic `OnGoodsyardAddGood` can pass `Add=false` to probe capacity and
skip its stock write, but it does not identify the worker or report the native
result in Post. The Armourer then consumes its carried item regardless of
that result. These two public events cannot be combined into an atomic,
exact-worker conversion. Changing `AddAmount` to two can also lose an item
when the armoury has one free slot, because the caller checked room for one.

`GameUnit` exposes `r_LinkedProductionBuildingId` and
`r_LinkedProductionBuildingGlobalId`. A trace can pair the callback's worker
ID with the exact living Armorer workshop and its saved production mode;
checking only the reusable building-array slot would be unsafe. The carried
sprite route can use the same worker-to-building check in each facing.

## First safe implementation route

1. Create a versioned, per-player **virtual Lamellar ledger** and a saved
   Heavy/Lamellar production mode keyed by each Armorer building's global ID.
   Keep this singleplayer until there is an explicit synchronization route.
2. For a Lamellar-mode Armorer, trace the exact worker's production and
   drop-off callbacks, then intercept the verified completed native Heavy
   Armour deposit at its transaction boundary. Let the engine consume its
   normal one iron and take its normal time, but replace that worker's one
   Heavy Armour with two virtual Lamellar atomically. The present observation
   callbacks cannot cancel or replace the deposit; this needs a narrowly
   extended detour that carries worker global ID, source building global ID,
   destination and result. Polling stockpile totals can steal another
   Armorer's Heavy Armour or duplicate goods and is not acceptable.
3. Add a selected-Armorer production toggle, an armory Lamellar row/icon/count
   and a trade buy/sell control backed by the virtual ledger. Each trade
   transaction must check funds/stock and debit and credit exactly once.
   A provisional price policy can follow the live configured Heavy Armour
   market: Lamellar buy = `ceil(heavyBuy / 2)`, sell =
   `floor(heavySell / 2)`. Normalize native **five-item** trade quotes to
   one-item prices first: the local defaults are 290/150 per five, or 58/30
   per Heavy Armour, giving 29/15 per Lamellar under literal half pricing.
   Verify buy remains above sell under custom prices
   and let the author balance the final values after in-game economy tests.
4. Extend the Imperial Garrison's provider/payment contract with a virtual
   Lamellar reservation **before** native recruitment. Its current
   `GoodsPaid : Dictionary<eGoods,int>` cannot express Lamellar. If any
   peasant, gold, sword or virtual armor check fails, spend nothing and create
   no unit. Confirm the intended Vanguard Lamellar quantity with the author
   when that purchase UI is built; the existing provisional cost is 35 gold
   plus one sword, with Lamellar still pending.
5. Render a Lamellar-carrying Armorer in all native worker facings, keyed to
   the exact producing building/mode rather than replacing every Armorer.
   Add the inventory icon by matching native armory slot size and style.
6. Native AI purchase queues take `eGoods`, so a virtual good needs its own
   AI demand/purchase transaction. The AI must decide when it needs Lamellar,
   choose production or trade, and preserve enough for planned Vanguards.

The one-at-each-half-cycle variant requires a persisted `ironReserved` and
`halfDelivered` state per building. Iron is charged once when a new pair
begins; after the first Lamellar is delivered, destruction, mode change or
save/load must neither refund it incorrectly nor grant the second item for
free. Implement this only after the two-at-completion transaction works and
is reproducible.

## Minimum shared extender contract

The missing callback should wrap the *actual* Armourer-to-armoury deposit,
not simply announce that its code path was reached. It needs exact worker,
workshop and destination **global IDs**, owner, native good and amount, plus
a result that says whether the native Heavy Armour addition occurred. A mod
must be able to claim that one deposit as a virtual-good transaction and let
the worker finish its carry/reset action without also adding Heavy Armour.
On failure, the callback should leave the native action intact or retry it;
it must never consume the finished piece while crediting nothing. One shared
hook with multiple subscribers is preferable to several independent native
detours, especially when other equipment mods are installed.

## Proof and acceptance

First trace the existing Armorer events and add a cancellable, exact-worker
deposit transaction in the extender or a shared compatibility layer. Locate
the native UI/worker carry hooks. Then test simultaneous Armorers in both modes,
full armories, missing iron, interrupted work, building deletion, mode
changes mid-cycle, save/load at both halves, trade limits, paid Garrison
recruitment, AI purchases, and stock Heavy Armour controls. No Lamellar or
Armorer changes are active today.

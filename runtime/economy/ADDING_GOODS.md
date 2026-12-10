# Adding goods to the Byzantine economy

This is the implemented Medium armor path as of 0.2.4 (2026-10-04), plus the
required procedure for the next good. The native game has 25 resource slots.
Medium uses a separate saved ledger and joins the existing UI; it does not
extend native arrays or borrow Heavy inventory. Runtime and visual checks in the
game are still required after the offline checks below.

## Define the good before touching its menu

Record a stable mod identity, display name, storage building, unit price, trade
lot, production inputs/timing/yield, mission availability and consumers. Treat
these as separate rules:

| Rule | Medium implementation | UI consequence |
| --- | --- | --- |
| Available in this mission/configuration | `IsTradeAvailable`: enabled configuration, valid singleplayer session and owner; independent of native Heavy availability | Entry and navigation include Medium even before a market exists |
| Market owned | `CanTrade`: availability plus native `gotMarket & 1` | Required to open/trade; **never** a reason to fade an otherwise available stock icon |
| Enough gold, space or stock | `MediumState.Trade` atomic plan under the engine lock | Commit the entire lot or show a native error; no partial purchases |
| Trade lot | 5 normally; Shift uses the native multiplier of 5, hence 25 | Quantity label, total price and transaction must agree |

Current unit prices are 30 buy / 15 sell: the five-unit buttons show 150 / 75.
Medium's availability is currently a mod configuration, not a native mission
editor flag. A future per-scenario restriction needs its own saved rule; do not
silently inherit Leather or Heavy restrictions.

## Use the game's actual trade screen

Read the installed `Assembly-CSharp.dll` and the corresponding extracted
`HUD_Buildings.xaml`. Keep proprietary decompilation and native art local.
Pin and audit the relevant versions before calling native helpers. The receipt
is `research/market_native_contract.json`; rerun
`research/verify_market_contract.py` after changing the integration.

The screen is app submode **57**, set up by
`MainViewModel.setUpInbuilding(57, 26)`. Its native controls are:

| Surface | Native owner | Extension responsibility |
| --- | --- | --- |
| Armory stock row | `ArmouryPanel`, `ButtonExtendedFeaturesCommand` | Insert one icon/count; use native market selection so the actual market becomes selected |
| Market weapons category | `TradingWeaponsPanel`, `ButtonNewTradeGoodsTypeCommand` | Insert one entry and enter mode 57 |
| Price list | `TradingPricesPanel` | Show per-unit prices and use the same entry route |
| Actual trade view | `TradingTradePanel` | Keep this grid; project the custom good into its view-model properties |
| Gold | `TradeGoldImage`; amount bound to `AllStoredGoods[15]` | Retain native image, font, margins and wallet binding; update the wallet after a committed custom trade |
| Buy/sell | `TradeBuy`, `TradeSell`, `ButtonBuySellCommand` | Intercept the custom selection; preserve native style and locale-dependent `BuySellFontSize` |
| Previous/next | `TradePrevGood`, `TradeNextGood`, `ButtonCycleTradeGoodsTypeCommand` | The displayed neighbor and the command's target must come from the same ordered list |
| Back/category | `ButtonBackToTradepost5`, `ButtonNewTradeTypeCommand` | Clear virtual selection and let native history return to its category |
| Feedback | `TradeErrorText`, `RefTradeErrorAnination` | Reuse the existing error display; play native trade audio once after success |

Do **not** append a duplicate trade grid, copy the native Buy/Sell buttons, hide
one category behind an overlay, add another goods title, or create a separate
gold label. The abandoned 0.2.0/0.2.1 overlay caused title bleed, wrong typography,
missing gold art, missing arrows and inconsistent commands. Changing only its
margins would not have corrected those issues.

`FatControler.NoesisGUIUpdateChecksInGame` rewrites the trade image, quantity,
prices and button availability from native resource arrays. Medium projects its
values **after that method**, as well as on the existing UI driver update. A
one-time image assignment is overwritten on the next native refresh.

Managed hooks in `MediumMarketPanel` cover native goods entry, stock shortcuts,
cycle, buy/sell, back/category and refresh. The IL callsite audit currently finds
one managed BuyGoods/SellGoods caller: `MainViewModel.ButtonBuySell`.
`ExtendedFeaturesFunction` also handles Goods/Objectives header toggles; those
do not cancel the custom selection. Only a numeric goods shortcut does.

## Navigation and selection are part of the feature

The native ordered table at RVA `0x312070` is:

```
apples, cheese, meat, hops, ale, wheat, bread, flour,
wood, stone, iron, pitch, bows, spears, maces, crossbows,
pikes, swords, leather, heavy
```

Native functions `0xCFD60` (previous) and `0xCF7E0` (next) skip mission-disabled
goods. Pitch is native ID 8 in this table and exposed as ID 7 in UI snapshots.
`MediumTradeNavigation` preserves that order, inserts Medium between Leather
and Heavy, skips disabled neighbors, and wraps at both ends. This also works
when Leather, Heavy or both are disabled. It never derives order from enum
numeric sorting. For another good, add its placement to this single list and
exercise both arrow directions across all affected boundaries.

`MediumTradeSession` binds the custom selection to the live panel, owner,
building slot/global identity and valid native anchor. The UI-only ID `-100`
never reaches `GameAction`, `goodsSpriteEnumFromGoodsEnum` or an engine array.
The anchor supplies native screen context only: it is **not** surrogate stock.
Every trade command while Medium is selected is consumed by the Medium handler,
including unsupported commands, rejected trades, pending entry and exceptions.
It must never fall through and purchase Heavy.

Native transitions are temporarily non-trading until the requested resource
snapshot arrives. Back, native goods entry, a changed owner/building identity,
map exit and stale selection discard the virtual selection. An invalid custom
context returns to the category instead of leaving a Medium image wired to a
native resource. Exercise rapid clicks and closing/reopening the UI, not just a
single slow successful purchase.

Medium supports **manual trading only**. Hide its native auto-trading switch;
do not let it edit the anchor's native auto-trade thresholds. Native goods keep
their existing auto-trading behavior and native navigation inside the auto page.
Adding custom auto-trade requires a separate persisted threshold/rate execution
path. Multiplayer likewise needs deterministic synchronized operations; current
Medium production/trading is singleplayer.

## Preserve economy and world identity

Use a ledger keyed by storage slot, global building identity and owner. A reused
slot is not the same building. Plan transactions before mutating anything; lock
against native simulation while validating owner, wallet and shared capacity.
The ledger, production phase, output identity and carried quantity must save
with the game. Check old saves, destroyed/captured storage, carrier death and
partially delivered loads.

Production choices affect the next batch; they must not relabel work already in
progress. Medium keeps the native Armorer cycle and iron debit, cancels the
specific Heavy output write, and applies its base two-suit output through native
productivity once. The observed three-suit trip is two plus the native bonus.
Do not replace that with an unrelated fixed trade lot or silently change yield.

Hook shared storage capacity/free-space as well as deposits, so native goods
cannot overfill a rack containing custom stock. A count in a UI label alone is
not inventory integration. World art must follow the actual carried batch and
real rack displays; see `MediumWorldArt`, `MediumRackRoute`, `MediumVisualPlan`
and the 2026-10-02 research for the pinned visual fields.

Keep custom and native stocks in separate visual piles. 0.2.1/0.2.2 combined
Medium with Leather and globally replaced Leather frames, which made real
Leather look like lamellar. In 0.2.3 the native four-rack allocator includes a
ninth, separate Medium pile. Native tie order and the limit of 16 suits per
rack remain. Four racks cannot necessarily display every good or every unit;
the visual budget must never change inventory.

Native Leather retains GM28 frames 129–144. Medium uses existing GM28 frames
161–176 as a distinct identity **only inside a validated Armory animation**.
Those frames belong to other goods elsewhere and must retain their native art
there. `MediumWorldArt` scopes the replacement to `GameMap.addUpdateBuildingAnim`
with a live Armory check; `MediumRackRoute` waits for successful world-art setup.
Different frame IDs also invalidate the native/managed sprite cache when equal
amounts of Leather and Medium replace one another. Do not decide captured
draw-list art from current stock, which can change before that list is drawn.

The pinned native Armory drawer routes images below 32 to GM104 and the rest to
GM28, so an arbitrary unused number may silently select the wrong sprite file.
Its rack object IDs are `building slot + sub-animation * 4000`, with slots
1–3999 and sub-animations 1–4. The later split into two shorts at radix 10000 is
serialization, not the building stride. Recheck this contract and existing
frame hashes with `research/verify_rack_identity.py`; the compact evidence is
`research/rack_identity_contract.json`. Further custom goods need their own
audited identity allocation or a different explicit renderer route.

## Native feedback and artwork

### Recruitment must use the same ledger

A functional market and stock display do not prove a good is consumed by units.
Until 0.2.4, Garrison recruitment used only native goods: Medium could be bought
and sold but never spent. Always audit the actual registered unit bill and paid
receipt consumer together with the new economy, including replacement costs.
The approved current Medium consumers are Icon Bearer (sword + Medium) and
Cataphract (mace + Medium + horse). Vanguard remains sword + gold.

`MediumRecruitmentApi` capability 1 is an optional reflection contract with
`Stock(owner)` and `ConsumeReserved(owner, key, unitGlobalId)`. It reads/debits
the exact `MediumState` used by production, the market and Armory counts.
An absent/unready economy returns -1 and disables only Medium-equipped offers.
TradingEnabled/market ownership do not govern consumption of stored equipment.

The pinned installed `GameRecruitmentAPI` holds `GameSimulationAPI.SyncRoot`
(the same `EngineInterface.threadLock` used by Medium) across its final provider
check, native purchase/verification, and the synchronous reservation callback.
The Garrison checks custom stock in that provider callback, debits it before
publishing the successful receipt, and rechecks every purchase in a bulk order.
No pending request reserves or spends armor. Failed native payments never call
the debit. Do not move debit to a UI update, event observer after publication,
or another thread: the check-to-commit lock is the required invariant. This
route does not introduce a general asynchronous reservation system. If the SDK
callback/locking contract changes, re-audit it before enabling custom payment.

`TryRegisterEquipmentV2` distinguishes consumers that verify `MediumArmorPaid`
and the changed Cataphract bill from older consumers expecting Heavy. The native
goods dictionary still contains only native goods; custom goods never reuse a
native ID. The unit receipt validates actual weapon, Medium and horse payment
before applying its Byzantine identity. Install all three components together.

Run the cross-component fixture in
`stronghold-static-preview/native-integration/checks/NativeIntegrationChecks.csproj`.
It loads the actual Medium API in a separate assembly, executes production
ledger/trade/recruitment/receipt code, and controls only native/GUI boundaries.
The key regression is buy five, recruit five Medium-equipped units, reject sale
of consumed stock, buy five, recruit again. Also test mixed units (four Vanguards
plus one Icon Bearer spend five swords and one Medium), individual shortages,
bulk limits, changed stock after enqueue, foreign/reused racks and save/load.

Prepare with `prepare_medium_recruitment_release.py`; install with
`install_medium_recruitment.ps1 -DryRun`, then without `-DryRun` while closed.
The coordinated installer validates all installed receipts, backs up six
DLL/metadata files and receipts, rolls back together on failure, and verifies
all other plugin/art/config files unchanged. No old save stock is inferred from
historical unit counts or automatically deducted retroactively.

The native successful trade validator at `0xD7080` calls the sound wrapper at
`0x2940` with **legacy sound ID 26** on both successful buys and sells. Medium
uses that same wrapper after committing the transaction, under the engine lock.
This is **not** `Enums.eSFX.FX_DRAWBRIDGE_CONTROL` (also numeric 26); the legacy
and Unity enums are different ID spaces. Never choose a similarly named sound
or replay native BuyGoods to obtain audio. Failed custom trades do not call the
success sound.

Production uses `BTN_RADIO_Image` and native N017/N018 button framing. Sprite3
is checked/pressed; normal and hover match native production behavior. Inventory
uses the native inventory button style with Sprite1 normal and Sprite2 hover.
Keep counts/decorative auto icons non-hit-testable. Record each supplied asset's
state, dimensions, source and hash; visually inspect normal and checked at their
actual UI sizes. A file called `selected` does not prove a visible selection.
R12 restores the stronger existing R10 Heavy checked image while retaining all
other R11 choices, including Medium's softer outline. No armor geometry changed.

Trade art has different framing from inventory art. R13 adds a lossless 81×84
alpha crop of the approved Medium inventory image, fitted inside native
`GameSpriteDims[SPRITE_GOODS_LARGE_ARMOUR]` (75×73 logical units): 70×73 for
trade, 35×36 for arrow neighbors. Native margins remain intact. Atlas source
pixels are not logical UI dimensions. Do not reuse a padded 100×100 inventory
image at its full canvas size in these native trade slots. All nine existing
inventory/production images are preserved; only the trade crop is new.

Existing button verbs, font sizes and hint text remain native/localized.
Medium's name and custom transaction-failure strings are currently English;
adding localization keys is separate from adding more goods.

## Verification and release procedure

1. Audit the installed native DLL, managed command callsites and native XAML.
   Retain a small hash/offset receipt rather than committing decompiled game code.
2. Run the pure selection, economy, visual-plan and market checks:
   `dotnet run --project runtime/economy/armorer-ui-checks/ArmorerUIChecks.csproj -c Release`.
   Add behavioral cases for the new good's ordering, restricted missions,
   ownership, lifecycle, pricing, capacity and failures.
3. Build the actual plugin against the installed game with warnings as errors:
   `dotnet build runtime/economy/ByzantineArmorerUI.csproj -c Release`.
   Rerun `research/verify_market_contract.py`, `research/verify_rack_identity.py`
   and the local `il-audit` tool when their interfaces change.
4. Stage through `build_armorer_ui_package.py`; hash the exact runtime and assets.
   Run `install_armorer_ui.ps1 -DryRun`. With the game closed, install and retain
   the prior receipted plugin. Independently verify every installed file hash.
5. Observe the game before calling it live-verified. Do not launch it without the
   author's request. Test the following matrix and record actual results:

| In-game check | Expected result |
| --- | --- |
| Armory without market | Available Medium icon looks normal; click cannot trade |
| Empty Medium stock + market + Armory space | Buy five; gold changes by 150; one native trade sound |
| Five Medium suits | Sell five; gold changes by 75; one sound |
| Shift held/released | 25/5 in label, total price and actual quantity |
| Too little gold/space/stock | No partial change; no success sound; native error presentation |
| Leather <-> Medium <-> Heavy | Both arrows and neighbor images agree; other categories/wrap still work |
| Leather or Heavy mission-disabled | Medium still participates independently |
| Native goods immediately before/after Medium | Native stock, prices, sounds and auto controls remain correct |
| Back, repeated opens, rapid arrows/trade clicks | No stale trade, wrong-good purchase or title bleed |
| Gold icon, amount, title, UI scaling | Same native positions/font and no duplicate labels |
| Medium trade icon and arrow neighbors | Native-sized artwork, correct aspect ratio and existing margins |
| Leather-only, Medium-only and mixed Armory stocks | Leather retains native art; Medium has separate lamellar piles |
| Equal-size Leather/Medium swaps; all four map rotations | Sprite identity updates; native rack placement retained |
| Other goods outside Armory | No lamellar substitution |
| Heavy/Medium production selection | Exactly one checked image; correct batch remains in progress |
| Save/reload, destroyed/reused rack, map switch | Ledger/selection do not leak or duplicate |

Offline passing checks are evidence for the logic and pinned interface, **not**
proof that the game displayed the screen or played the audio. Keep that
coverage distinction in release notes and the installation receipt.

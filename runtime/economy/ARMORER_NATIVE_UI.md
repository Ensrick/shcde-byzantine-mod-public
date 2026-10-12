# Armorer native GUI

## Current integration: 0.2.4, 2026-10-04

**Installed 2026-10-04T16:31:18.5960992-05:00.** Armorer 0.2.4 / Garrison 0.5.4 /
Units 0.1.43. The Units build uses an isolated copy of the latest installed
0.1.42 export plus the Medium receipt changes, preserving the newer Fire
Siphoner fixes. Shared unfinished combat edits were not deployed. All six
changed files, all 31 Armorer files, all 136 Units files, and ten backup files
were independently hash-verified. Other plugin/art/config files are unchanged.
Backup: `backups/medium-recruitment-20261004-163111-431`. No game launch;
live recruitment acceptance remains pending.

Coordinated with Garrison 0.5.4 and Units 0.1.43. Deployment authority:
`medium_recruitment_installed.json` and the individual installed receipts.

The October 4 session exposed a missing consumer connection. Medium trading
and Armory stock were real, but Garrison 0.5.3 never consumed Medium: Icon
Bearers cost only a sword, and Cataphracts still charged Heavy. The latest log
shows four Vanguards and one Icon Bearer spending five swords, followed by a
successful sale/rebuy of five untouched Medium suits. Armor rebuying could not
replace the exhausted swords. The corrected mixed bill is five swords plus
one Medium, since Vanguard's confirmed bill remains sword + gold.

`MediumRecruitmentApi` now exposes the same saved rack stock to the Garrison.
The native recruitment session rechecks stock immediately before each purchase,
then debits one suit in its verified reservation callback under the same engine
lock. Failed native purchases do not debit Medium. Icon Bearer pays sword +
Medium; Cataphract pays mace + Medium + native horse. Gold prices are unchanged.
V2 providers independently validate `MediumArmorPaid`; old consumer plugins
cannot purchase Medium-equipped units. The Garrison shows separate Medium and
sword stock counts and logs them when availability changes.

No art, native resource arrays, SDK binary or saved ledger format changed.
Existing saves retain their recorded stock; no speculative retroactive debit.
1512 controlled production-source checks execute the real ledger/reflection API,
purchase adapter and unit equipment contract. Buy/recruit/sell/rebuy, bulk
exhaustion, shortages, stale requests, split racks, ownership and save/load pass;
the existing economy/unit/art/audio checks also pass. Live acceptance is pending.

## Prior integration: 0.2.3, 2026-10-03

Installed 2026-10-03T20:59:08.8271808-05:00; all 31 installed file hashes
independently verified. Version 0.2.2 is preserved in
`backups/upgrade-20261003-205907-191`. The install receipt is the deployment
authority; 28 prior artwork/credit files are unchanged, with one market crop
added and only the runtime DLL/version metadata replaced.

The market now uses a lossless crop of the approved armor artwork, fitted into
the native Heavy trade icon bounds: 70×73 logical units, with 35×36 previous/next
neighbors. Native margins and all nine existing inventory/production button
images are unchanged. R13 adds only `medium_armor_market.png`.

Leather and Medium now have separate rack display piles. Leather retains its
native GM28 129–144 artwork. Medium has distinct 161–176 frame identities, with
lamellar substituted only inside a validated Armory building animation. Mixed
stocks retain both identities, and equal-size swaps trigger the native sprite
cache. Other buildings/goods retain their original artwork. The four native
rack positions, map rotation, capacity and saved inventory are unchanged.

The pinned drawer uses GM28 only for images >=32 and encodes rack object IDs
with a 4000 stride. These were traced through the native draw stream and managed
GameMap before implementing the scoped replacement. See
`research/rack_identity_contract.json` and [Adding goods](ADDING_GOODS.md).

Verification: net481 build with zero warnings/errors; 37 selection, 2758 economy,
4989 visual-plan and 17474 market assertions; pinned market/rack contracts.
The comparison image was inspected at native logical dimensions. New runtime
hook and visual acceptance remain pending the author's in-game test; no game
was launched or controlled by the agent.

## Prior integration: 0.2.2, 2026-10-03

Installed 2026-10-03T11:06:25.6752669-05:00. All 30 installed file hashes independently
verified; previous version preserved in `backups/upgrade-20261003-110625-116`.

The 0.2.1 custom market overlay has been removed. Medium now enters the actual
native mode-57 trade panel: original gold icon/wallet binding, text sizes and
margins, Buy/Sell controls, error animation, back button and goods arrows.
There is no extra Medium title or hidden category underneath an overlay.
The post-native refresh hook supplies Medium stock/prices and adds it between
Leather and Heavy in both directions, including mission-disabled neighbors.

Availability and market ownership are separate. The stock icon remains normal
before a market exists; opening/trading still requires an owned market. Trades
are five suits (Shift 25), at 30/15 per suit, with the native successful-trade
sound. Pending/stale custom selections never fall through to Heavy purchases.
Medium's auto-trade switch is hidden because that feature is not implemented;
native goods retain their own auto-trading. Singleplayer scope is unchanged.

R12 restores the stronger R10 **Heavy production checked** image; all other R11
asset choices remain, including Medium's softer contour. No armor geometry,
carry/rack art or production yield changes. Native stock-row counts and auto
markers no longer intercept icon input. The author's exact Heavy control
(Armory stock hover versus Armorer production selection) was queried and not
clarified; the checked-image correction addresses production selection. Native
Armory Heavy hover still uses the game's original I041/I042 images and style.

Verification: clean net481 build, 37 selection + 2758 economy + 413 visual-plan +
17472 market assertions; pinned native cycle/sound and XAML contract audit;
managed IL has one native Buy/Sell callsite, covered by the command hook.
**Live screen/audio validation is pending.** See `armorer_ui_installed.json` for
the exact installed package and backup; no game was launched by the agent.

For repeatable future work, use [Adding goods](ADDING_GOODS.md). It documents
native controls, command interception, lifecycle/identity guards, availability,
trade lots, sound ID namespaces, storage/production integration and a live QA
matrix. Historical descriptions below do not describe the current market UI.

## Prior installed fix: 0.2.1, 2026-10-02

Latest author test: Medium entry disabled, worker still carrying the native
Heavy shield, Armory stock invisible, and three suits per trip. Logs confirm
six Medium deposits; three is the configured base two plus native productivity
bonus. Production yield is unchanged.

0.2.1 separates Medium market availability from Heavy's native
`AllStoredGoodsVisible[24]`/`trade_buy_amounts[24]` gate. Medium trading defaults
on and still requires an owned market, gold and shared Armory space. R11 softens
only the selected contour; approved R10 normal/hover art and camera are retained.

World art is now included: 256 native carry poses/masks route by the actual
carried Medium batch, including both intermediate frames and all eight facings.
The original workbench and Heavy carry remain native. The approved R4 leather
rack appearance replaces GM28 images 129–144 as requested. Medium contributes
to those native display piles, without being credited as native Leather stock.
The pinned Armory update's four display fields supply placement, visibility,
rotation and draw order. See the detailed derivation in the research document.

Validation: zero-warning build; 37 selection, 2758 economy, 413 visual-plan
checks; every carry atlas cell/mask verified and all 256 poses inspected on
contact sheets; 16 approved rack images preserved; 30-file installer dry run
passes. Full-walk author approval and new runtime in-game validation are pending.
Installed after the other worker closed the game. All 30 installed hashes were
verified and the previous plugin preserved in a scoped backup. No game was
launched. `armorer_ui_installed.json` remains the deployment authority.

## Prior installed build: 0.2.0

The author requested functioning production buttons and market controls, native
button feedback, a more side-facing Medium icon, and a selection outline.
The installed package uses the author-approved GUI R10 normal 50mm view
(39.598-degree FOV) with symmetric shoulders and corrected native button art.
The earlier
0.1.0 UI-only description below is retained as history, not current behavior.
The 0.1.0 game log confirmed that its buttons received Heavy/Medium clicks.

- Heavy/Medium selection queues the next batch; existing work and carried goods
  keep their identity. Medium consumes native iron at the native debit, produces
  a saved workshop batch, then uses the existing worker movement and delivery.
- Each Medium batch applies its base yield through the native productivity
  helper once at pickup. Medium output bypasses the native Heavy stock write;
  no fictitious native resource index is passed to the engine.
- Medium occupies actual Armory records identified by slot, global ID and owner.
  Native capacity/free-space hooks and the goodsyard-add guard account for it.
  Full/unreachable destinations retain undelivered suits for another path search.
  Completed workshop stock survives replacement of its worker. Carried stock is
  lost on carrier death, and destroyed/captured Armory allocations are discarded.
- The native Armory row, market weapons row and price list have a Medium entry.
  It opens native-styled Buy/Sell buttons with real wallet/stock transactions.
  Click trades one suit; Shift trades five. Failed transactions change neither
  stock nor gold. Native armor trading availability and an owned market are
  required. Stock, forging/ready/carry phases and batch yields save with the map.
- Production normal and hover use the same artwork, matching native workshop
  radio controls. Pressed/checked uses the actual native empty N018 selected
  button; normal uses N017. The custom contour matches the thin pale native
  outline and soft glow. Inventory hover keeps its separate native brightening
  convention. R10 retains original symmetric shoulders, 30-degree turn and
  6-degree camera elevation; its full silhouette is centered and 5% smaller.
  The author approved the normal 50mm comparison column (labeled 39.6 degrees)
  and authorized installation. R3 remains a preserved prior approval checkpoint.
  No carry/rack atlas was changed in this update.

Balance assumptions are configurable in `ByzantineArmorerUI.cfg`: Yield=2,
BuyPrice=30, SellPrice=15. Native forging duration is preserved; the older 1.5x
duration proposal is not implemented or claimed approved. This build supports
singleplayer production and manual trading. AI demand, autotrading, multiplayer,
Garrison consumers, carry compositing and world rack deployment remain separate.

Verification: zero-warning build against the installed assemblies; 37 selection
checks and 2,757 economy assertions (including all shared-capacity boundaries,
atomic failed trades, save truncations and replacement workers). The installed
DLL file is pinned to FBCB9319..., its complete Armorer function is hash checked,
the three hook entry points must still match original bytes, and native struct
sizes/offsets are checked. Offline PE audit found no relocations in the hashed
Armorer function. These checks do **not** establish live gameplay success.

`armorer_ui_installed.json` records the exact final DLL and all 12 installed
files. The installer verified the previous receipt, preserved that plugin in
`backups/`, installed with the game closed and checked every hash. No game was
launched. Live QA of 0.2.0 remains pending.
The R10 installation changes only nine images and attribution text; runtime DLL
and info.json are byte-identical to the previous installed 0.2.0 package. The
existing runtime checks above were not rerun for this art-only update.

Expected log evidence on the next run:
`Medium economy ready`, `Armorer native GUI ready`,
`Medium stock and native market controls attached`, `Medium batch started`,
`Medium batch forged`, `Medium pickup`, `Medium delivered`, `Medium market`.
Start one Heavy and one Medium Armorer; switch modes during work and delivery;
save/reload with output in each stage; test a full/deleted Armory and market
buy/sell with empty stock, insufficient gold and a full store. Keep live findings
separate from the offline assertions above.

## Historical 0.1.0 implementation

**Installed 2026-10-02:** `ByzantineArmorerUI` 0.1.0, seven files verified
against the package. Receipt: `armorer_ui_installed.json`. The game was closed
at installation. Next launch loads the plugin; live UI QA remains pending.

User: "No option in-game at the armorer building. When I click on it, I should
see those two options using native GUI."

`ByzantineArmorerUI` adds two real Noesis radio controls to the existing
`HUD_Buildings.InBuildingLayoutRoot`. It uses the loaded Blacksmith
`ProducingSwords.Style` (`BTN_RADIO_Image`), the same 57px sizing and
380/437px positions, and approved R3-derived Heavy/Medium button images.
No browser or Unity IMGUI overlay is involved. The native workshop background,
worker controls, pause, help and building sketch remain in place. Only the
generic description text is hidden while this Armorer selector is visible,
then restored on exit. Other workshops keep their existing controls.

Visibility checks the installed game's `Enums.InBuildingModes`
`INSIDE_ARMOURERS_WORKSHOP` (16), current building selection, live Armorer type,
alive state and native building panel visibility. Clicks revalidate array slot,
global ID, owner and local player; multiplayer changes are disabled. The UI
driver survives scene changes and attaches again when HUD_Buildings is recreated.

The requested selection is persisted per building global ID and owner through
`ModSaveDataAPI`, with map-unload clearing and Heavy as the old-save default.
This UI state is intentionally distinct from produced/current/carry identity.
**Medium production is not implemented.** The panel explicitly says
"Medium production is not available yet" when selected; native Heavy output
is unchanged. There is no invented goods ID, stock conversion, new price,
yield, duration, or completed-batch relabeling. The separate resource work in
`MEDIUM_ARMOR_RESEARCH_2026-10-02.md` remains required.

## Build, package, install

1. `dotnet build runtime/economy/ByzantineArmorerUI.csproj -c Release`
2. `dotnet run --project runtime/economy/armorer-ui-checks/ArmorerUIChecks.csproj -c Release`
3. Run `build_armorer_ui_package.py` with the local Pillow Python runtime.
4. `runtime/economy/install_armorer_ui.ps1 -DryRun`
5. With the game closed, `runtime/economy/install_armorer_ui.ps1`.

The new plugin directory contains seven receipted files. The installer verifies
every size/hash, refuses unknown existing files and never rewrites the extender,
native XAML, other plugins, art atlases or user config. New-install failures move
the partial folder into a scoped backup. `-Rollback` verifies the receipt then
moves only this plugin folder into backups; the game must be closed.

Actual evidence: build against installed assemblies succeeded with zero
warnings/errors; 37 offline checks cover per-building/owner selection, stale
clicks, slot reuse, invalid choices, save round trips, deterministic saves,
malformed and duplicate records, map unload and old-save fallback. Packaging
checks all approved R3 icon hashes and source button dimensions. These are
offline checks, not a claim of observed in-game appearance. The installed
receipt, when present, records deployment separately from live QA.

Logs distinguish startup, native attachment, selected workshop and clicks:
`Armorer native GUI ready`, `Armorer controls attached to HUD_Buildings`,
`Armorer panel shown`, `Armorer choice saved`.
After installation and the next launch, select an own Armorer and switch
between Heavy and Medium; reopen it and save/reload. Check a Blacksmith,
Fletcher, Armory and reports to confirm the custom controls disappear.

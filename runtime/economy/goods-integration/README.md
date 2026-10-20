# Medium armor goods integration â€” issue58

Author request October8, 2026: add score-screen entries and goods enable/disable
mission options for custom scenarios/skirmish, accounting for restricted
invasion/economic maps and all surfaces touched by a new good.

State: **INSTALLED0.1.1 / author acceptance pending**, from commit
`f441278118cb2afcadb7683f9cd9975efb7b0607`; authoritative installation receipt
`runtime/abi/receipts/20261011-224110.json`. The current Armorer dependency is
0.2.5 (`runtime/abi/receipts/20261011-224158.json`). See `installed.json`
`currentDeployment` / `supersededBy` for the current pointer.
Historical 0.1.0 receipt fields, its 90 checks and ABI24/5 result remain preserved;
this metadata reconciliation records no new install or runtime/author acceptance.
No game launch or input. Companion issue:
https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/58

**0.1.1 INSTALLED 2026-10-11 22:41 over 0.1.0, author verdict pending (FWP-D1-02;
receipt runtime/abi/receipts/20261011-224110.json).** 0.1.0 failed at every launch on SE
2.14.1 ("Path is empty"): the loaded Assembly-CSharp has no Location because it is loaded
from memory; SE's KillSwitch preloader targets it, with an empty Patch body (SE v2.14.1
src/SHCDESE.KillSwitch.Preloader/KillSwitchPatcher.cs:16, :160) [BepInEx load-from-memory
detail unverified]. 0.1.1 hashes `Path.Combine(BepInEx.Paths.ManagedPath,
"Assembly-CSharp.dll")`, accepts the Armorer 0.2.4.1 and 0.2.5 builds, and its info.json
declares `GUID` ByzantineMediumGoods and `NetworkMode` 0. See CHANGELOG.md.

## Research findings and implemented candidate

The pinned native scenario `ScenarioViewTradedGoods` has a 6-column icon matrix.
`MainViewModel.ButtonScenarioStartingTraderToggle` updates a fixed25-slot trade
availability array and sends `Scenario_Set_Trading`. Its All/None commands are
1000/1001. These are **trading** restrictions, distinct from production rules and
the ability to equip goods already in storage. Never send a custom goods ID to
this native command or extend its fixed buffers.

The candidate uses the unused fifth cell of the armor row, the native Heavy
button's style/geometry and localized native On/Off text, with the approved
Medium icon. All/None includes Medium. A conflicting occupied UI slot refuses
attachment. The switch writes a separate map rule through `ModSaveDataAPI`,
which explicitly supports both map and gameplay saves. Custom skirmish maps use
the same saved map rule; there is no new frontend skirmish override in this round.

Rules are Legacy/Allowed/Disabled. An explicit rule is independent of every
native good. Legacy maps lacking a Medium rule allow trading only when all20
native tradable goods are allowed; restricted legacy missions require an explicit
Medium opt-in. This conservative default prevents a new market good bypassing
old mission restrictions. Market ownership, stock and global Armorer trading
configuration remain separate prerequisites. Disabling trading leaves production
and existing equipment use intact, matching the native menu's meaning.

The existing Armorer is not edited, rebuilt or replaced. A separate plugin binds
to its exact shipped hash, private method signatures and thread-local batch
fields, verified in `ArmorerContract`. Both market availability and the committed
trade entry enforce the rule. Successful transactions/recruitment alone update
counters. The actual worker and output observation routes credit completed
forging and the native pickup bonus once, rather than observing stock changes.
Native forwarding happens exactly once; unrelated goods and exceptions retain
their original behavior. Observation errors log once per stage.

The score UI exposes an aggregate Weapons produced statistic; native SP score
and skirmish statistics have different formats. This round adds explicit
local-player Medium produced/bought/sold/equipped entries inside the existing
result control. It does not invent points or alter the native aggregate, rankings,
awards or leaderboard submissions. Aggregate production accounting still needs
an audited native counter comparison. Saved counters do not reconstruct output
from older saves or current stock. Historical Skirmish Masters screens deliberately
omit the current map's Medium counters rather than assigning them to an old game.

## Contracts and checks

The audited installed Armorer assembly is0.2.4.0, SHA-256
`6da4346cb295eedb21dfd110616fae298e253e59c1748942a91afe3ec8e2156f`.
0.1.1 also accepts Armorer 0.2.5 (FWP-D1-02), SHA-256
`be1de02329243e16b4508ecce2c065f1d29db85193b1b49e9f43122b8774fd67`; the managed game
assembly is hashed from `BepInEx.Paths.ManagedPath`, never from the loaded assembly.
Managed game assembly SHA-256:
`bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789`.
Native scenario XAML SHA-256:
`db3fe87f3bf4964051231b90e49bd780d42fca78a5d9503d225573c8440bd5f1`.
Official SE currency was verified against the fresh official GitLab releases API:
installed/latest2.14.1.0; hash
`b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780`.
Keep decompiled proprietary game code in ignored local research folders.

Run `dotnet build checks/GoodsChecks.csproj -c Release -p:GameDir=<game> -warnaserror`,
then `checks/bin/Release/net481/GoodsChecks.exe <game>`. The fixture first records
RED policy/statistics behavior without hooks, then executes the production
managed detours. It covers blocked/direct transactions, native prerequisite
forwarding, five/25-unit lots, failed trades/recruitment, independent equipment
use, base output/bonus, duplicate/failed/nested worker updates, exceptions,
detach, actual shipped private contracts, schema corruption, map/save separation,
duplicate unload and missing-payload map transitions. Native worker/GUI operations
are controlled boundaries; passing does not establish Unity/Noesis activation,
native aggregate scoring or live acceptance. The isolated CLR fixture's Cecil
redirect uses the shipped core; it changes no game loader/configuration.

Build the plugin with warnings as errors. Stage from a committed export with
`prepare.py --commit <sha> --game <game> --out <fresh ignored folder>`. Run the
existing guarded installer only through `install.ps1`. No game launch/input.
After every write require whole-install `AbiCheck --game <game> --native` and
retain the install receipt/rollback. A changed private contract requires a new
audit, not a relaxed hash check. The package carries no game code/art/dependencies.

## New-good integration matrix

Each new good needs an explicit row for every surface below. OPEN means the
feature or verification is missing, not that it can be silently skipped.

| Surface | Medium status / required next step |
| --- | --- |
| Stable identity/native buffer bounds | Existing separate ledger; candidate never indexes native arrays with Medium |
| Map goods/trading availability | Candidate independent rule and native editor control; live save/map-share/restriction QA OPEN |
| Legacy map/default behavior | Conservative restricted-map opt-in; author acceptance OPEN |
| Skirmish map rules | Same persisted map policy; all native/custom setup and restart variants require live QA |
| Frontend skirmish overrides | OPEN; no separate setup control in this round |
| Starting goods/presets | OPEN; Medium quantity not added to native scenario presets |
| Production availability/recipe/yield | Existing worker path; audit separate production restrictions rather than reusing trade policy |
| Cargo/delivery/storage/capacity/world racks | Existing distinct identity/ledger/art; regression and current installation reconciliation OPEN |
| Stock UI/market/category/prices/arrows/sounds | Existing integration; candidate policy reaches entry/navigation and transaction checks; live regression OPEN |
| Production/recruitment/trade statistics | Candidate counts real Medium events; old-save history unavailable; live comparison OPEN |
| Native score totals/awards/leaderboards | OPEN; audit native accounting before altering totals; no invented weights |
| Historical score records | OPEN; no custom historical payload/backfill yet |
| Recruitment/payment/failed bulk orders | Existing shared-ledger consumer; candidate counts only successful debit; preserve use of stored armor when trade is disabled |
| Objectives/event conditions/actions/resource pickers | OPEN; no custom native-array ID or objective alias |
| AI manufacture/purchase/equipment supply | OPEN; existing Medium singleplayer rules alone do not establish AI integration |
| Automatic trade | OPEN separate persisted threshold/execution implementation |
| Multiplayer/synchronization | OPEN; existing Medium economy is singleplayer |
| Save/load/new map/restart/sharing/old formats | Candidate strict custom schema, counters only in saves; actual archive/lifecycle integration QA OPEN |
| Icon states/hints/localization/accessibility/scaling | Approved Medium art reused, native On/Off localized; custom labels currently English; Noesis layout/scaling QA OPEN |

## Live acceptance required

Save/share/reload an invasion, economic and custom skirmish map with Medium on
and off independently of Leather/Heavy. Exercise All/None, an unbuilt market,
zero stock, arrows, stock shortcuts and direct trades. Verify trading restrictions
do not debit gold or change other goods, and stored suits remain equippable.
Observe a complete forge/bonus/delivery, buy/sell/recruit and a failed transaction;
compare the Medium result entries and native weapons aggregate. Check victory,
defeat, restart, old saves and switching to a map with no custom rule. Review
layout at supported UI scales. Do not close issue58 on offline checks alone.
## 0.1.2 readiness correction, offline qualified

Installed DLL `e39abdd2` calls MainViewModel.get_Instance at GoodsPanel.Update's
first instruction. Its persistent driver can reach this UI poll from LateUpdate
without checking publication. This static path is verified from the exact
installed DLL; it does not prove callback order or the startup exception cause.

The source correction uses a cached, validated private publication field and the
readiness flag. An unpublished VM stays unavailable; no getter or constructor is
invoked. Update reuses one read for its direct panel decision, standalone trading
checks read publication before accessing Noesis, and All/None uses its supplied
VM after forwarding native once. Policy, saves, counters and visuals are unchanged.

One existing GoodsChecks build/run passes 113 assertions with no warnings/errors,
Job active zero and stable source/environment bookends. It executes the actual
reader with a declared managed VM fixture and checks real shipped field metadata;
it does not execute GoodsPanel/AllNone's native UI. Installed baseline metadata
receipt `e500da79`, focused receipt `cb47b7d0`, and source packet `4a3b7562` are under
`_work/startup-resume-20261020-1/medium-goods-*`.

Current deployment remains 0.1.1. The separate 0.1.2 package is now qualified
offline from commit c0d69a1f against staged official SE 2.14.3: one production
build with zero warnings/errors, candidate ABI 1/0 errors/0 warnings, and proposed
32-plugin ABI 0 errors/15 retained warnings. Compiled metadata confirms version,
provenance and all eight selected readiness methods; target code was not run.
DLL `7bd83010` and info `75d8b0c7` form the two-file package, with explicit old-file
replacement hashes. Closed receipt `c3588f5c` and Root readback `ae250294` are in
`_work/startup-resume-20261020-1/medium-goods012-se2143-production-package-execution-3/`.
All four jobs closed with stable input/environment bookends. The earlier
preparation/controller failures are preserved; the actual SDK build ran once.
The immutable pending13 bundle is unchanged. Exact SE 2.14.3 approval, a current
coordinated selection, locked installation and actual silent launch remain
required before author testing. Issue58/S-ARMOR-05 and the startup issue remain
open; no native UI, NRE, stall or performance improvement is established.

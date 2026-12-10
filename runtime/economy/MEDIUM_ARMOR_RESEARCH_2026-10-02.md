# Medium armor: Armorer, sprites and resource feasibility

Research date: 2026-10-02. Scope: the author's Varangian chest-only direction,
native Armorer extraction, and a separate Medium armor good. This is an
offline asset/source/binary study. It does not establish in-game success.

## Recommendation

The feature is feasible as a mod-managed resource with native Armorer
movement and carefully extended production/storage transactions. It is not
an asset-only change. Keep the original worker, render the Nordwar chest as
a carried prop, and composite it into the finished-armor carry frames. Use
one Medium armor stock item for both scale mail and lamellar.

Use custom saved resource data rather than extending the native `eGoods`
enum in isolation. Native Heavy armor and native worker behavior should
continue through their original paths when Heavy is selected. A Medium
batch needs its own identity from iron consumption through workshop stock,
carriage and final Armory storage. An end-of-delivery stock conversion is
too narrow for the behavior actually found.

## What is available now

The [art package](../../art/medium_armor/README.md) contains the exact steel
chest candidate and all 1,184 native Armorer/workshop color sprites, with
original rects, pivots and hashes. The 256 finished-armor carry images have
matching exported native masks. Eight-direction GIFs are ready for review.

The extracted runtime assets are 2D sprites, not an editable worker skeleton.
No new worker animation is needed to keep the original walking and handling
motion. The separate workshop animation is also available, including the
workbench and metal workpiece visible in its 16 frames.

The chest candidate retains the original front/back lamellar shell and PBR
maps; other garment components and lower flaps were removed. It has been
visually inspected from three angles and at inventory size. It is not yet
composited onto the worker. Neither that art nor a live Medium resource is
approved or installed.

## Native production: measured behavior

Installed `CrusaderDE.dll` SHA-256:
`FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`.
The Armorer update is RVA `0x13CF30`–`0x13E0A5`. The current binary matches the
local decompile's fingerprint. All six extender Armorer signatures were
freshly checked and each has one match inside this function; see
[the numeric receipt](../../art/medium_armor/native_code_receipt.json).

| Stage | Native state / operation | Consequence for Medium |
| --- | --- | --- |
| Fetch iron | States 1–2, native good 6, empty/tool walk base 1 | Keep pathfinding and iron handling |
| Bring iron inside | State 3, walk base 257, adds iron to workshop local stock | The incoming material remains native iron |
| Start work | State 6 removes one iron, resets building work control, enters state 5 | Capture the production mode and batch identity here |
| Finish work | State 5 polls work control and adds one native good 24 to workshop stock | Medium must claim output here, before it becomes Heavy stock |
| Collect output | State 6 pauses, may process further available iron, removes workshop output, initializes carried quantity | Preserve the produced good's identity even if the UI mode changes |
| Find Armory | State 7, walk base 129, checks room for carried quantity | Select a reachable destination using actual remaining capacity |
| Deliver | State 8 checks capacity and deposits one item per delivery step, decrementing the carried count | Commit exactly once per delivered piece; keep failed items carried |
| Return | Empty walk / workshop entry transitions | Reset carry appearance when no Medium remains |

Walk base values are native one-based images; exported zero-based bases are
0, 256 and 128. The native renderer then adds `8 * phase + facing`.

The building helper at `0xB6240` controls/reset-checks production state. It
is **not** a complete forging timer: mode 2 resets progress; other modes
set activity and return the building progress/completion field. A proposed
1.5× duration therefore needs the actual progress-update path mapped and
tested. Delaying only the carry animation would not implement that balance.

### Output bonuses matter

At pickup, `0x18D940(worker, 1, 1)` calculates the carried amount using an
owner-dependent percentage, a global bonus branch, and saved fractional
remainder fields on the worker. It can return more than one item. This is
visible in the fingerprint-matched decompile; the precise gameplay meaning
of the global bonus flag was not established in this study.

Consequently, the existing prototype rule “one deposit = one iron = two
Medium suits” is not a complete live contract. A bonus delivery can contain
several deposit steps. Record iron debit once per production batch, apply the
chosen yield/bonus policy once, and move the resulting pieces from workshop
to carried to stored quantities. Never charge another iron or award another
whole batch just because the delivery callback fires again.

### The existing drop-off event is too late

The actual stock addition is `call 0xB6100` at RVA `0x13DA12`. The extender's
worker-aware `OnArmourerDropOffProduce` starts at `0x13DA1E`, after the add.
That ordering was freshly verified in the installed binary. The six public
Armorer hooks raise observational context events; they do not read back
mutated cancellation/output fields.

The general `OnGoodsyardAddGood` event can change arguments but does not
supply the worker. Its Post event does not report the actual native result.
The Armorer then updates a player-indexed counter, emits a native event and
reduces carried quantity without checking the add's return at that point.
The counter's exact gameplay meaning remains unverified. See the earlier
[deposit audit](DEPOSIT_HOOK_AUDIT.md) for the instruction-level evidence.

**Required extension:** one shared, worker-aware transaction boundary before
the real add, with verified worker/workshop/destination global identities,
batch good/quantity, capacity reservation, and explicit success/retry
semantics. It must control both the addition and the caller's subsequent
bookkeeping. Scoped context around the Armorer update is a possible design;
it is not an implemented guarantee. Broad Heavy-armor interception or stock
polling would misattribute simultaneous Heavy and Medium producers.

## Capacity is shared, not one new unlimited counter

The native Armory finder is `0xB9AA0`; its capacity helper `0xC6EA0` checks
Armory type, alive state, owner, and:

`free = 50 - sum(all 25 native goods counts in that storage record)`.

Although the finder receives a good argument, this helper's inspected body
does not use it to select a separate per-good capacity. The companion free
space helper `0xC6FC0` computes the same aggregate. Thus “50 Heavy plus 50
Medium in each record” would not match native storage behavior.

Recommended data model: quantities allocated to actual Armory storage
records/global identities, plus a derived per-player total. Count Medium
against shared space. Native additions, market purchases and other producers
must also see the space occupied by Medium; changing only Medium's own
capacity check permits later native deliveries to overfill storage.

This requires auditing all native stock-add/free-space paths, not only these
two helpers. Also handle Armory deletion, fire/destruction, ownership change,
unreachable entrances and delivery reservations. Do not silently leave an
unlimited player stock after its storage buildings are gone. The exact policy
for displaced goods should match the native behavior after live observation.

## Best art method

Use an offline composite to produce complete replacement worker frames.
It avoids relying on a separate prop renderer to guess whether the chest
belongs in front of or behind the native arm in every facing.

1. Keep each original color frame and pivot. Finished armor occupies slots
   128–255 and their `x` counterparts: **256 frames total**.
2. Render the same chest mesh from the corresponding eight orthographic
   directions. Fit scale from the carried bundle and hand contact; preserve
   the chest's proportions. Position/rotate it per animation phase instead
   of stretching one icon across all views.
3. Remove the old carried shield/armor silhouette. The native shader/team
   mask is useful evidence, but it is **not a semantic object mask**: it
   cannot reliably identify hands, white heraldry, outlines or hidden body.
4. Restore the visible hand/forearm over the new prop using a separate
   foreground mask. Where the old bundle exposed different body/background
   areas, make a small clean plate. The aligned empty walk can help, but its
   arm poses differ, so a whole-arm substitution is not safe.
5. Preserve the native worker's remaining colors/mask, feet, body placement
   and shadow. Clear team-color influence on the new steel prop. If its
   silhouette changes materially, clean the old bundle's shadow as well;
   preserving the entire old shadow blindly can leave a shield-shaped mark.
6. Check all directions, primary/intermediate transitions and the loop at
   native size. Front/side/back occlusion differs; approval of one view
   cannot establish the other seven.

The existing sprite routing in `runtime/preview/src/SpriteSwap.cs` already
binds renderers to native worker/unit IDs and validates identities for other
private variants. Extend that pattern for verified Medium carriers, including
the managed interpolation call that selects `x` after halfway through a
movement phase (`GameMap.cs:2634`). A global `body_armourer` replacement would
also change Heavy workshops. Select by the **carried batch**, not today's
production-toggle value or only the reusable worker array slot.

The workshop workpiece can later use a conditional version of its 16-frame
animation. Inventory icons, carried props, workbench parts and Armory piles
are separate render targets, even though they share one chest source mesh.

## UI, trade, saves, recruitment and AI

| Area | Existing support / evidence | Work still required |
| --- | --- | --- |
| Armorer choice | Native Fletcher/Blacksmith choice panels and extender XAML/ViewModel support | Add Heavy/Medium selection; queue changes until the current batch/carry is settled |
| Armory stock UI | Installed `HUD_Buildings.xaml`: eight native icons, 50px wide; Heavy uses `AllStoredGoods[24]` | Add a separate Medium property/control; re-space the row and market button, keep native bindings |
| Market | Custom ViewModels/commands and native wallet operations exist | Atomic gold/Medium transaction, shared storage capacity, zero/full cases, configured quantities/prices |
| Save/load | `ModSaveDataAPI.RegisterModDataHandler` embeds mod data in map/save archives; used by this repo's units | Versioned workshop batches, carried goods, Armory allocations, reservations and identity validation |
| Recruitment | Existing ledger reservations and Garrison payment path | Reserve Medium together with native weapon/gold/peasant/horse costs; rollback if creation fails |
| AI | Native AI fields cover native goods only | Custom Medium demand, production-mode decisions, buying/selling and recruitment reservations |
| Multiplayer | Extender supports tick-aligned chore transport | Deterministic identities and transactions, synchronized commands/config, save/reconnect tests |
| World Armory piles | Native `tile_goods`/`anim_goods` sprite families and resource-visual update APIs exist | Map the stack placement/occlusion path; add a count-driven Medium pile tied to its real storage allocation |

Native `eGoods` ends at Count=25 and the managed HUD refresh loops exactly
25 resource entries (`MainViewModel.cs:34740`). Extending a C# enum or adding
an `AllStoredGoods[25]` binding does not extend the native arrays, saves, AI
or UI snapshot. Do not pass an invented good ID to those APIs.

Use the game-associated Save Data API rather than one global persistent JSON
file. Loading an older save must restore its own economy, including output
inside workshops and in workers' hands. Do not infer existing Heavy stock
was Medium when importing an old save with no Medium data.

For multiplayer, use chore transport for user actions such as mode switches,
trades and purchases, with ownership checks on the command handler. The
ledger currently creates local `Guid.NewGuid()` tokens; these must become
synchronized or deterministic before a multiplayer claim is possible.
Deterministic production should execute once on each peer, not be credited
again by an extra broadcast. Validate in singleplayer first.

The actual native mapping for a **ninth good's world pile** has not been
completed. The recommended direction is a separate count-driven sprite tied
to an Armory storage record, with correct camera rotation and roof/layer
occlusion. Do not replace Heavy's pile globally or fake Medium by adding
Heavy to native stock; that would make it spendable as Heavy armor.

## Existing prototype and next implementation order

`LamellarLedger.cs` is useful groundwork: reservations, duplicate receipts,
mode identities, trades and serialized state, with the previously recorded
97 offline assertions passing. It was not changed or re-certified as a live
adapter here. It has a per-player stock total and a fixed one-to-two deposit
conversion. It still lacks the complete workshop/carry/allocation model,
shared native capacity integration, production timing and multiplayer
identity policy discovered above.

1. Approve the simple chest source and finish the 256 carry composites, with
   front/side/back and intermediate-frame review before export/deployment.
2. Add a read-only trace of actual iron debit, work completion, workshop
   quantity, pickup amount, capacity selection and delivery. Compare normal
   and bonus output and two mixed-mode workshops. Do not ask the author to
   launch until the diagnostic build actually contains those checks.
3. Implement the batch/workshop/carry/storage ledger and transaction hooks,
   initially with existing native timing to isolate accounting from balance.
4. Wire Armorer choice, Armory count/icon and game-associated save/load.
5. Implement trade and confirmed unit consumers, then world piles and AI.
6. Map/test adjusted production progress if the proposed duration is adopted;
   add multiplayer only after the singleplayer transactions are reproducible.

Minimum live acceptance: one iron consumed once; no accidental Heavy output;
Heavy and Medium producers coexist; quantity bonuses don't duplicate batches;
full or destroyed Armories don't lose carried output; switching modes cannot
relabel work already made; save/load at every stage preserves totals; native
weapons respect Medium's occupied space; failed trades/recruitment spend
nothing; all eight carry views retain correct hands, masks and pivots.

Production yield, duration and prices remain proposals. In particular, one
iron → two suits in 1.5 Heavy cycles and 30/15 buy/sell are not approved
defaults. Confirmed Medium consumers in current design are Cataphract and
Icon Bearer. Vanguard's Medium requirement remains a proposal; Hoplite still
uses leather and Varangian remains gold-only.

## Sources and scope of verification

- Fresh local DLL/asset fingerprints and all six Armorer signature matches:
  [native code receipt](../../art/medium_armor/native_code_receipt.json) and
  [asset inventory](../../art/medium_armor/native_inventory.json).
- Fingerprint-matched native decompile in sibling `ranger-sprite-prototype`,
  `vendor/runtime-research/Serpens66/_inspect/CrusaderDE-Native-Baseline/`:
  Armorer update line 182103; work control 104226; Armory finder 106457;
  shared capacity 113749; quantity helper 224941. Decompiled names/semantics
  are treated cautiously; unconfirmed counter/timer meanings are stated above.
- Extender checkout `f8d51730fcb54b25af43d3c9348d57db058e077f`:
  `BulkUnitDetours.cs:538–604`, `BulkBuildingDetours.cs:638–673`,
  `Interop/GameBuilding.cs`, `Interop/Enums.cs`, `API/ModSaveDataAPI.cs`.
  The checkout contains unrelated changes; it was read, not modified.
- [Extender Asset API](https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/docs/guides/asset-api.html):
  source-pixel override, masks, pivots, partial atlases and provider scope.
- [Extender XAML API](https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/docs/guides/xaml-api.html):
  targeted UI patches and custom ViewModels.
- [Extender Networking API](https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/docs/guides/network-api.html):
  chore transport and registration/synchronization requirements.
- [Save Data API source](https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/blob/main/docs/guides/save-data-api.md):
  verified against the local guide and implementation, including archive and
  unload callbacks. Generic persistent-file storage is a different facility.
- [UnityPy](https://github.com/K0lb3/UnityPy): actual extraction used 1.25.3,
  with the same sprite mesh/crop operation for color and mask.

Checks completed: original chest source hash retained; 40 donor components
identified; chest-only Cycles views inspected; 1,184 color sprites exported;
256 carry colors and matching mask dimensions checked; pivot-aligned offline
previews inspected; native fingerprint and hook locations verified. Not
completed: carry compositing, worker/prop contact review, ninth-pile routing,
live hooks, in-game economy/animation tests or author approval.

## 0.2.1 correction — native rack routing and carry integration

The earlier unfinished-world-art statement above is historical. The new package
contains 256 carry frame/mask composites and the 16 author-approved R4 rack
images. Native workbench art remains unchanged. All carry frames were reviewed
on four contact sheets; full-walk author review and live runtime QA are pending.

The decisive native routine is Armory update RVA `0xAF210` through `0xAFA1A`,
SHA256 `c86f092a1020560493eaaf20762abc1376536b015e2b2828b52492b19ed6110a`.
Its global dispatch slot is at RVA `0x8F9BE4` (RIP-relative read at AF224).
The building manager starts at `0x64CCBB0`; its first record has offset `0x5C`.
Native manager-relative field offsets must subtract that prefix when accessing
an actual `GameBuilding*`. Confusing the two would corrupt unrelated fields.

At AF781–AF7B9, it loads the eight native weapon/armor counts. AF8C6–AFA02
selects the largest remaining pile four times, up to 16 per display. Ties favor
bow, crossbow, spear, pike, mace, sword, Heavy, then Leather. Image bases are
32, 48, 64, 80, 96, 112, 0, 128 respectively. Four native animation image fields
are actual building offsets `0x5C`, `0x64`, `0x7C`, `0x84`. Display enable is
`0x34`; native visibility short is `0x9E`. The recent-stock timer at `0xA4`
is set to 100 by native stock changes and is mirrored for Medium changes.

The post-update hook includes Medium in the Leather-family display count only,
using the requested lamellar replacement. It never writes native goods or total
stock/capacity fields. The native engine owns rack coordinates, rotation,
layering, object IDs and culling. Up to four displays remain the native limit.
Existing Leather stock also uses the lamellar appearance, as the user requested
overriding that native art family; its inventory remains separate.

Managed `SpriteMapping.SetBodySprite` uses GM102 image-minus-one for body slots,
and GM28 image directly for rack frames. `spriteLoader` registers anim_goods
with `plainShader: true`, so the custom rack images safely retain the native
plain material and transparency. Carry has private color/mask atlases with seven
native foot-clipping material variants. Unit visual spawn/interpolation events
bind renderers to live worker slot/global ID/owner and carrying-batch identity.
Changing workshop selection cannot relabel a load already in transit.

Offline evidence: zero-warning build, 37 selection + 2758 economy + 413 visual
plan assertions, all 256 atlas-cell/mask hashes and alpha margins, 16 unchanged
rack images, 30-file installer dry run. Log messages distinguish route startup,
actual rack fields, actual managed rack painting, and actual carry painting.
Market diagnostics report its own gate and the old Heavy flag separately.
No game was launched by this agent. Installation status belongs to
`armorer_ui_installed.json`; the new native/rendering paths require live QA.

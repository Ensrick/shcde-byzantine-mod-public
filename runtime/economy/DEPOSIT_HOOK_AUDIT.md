# Lamellar deposit hook: static feasibility audit

**Result:** the installed game does route an Armourer's completed Heavy Armour
deposit through the extender's `OnGoodsyardAddGood` detour. For an ordinary
positive-capacity call, changing `Add` to `false` makes the native function
check capacity and return success without writing the item. However, the
current two public events do **not** form a safe, exact-worker, atomic
Heavy Armour-to-Lamellar replacement. This is a source and binary audit only;
no game process was launched and no hook or ledger was changed.

## Audited build and hook sites

The native file was the installed
`Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll`
(SHA-256 `FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`).
The extender source checkout was commit
`f8d51730fcb54b25af43d3c9348d57db058e077f`; it contained unrelated local
changes, which were not used or edited for this audit. RVAs below are relative
to the native DLL image, not process addresses.

| Site | Extender AOB signature | Unique installed-binary match |
| --- | --- | --- |
| `c_game_add_good_to_goodsyard` | `48 89 5C 24 ?? 48 89 6C 24 ?? 48 89 74 24 ?? 48 89 7C 24 ?? 41 56 48 83 EC ?? 44 8B 74 24` | RVA `0xB6100`, file offset `0xB5500`, native function ends at `0xB6219` |
| `c_game_unit_armourer_update_dropoff_produce_hook` | `44 8B C6 48 69 C8 ?? ?? ?? ?? 4A 0F BF 94 29` | RVA `0x13DA1E`, file offset `0x13CE1E`, within Armourer update function `0x13CF30`–`0x13E0A5` |

The signatures are installed by
`shcde-script-extender/src/SHCDESE.BepInEx/Detours/BulkBuildingDetours.cs:87-89`
and `BulkUnitDetours.cs:586-594`. The latter source's comment at line 544
already describes this point as produce that **“has stored it.”**

## Armourer native call order

The matched Armourer function has this direct path (disassembled from the
fingerprinted DLL):

| RVA | Observation |
| --- | --- |
| `0x13D9CF`–`0x13D9D6` | Calls a destination/capacity helper at `0xB9AA0`; branches away when its result is zero. This is a separate pre-check, not an `AddGood` call with `bAdd=0`. |
| `0x13D9E3`–`0x13DA0F` | Sets native `good=0x18` (`STORED_METAL_ARMOUR`), `addAmount=1`, `capacity=0x32` (50), `bAdd=1`, and a destination building slot/global ID. |
| `0x13DA12` | `call 0xB6100`: the actual goodsyard/armoury addition. |
| `0x13DA1E` | The extender's `OnArmourerDropOffProduce` context-hook instruction begins. It executes **after** the add call. |
| `0x13DA3B`, `0x13DA5E` | The caller increments another native counter and decrements the worker's carried-produce count. It does not test the add call's return between `0x13DA12` and those updates. The exact meaning of the counter at `0x13DA3B` is not established here. |

`0x18` matches the zero-based `eGoods` enum's `STORED_METAL_ARMOUR` in
`shcde-script-extender/src/SHCDESE.BepInEx/Interop/Enums.cs:40-69`.
`OnArmourerDropOffProduce` provides a worker slot `UnitId`, but its context
callback only raises a Pre event and never reads mutated `UnitId` or
`SkipOriginalFunction` back (`BulkUnitDetours.cs:586-594`). In particular, it
cannot identify the worker *before* the goodsyard Pre event fires.

## What `bAdd=0` actually does

The native add function compares the supplied building global ID, computes
`newCount = oldCount + addAmount`, and rejects a negative or over-capacity
count (`0xB6152`–`0xB6191`). At `0xB6191` it tests `bAdd`; with zero it jumps
to `0xB620F`, returns `1`, and skips the stock write and downstream update
calls at `0xB6198`–`0xB620A`. Thus, for the Armourer's positive capacity of
50, `bAdd=0` is a successful capacity probe when all earlier checks pass.
It is **not** universally side-effect free: with `capacity=0`, the special
branch at `0xB615B`–`0xB6163` writes the tile's count to zero and returns
failure. Nor is `AddAmount=0` an equivalent cancellation: with `bAdd=1`, the
function still takes its write/update branch after passing checks.

The extender's `OnGoodsyardAddGood` Pre args expose mutable destination ID,
global ID, good, amount, capacity, and `Add`. The detour forwards those
mutated values to `Original` (`BulkBuildingDetours.cs:647-667`). It **always**
calls `Original`; it does not honor `SkipOriginalFunction`. It then raises a
new Post event constructed from the *original* input values, without the
native result (`BulkBuildingDetours.cs:669-671`). The event's `ReturnValue`
property is read-only and remains zero
(`EventAPI/Buildings/AddGoodToGoodsyardEventArgs.cs:6-29`). The public API's
`AddGoodToGoodsyard(..., add=false)` documentation likewise describes this
as a check without an addition (`API/GameBuildingManagerAPI.cs:606-628`).

## Safety conclusion for Lamellar

A subscriber could set `Add=false` on some Heavy Armour add calls and the
native store would not receive that item. That alone is **unsafe** as a
Lamellar conversion:

1. The shared goodsyard event has the *destination*, not the producing
   Armourer worker/workshop. Several Heavy Armour producers can share an
   armoury, so destination, good and amount do not identify which workshop
   was set to Lamellar mode. The exact-worker observation comes too late.
2. The Armourer caller proceeds with other native bookkeeping and consumes
   its carried item even if the detoured add is merely a probe or fails. The
   goodsyard Post event does not report success. Suppression plus virtual
   credit therefore lacks one reliable commit/rollback boundary.
3. Raising `AddAmount` to two is not a safe substitute. The caller pre-checks
   room for **one** item. At 49/50 stock, two would fail the native add's
   capacity check while the caller still consumes its item.
4. The detour is shared by many native callers, not just Armourers. A broad
   predicate would also affect ordinary Heavy Armour production and other
   goods routes.

The existing `LamellarLedger.TryReplaceDeposit` contract needs a truthful
native-suppression claim under an engine lock. The current public hooks cannot
provide that claim for an exact worker. A shared extender change should hook
the Armourer's actual deposit transaction **before** `0x13DA12` (or pass
verified worker/workshop global IDs through a scoped hook), report the native
result, and define how the caller's post-deposit bookkeeping is handled.
Any implementation must be validated against this DLL fingerprint and then
tested in game with two Armorers sharing an armoury, a full armoury, a mode
change, and interrupted/deleted workers before Lamellar production is enabled.
## Current production-path audit, 2026-10-20

Medium production is deployed: Armorer0.2.5 DLL `be1de023` and info `9fe5a37e`
match receipt `runtime/abi/receipts/20261011-224158.json`. Current MediumEconomy
(`84a07198`) and MediumState (`bc766fb5`) sources are byte-identical to that
receipt's source1d70ac2a. This is a receipt/source join, not independent installed
IL or live callback verification. Goods0.1.1 is separately deployed. The old
P-11 source-only/no-live-good summary is superseded; author acceptance stays open.

Fresh passive disassembly confirms the same pinned native DLL `fbcb9319` and
worker-body digest `93e24b03`. Two distinct transaction gaps remain:

- State6 calls the iron debit at `0x13D6C7`; current UpdateWorker allocates and
  registers the Medium batch only after observing that debit/state5 transition.
  Admission failure can therefore occur after native work has begun. A future
  admission must respect the native signed16 timer and existing ready-output mask.
- Delivery calls native AddGood at `0x13DA12`, then unconditionally updates the
  owner-indexed counter (`0x13DA3B`), invokes `0x19D030` and decrements carry
  (`0x13DA5E`). Current OnAdd suppresses Heavy before a fallible Medium deposit;
  the later wrapper repairs carry only. It cannot undo those success effects.

The existing extender observation at `0x13DA1E` must remain intact. A proposed
pre-delivery aperture at `0x13D9DC` could distinguish ordinary, accepted Medium
and refused Medium paths; branch relocation/register/stack semantics and exact
RedBird continuation support still require verification. An accepted path would
preserve existing success bookkeeping once. Refusal must retain already-made
stock and skip success effects; it must not refund the earlier valid iron.
Native counter/event meanings remain unresolved. Normal tick lock ownership is
now established statically below; runtime and alternative entries are unproved.
The cancellation stub still requires implementation and qualification.

Private exact instructions, source/install joins and independently reviewed
plan are under `_work/startup-resume-20261020-1/p11-deposit-precall-audit-1/`
(report `a2dc8f58`). No native target code ran and no hook, ledger, production
policy, save schema or installation changed. Real coexistence, shared/full
Armory, worker deletion/capture, productivity and save/load tests remain pending.
### Shipped hook capability and normal tick serialization

Staged official2.14.3 ships RedBird1.5.0; its four inspected assemblies match
the cached official package byte-for-byte (X64 `e085b83b`, repository3a9377e1).
The actual ContextHookDelegate receives GPR/flags context with no RIP or
continuation field. Placement and InstructionSelector choose displaced replay
at generation time; ordinary AddContextHook always resumes at the fixed end
of its displaced span. Neither changing saved RSP nor Placement.Suppress
provides per-invocation cancellation.

The public lower-level AddInline generator can express custom branches, but
none was implemented or generated here. At13D9DC the minimum14-byte patch
displaces18 whole-instruction bytes and ends13D9EE,48bytes before13DA1E.
Patching at13DA12 would displace15bytes and overlap that observer. The custom
stub must qualify exact normal replay, accepted/refused destinations, decision
channel, register/flags/stack liveness, exception behavior and coexistence;
the package's All-register option is not proof of SIMD or incoming-flags
preservation. Sealed capability report `6ddf760c` is under
`_work/startup-resume-20261020-1/p11-redbird-context-capability-1/`.

Normal shipped dispatch is now traceable under EngineInterface.threadLock:
EngineInterface.run enters Monitor atIL001D and calls DLL_RunTick atIL0222;
native86680 reachesCDE60, whose chained body calls182B00 atCE239; the dispatcher
uses unit-type slot321D50 for Armorer20, which points to13CF30. The synchronous
call returns before managed finally releases the same lock atIL0291. This
static chain supports a bounded Monitor.IsEntered precondition for Medium
transactions; it does not justify masking unknown entry by acquiring another
lock. Actual installed hook entry, alternative plugin calls and runtime
coexistence remain unobserved. Lock report `89d12408` and exact inputs are under
`_work/startup-resume-20261020-1/p11-worker-lock-audit-1/`.

These read-only findings reduce the implementation unknowns; they do not prove
atomicity or repair production accounting. No build, hook construction, native
target invocation, game launch or installation occurred in either follow-up.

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
match receipt `runtime/abi/receipts/20261011-224158.json`. At collection, MediumEconomy
(`84a07198`) and MediumState (`bc766fb5`) sources were byte-identical to that
receipt's source1d70ac2a; the later narrow State correction is recorded below. This is a receipt/source join, not independent installed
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
Native counter/event meanings are resolved in the follow-up below. Normal tick lock ownership is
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
### Finished-stock correction and delivery follow-up, 2026-10-20

Only Ready-batch worker adoption has a qualified source correction. The new key
is inserted before removal of the old key or identity mutation, so insertion
failure preserves already-made stock. The same actual MediumState.AdoptReady
regression ran against the old and corrected sources. A controlled Dictionary
comparer throws at the actual new-key Add: the old method exits1 at the exact
preservation assertion; the corrected method passes all three new assertions
and the existing five managed suites. Both builds have zero warnings/errors.
The private handled entry boundary is identical in both runs and changes no
production/test method body. This is not real OOM, a native worker invocation,
rendered UI testing or full production compilation.

The bounded run completed in5.85s, left zero owned active processes, and preserved
all declared inputs and persistent environment values/types. Result `c9d8702a`
and Job receipt `4462bc94` are under
`_work/startup-resume-20261020-1/p11-ready-adoption-checks-job-1/`.
The full pre-iron draft `f03c1347` remains rejected and private: retaining an
ordinary Forging row after ambiguous native entry is not recovery, and restoring
masked iron could overwrite a nested change. The small adoption fix does not
resolve either problem. Save/load bytes/schema, output/pickup/yield and delivery
are unchanged. Installed Armorer0.2.5 and the held Goods0.1.2 package are unchanged;
a later production version needs coordinated contract/build/install/launch gates.

Passive native and shipped-managed tracing now identifies delivery success
effects precisely: `13DA3B` increments aggregate weapons_produced; `13DA4B`
queues owner-gated Weapon_Stored(3), adding one toward Store_1000_Weapons;
`13DA5E` decrements native carry, and the existing latch can queue
FX_STOCK_WEAPON(39). The aggregate is displayed/ranked in the mission-over UI
and can contribute its one-point production award. This establishes reachable
effects, not an observed live overcount or every scoring formula.

An accepted Medium deposit must commit one virtual suit/carry decrement and
execute that native success tail once. A retry must retain the load and skip
all success effects. Medium's separate Goods Produced metric is already credited
at forge/pickup and must not be credited again at delivery. Bookkeeping report
`8bfc904b` is in `p11-delivery-bookkeeping-audit-1` under the same private root.

Public RedBird AddInline plus X64FastcallSafe offers a concrete single-hook
route, following the existing SDK finder-hook pattern. The delegate can use a
64-bit RAX decision and custom branches without an unavailable context RIP field.
It must remain rooted independently of the not-yet-published transaction handle.
Report `7ec5a812` in `p11-redbird-inline-composition-audit-1` records that API
boundary; no construction/generation/native execution proved this route here.
The separate delivery candidate remains private; managed/compile results follow. Full P-11
admission/delivery, native lifecycle/coexistence and author acceptance remain open.
### Private delivery qualification, 2026-10-20

The private delivery candidate now passes the existing managed suite and one
ordinary complete Armorer production compile against staged official SE 2.14.3.
The suite executes the actual decision helper and MediumState.Deposit, with
21 new refusal/commit assertions and all existing checks: 25,342 total assertions.
It does not execute MediumEconomy, native pointer reads, the callback or emitter.
Independent source review covered the frozen candidate and its two small
successors; it did not establish native behavior.

The first production compile failed with four CS0119 errors: the helper's
Register method shadowed Iced's Register enum. That failure remains preserved.
Only the method and its call site were renamed RegisterHook; unchanged managed
tests were not rerun. The fresh ordinary net481 compile passed with zero
warnings/errors in 2.015 s. Private DLL SHA256
`a751b28172d21e508c87c948ae470e4527666b61e46c7997dcfe9c991618682c`
is 81,920 bytes. It retains source Version 0.2.5 with explicit private provenance
`p11-private-registerhook-p3`; it is not an installable versioned release.

Closed receipt `79e6b2ff` is in
`_work/startup-resume-20261020-1/p11-delivery-hook-private-3/`.
Managed receipt `5d995baf` is in `p11-delivery-managed-checks-job-1` under the
same private root. The successful compile's 64 declared source/reference/tool
inputs and persistent environment values/types remained exact; the owned Job
reached zero active processes and all recorded handles closed. These declared
pins are not a complete actual SDK/compiler input capture. The failed compile's
final Job count remains unknown; its typed closes and later scoped zero-match
process census do not rewrite that result.

The corrected private frame preserves its carried batch's original workshop
slot after workshop destruction. Retry writes recheck the actual live worker
and tracked batch immediately before mutation. Normal native entry uses the
verified engine lock; startup and disposal wait on that lock and reject
same-thread disposal during an active owned worker. Those are reviewed source
contracts, not executed lifecycle or unpatch results.

That qualification did not generate or execute the delivery stub. Instruction encoding,
relocation, registers/stack, actual native success/retry effects, observer
coexistence, rollback and real save/load remain unverified. At that point there was no
selftest scenario for native Armorer employment/production. The subsequent S3
probe below must demonstrate genuine native hiring before any production verdict. Full pre-iron admission remains open. None of
this private delivery code is integrated into canonical production source or
installed; a future release needs a new version, coordinated Goods contract,
ABI/native checks, locked installation and actual silent launch.

## Actual emitter qualification, 2026-10-20

The subsequent private three-path successor extracts the same generator with
a lazy callback-address provider. Production still obtains its rooted callback
pointer only after the displaced-instruction guards. The managed suite now
invokes that actual generator and the pinned Iced/RedBird helpers, without
constructing a hook or obtaining a native callback pointer.

All 25,752 assertions passed, including 410 new encoding checks. Three 211-byte
bodies assembled at near, lower and upper numeric origins. Actual decoding
checked the RIP-relative replay, registers/XMM/stack saves, callback literal and
Native/Committed/Retry continuations. The normal tail was explicitly appended
by the fixture; actual Generate, allocation, patching and native execution were
not exercised. The checks build retained two MSB3277 warnings: primary .NET 9
Json/DiagnosticSource references conflict with the staged RedBird dependencies'
10.0.0.10/10.0.0.12 references. This is a passing executed code path, not a
warning-free dependency qualification.

The ordinary full net481 production compile then passed with zero warnings and
errors. Private DLL SHA256
`d4fba9aec0e90290e0d9a4362f97483e2256f73550b7f418ed82085841b6496f`
is 81,920 bytes, still Version 0.2.5 with private provenance. Both bounded Jobs
closed at zero active processes; declared source/reference pins and persistent
environment values/types stayed exact. Closed receipt `e5e5b5ba` is under
`_work/startup-resume-20261020-1/p11-delivery-generator-qualification-preparation-1/`.

This supersedes only the earlier unperformed encoding checks. Native hook
lifetime/coexistence, success/retry bookkeeping, worker employment, production,
save/load and full pre-iron admission remain open. Private delivery source is
still neither integrated nor installed; these results do not establish a
runtime fix or a release ready for author testing.

## Committed native employment probe, 2026-10-20

S3 is now a maintained, explicitly selected batch-only native setup/employment
probe. It creates native economic building prefabs and waits for actual hiring,
requiring the same live Armorer global ID and reciprocal workshop links on two
simulation ticks. It does not fabricate workers or validate Medium production,
delivery/retry bookkeeping or save/load. The existing RAM, Job, lock and
restoration guards remain in force. See the selftest README for exact bounds.

The source passed 551 guard and 129 runner-library checks. After the separate
S2 common-route correction, one committed-source full harness build from
`bc30a42eb2f9b3152eecd59843d2f54327f2b377` passed with zero warnings/errors,
172 installed bindings, and zero-error/warning ABI checks against both actual
installed SE 2.14.2 and staged official SE 2.14.3. Harness SHA256
`65db8466c12bbc94eb873018c48bb47f5530be8fdf246c5189835845daee885a`
identifies the 353,792-byte diagnostic artifact. The single bounded Job finished
in 4.85 seconds at zero active processes; source/index/reference and persistent
environment value/type bookends stayed exact. Closed receipt `38755216` is
under `_work/startup-resume-20261020-1/s3-committed-harness-build-preparation-1/`.

The maintained launch dry-run then returned refusal: 12.4 GiB free physical RAM
was below the unchanged 7+6 GiB S3 start requirement. A real-run work-log claim
was deliberately omitted from this dry-run and was also reported as missing.
No lock was acquired, plugin installed or game launched. Output is retained in
`s3-current-employment-preflight-1` under the same private root. Native hiring
and all full P-11 production/delivery/save acceptance remain unverified; the
probe and successful compilation are not a runtime fix or an author handoff.
## Held delivery lifecycle gap, 2026-10-20

A subsequent review of the actual RedBird implementation identified unresolved
lifetime requirements in the private delivery candidate. Its MediumEconomy
source `12f762ca` enables three detours and the inline hook through the default
transaction path, which can activate before publishing typed Original handles.
The inline generator already uses a separately rooted callback; that part does
not depend on an unpublished handle. No ordinary startup failure was observed
from this source review.

More significantly, constructor rollback and Dispose trust transaction.Dispose
and release the native region in finally. RedBird can swallow individual hook
cleanup failures; a normal return does not prove removal. The candidate also
marks itself disposed before release, preventing a retry after partial cleanup.
Before promotion it must prepare and publish all Originals before activation,
verify removal and original entry bytes for every hook before freeing buffers,
confirm final disposal states, and retain failed owners and delegates for retry.

The normal worker uses the verified engine lock and an active-worker counter.
Capacity/free callbacks neither assert that lock nor join the counter, and
Ready=false still permits their Original calls. Their complete quiescence must
be established before teardown; a callback counter alone cannot exclude an
already redirected native entrant. This remains a native lifetime qualification
gap, not a failure reproduced by the managed decision or encoding tests.

The frozen readout `db898fac` is under
`_work/startup-resume-20261020-1/p11-delivery-lifecycle-readonly-audit-1/`.
It changes neither canonical runtime code nor the installed Armorer. Previous
compile and encoding results remain valid within their stated boundaries; the
private candidate is still uninstalled and not ready for author testing.
## Actual S3 fixture failure and coordinate audit, 2026-10-20

The first actual S3 run used the committed harness above on unchanged installed
SE 2.14.2. It reached the batch menu, disposable editor and 103 simulation
callbacks over three seconds, then failed its first Keep capture: scalar return
60, zero accepted spawn records. Raw result is 8 PASS, 2 FAIL and one required
SKIP; the second failure is the existing Animals dependency refusal. Employment
was never reached. Return 60 is opaque, and zero captured events alone does not
prove native placement failed or that events are asynchronous.

The installed SDK metadata establishes the concrete fixture defect. Tile bounds
use an 800-square grid centered at (400,400), with the playable diamond limited
by map size. S3 requested (60,60), whose center distance is 680, outside even the
largest supported diamond. The actual mapper scales are Keep7, Hovel4, Stores5,
Granary4, Armoury4 and Armorer4. Native high-level placement validates before
its creation dispatch; both managed event paths are synchronous when invoked.
The next correction is a centered, spaced fixture with full padded footprint
checks and finite placement/event diagnostics, retaining native validation.

The game exited naturally with code0 after 56.341 seconds. This is total process
lifetime, not startup time. Job commit peaked at 9.631 GiB and game working set
at 4.571 GiB; no menu/private-memory comparison was collected. All six restore
steps and 29 actions passed, with 5,012 identical protected hashes, 5,111 other
listing rows unchanged, saves preserved, native ABI32/14warnings unchanged,
31 selected source pins stable, and a fresh empty owned-PID scope/free lock.

Evidence under `_work/startup-resume-20261020-1/`: actual run
`s3-current-employment-validation-1` (Root closure `3a0f07b7`, independent
readout `b7d7b5ce`), installed metadata `s3-prefab-installed-api-readonly-1`
(`1d2d2e23`), and cause audit `s3-createprefab-failure-readonly-1`
(`8f664ca4`). No production code was installed. Native fixture setup, employment
and the full Medium production/delivery/retry/save acceptance remain open.
## Centered S3 source admitted; native rerun resource-blocked

The five-path fixture correction is committed as `78b5bd9b`. The actual prior
native failure remains the RED baseline. All 588 managed checks passed,
including 37 checks of the real planner through a controlled tile inspector;
no native placement or hiring was simulated. Both private builds were clean.

The exact committed 23-blob harness export then built with zero warnings/errors,
172 binding targets and zero-error/warning single-target ABI checks against
current SE 2.14.2 and staged 2.14.3. The final diagnostic DLL is SHA256
`b64cc318a0b8450b8c24e2e1deb4a5ecf50578764a808b89f5aabf7f191feb7e`
(360,960 bytes), ProductVersion `0.1.0+78b5bd9bda49602447887ee933aaf1d6d4235889`.
The bounded job ended at zero owned processes with all handles closed and
106 source/reference pins, shared index and environment values/types unchanged.
Closed receipt `7128ab26` is in `s3-centered-committed-harness-1` under the same
private evidence root. The private qualification receipt remains `061a48d7`.

The maintained S3 preflight returned3 for RAM alone: 12.8 GiB available against
the unchanged 13 GiB minimum. Every other preflight condition passed, including
committed provenance and the unchanged whole-install ABI32/14warnings. This
was a dry run: no lock, plugin installation or game launch. Evidence is in
`s3-centered-employment-preflight-1`. Native centered setup, employment and all
full Medium production/delivery/retry/save acceptance remain pending.
## Native composite audit holds the centered predecessor

The next actual dispatch was refused before lock acquisition, plugin copy or
game launch. RAM fell from the parent's 13.1 GiB reading to 12.9 GiB in the
maintained preflight. It also caught a Root controller error: its separate H
assertion named the new b64 artifact, but inherited `-PluginBuild` still selected
old65db. The committed-source guard refused that stale selection. Failed
controller/arguments/output are preserved; Root refusal receipt `a4414a78`
records the error and 32 unchanged input pins. Future dispatch must explicitly
join the resolved selected DLL path and hash to its intended artifact before
starting the runner. No launch result is inferred from this refusal.

An independent native-contract audit found that b64 also has a concrete fixture
logic defect. Exact FBCB mapper/constructor joins show Keep1 emits nine building
records across 12 by 15 tiles: its main7-square, three1-square markers, a7-square
campfire and four2-square stockpile parts. Stores emits four2-square records
inside its nominal5-square. Their public nominal scales are not complete prefab
reservations. The predecessor's tight Keep envelope and unique5-square Stores
test would refuse valid output, and pitch12 overlaps the native Keep compound.
Those earlier managed/build results remain limited to their recorded coverage;
the predecessor is held and native employment remains untested.

Native report `90165735` and receipt `5f78deff` are under
`_work/startup-resume-20261020-1/s3-two-prefab-contract-audit-1/`.
The focused successor proposal `b03dbfd8` reuses the native Keep's stockpile,
uses five prefabs, reserves the full compound with wider spacing, and validates
its exact part set. Private source work is authorized after the actual SDK
geometry layout and native-identity boundary are pinned; review, compilation
and a fresh guarded native run remain required. Full Medium acceptance stays
open. Nothing new was installed in the production game.
## Actual composite fixture and editor population boundary, 2026-10-21

Committed diagnostic source `dc96b54b`, harness `e939e253`, completed one real
silent batch run on installed SE2.14.2 (`byz-20261020-194133-871fc2`). All five
native CreatePrefab calls and all thirteen identity-pinned parts/topologies
passed. The full Keep compound and its stockpile worked; public native
Keep/housing, bread and iron readback passed. The composite correction is now
verified at this setup boundary, beyond its managed tests.

Employment still failed: at4,839 OnTick events there were no peasants, ready
population or linked Armorer worker. Raw END remains9PASS/2FAIL/0SKIP and
overallFAIL; the other driver failure is the pre-existing Animals refusal.
This does not prove a production Armorer defect. The game exited naturally0;
six restoration steps/29 actions,5,012 protected hashes and5,111 listing entries
matched. All34 selected inputs matched; native ABI remained32 targets/14 warnings,
four owned process IDs were absent and the install lock was free.

The subsequent finite existing-text audit identifies why the editor fixture is
unsuitable for natural employment. In exact FBCB text, Editor preinitialization
`85E90` sets the game-type global to1. The actual harness uses the corresponding
`EditorDirector.createNewMap` -> `EngineInterface.newMapEditor` lifecycle.
RunTick -> `CDE60` -> `D1AD0` reaches the peasant birth call `D2C40` only inside
`gameType !=1 && gameType !=6`. The related `D2F30` economics path has the same
exclusion. Advancing editor ticks therefore do not establish that native birth
or economic scheduling executes. The raw game-type global was not sampled;
this diagnosis joins the actual editor entry point to pinned initializer/caller
code, rather than claiming an observed runtime field value.

Do not flip game-type fields, fabricate peasants or assign worker links to
manufacture acceptance. Source discovery identifies the public JustBuild
lifecycle, including scene preinitialization, mission start, native load and
postLoading. Its shipped metadata contracts, valid native-map input, complete
async scene lifecycle and protected-file behavior require qualification before
a new fixture. No ordinary economic map has yet been loaded by this test.

Evidence under `_work/startup-resume-20261020-1/`: actual S3 independent closeout
`e111b81c` and Root closure `c7f52f54` in `s3-composite-employment-validation-1/`;
pinned native gate report `632203d1` and findings `78fbe7aa` in
`s3-native-peasant-gates-readonly-1/`. Native text SHA`17c4af34` belongs to the
same FBCB image used by the actual fixture gate. No Medium forging, pickup,
delivery, rejected-deposit bookkeeping, delete/retry/save acceptance or pending
transaction-stub activation follows from this setup result. Those remain open.

## Ordinary fixture packaged; lifetime candidate qualified offline, 2026-10-21

Diagnostic source `f4c645b1` now uses the actual Free Build lifecycle, exact
native/managed/Cactus Valley file gates, fresh two-tick ordinary readiness,
existing-Keep reuse or the audited thirteen-part fixture, and a bounded native
terrain search. Its source peer passed after correcting deadline ordering.
Actual linked GuardTests pass798/0; the committed rebuild passes172 bindings
and both single-target static ABI checks without warnings. The net481 build
retains the existing Cecil MSB3277 family with no compiler errors. Exact DLL
`f93fde9a`/414720B has ProductVersion0.1.0 plus the full source commit. One
corpus was reused after forty Git/LF parity checks; the preceding private DLL
was preserved. The Root admission helper's first legacy-receipt-key refusal
occurred before source mutation and remains preserved separately.

The maintained DryRun refuses **only RAM:11.8GiB available,13GiB required**.
Its whole-install ABI is32 assemblies/14 warnings; committed provenance,
harness ABI and172 bindings pass. No game or lock was started, no test plugin
was installed, and all43 selected inputs remain unchanged. A later read was
12.219GiB, still below admission. Therefore actual ordinary-map loading,
native employment and runtime Saves/desktop checks remain PENDING. This is not
a first-launch handoff to the author. Closed preflight297ce9fa is under
`_work/startup-resume-20261020-1/s3-economic-employment-validation-1/`.

The separate five-path lifetime prototype remains **private, held and
unadmitted**. It caches all typed Originals before any Enable, derives exact
owned entry expectations from the pinned public backend, retains the complete
native/outer graph after activation begins, and preserves active policy/save
support when rejecting hot disposal. No counter value is treated as quiescence.
Its pure patch construction is shared with actual-source Iced vector checks;
the accounting and delivery-emitter decisions remain at the held predecessor.

Actual offline qualification passes25,864 assertions:37 selection,3192 Medium
(including410 encoding),4989 visual-plan,17474 market and172 startup/lifetime.
The112 added checks are39 lifetime and73 patch vectors. The ordinary production
build has zero warnings/errors. Both static ABI reports link one assembly with
zero errors and **one NATIVE-SITE-SHARED warning**: continuation13DA17,+16
overlaps the SE observation at13DA1E,+15. The actual patch entry13D9DC/span18
is disjoint by source; continuation/coexistence behavior is still unverified.
This warning is retained, rather than described as warning-free qualification.

The five-phase Job exits0 in6.953s, peak271785984B, owned active0 and both typed
handle closes1. All77 actual pins (73 declared plus four controls) and persistent
environment values/types match before/after/fresh. Canonical protected sources
and held preimages match. Fresh index equality to the earlier f4 checkpoint is
separate from job bookends; this Job did not capture an index-before row. Exact
private DLL2d585a92/91136B and closeout14ea4e46 are retained under
`_work/startup-resume-20261020-1/p11-lifetime-qualification-plan-1/`.

No native detour was prepared or activated, executable hook buffer allocated,
target callback invoked, production source admitted or game installation changed
by this qualification. Partial feature publication/continued gameplay, capacity
and free-space native caller locking, entry ownership, full Medium production,
delivery/retry/delete/save and author acceptance remain unqualified. The
prototype is not an installable correction against the older canonical economy.

Fresh official API receipts in
`_work/startup-resume-20261020-1/dependency-currency-20261021-1/` identify staged
2.14.3/5cb as CURRENT and installed2.14.2/577 as OUTDATED. Current-stack static
ABI here is diagnostic compatibility only. The separately staged main18 bundle
is unchanged and uninstalled; exact2.14.3 approval and maintained transaction
gates remain required. No loading-time or RAM improvement is claimed from these
offline checks or the refused launch. P-11 remains OPEN.

## Managed capacity-entry diagnostics qualified privately, 2026-10-21

The finite caller audit found the ordinary managed GameAction wrappers hold the
engine lock, while native update/Armory-maintenance joins remain incomplete.
No exact unguarded invocation has been established. Adding a worker-frame-only
guard to capacity/free would not resolve their wider shared-Armory role.

The proposed interior observation windows are disjoint source apertures after
validity checks, so they would miss early native rejections and pre-native
managed state access. Existing S2 context emission is not a general incoming
flags/full-SIMD preservation contract; that alternative remains held. Its
narrower consumed-cadence observations are not invalidated by this finding.
No new native observation hooks or emitter changes were implemented.

The narrower private successor instruments the existing CheckCapacity/GetFree
managed entries before Ready/Rack/State/Original access. It caches the exact
child-only opt-in BYZ_P11_LOCK_ENTRY_DIAGNOSTICS=1; default is off. Four bounded
atomic held/unlocked counters observe cached Monitor.IsEntered without taking
the engine lock or changing forwarding. The existing persistent driver reports
first, at most 32 times with at least 5 s spacing. Counters are independent,
cumulative nonfinal lower bounds; faults/saturation/missing reports mean
incomplete evidence. Caller identity is unknown. There is no reset, final seal,
quiescence claim or new release authority.

Final source handoff `da8ef151` and sole peer `92b5cab0` passed; source `efa57e60`
verifies stripped-Observe capacity/free parity, unchanged worker/delivery and
the single driver-report delta. The candidate composes four changed files plus
unchanged ArmorerStartup over the held lifetime prototype, not older canonical
economy source. Its original source/metadata evidence remains preserved.

Actual qualification passed 25,929 checks: 37 selection, 3,192 Medium (including
410 byte-only encoding), 4,989 visual-plan, 17,474 market and 237 startup/lifetime.
The 65 new checks exercise actual Monitor ownership, disabled/null/bad inputs,
bounded saturation/concurrent loss, monotonic lower bounds, reporting bounds
and 10,000 warmed helper/read iterations allocating 0 B on the net9 test runtime.
This does not prove allocation cost or invocation coverage in native callbacks.
The guard build retains the two known Json/DiagnosticSource MSB3277 families;
the full net481 build has zero warnings/errors. Both ABI checks link one target
with zero broken/errors and the same one continuation-overlap warning.

One 6.89 s Job peaked at 272,850,944 B; owned active count 0, typed handle closes 1.
All 107 before/end/fresh input pins and persistent environment values/types match.
The 24-file source corpus and predecessor artifact `2d585a92` remain intact. New
private DLL `882cb538` (94,208 B) has ProductVersion
`0.2.5+private-p11-lock-entry-da8ef151`. Closeout `9cdcc76e` is under
`_work/startup-resume-20261020-1/p11-lock-entry-qualification-plan-1/`.

A separate single actual S3 dispatch used the unchanged committed f4 harness
`f93fde9a`. Root observed 13.036 GiB, but the maintained child refused solely
12.9 GiB < 13 GiB before lock acquisition, plugin copy or game launch. Provenance,
172 bindings, whole-install ABI 32/14 warnings and harness ABI 1/0 warnings pass;
43 selected inputs remain exact, lock is free and no ACTIVE_RUN/test plugin
exists. Closeout `7c6e04dd` is under
`_work/startup-resume-20261020-1/s3-economic-employment-validation-2/`.
No loading-time or game-RAM measurement resulted. Two Root closeout/release
helper refusals (lock stdout format and path spelling) occurred during read-only
preparation, before game/install changes or the qualification Job. First helpers
and evidence are preserved. The actual SDK Job ran once.

Fresh official currency still identifies staged 2.14.3/5cb as current and
installed 2.14.2/577 as outdated. Current-stack ABI is diagnostic only; exact
version approval and maintained deployment gates remain pending. No production
installation, Script Extender swap or canonical economy admission occurred.
Actual ordinary-map employment, callback ownership, native publication and
coexistence, partial-startup behavior, full Medium production/delivery/retry/save
and author acceptance remain unqualified. P-11 and performance work stay OPEN.

## October21 actual ordinary-map S3: fixture refusal before employment

The committed f4/f93 harness ran on installed SE5cb/main18. Ordinary FreeBuild
admission passed at two distinct ticks: simulation true, editor false,
native/managed mode2, BUILD true, player1 and networking false. Native fixture
setup then stopped on CreatePrefab(1,376,386,MAPPER_KEEP1,7,0,true,false).
High-level Pre/Post each fired once; opaque return0, accepted/corePre/corePost0,
with no overflow. Armorer employment remains required-SKIP and untested.

Pinned native6D580 can return after validator77E60 sets placement blocked before
Keep dispatch; another later early-return gate exists. Existing evidence does
not capture the actual call receiver, finalized arguments or validation state,
so it does not establish which branch rejected placement. Cached77E60
decompilation itself is incomplete. An unload-map receiver is not evidence of
the CreatePrefab receiver. No bypass or fabricated employment is justified.
Next bounded work is current5cb contract qualification and passive scalar/
occupancy/validation observations of one call, preserving all placement guards.
Do not rerun the unchanged fixture or treat terrain reservation as placement
admission. No private P11 diagnostics or new production transaction hooks were
installed during this run.

Natural exit0 after35.024s,7.066116GiB peak commitment/16GiB cap,
3.840870GiB game working-set peak. Full restoration/lock/process checks pass;
raw8PASS/2FAIL/1 required SKIP remains FAIL (Animals plus fixture). Native
read-null diagnostic pair is preserved. Full Medium production/delivery/retry/
save and author acceptance remain OPEN. Evidence under
`_work/startup-resume-20261020-1/resume-20261021-2017-1/s3-economic-main18-1/`:
`CLOSED_READONLY_ANALYSIS.json` (7a0359ba) and
`EXISTING_LOG_RECEIVER_ADDENDUM.json` (afd30c2d).
## October21 one S3 partial prefab observation on fixed033/Heraldry014

One maintained S3 used source04be4ee1 and fresh harness1d3f1ebd (428,544 B),
qualified by806 guard passes and172 binding passes, on unchanged SE5cb,
Framework0.3.3 and Heraldry53b. The identical public CreatePrefab request ran
once. Six bounded snapshots have zero observer faults/overflow: the typed
blocked getter is false before/highPre/validatorPre and true at
validatorPost/highPost/after. Final captured arguments remain player1,
(376,386),mapper60,scale7,highUnknown1=0/validatorUnknown2=0. Accepted/core
Pre/Post remain0, opaque return0; fixture admission fails and employment is
required-SKIP. Raw OVERALL FAIL remains8PASS/2FAIL (Animals and fixture)/1SKIP.

Captured CustomValidationRules=false and overrideEnabled=false accompany
ForceBlockPlacementState=true, its constructor default. Exact5cb producer IL
orders Original, conditional custom setter, conditional override setter, then
Post; ForceBlock truth alone is not evidence of forced placement. Retained
SkipOriginal=false is observed, although high/validator producers do not read
that flag. Published/cached nonzero addresses match at all samples, but the
native receiver is not independently captured. Existing highPre sees mirror
Lazy already created and mirror disabled; earlier Original activity remains
unknown. One public call does not establish one Original/native call.

Lightweight static decoding of frozen FBCB validator77E60's7,241-byte range
resolves the finite switch: mapper60 enters default78586 and later the
60..62 path. There are31 direct writes of1 across the whole function; only six
are possible on this mapper60/default path, plus the shared write of2 for
coordinate bounds/indexed-byte/mask0x30 checks. Immediate conditions depend
on untraversed helper results. The typed getter tests raw==1, while caller
6D580 tests raw!=0. This narrows static candidates without identifying the
actual branch, native receiver, helper results or call count. No bypass,
extra call, fabricated employment or unchanged rerun follows.

Natural exit0 after37.8804s, peak job commit6.786079GiB/16GiB cap and game
working set3.634930GiB; no memory-floor event. Full restoration including
5,011 protected hashes, owned PID absence and free install lock is verified.
The native read-null AV log/minidump remains preserved despite exit0.
Economic/Garrison issues, full employment/production/delivery/retry/save and
author acceptance remain OPEN. Evidence under
`_work/startup-resume-20261020-1/resume-20261021-2017-1/`:
`s3-prefab-partial-2/CLOSED_ACTUAL_S3.json` (0614e0b8) and
`s3-prefab-refusal-diagnostic-source-1/native-static-audit-1/KEEP60_STATIC_CONDITIONS.json`
(678b766c). Further native receiver/helper-predicate measurement needs a
separately reviewed contract and Root admission; none is authorized here.
## October22 UTC target-cell S3: complete samples, fixture still refused

One maintained S3 on current SE5cb/Framework034/Heraldry53b captured six
fault-free, complete target-cell records. All retain (376,386), tile149745,
row-LUT index1158 and stable published/cached and row addresses. Logic flags
are32768 (0x8000), named IsLand/Free in SE source, with border mask0x30 clear;
height8 matches fixture8. These facts cover this checked cell only. Footprint
count/X/Y changes from1/0/0 at before/highPre/validationPre to25/4/4 at
validationPost/highPost/after, while the typed blocked getter flips false to
true. Arguments remain unchanged, CustomValidationRules=false and retained
SkipOriginal=false. One public call returns opaque0 with accepted/core events0;
this does not count Original/native calls or capture the native receiver.

Rooted validator77E60 has no direct0x8000 rejection. Completed cached69850
writes footprint count=size squared; rooted797f0-797fb passes size5, consistent
with25. This is not an actual branch witness or evidence of missing cursor
initialization. Validator77f3b/77f68 itself loads placement height constraints;
height8 at one cell cannot eliminate those constraints or other footprint,
occupancy and helper conditions. At797db/797e3 mapper-specific data shifts the
origin before that size5 loop, so target+(4,4) is not a qualified native-tested
cell. Existing qualified public footprint getters expose only count/X/Y,
already captured; no qualified footprint origin or refusal-result getter is
established. No cursor fix, additional cell scan or unchanged rerun follows.

Static proof remains frozen under
`_work/startup-resume-20261020-1/resume-20261021-2017-1/`:
`s3-prefab-refusal-diagnostic-source-1/native-static-audit-1/77e60.bin`
(7241B, SHA256 `4a72a2926bda5fb45f5bd130878fe26dc8eb801b530ee8c50c4b527db59bb66d`)
and `ROOTED_STATIC_DECODE.json`
(`5fe0cf1a04c825a0b8478deaec110b59e6f0a0c75228ae220d9309949cc172c6`).
The completed69850 cached C body is bytes2078246-2079279 (end exclusive),
SHA256 `36d6cc57824298ea5cde876642a11d41997e1a9f254344b7fe8bc37b58672e8c`,
in frozen FBCB export `decompiled-functions.c`
(`17c4af34fbbdf5a3e4edf4b6e6185984d99edbcf0fea2fd7777efb6f24a9d541`);
this is cached decompilation, not newly rooted69850 disassembly. Cached77E60
remains incomplete; the existing rooted raw decode supplies the path evidence.

Actual `s3-target-cell-native-1/CLOSED_ACTUAL_S3.json` SHA256
`2029856c6e1817eb470966de9263a784e0b6507b8d216c3959183306aa6f2ba2`
pins result.jsonl `b9dd37643c714583b6733d6d27b2352d0c4309cb77de512b3c60141f14834c5e`.
Raw FAIL remains8PASS/2FAIL/1requiredSKIP; Animals/native artifacts are retained.
Natural exit0, all30 restorations,195 source/tool/cohort pins and all seven
owned PID absences are closed, with no memory-floor event. Employment, full
Medium production/delivery/retry/save, economic/Garrison acceptance and the
actual refusal reason remain OPEN or untested. This documentation grants no
new runtime admission; Root retains the active S3/S4 claim.

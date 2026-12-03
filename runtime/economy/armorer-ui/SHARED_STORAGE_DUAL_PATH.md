# Medium armor storage on APIShared: dual-path design (stage B0, 2026-11-27)

Status: design only. Nothing here is built, installed or accepted. Owner: Claude (OWNERS.md economy row).
Decision basis: the lead's plan approval of 2026-11-27 (config flag, default off; storage and market first;
production, delivery and Medium recruitment billing stay private). Starting points: installed Armorer 0.2.5
(`runtime/economy/armorer-ui`, 1,714 lines) and Codex's shared-only branch
`codex/medium-shared-storage-migration` 5bfa62b7 (its SHARED_STORAGE_MIGRATION.md), which
compiles and passes both check suites against APIShared develop d2c9e9f (0.76.0) but has no private path.

## Requirements (lead, 2026-11-27)

1. `[SharedStorage] Enabled = false` by default. Off: every world runs the private 0.2.5 economy exactly as
   today (same save bytes, same hooks).
2. On and a capable APIShared: a new world keeps Medium rack stock in APIShared `NativeStorage` (Armory
   pool). A legacy MED2 world switches at load only after a reversible legacy export is written outside
   every game-read path, its path and SHA-256 are logged, and it re-reads byte-equal.
3. Flag off or an older APIShared on a shared world: a shared-to-legacy export restores the private racks;
   legacy -> shared -> legacy keeps stock and market state byte-equal (tested).
4. One `BZSTAT kind=profile` line per load naming the owner (private/shared) and the reason.
5. Production, delivery and recruitment billing keep the private logic; in a shared world their rack
   deposits/withdrawals go through the shared store.

## Facts that shape the design

- **One capacity owner per process.** APIShared develop `docs/NATIVE_STORAGE.md`: "Existing private Medium
  capacity detours overlap these helpers. Live-byte and ownership checks fail closed on that conflict."
  The private `MediumRackRoute` Armory detour (0xAF210) and APIShared's storage cohort cannot both be
  installed. The owner is therefore chosen once at startup (flag + capability), not per world.
- **The private stock is small and canonical.** `MediumState` (MediumState.cs) holds racks (Armory slot,
  identity, count <= 50 - native count) and worker batches; `Save()` writes MED2 schema 1 sorted by slot and
  worker global ID, `Load()` is failure-atomic. A canonical record re-saves byte-equal.
- **APIShared keeps unknown or unregistered storage records passive** and may refuse saving when matching
  state cannot be validated (`docs/NATIVE_STORAGE.md`, "Material save-policy compatibility change"). A
  shared world loaded by a private-mode process (flag off, APIShared still capable) therefore leaves an
  APIShared record holding Medium that nothing has registered.
- Capability detection must not touch APIShared types from methods that can JIT on 0.73.4: the shared store
  lives in its own class, reached only after a reflection probe of the loaded APIShared assembly finds
  `NativeStorage` registration and protected-cohort enrollment.

## Design

- **Seam.** `IMediumRackStore` with `Count/Free/Add(rack, delta)/Total(owner)/Snapshot()`. `PrivateRackStore`
  wraps today's `MediumState.Racks` (no behaviour change); `SharedRackStore` maps each call to
  `NativeStorage.TryObserve` / `NativeStoredGood.TryExchange` (gold delta 0 for production deposit and
  recruitment debit, signed gold for market trades, atomic with the stock change). `MediumState.Trade`,
  `Deposit` and `Consume` call the seam; batches stay in `MediumState` on both paths.
- **Shadow snapshot.** In a shared world every save also writes the racks as they stand, in MED2 schema 1
  layout, inside our own record (schema 2 = schema 1 + owner marker + shadow racks). A private-mode load uses
  the shadow; a shared-mode load uses APIShared's store and checks the shadow against it (mismatch = WARN, no
  write).
- **Legacy export at switch.** Flag on, legacy record: write the exact MED2 bytes to
  `BepInEx/plugins/ByzantineArmorerUI/legacy-exports/<save>-<utc>.med2` (a folder the game never reads), re-read
  and compare SHA-256, then import racks through `NativeStorage` import; any failure keeps the world passive
  (no Medium economy, stock untouched, one WARN) rather than half-switched.
- **Flag off on a shared world while APIShared is capable.** Recommended: keep the world passive for Medium
  (APIShared record and shadow untouched, economy off, one WARN naming the fix: turn the flag back on). Loading
  the shadow into private racks there would hold the same stock twice and the APIShared record would block
  saves. Bringing such a world back to private while APIShared stays installed needs a framework contract to
  retire one owner's goods from a world (not in develop d2c9e9f).
- **APIShared downgraded below the capability.** No APIShared storage participant: private mode restores the
  racks from the shadow snapshot (no loss), logs the export source, and the next save writes schema 1 again.

## Finishing existing private worker batches before a production-owner change

Set `[MediumArmor] FinishExistingBatchesOnly = true` before restarting the
incumbent plugin. Keep the save's current stock owner when restarting. Newly
idle Armourers can make native Heavy armor. Previously requested Medium choices
stay in the selection record and apply again if the process restarts with the
setting off. Paid forging, finished workshop output and carried Medium suits
continue through their original owner. Carrying still needs a reachable allied
Armory with space. The setting leaves trade and recruitment available.

A normal save attempt records `subject=medium-production-drain phase=checkpoint`
with the counts of `forging`, `ready` and `carrying` batches while the current
owner holds the engine monitor outside its worker callback. Wait for all three
to reach zero and confirm the save completed. The log describes the batch
ledger at the checkpoint. Save success is a separate operation. Keep a known
readable save when preparing a separate restart with a qualified production
owner.

The existing APIShared recipe owner can continue a supported already-paid
Forging charge from an exact unprotected legacy import after the former
worker/output mutation route is absent. Private Ready and Carrying have
different custody. This drain lets those rows finish before any switch, including
for saves already using APIShared for rack stock. The incumbent retains its
worker interception and save contracts throughout the drain. A separate,
qualified startup must select a single production owner.

## Tests to write before any build

- Codec: legacy bytes -> private state -> shadow -> private state -> bytes, byte-equal, for empty, full (50 per
  rack, 10,000 rows) and mixed batch phases; malformed shadow refuses atomically.
- Seam: the existing Medium economy/market suites (2967 / 17474 checks) run unchanged against
  `PrivateRackStore`; the same trade/deposit/consume sequences on `SharedRackStore` over the real develop
  `NativeStorage` test doubles give the same racks and gold.
- Switch: legacy -> shared (export written, verified, imported) -> save -> downgrade load -> racks and market
  state byte-equal to the original legacy record; export failure keeps the world passive.
- Startup: flag off never loads an APIShared storage type (JIT isolation checked in the built IL); flag on with
  0.73.4 logs `owner=private reason=apishared-incapable`.

Open: the APIShared hold for Medium recruitment billing (APIShared issue #135) and an owner-retire contract
for the flag-off case.

## Progress and notes for stage B2 (2026-11-27)

- B1 done in 67bd0ad9: `IMediumRackStore` / `PrivateRackStore`; MED2 schema 1 round-trip checks.
- APIShared surface to use (develop d2c9e9f, `examples/ThirdPartyMod/NativeStorageExample.cs`):
  `client.NativeStorage.TryRegisterGood("medium-armor", NativeStoragePool.Armory, out good, out reason)` once at
  startup; `TryObserve(buildingId, out snapshot, out reason)` and `good.TryGetQuantity(snapshot, ...)` under the
  engine monitor; `good.TryExchange(snapshot, sequence, quantity, goldDelta, out status, out reason)` (single
  store; exact retry returns `AlreadyApplied`) and `TryExchangeBatch` for multi-Armory market lots;
  `good.TryGetLastSequence` for the next positive Int64 sequence. A shared `Trade` must be one batch call with
  the gold delta, not per-rack `Set` plus a separate gold write.
- Reusable from Codex's 5bfa62b7 `MediumSharedStore.cs`: the `VersionedSaveData` registration with a
  `LegacyReader` for the raw MED2 key, `CriticalSaves.TryEnroll(... RequiresNativeStorage = true)` before the
  first `TryRegisterGood`, mission-lifecycle observers and `NativeStorageImportPlan` import. Its
  `MediumState` actor schema 2 and the removal of the private economy are not taken.
- Native sites: the private Armory detour 0xAF210 (MediumRackRoute.cs:33-44) is the documented conflict with
  NativeStorage and is skipped in shared mode; the worker state-machine detour 0x13CF30 stays (production
  remains private). Re-check every private detour against the APIShared develop install with AbiCheck and
  the live-byte guards before any shared-mode build.

## Status after stage B2a and the B2b entry points (2026-11-27)

- Done: B1 (67bd0ad9, rack-store seam), B2a (02ae55f1, `MediumOwnerPolicy` and MED2 schema 2 shadow codec,
  4520 checks). Lead decisions folded in: per-process owner; passive plus WARN for a shared world in a
  private process while APIShared is capable (owner-retire contract: APIShared issue #136); recruitment
  billing private until a pre-payment hold exists (APIShared issue #135).
- Capability probe (strings only, no APIShared type in a method the private path JITs): installed 0.73.4 has
  no `APIShared.Economy.NativeStorageClient`; develop d2c9e9f has it with `TryRegisterGood`, `TryObserve`,
  `TryExchangeBatch`, `IsCurrentWorldReady`, `TryPrepareImport`, `TryCommitImport`
  (src/Economy/Storage/NativeStorageContracts.cs:114-122, NativeStorageImport.Contracts.cs:57-120). Client:
  `APIShared.ApiShared.ForMod(Plugin.Guid)`; readiness: `ApiShared.WhenReady`.
- Shared capacity: develop NativeStorageNativeDefinition.cs:32 and :40 own 0xC6EA0 (ArmoryAdmission) and
  0xC6FC0 (ArmoryFree), the two private capacity detours in MediumEconomy.cs:87-88. In shared mode those two
  are not installed and the OnAdd native-capacity branch (MediumEconomy.cs:267-274) is skipped; the worker
  detour 0x13CF30 and the 0xAF210 display route stay.
- Legacy import needs the protected save path: `TryPrepareImport(CriticalSaveParticipant, VersionedSaveLoad, ...)`.
  In shared mode the `ByzantineMediumEconomy` record is therefore registered through `VersionedSaveData`
  with a `LegacyReader` for the raw MED2 bytes and enrolled with `CriticalSaves.TryEnroll(...,
  RequiresNativeStorage = true)` before the first `TryRegisterGood` (pattern: Codex's 5bfa62b7
  MediumSharedStore.cs constructor). Private mode keeps the raw `ModSaveDataAPI` handler unchanged.
- Tests for B2b: Codex's controller fixture (armorer-ui-controller-checks on 5bfa62b7) already runs real
  develop State/CargoEngine and registry/critical/atomic callbacks behind native doubles; extend that
  harness for `SharedRackStore` deposit/consume/trade, the legacy export-then-import and schema 2 saves.

## Stage B2b: the dual path built (2026-11-27, Armorer 0.2.6, PROPOSED)

Built and staged, not installed. Nothing changes for a player until `[SharedStorage] Enabled = true` and an
APIShared release with NativeStorage are both installed; on the installed APIShared 0.73.4 the flag-on
process logs `owner=private reason=apishared-incapable` and runs the private economy.

- **Two assemblies.** `ByzantineArmorerUI.dll` references no APIShared assembly. The shared path is the
  satellite `ByzantineArmorerUI.SharedStorage.dll` (`armorer-ui-shared/`, compiling `MediumSharedStore.cs`
  and `MediumSharedBoot.cs`), loaded by `SharedStorageAssembly` with `Assembly.LoadFrom` and reached by
  reflection. Reason: with the shared types inside the main DLL (first build of b1b12467) AbiCheck on the
  installed APIShared 0.73.4 reported BROKEN, 42 unresolved references, all inside those types; the
  installer refuses BROKEN candidates and the in-game ABI guard would log INCOMPATIBLE at every launch.
  JIT isolation is not visible to either gate; assembly isolation is. The satellite is staged separately
  and installed only together with an APIShared release that has NativeStorage (then it links: AbiCheck
  PASS against the develop pair).
- **Files.** `SharedStorageProbe.cs` (capability by name), `SharedStorageAssembly.cs` (satellite loader),
  `SharedStoreContracts.cs` (APIShared-free `ISharedMediumStore`, `IMediumSharedHost`),
  `MediumSharedStore.cs` (store, record callbacks, activation, shadow), `MediumSharedBoot.cs` (production
  entry points and the APIShared adapter), `MediumArchive.cs` (APIShared envelope v1 reader with no
  APIShared type; private-process load), `MediumEvidence.cs` (BZSTAT lines). `MediumState`'s seam gained `Free`, `TryChange` and `TryExchange`;
  the private store implements them with the 0.2.5 arithmetic (unchanged suites prove it).
- **Process owner.** Flag off: no probe, private. Flag on: probe at Awake; capable and satellite present
  (else `reason=shared-assembly-absent`, private) -> wait on the Unity
  thread for `ModApiClient.WhenReady` and `LibraryLoaded`; publication not Ready -> private with
  `reason=apishared-not-ready`, and a shared world loaded there stays passive (APIShared may hold it).
- **Record.** Version 2, minimum reader 2, entries `med2` (MED2 schema 2), `legacy-med2` (LegacyReader
  output, never written) and the reserved marker `shared-storage-v2`; scope SaveGamesAndMaps,
  SimulationRelevant. Enrolled with `CriticalSaveOptions(marker, 2) { RequiresNativeStorage = true }`
  before `TryRegisterGood("medium-armor", Armory)`. Codex's 5bfa62b7 constructor order is kept; its
  actor schema, shared cargo and custody code are not.
- **Load.** NoRecord -> new world. Protected record with `med2` -> shared world, shadow checked after
  activation (`kind=readback ... shadow=match` or `kind=fault ... shadow=mismatch`, report only).
  Unprotected `legacy-med2` -> export, verify, `TryPrepareImport` (racks only; carried loads stay private
  batches, so the cargo list is empty), commit at activation. Anything else -> passive.
- **Activation** runs lazily under the engine lock from every store call, the mission Start observer and
  the simulation tick; until it succeeds stock reads are zero, deposits and trades refuse and protected
  saves refuse (carriers keep their loads and retry).
- **Facts found while testing** (APIShared develop d2c9e9f): (1) `TryExchange` refuses inside the
  native add-goods chain (NativeStorageRuntime.cs:379-381), so the shared deposit is deferred out of the
  OnAdd Pre callback to the end of the worker update; (2) a world whose enrolled record is kept (passive:
  failed export, unprotected or unreadable record) makes the real critical writer refuse every protected
  save ("A joined source retains unavailable loaded bytes", VersionedSaveCriticalCapture.cs:505-507); the
  WARN names the way out (flag off, private economy); (3) an exact retry of a single-store exchange returns
  `AlreadyApplied` and moves nothing; the store never retries, it allocates `last + 1` per change;
  (4) our record sets no `RequireAtomicWrite`; the controller checks still compose an ordinary atomic owner
  with the critical frame (the issue #134 case is the atomic-only save without that frame).
- **Goods pin.** Byzantine Medium goods pins the exact Armorer DLL SHA-256 (ArmorerContract.cs), so 0.2.6
  ships with Goods 0.1.3, which adds that hash; the private member contract it reads is unchanged.
- **Still open:** APIShared issue #135 (hold across a native recruitment purchase: a shared debit after
  payment can still fail), #136 (retire one owner's goods so a shared world can return to a private
  process while APIShared stays installed), an APIShared release with NativeStorage, and every in-game
  check (no shared-mode launch is possible on 0.73.4).

## Stage state (2026-11-27, after B2b)

| Stage | State | Evidence |
|---|---|---|
| B0 design | done | 981586c6 |
| B1 rack-store seam | done | 67bd0ad9 |
| B2a owner policy, schema 2 shadow | done | 02ae55f1 (DualPathChecks 4520) |
| B2b dual path built | PROPOSED, staged | b1b12467, 15a1e8d9 (satellite split); Goods pin b38670a2 |
| C switch, export and downgrade tests | done offline | controller checks 565: LegacySharedLegacyRoundTrip (export written, read back and logged, import committed once, deposits/recruitment/trades equal to a private twin, protected save, downgrade restore byte-equal, flag-off passive, protected reload without re-import), FailedExportStaysPassive, StoreLossAndCapture, UnprotectedSharedRecordStaysPassive; archive checks 2420; probe 3; assembly isolation 7 |
| Install | queued by the lead for the next live window | bundle `_work/medium-b2b-20261127/bundle-armorer-0.2.6-goods-0.1.3` (Goods 0.1.3 05E184C8, Armorer 0.2.6 1248EA94), dry run PASS; the SharedStorage satellite (CDACC23B) is NOT installed until an APIShared release with NativeStorage |
| Live acceptance | pending | G0 and S5 lines listed in the B2b report: private startup line unchanged, `phase=startup owner=private reason=flag-off`, per load `owner=private reason=flag-off action=None record=legacy` (or `record=none`), no ABI guard INCOMPATIBLE for the Armorer |

Shared mode itself cannot run in game before such an APIShared release; its live checks (switch of a real
legacy save, shared saves, downgrade) and APIShared issues #135 and #136 remain open.

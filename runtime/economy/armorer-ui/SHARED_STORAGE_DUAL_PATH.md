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

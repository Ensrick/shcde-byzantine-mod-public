# Changelog: ByzantineArmorerUI

Versions up to 0.2.4 are recorded in [../ARMORER_NATIVE_UI.md](../ARMORER_NATIVE_UI.md). 0.2.4.1 is
the AbiMigrate R1 rebind of the 0.2.4 DLL to Script Extender 2.14
([incident record](../../../docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md)); it has no source of
its own.

## 0.2.7 (2026-12-03)

PROPOSED: built from a commit and staged, not installed. Ships with Byzantine Medium goods 0.1.4, which pins
this DLL's hash. The save fix of Codex's branch codex/medium-reader-save-floor-20261202 (ba79cb77, part of the
rollout a53823a5, which built new bytes under the unchanged version 0.2.6), rebased onto main.

- A `ByzantineMediumEconomy` record in APIShared's envelope whose minimum reader is newer than this
  plugin's (3 or more; 0.2.6 reads 2) is kept as it is: the world stays passive, its exact bytes are saved
  back, and neither the record nor the preceding world contributes private stock or batches. 0.2.6 treated
  such a record as unknown, cleared the world and then wrote an empty MED2 schema 1 over it at the next
  save. Log: `BZSTAT ... owner=passive reason=medium-record-reader-3-required ... record=too-new` and one
  WARN "Medium economy passive: this record requires reader 3; current reader is 2. Its original bytes
  are saved back unchanged." A newer writer that still allows reader 2 loads as before.
- Unchanged: MED2 schema 1 and empty records, the shared-record policy, the startup sequence and its
  lines, the three private detours, the satellite split (the satellite is rebuilt at 0.2.7 with no
  source change and is still not installed).
- Checks: armorer-ui-checks archive and private load 2420 -> 2435 (the too-new cases moved from "unknown"
  to "kept passive"; a newer writer at reader 2 stays shared), all other suites unchanged; controller checks
  gain Codex's reader-floor case (565 -> 755) against APIShared's real codec.

## 0.2.6 (2026-11-27)

PROPOSED: built from a commit and staged, not installed (stage B2b of SHARED_STORAGE_DUAL_PATH.md).
Needs Byzantine Medium goods 0.1.3, which adds this DLL's hash to its exact Armorer pin.

- New `[SharedStorage] Enabled` (default `false`), read once at game start. Off, or on with an APIShared
  that lacks NativeStorage (installed 0.73.4), the private 0.2.5 economy runs as before: same three
  native detours, same raw `ByzantineMediumEconomy` handler and MED2 schema 1 bytes.
  `ByzantineArmorerUI.dll` references no APIShared assembly (AbiCheck PASS on the installed 0.73.4).
  Shared mode lives in a new satellite, `ByzantineArmorerUI.SharedStorage.dll`
  (runtime/economy/armorer-ui-shared), loaded by file name only after `SharedStorageProbe` (reflection by
  name) finds a capable APIShared; it is installed only together with an APIShared release that has
  NativeStorage. Without it, flag on logs `reason=shared-assembly-absent` and runs privately. A first
  build with the shared types inside the main DLL was BROKEN for AbiCheck on 0.73.4 (42 unresolved
  references, all inside those types), which the installer and the in-game ABI guard both refuse.
- On with a capable, Ready APIShared: rack stock lives in APIShared NativeStorage (good `medium-armor`,
  Armory pool); 0xC6EA0 and 0xC6FC0 are not detoured (APIShared owns them) and the OnAdd capacity
  branch is skipped; the worker detour 0x13CF30 and the Armory display 0xAF210 stay. Deposits and
  recruitment debits are single-store exchanges with gold 0; a market trade is one `TryExchangeBatch`
  carrying its signed gold change. A delivery cancelled in the native add-goods chain commits after the
  worker update returns (APIShared refuses exchanges inside that chain).
- The shared record is an APIShared versioned record (version 2, entries `med2` and `legacy-med2`, marker
  `shared-storage-v2`) enrolled as a critical participant with `RequiresNativeStorage` before the good is
  registered. `med2` is MED2 schema 2: the batches plus a shadow of the racks. A legacy MED2 world is
  written to `legacy-exports/<save>-<utc>.med2`, read back, its SHA-256 logged, then imported once; any
  failure leaves that world passive and the record untouched.
- Private process loading a shared world: with no capable APIShared the shadow becomes private stock
  (byte-equal MED2 schema 1); with a capable APIShared (flag off, or not Ready) the world stays passive,
  one WARN, and the record is saved back unchanged.
- Log: one `BZSTAT schema=1 kind=profile subject=medium-storage phase=startup owner=... reason=...` line at
  startup and one `subject=medium-storage owner=... reason=... action=... record=...` line per load. The
  private startup line is otherwise unchanged ("Medium economy ready: pinned native worker/capacity
  hooks; ...").
- Checks: armorer-ui-checks unchanged suites (37, 4968, 4520, 4989, 17474, 60) plus archive and private
  load 2420, capability probe 3 (develop d2c9e9f capable, official 0.73.4 not), assembly isolation 7. New
  armorer-ui-controller-checks: 565 checks over APIShared develop's real NativeStorage state, exchange,
  batch, import and loss reconciliation and its real save registry, critical participant and record
  codec, including legacy -> shared -> legacy byte-equal after deposits, recruitment and trades, a
  shared reload, store loss and capture. RED: dropping the batch gold delta fails them.

## Unreleased: owner policy and shadow record, stage B2a (2026-11-27)

Source only; not wired into startup or saves yet, so no behaviour or save byte changes. New
`MediumOwnerPolicy` maps ([SharedStorage] flag, APIShared capability, saved record kind) to private,
shared or passive with a logged reason and load action (lead decisions 2026-11-27: per-process owner,
passive with a WARN for a shared world in a private process while APIShared is capable, shadow restore
without it, export-then-import for a legacy world in a shared process). `MediumState` gains MED2 schema
2 (schema 1 layout plus a storage-owner marker; the racks it carries are the shadow of the shared
store), `Peek`, `LoadAny` and `LegacyFromShared`; the private `Load` refuses schema 2 atomically. New
DualPathChecks: the full decision table and 300 randomized legacy -> shared -> legacy round trips
(byte-equal record, per-owner stock, market trades through the shadow), unknown kinds and markers
refused (4520 checks). Existing suites unchanged; plugin build 0 warnings.

## Unreleased: rack-store seam, stage B1 of the shared-storage dual path (2026-11-27)

Source only; not built as a release or installed. `MediumState` now reads and writes rack stock through
`IMediumRackStore`; `PrivateRackStore` is the unchanged 0.2.5 rack dictionary that MED2 schema 1 saves
(design: SHARED_STORAGE_DUAL_PATH.md). No behaviour, save byte or hook changes. New checks: MED2 schema 1
re-saves byte-equal for an empty record, a 10,000-rack record and 199 randomized rack/batch records,
per-owner stock survives, and a truncated record refuses without changing the loaded state. Medium
economy checks 2768 -> 4968; selection 37, visual 4989, market 17474 and startup 60 unchanged; plugin
build 0 warnings.

## Unreleased: finished-stock worker adoption (2026-10-20)

Source and managed regression qualified; not built as a production plugin or installed.
Register a replacement worker's batch key before removing the original key or changing
the batch identity. If registration fails, already-made Medium stock remains available
to the original identity and a later replacement can retry. Three new checks execute
the real MediumState.AdoptReady method with a controlled Dictionary insertion fault.
The old method fails the preservation assertion; the correction and existing suites
pass with zero build warnings/errors. This is not real OOM or native worker validation.

Pre-iron admission, cancellable delivery and native coexistence remain open. No save
schema, production policy, plugin version or installed bytes change in this commit.
The eventual production package needs a new version and coordinated Goods contract
qualification; the held Goods0.1.2 package is unchanged.

## 0.2.5 (2026-10-11)

INSTALLED 2026-10-11 22:42, author verdict pending (ISSUES.md FWP-D1-02; receipt
runtime/abi/receipts/20261011-224158.json, replaced 0.2.4.1). Built from a commit and reviewed.

- The market panel hashes the game's `Assembly-CSharp.dll` on disk
  (`Path.Combine(BepInEx.Paths.ManagedPath, "Assembly-CSharp.dll")`) instead of the loaded
  assembly's `Location`, which is empty: Assembly-CSharp is loaded from memory because SE's
  KillSwitch preloader targets it; its Patch body is empty (SE v2.14.1
  src/SHCDESE.KillSwitch.Preloader/KillSwitchPatcher.cs:16, :160) [BepInEx load-from-memory
  detail unverified]. 0.2.4.1 therefore failed at every launch with "Armorer UI startup failed:
  System.ArgumentException: Path is empty". The pin `bc8b6a39...` is unchanged; the file on disk
  matches it.
- Startup is one transaction (`ArmorerStartup`). If any part fails, everything installed before it
  is removed, newest first: the driver, the six managed market hooks, the Armorer panel, the Armory
  display detour (0xAF210), the recruitment API binding, the Medium economy (its three native
  detours 0x13CF30, 0xC6EA0, 0xC6FC0, four event subscriptions and the `ByzantineMediumEconomy`
  save handler) and the `ByzantineArmorerUI` save handler. 0.2.4.1 left the economy and Armory
  detours installed after the market failure. New: `Dispose` on MediumEconomy, MediumRackRoute and
  MediumMarketPanel, `MediumRecruitmentApi.Unbind`, `ArmorerUIDriver.Stop`.
- Source port to SE 2.14: the two `GameUnit.r_ControllableForPlayerId` reads (now `ushort`) are cast
  to `byte`, the same read the installed 0.2.4.1 makes after its R1 rewrite. Decompiled diff against
  0.2.4.1: only the changes above and the version.
- Checks: `armorer-ui-checks` adds 60 startup failure-injection assertions over the production
  startup sequence (a failure at each of the seven steps leaves nothing installed); they fail with
  the rollback removed.

Log lines: success is unchanged ("Armorer native GUI ready: ..."); a failure now reads "Armorer UI
startup failed; Medium hooks rolled back: ...", and any undo that itself fails adds "Armorer UI
rollback step failed: ...".

Byzantine Medium goods integration pins this DLL's SHA-256; its 0.1.1 accepts both 0.2.4.1 and
this build.

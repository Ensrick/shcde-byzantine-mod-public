# Changelog: ByzantineArmorerUI

Versions up to 0.2.4 are recorded in [../ARMORER_NATIVE_UI.md](../ARMORER_NATIVE_UI.md). 0.2.4.1 is
the AbiMigrate R1 rebind of the 0.2.4 DLL to Script Extender 2.14
([incident record](../../../docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md)); it has no source of
its own.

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

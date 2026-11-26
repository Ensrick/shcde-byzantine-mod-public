# Changelog: ByzantineArmorerUI

Versions up to 0.2.4 are recorded in [../ARMORER_NATIVE_UI.md](../ARMORER_NATIVE_UI.md). 0.2.4.1 is
the AbiMigrate R1 rebind of the 0.2.4 DLL to Script Extender 2.14
([incident record](../../../docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md)); it has no source of
its own.

## Unreleased: published-framework and registry callback checks (2026-11-26)

The unchanged production migration compiled against the source-qualified runtime
shared by the published framework PRs. Extend the existing controller fixture
with real registry/critical/atomic callback composition; retain its explicit
native and transport boundaries. The tested Program and current/older provider
scopes are documented in [offline qualification](SHARED_STORAGE_MIGRATION.md#offline-qualification-2026-11-26).
No production behavior, persisted format or version change; migration remains
NOT INSTALLABLE and native/save/payment/launch acceptance remains pending.

## Unreleased: paused-carrier checkpoints and tracked migration checks (2026-11-26)

Offline production compilation and direct-source regression checks passed; not
installed or accepted in game. See the [qualification and remaining gates](SHARED_STORAGE_MIGRATION.md#offline-qualification-2026-11-26).
Keep exact paused armourer cargo saveable under the same custody and sequence
checks as active carriers. The worker's active-only advancement rule is unchanged.
Unknown identity/status reads and confirmed death remain distinct. Custody reads
are a production partial compiled directly by the maintained controller fixture;
no extracted-method generator is needed by tracked tests. Version remains 0.2.5;
this is source qualification, not a release or installation authorization.

## Unreleased: shared storage consumer migration (2026-11-20)

This entry records the initial private source proposal; version remains 0.2.5.
The migration remains NOT INSTALLABLE. See [shared storage migration](SHARED_STORAGE_MIGRATION.md)
for current qualification, ownership, compatibility and missing native contracts.

- Shared Armory storage, market exchanges, stock/art observations, protected-save
  enrollment and cold legacy import are implemented as source. The private rack ledger
  is not a fallback, and competing consumer capacity detours are removed.
- Preserve Forging/Ready as actor progress and Ready.Yield as base input. Import legacy
  rack amounts as physical stock and positive final Carrying amounts as cargo. The
  actor-only codec and managed session-origin selector preserve the distinction.
- Production and delivery are unavailable until a shared owner can safely adopt actors
  and own production admission, native writes, bonus/custody handoff and commit/abort.
  The retained worker hold is a source diagnostic, not a qualified production path.
- Migrated recruitment is unavailable. MediumRecruitmentApi version 1 stays unchanged;
  stock returns -1 (unavailable), not zero. Safe recruitment requires shared pre-payment
  physical reservation plus owned commit/abort across native payment and unit transition.
- Preserve the rejected consumer delivery prototype only in REJECTED-HANDOFF.patch.
  Its active helper and fixtures are removed. Final-field observations could not prove
  the original Pre tuple, protect masked iron, or make post-payment debit transactional.
- Require both SE library and APIShared readiness on captured Unity context. Shared
  ownership/enrollment is process-lived; failed partial startup requires restart.

The initial source proposal did not execute the managed checks. Later offline
qualification is recorded in the linked migration guide. Native production,
recruitment, installability and launch remain pending; visual and sound acceptance
remain the author's responsibility.

## Unreleased: finished-stock worker adoption (2026-10-20)

At this step, source and managed regression were qualified; no production plugin build
or installation was claimed.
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

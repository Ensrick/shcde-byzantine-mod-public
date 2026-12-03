# Medium cutover preservation (branch claude/medium-drain-carrier-preserve)

Preservation of Codex's uncommitted Medium cutover work at the 2026-12-03 hand-off, on top of his last
committed tip e754e745 (codex/medium-prepare-shared-handoff-20261203). Not for release: the protected
cutover stays parked until an APIShared release contains NativeStorageArmoryCapacity and the #159 removal
receipts. Chain map: runtime/economy/armorer-ui/CODEX_MEDIUM_CHAIN_MAP.md on main.

## What is here

| Item | Codex source (framework plan `.local/autonomous-20261130/`) | Form on this branch |
|---|---|---|
| Incumbent production drain | medium-incumbent-production-drain-source-1/PATCH.diff | applied to runtime/economy (ArmorerSelection, ArmorerPanel, Plugin, MediumEconomy, MediumChecks, SHARED_STORAGE_DUAL_PATH.md) |
| Drained-save verifier | medium-drained-checkpoint-reader-source-1 (3 files) | tools/medium/Inspect-MediumDrainSave.ps1, MediumDrainSaveProbe.cs, MediumDrainSaveChecks.cs |
| Protected carrier original binding | medium-protected-carrier-original-binding-source-1 | tools/medium/protected-carrier/ (postimages, PATCH.diff, BOUNDARY.md), not compiled into the product: its MediumEconomy postimage is Codex's archived worker owner, not this branch's economy |
| Carrier in-memory tests | medium-protected-carrier-transaction-source-1 and -original-binding-source-1 | tools/medium/protected-carrier/Test-*.ps1 with the APIShared pins as parameters |

## Changes made while preserving

- APIShared pins repointed from the draft heads (#159 1fd5452f for the WorldMutation sources, a build of
  the #158 draft 4fbf3b09 as the provider) to develop ed0c11c. The four WorldMutation sources are
  byte-identical at both commits; the provider is an APIShared build of ed0c11c.
- The verifier read APIShared's NativeStorage companion (version 3, reader 3) through
  `MediumArchive.TryReadEntries`, whose reader floor (Codex's ba79cb77, Armorer 0.2.7) rejects reader 3:
  its 14 fixture cases failed on this branch until `MediumArchive.TryReadEntries(data, readerVersion, ...)`
  was added and the probe reads each member at its own floor. Codex built the two pieces on separate
  branches; the combination had not been compiled before.
- The verifier is portable: sources resolve inside the checkout, the Script Extender libraries come from
  `-ScriptExtenderDir`, the fixture save goes to the temp folder (Codex's wrote into its .local folder).
- `armorer-ui-checks/ArchiveChecks.cs` carries main's 0.2.7 update (the too-new cases are kept, not
  thrown); without it this branch's suite stopped at the archive checks.

## Results (2026-12-03, offline, nothing installed)

| Check | Result |
|---|---|
| Codex's Test-MediumDrainInMemory.ps1, in place | MediumChecks 4,972 PASS |
| This branch's armorer-ui-checks (main + satellite built against ed0c11c) | 37 / 4,972 / 4,520 / 4,989 / 17,474 / 60, archive 2,435, probe 3 (ed0c11c capable), isolation 7 |
| Test-ProtectedCarrierInMemory.ps1 (transaction), draft pins / ed0c11c | 443 / 443 PASS |
| Test-ProtectedCarrierOriginalInMemory.ps1, draft pins / ed0c11c | 1,018 / 1,018 PASS |
| Inspect-MediumDrainSave.ps1 -Fixture on SE 2.15.0 (staged) and 2.14.6 (installed) | 14 / 14 PASS each |
| armorer-ui-controller-checks against ed0c11c | does not compile: develop changed internal NativeStorageExchangeEngine.TryExchange (readFinal, ArmoryTransaction); main keeps the d2c9e9f pair; update the boundary with the release |

## Running

```powershell
# Drained-save preflight on a completed save (exit 0 drained, 2 batches pending, 1 unverifiable)
pwsh -NoProfile -File tools/medium/Inspect-MediumDrainSave.ps1 -Save <completed.sav> -ScriptExtenderDir <game>/BepInEx/plugins/000shcdese
pwsh -NoProfile -File tools/medium/Inspect-MediumDrainSave.ps1 -Fixture -ScriptExtenderDir <000shcdese folder>

# Carrier tests over Codex's frozen inputs (read only)
pwsh -NoProfile -File tools/medium/protected-carrier/Test-ProtectedCarrierInMemory.ps1 `
  -SourceDir <framework-plan>/.local/autonomous-20261130/medium-protected-carrier-transaction-source-1 `
  -ApiSharedGit <APIShared clone>/.git -ProviderDir <APIShared ed0c11c build>/bin/APIShared/Release/v4.8.1
```

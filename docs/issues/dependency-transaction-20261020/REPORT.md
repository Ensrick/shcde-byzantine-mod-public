<!-- byzantine-defect: DEP-TXN-01 -->
# Coordinated dependency update can leave mixed versions after failure

State: **open; source corrected and focused regressions pass; rollout pending**.
Found during the October20 startup/performance investigation, before installing
the prepared SE2.14.3/dependent bundle. No live update was attempted. This defect
does not establish a cause for the author's original launch stall.

## Observed source paths

The baseline [updater](../../../tools/dependencies/update_script_extender.ps1)
installs the dependent bundle, then writes/copies the SE receipt and records its
journal entry. A later terminating error enters a catch that restores the SE,
preloader and root files but never restores dependent DLL or metadata targets.
The result can combine the old extender with new dependents.

The baseline [child installer](../../../tools/abi/install_abi_migration.py) also places
its final whole-native ABI call, receipt publication and journal write after
its file-restoration try/catch. That ABI return code is not enforced there.
A child failure after writes can therefore leave changed files without printing
the receipt on which the caller might otherwise rely.

Calling the existing rollback immediately is insufficient: it requires a clean
whole-install ABI while old dependents would temporarily coexist with the new
SE. Recovery must restore the complete old set before checking its ABI.

Related source findings: updater ignores native journal/release exit codes,
removes rather than restores a caller's lock-token environment, and records the
pre-update Units hash even when the dependent bundle replaces Units. Nested
acquisition returns a nested token marker; a child must receive the raw held
token, with the caller's environment restored on exit.

## Required behavior and verification

| Requirement | Evidence needed |
| --- | --- |
| Snapshot all supported dependent target forms before mutation | Actual new-files and migration-receipt cases, exact original/candidate hashes and absence state under the shared lock |
| Keep writes within the declared game/plugin roots | Duplicate, overlap, traversal and reparse refusals; changed preimage refusal |
| Recover after late outer publication failure | Actual updater control flow: old source fails, corrected source restores SE, dependents and metadata |
| Recover after child post-write failure without a printed receipt | Genuine fixture file mutations, child nonzero and exact whole-set restoration independent of its stdout |
| Validate only a coherent final cohort | Whole-native ABI after successful placement or after complete rollback; reject nonzero |
| Preserve unrelated state | Config/protected hashes, caller environment and lock ownership retained; candidates archived |
| Report cleanup failures honestly | Preserve primary and recovery errors; check journal/release results; no false INSTALLED/restored result |
| Preserve successful behavior | Normal coordinated update installs the exact declared set and receipt records actual final Units hash |

Use the maintained updater and focused extensions, with explicitly controlled
external command/API boundaries and genuine isolated filesystem operations.
Synthetic authority/gate responses prove transaction behavior only. They do
not replace the existing real official-package, ABI32/SDK11 or future runtime
checks. No new game harness or alternate installer is needed.

The prepared13-file bundle remains unchanged. Root's current preimage readback
passed; exact SE2.14.3 authorization, fixed committed updater, fresh locked
placement checks, safe-resource agent launch and measured performance remain
separate gates. Keep DEP-TXN-01 and PERF-01 open until their respective conditions
are verified.

Local evidence and private correction are under
_work/startup-resume-20261020-1/updater-transaction-audit-1.

## Corrected source and actual focused results (October20)

The maintained updater now snapshots the supported dependent target domain under
the install lock, freezes the consumed bundle, and admits exactly that domain in
the child. Ordinary late failures restore the complete old cohort before native
ABI validation. Recovery preserves unexpected foreign bytes and refuses lost
lock ownership. Receipts, final Units identity, caller environment, owned transfer
files and cleanup failures are checked explicitly.

Actual isolated execution passed16 updater cases (one old-source failure
reproduction plus15 candidate cases) and14 child cases (six old-source failures,
six candidate recoveries and two target-domain controls). Raw exits were0;
26 input bookends stayed identical; the owned Job closed with no remaining
processes and all typed handle closes succeeded. The earlier HTTP-mock and
foreign-temp-oracle fixture failures are preserved and their narrow corrections
were independently reviewed. The legacy package test only updates its expected
rollback message; that real-package integration was not executed here.

These tests execute the actual updater/installer control flow and isolated file,
ZIP, hash and receipt operations. External API, process, child, lock, gate and
native ABI boundaries are explicitly controlled where documented by each test.
They do not prove official authority, real native ABI or runtime activation.
The unchanged nine-case art rollback suite subsequently passed against committed966657a2; its process/build/native ABI boundaries remain controlled.

Closed local evidence: _work/startup-resume-20261020-1/updater-transaction-audit-1/
closed-readback-1/CLOSED_READBACK.json, SHA256 c3cabd9173efa0bce294af21dbfede5c9d75b2cb3abf6203300e41e96fd223f1.
The source correction is committed for controlled rollout; no live update or
game launch occurred in this phase. Exact-version authorization, fresh locked
compatibility checks and agent launch remain pending. This is not a stall fix.
## October21 approved update, actual failure and corrected installation

The author approved official SE2.14.3 and the frozen18-file bundle. The first
actual transaction passed ABI32/SDK11, then failed replacing existing
`msvcp140.dll`: PowerShell converted `$null` to an empty backup path for
`File.Replace`. The complete old cohort was restored and passed native ABI32
with14 warnings. All18 preimages, oldSE577f9aab, logs and failed candidates were
preserved; the lock released and persistent environment values/types matched.

Commit c4c8d98a supplies `[NullString]::Value` while retaining atomic replacement.
The frozen failed helper reproduces the exact exception. Two actual-helper
RED/GREEN cases and16 controlled updater cases pass, including existing-file
replacement, additions, late failure and complete restoration before ABI.
Root independently reviewed the narrow helper/test diff. The fixture controls
external authority/process/child/ABI boundaries; actual installation is separate.

The approved retry installed officialSE5cb1c33b and all18 exact manifest5d898961
payloads. Whole installed native ABI:32 targets,0 broken/errors,14 preserved
warnings. Preparation's fifteenth warning is solely the comparison that
GameUnit.r_AttackingUnitGlobalId was absent from the old SE. Currency CURRENT,
owner preimages, settings, unrelated plugins and environment checks pass.
Actual G0/S1/S2/S3 launches exited0 and restored their complete test environments;
raw QA failures and required gaps remain open in their owning issues.

Local immutable evidence: `_work/startup-resume-20261020-1/resume-20261021-2017-1/`
`failed-update-evidence/PRESERVED.json`, `atomic-null-fix-20261021-1/QUALIFICATION.json`
(5cf7b417); successful transaction/readback under sibling
`resume-20261021-se2143-retry1/CLOSED_INSTALL_READBACK.json`.
This supersedes the earlier rollout-pending/no-live-attempt status, and does not
establish that the update fixed the original startup incident.

<!-- byzantine-defect: DEP-TXN-01 -->
# Coordinated dependency update can leave mixed versions after failure

State: **open; source defect established; correction and regression pending**.
Found during the October20 startup/performance investigation, before installing
the prepared SE2.14.3/dependent bundle. No live update was attempted. This defect
does not establish a cause for the author's original launch stall.

## Observed source paths

The current [updater](../../../tools/dependencies/update_script_extender.ps1)
installs the dependent bundle, then writes/copies the SE receipt and records its
journal entry. A later terminating error enters a catch that restores the SE,
preloader and root files but never restores dependent DLL or metadata targets.
The result can combine the old extender with new dependents.

The [child installer](../../../tools/abi/install_abi_migration.py) also places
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


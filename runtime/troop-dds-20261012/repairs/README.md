# DDS follow-up DLL promotion

`promote.py` is a bounded adaptation of the existing startup-hash outer
transaction. It upgrades a reviewed subset of the five **SourceO** DLLs through
the supported `tools/abi/install_abi_migration.py` whole-file `new-files.json`
route. It never converts, stages, replaces or archives troop images, changes
dependencies, launches the game or operates the desktop.

This module is a deployment guard, not proof that a candidate fixes gameplay.
The build must separately prove its complete method/resource/layout scope,
version metadata, audio quarantine and applicable production regressions. The
review must bind those actual candidate proofs. Installation remains distinct
from runtime activation and the author's acceptance.

The finite baseline hashes and old/new version pairs in `TARGETS` are deliberately
not reusable against later DLL revisions. Heraldry uses file version
`0.1.1.0` → `0.1.2.0`; its unchanged assembly version is checked by its build gate.

## Plan and stage

Run the **exported committed** script, supplying a fresh stage's plan, the shared
repository (for committed shared deployment tools), actual game and independent
review:

```text
python <frozen-source>/runtime/troop-dds-20261012/repairs/promote.py
  --repo <repository> --plan <stage>/plan.json --game <game> --review <review.md>
```

The plan has these fields:

| Field | Contract |
| --- | --- |
| `schema` | `troop_dds_dll_repair_plan/1` |
| `promotable` | Boolean `true`, only after the actual committed build gates pass |
| `sourceCommit` | Exact 40-character lowercase owning commit |
| `frozenSourceRoot` | `src`, or another explicit stage-relative/absolute frozen export |
| `buildSourceHashes` | Repository-relative consumed source/test/fixture paths → exact exported SHA-256; enumerate the complete actual build closure |
| `sourceBindings` | Each consumed source plus the guard's finite `MANDATORY` and `EXTRA` paths → `{blobSHA256, exportSHA256}` |
| `buildEvidence` | Nonempty list of `{path, sha256}` for actual candidate build/scope/regression/native/quarantine proof files; paths may reuse existing immutable evidence |
| `buildStack` | Complete game-relative executable inventory → lowercase SHA-256, including all five SourceO providers and the pinned official SE |
| `stackRoot` | Existing frozen executable capture, stage-relative or absolute |
| `stackSourceOverrides` | Optional map of only SourceO provider targets → exact captured SourceO DLL paths, avoiding another whole stack copy |
| `baselineVersions` | Exact target → current version for precisely the selected repair targets |
| `files` | The exact `new-files.json` array described below |

`bundle/` contains **only** selected candidate DLLs and `new-files.json`.
Each manifest row has `target`, `source` (the DLL basename), lowercase `sha256`,
`replaces` (the exact SourceO hash), `sourceCommit` and new `version`. Targets
are confined to the five fixed provider DLL paths. The build gate proves the
DLL's actual version; this guard refuses any other declared version pair.

`buildStack` includes every `.dll`, `.exe`, `.so` and `.dylib` under the game,
excluding `BepInEx/plugins_archive/`; it does not merely enumerate active mod
DLLs. Frozen captures are rehashed, including SourceO overrides. The live
inventory must match exactly, with selected candidate hashes substituted only
after installation. `stackSourceOverrides` enables reuse of the existing engine
capture with five newer provider artifacts. No DDS corpus copy is required.

The independent review has exactly one of each marker, binding the actual
plan and candidates (replace the example assembly name for every selected DLL):

```text
Result: **PASS**
Source commit: `<exact source commit>`
Plan SHA-256: `<exact plan SHA-256>`
ByzantineUnits SHA-256: `<exact candidate SHA-256>`
```

The plan and all referenced evidence must be prepared from committed sources;
the guard checks Git blobs against the actual export. The plan is generated
after that commit and bound by its reviewed hash; it need not contain its own
hash or require a circular self-commit. No historic receipt is rewritten.

## Transaction and recovery

The outer shared lock covers fresh official SE currency, the full native ABI
before, explicit candidate `--plugin`/`--env` native ABI, independent small
rollback copies, protected inventory checks, the supported dry run/install,
actual installer receipt verification, rollback dry run and whole native ABI
after. Existing plugin/config bytes outside the selected DLLs stay protected,
including troop art, dialogue, configuration and the audio quarantine. The
complete executable fingerprint is checked again before and after writes.
Immediately before each shared-installer dry run and real dispatch, every
selected `<DLL>.abi-new` path must be absent according to `lexists`. Existing
files, directories and dangling links are refused without deletion or overwrite;
the shared installer's temporary-copy path must not consume foreign bytes.
The protected inventory covers `plugins/` and `config/`; it excludes
`plugins_archive/`. Existing archived sound packs are not fingerprinted by this
guard. The supported installer writes its new owned ABI backup folder there,
and this guard verifies those selected prior DLL backups. Compiled/configured
quarantine preservation is a build-scope and protected-inventory claim, not a
broad audit of archive contents.

Owned child processes set `DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE=true` and
write stdout/stderr directly to their phase log. A 600-second direct-child timeout
and 16 MiB log admission limit bound each phase. This avoids waiting on inherited
PIPE handles from a background SDK notification process after the build exits.
The setting applies only to this transaction's children, not the user's environment.

The generic installer has a final ABI return outside its inner restoration
block. Therefore **any** failure after invoking its real install triggers the
outer recovery while the same lock is still held, even if the child never
produced a receipt. Recovery first checks every owned DLL and backup, refuses
foreign target hashes before making any recovery write, retains any failed
candidate, restores only known candidates atomically and then rechecks ABI,
protected inventory and the full stack. Foreign bytes are never broadly restored.
An incomplete recovery is reported as an error and preserved for the owner.

`root-promotion.json` records a successful install with live acceptance pending.
`root-promotion-failure.json` records a failed transaction and the exact recovery
outcome. Actual supported installer receipts, phase logs, ABI JSON reports,
official currency response, prior DLLs and failed candidates remain in the
owned stage or the shared installer's normal archive. A stage is single-use.

## Offline tests

```text
python runtime/troop-dds-20261012/repairs/tests/promotion_checks.py
```

The fixture uses temporary files and controlled process/lock/ABI boundaries.
It checks exact-byte recovery and refusal behavior; it does not install plugins,
contact official services, launch the game, establish native coexistence or
claim runtime acceptance.

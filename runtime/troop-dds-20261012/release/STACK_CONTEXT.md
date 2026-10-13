# Original art and current installation contexts

The original `troop_dds_baseline/1` capture remains immutable at index SHA-256
`43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064`.
It remains the source for art fidelity, the 983-page census, the 168 migrated
metadata files and all five original provider DLL pins. A current installation
stack never replaces these inputs or grants live acceptance.

`capture_stack.py` creates a fresh `troop_dds_installation_stack_baseline/1`
context. It copies only the complete executable/native set, plus small evidence
files. The observed historical set has 344 files; the collector derives membership
from the current game and requires exact equality with the original set. All
plugin/config paths and hashes are recorded and rechecked. All 1,481 historical
troop-art entries, including PNGs outside the migration subset, must remain
unchanged. Streaming hashes/copies use 1 MiB buffers and at most four workers.

The sole reviewed drift is the author-installed LandscapeAnimals 0.2.2 release.
Authorization SHA `beba0b1b266bcca58dc364c3c241ce14a9ff69c5831c1dfd222e0b7d1b6fdad6`
binds source receipt SHA
`9350a6e5198aebd5815230d2904827db5721fc1890cc7aad33c048bc05c11968`.
Its 19 installed rows contain 18 actual hash changes and one unchanged PROVENANCE
row. Current protected and native path sets must equal the historical sets; every
actual hash delta must exactly equal the reviewed rows. Missing, additional or
changed target/art/dependency paths are refused. This collector does not authorize
future drift, refresh inputs automatically, install anything or control the game.

Run the committed/exported collector only after the root session has reviewed
the source and authorized capture. All paths below are explicit absolute paths:

```text
python capture_stack.py --repo <repo> --game <game>
  --original-art-baseline <original-baseline>
  --authorization <reviewed-landscape-stack-delta.json>
  --authorization-sha beba0b1b266bcca58dc364c3c241ce14a9ff69c5831c1dfd222e0b7d1b6fdad6
  --out <fresh-private-stack-context> --workers 2
```

An active installer/lock, file churn, raw-path symlink/junction ancestry,
nonregular input, insufficient disk reserve or partial copy fails the capture.
Failed outputs remain evidence and cannot be reused. The collector does not
require stopping an already running game; it performs read-only file operations
and refuses source or inventory churn. No install lock is created or modified.

The current index binds these files:

| File | Index binding |
| --- | --- |
| `protected-inventory.json` | `protectedInventorySHA256` |
| `executable-stack.json` | `executableStackSHA256` |
| `drift.json` | `driftSHA256` |
| `original-owned-identity.json` | `originalOwnedIdentitySHA256` |
| `reviewed-unowned-stack-delta.json` | `reviewedAuthorizationSHA256` |
| `source-receipt.json` | `sourceReceiptSHA256` |
| `journal.jsonl` | `journalSHA256` |

Each executable record has `source`, `copy: "stack/" + source`, `sha256`, `bytes`,
source before/after hash/stat, `stableDuringCopy` and `copyMatchesSource`. The
complete index records the original art root/hash, source before/after bindings,
actual executable/protected counts, `artCopyFiles: 0` and `gameWrites: false`.
`capture-state.json` must say COMPLETE and bind the exact current index hash.

`original-owned-identity.json` uses `troop_dds_original_owned_identity/1`. It binds
the original art inventory, the three pinned design documents, exact
`sourcePNGHashes` (983), `sourceMetadataHashes` (168) and `targetDLLHashes` (5).
The collector independently checks those hashes against the historical art tables
and the current protected inventory. The broader all-art equality is also retained.

The transform builder accepts the optional pair:

```text
python transform/release.py <prepare|check|build> --baseline <original-baseline>
  --out <private-transform-output>
  --installation-stack-baseline <current-stack-context>
  --installation-stack-sha <exact-current-index-sha256>
```

Omitting both flags retains the original stack contract. Supplying only one is
refused. Helpers, compiler references and recipes use the selected complete stack.
The conversion mapping and asset-fidelity gate always use the original art root.
Recipes explicitly bind `originalArtBaselinePath`, `originalArtBaselineIndexSHA256`,
`installationStackBaselinePath`, `installationStackBaselineIndexSHA256` and
`installationStackBaselineSchema`. Release receipts retain the historical
`baselineIndexSHA256` field and add `originalArtBaseline` and
`installationStackBaseline` objects with `path`, `indexSHA256` and `schema`.

The C# validator independently verifies both index schemas/hashes, current copy
records, complete dependency/path equality, the reviewed drift, original-owned
identity and the fixed SE hash. It refuses provider inputs outside the selected
stack. Runtime art/logger logic is outside this change.

`test_capture_stack.py --out <fresh-private-controls>` checks real historical
metadata, controlled copied-native boundaries and actual filesystem refusals.
Its synthetic current index is explicitly a metadata fixture; it does not prove
a live stack capture, compile success, ABI/runtime behavior or art acceptance.
Actual current capture and build remain separate reviewed gates.

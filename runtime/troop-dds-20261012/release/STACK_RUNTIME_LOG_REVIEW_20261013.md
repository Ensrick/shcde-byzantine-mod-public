# Schema2 current-stack source review

Result: **PASS** for the frozen source and stated offline boundaries. Actual
committed-export capture, C# compilation/native checks and live acceptance remain
separate gates. This review performs no actual current-stack capture or game write.

Reviewed source SHA-256 values:

| Source | SHA-256 |
| --- | --- |
| `release/capture_stack.py` | `9f757fe99b09d5f762233d6b84c440453b7d778ea3dd0336b8813509ab2a707b` |
| `release/test_capture_stack.py` | `6b82ef0b6a0e646f1b20cba62a3aadd1dc65195d190667e465c84797e3c299a7` |
| `release/STACK_CONTEXT.md` | `529aa6778c93f868392af3ea7c2cb58a167aacb3e04248cc4ef0f259faca21ac` |
| `transform/Program.cs` | `74b221da7c85a51cf969601a5623d76425a84d773bb44ab15cc31eae819c7f90` |

The independent replay passed all 56 controls, retaining the original 40 and
adding 16 schema2/log controls. Its receipt is
`_work/bc7-dds-20261012/release/schema2-independent-20261013-1/report.json`, SHA
`7689365130cb6749642e8503e31f94c490f8f7b662f6e99c5d2f252caadd7a6e`.
Source before/end inventories match. Positive copied-native paths/hashes are a
declared controlled boundary; UTF8, hash, path and reparse refusal controls use
actual files. No native DLLs were loaded or C# compiled by this review.

The exact schema2 authorization SHA
`87b693754dad54d0353ab1511d7f97af599d63aa22f4dc55bddd22477d328ba8`
retains the complete original UTF8 authorization with SHA
`beba0b1b266bcca58dc364c3c241ce14a9ff69c5831c1dfd222e0b7d1b6fdad6`.
Its 19 Landscape Animals rows, 18 actual changes and one unchanged provenance
row remain intact. Only the two specifically named, hash/size-bound UTF8 Icon
logs are added. Their producing DLL stays at its original pin. Native membership,
all original art and five target DLLs remain unchanged; there is no wildcard
log, new binary or extra copied-evidence allowance.

Python and C# independently verify the log companion and exact copies, including
source/copy hashes, regular/reparse status, UTF8, stable source metadata and no
extra copied logs. The original art index, 983 migrated PNGs, 168 metadata files
and provider identities retain their historical bindings. Native/protected
installation context remains distinct from source-art quality evidence.

The initial disk finding is corrected: pre-copy capacity includes native copies,
both logs, a 16 MiB metadata allowance and the unchanged 1 GiB reserve. Native
`copyBytes` remains separate from runtime-log bytes and the total required budget.
The C# file outside `ValidateDependencies` and the new `ContextRuntimeLogs` method
is byte-equivalent after newline normalization to commit
`99dd51cc13232c09b5daf2df1a0cbbc6fd2440e9`; art/transform behavior is outside this change.

An earlier audit mistakenly applied a pre-freeze raw-JSON comparison to the final
C# source. Final `74b221...` already compares reviewed rows and source-receipt
fields semantically. The actual LF/CRLF field difference therefore does not cause
that claimed refusal. The failed assessment is retained as superseded at
`_work/bc7-dds-20261012/release/schema2-independent-20261013-1/raw-field-red.json`;
no patch was made for it. The corrected machine-readable review is retained beside
the controls receipt as `independent-review.json`.

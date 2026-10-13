# Independent dual-context source review

Result: **PASS for the frozen source and bounded controls only.** This does not approve an actual capture, compiled transform, installation, native ABI or live rendering.

Reviewer: Sol, Border colour diagnostic subagent, independent of the dual-context source author. The source files and historical/authorization inputs remained byte-identical before and after this review. No actual collector invocation, compilation, native assembly load, art copy, encoder or game/desktop control ran.

Frozen source SHA-256:

| File | SHA-256 |
|---|---|
| `release/capture_stack.py` | `57edf522ce449393eafe431d922500c02b85d5262af503463e99c39b3cd56317` |
| `release/test_capture_stack.py` | `7f3ed7da3a2075b1ac54495f720daddc76fad41127c6120550ca20fe384dcf86` |
| `release/STACK_CONTEXT.md` | `92fde8cf25acd4a8609f2b9afc4ad47df64a3d464a321fc713ceef0450bf0ebe` |
| `transform/Program.cs` | `b34786ac104929d366645848479ba8deff248b48f2f97b41bad18fce73949b08` |
| `transform/release.py` | `27b925eee51e02c324a3cccf8ca29a67b3975b1a5a8ba4c7c7c8427becfca964` |

The original art baseline remains hard-pinned to `43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064`. The current stack is a separate, explicitly supplied root/index-hash pair. Supplying only one is refused. COMPLETE capture state must bind that exact current index SHA; its schema, historical original-art pin, inventory/provenance hashes, source stability, copied-record integrity and complete executable/protected path sets are checked before selecting dependencies. Original conversion/fidelity inputs remain on the original art baseline.

The reviewed authorization is fixed at SHA `beba0b1b266bcca58dc364c3c241ce14a9ff69c5831c1dfd222e0b7d1b6fdad6`, linked to the existing LandscapeAnimals 0.2.2 installation receipt SHA `9350a6e5198aebd5815230d2904827db5721fc1890cc7aad33c048bc05c11968`. It contains exactly 19 rows: 18 actual changes and one unchanged `LandscapeAnimals/PROVENANCE.json`. Authorization/receipt path sets, versions, source commits and before/after hashes match. Any additional, missing, changed or case-colliding protected/native path is refused. All 1,481 original art inventory entries and the original 983 PNG / 168 migrated metadata / five provider DLL identities are retained. The unchanged PROVENANCE row is required, rather than silently dropped from the authorized set.

The collector uses bounded streaming copies/hashes and at most four workers, rejects raw-path reparse ancestry, active installation gates, insufficient reserve, nonregular/churning inputs and incomplete copies. Failure leaves a failed-state artifact. It writes only a fresh nonoverlapping private context and does not refresh the original capture or grant future stack drift.

All **40** supplied bounded controls passed when replayed in `_work/bc7-dds-20261012/review/stack-context-border-independent-1/controls`. Report SHA is `068174650a2260e8be6d354d01d8f5b735a400376777999693240840b555310e`. These include exact reviewed drift, original art/metadata/provider and SE drift refusal, missing/extra path and bad hash/schema/context/count/state refusal, stable streaming copy, overwrite/pin/stat-churn refusal, escaping paths and real Windows junction/dangling-junction refusal. Only the positive metadata fixture's copied-native hash/path boundaries are controlled; no executable dependencies are copied or loaded. C# context validation was reviewed statically and was not compiled or executed in this review.

Against captured HEAD `76bc0fed7e4380004f3e69c8e0fdd0d98d5e5d9c`, `Program.cs` is byte-identical after LF normalization outside these regions: `ValidateDependencies` plus the new Context helpers up to `Apply`, the added context/dependency negative controls, and the five context Recipe fields. The asset/loader, IL transformation, metadata preservation, release version, rendering, logging and other production bodies outside those regions remain unchanged. The Python builder selects compiler/helper dependencies from the validated chosen stack while preserving the original asset gate and emitting both context bindings in recipes and receipts; it revalidates the selected context before its final receipt.

No blocking source defect was found in this scoped review. Remaining mandatory gates are the actual committed/exported read-only capture, its COMPLETE index and exact copied-byte proof, a transform build against the selected context with its real negative/scope/determinism checks, full native ABI/coexistence and reviewed installation safeguards. The existing unconverted art remains failure evidence; this review supplies no art-quality or performance acceptance.

Private evidence: `inputs-before.json`, `inputs-after.json`, `program-outside-comparison.json`, `controls/report.json` and `review.json` in the review namespace above. Source hash changes invalidate this review.

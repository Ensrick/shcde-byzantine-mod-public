# G88 signature comparison failure

G88 remains **FAILED** at source checkpoint `2d788970`. All 100 sampled critical
rows had zero violations, but the final whole-model signature assertion failed;
no complete `CHUNK.json` was produced. Native exit was 1, without resource
termination. The original R44 code, output, logs and frozen inputs are retained.

[Preserved evidence](D:/CodexArtWork/Lord_Greeting_R41/g88_signature_failure_v1/PRESERVED.json)
has SHA-256 `4c1040b480d2e15e8721addddd974e07e968abc01b0b9f8ff58d08c52b933ad9`.
It binds 206 evidence files and confirms all 650 frozen inputs remained unchanged.

The cause was a representation mismatch in the validator. The original
`model_signature.signature()` emits shape-key records as tuples. JSON loading
restores those records as lists. G83 compared two native signatures successfully;
R44 compared a native signature directly with its JSON-loaded expectation.
Python therefore reported inequality for identical shape-key names and hashes.
The focused production-expression regression reproduced this on ten shaped
meshes containing 1,640 tuple records. This was not evidence of damaged geometry.

G89 then tested the exact unchanged candidate in a separate read-only native job:

| Snapshot | Raw Python comparison | Full JSON-representation comparison |
| --- | --- | --- |
| Fresh frame 0 | False | True |
| Frame 49.5, then frame 0 | False | True |
| Frame 282, then frame 0 | False | True |

All three actual full-signature JSON files have the same SHA-256 as the original
expected file: `4ca840134041213a1f8c735e46d5ea4c33e37f4079aab3f86afe75a2d827acbd`.
The probe also retained raw type differences and all four rigs' detailed state.
[G89 diagnostic](D:/CodexArtWork/Lord_Greeting_R41/signature_diag_r45_v2_run_r1/output/DIAGNOSTIC.json)
has SHA-256 `8d317ba6b7ec11e2240c7c5451c967faa5db4b86d313bc97b768a9d753b39166`.

The original-handle G89 native job and caller both completed successfully. The
5 GiB launch floor, 15-second sustained launch gate, 300-second startup bound,
2 GiB live reserve, CPU2/BelowNormal and 1,200-second job bound were unchanged.
Observed minimum available RAM was 2.2801666259765625 GiB. No model was saved,
rendered or edited, and no physical action samples were repeated by this probe.

The separately versioned [R45 validator](actor_chunks_r45/README.md) corrects the
signature's JSON representation and writes the actual signature and comparison
proof **before** asserting equality. It retains every signature field, hash,
array order and numeric value; there are no model edits, exclusions or loosened
physical/joint/temporal guards. R44's failed receipt is not relabeled successful.
R45's complete 565-phase validation, fresh cloth and final author preview remain
separate gates.

For future validators, preflight the exact native-to-JSON round trip before an
expensive run. Compare complete signatures in the same representation, using
strict finite JSON conversion without rounding or omitted fields. Always persist
the actual signature and categorized differences before the equality assertion,
so a failure exposes its first differing field instead of discarding the evidence.

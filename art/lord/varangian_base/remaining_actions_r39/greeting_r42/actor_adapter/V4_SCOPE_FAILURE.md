# R42 V4 diagnostic scope failure

V4 is preserved unchanged. Root observed native exit 1 after 44.578 seconds,
with 5.88 GiB minimum free RAM, at `sample_human`: `dependencies` was undefined.
This was an authoring bug in the diagnostic, not a model or resource failure.
A repeated text anchor placed the replay setup in `sample_human` instead of
`main`; syntax parsing alone missed its enclosing scope. No candidate saved.

The separate V5 diagnostic moves only that replay setup into `main`, after the
dependency map exists. Its actual enclosing AST scopes were checked and the
exact setup block executed offline against all 433 preserved V3 rows and real
input hashes. This checks the scope correction, not native geometry. The early
source-restoration comparison and unchanged final preservation assertion remain.
No source-channel restoration fix or guard relaxation has been applied.

The original V3 preservation failure remains open until the actual native
before/after field differences identify its cause. All old builders and failed
native outputs remain reproducible. Both shared failure-review guides were read.

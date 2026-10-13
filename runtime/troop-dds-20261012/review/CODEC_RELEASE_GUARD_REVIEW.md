# Frozen codec release guard review

Result: **CORRECTIONS REQUIRED** for the six-file working-source handoff below.
The unmodified offline suite passes, but independent controls reproduce two gaps.
This is a source/tooling review, not approval of an installation plan or actual
portable proof package.

## Exact reviewed source

Parent handoff:
`_work/bc7-dds-20261012/release/codec-release-source-snapshot-1/HANDOFF.json`
SHA-256 `2f844c700f262258611eb5ebd2c8b429bb5337b7d6e00a0fd4791942fbb7e398`.
The handoff names base commit `756ea49e87ae5737fa5a7852a2c1115d71872706`, but
the reviewed changes were working source, not an exported committed release.

| File | Exact raw SHA-256 |
| --- | --- |
| capture.py (unchanged) | `1cbc9e66cec2719f9af6645bcb6dfd150e65913a693ff4baeccda39905bc6c1b` |
| transaction.py | `824d51f540a11edd23a22ae21c8133c3dad0c8b79a5d287aec9a32cdb5ee84ba` |
| build_plan.py | `963bada72f077db60cd0ab378ac4e4d6faaba3ce0e5171493e6ee892ed445a1c` |
| test_transaction.py | `020cce259e284fd3dedaefe1a0c97afacbb0f471af915df33bf1597686113aff` |
| README.md | `97f67ba92e886e9146b071366eb29973103f543ba4b691540306eb7235ebf00a` |
| INPUT_SCHEMA.md | `8e98562b4d069a805d6a3ece3ad147ac3d7110932a30d7b804ab0a454cd4f10c` |

The reviewer copied exact raw bytes into the private
`_work/bc7-dds-20261012/review/loader/release-codec-independent-1/source-snapshot`
and ran the suite there with Python bytecode disabled. The six source files and
the additional unchanged encoder-pin.json form the seven-file source closure;
the suite's three executing Python source hashes match the frozen files at end.
Mutable production working source and parallel fixtures were not executed.

## Independent replay and retained failures

The fresh unmodified replay `replay-2/tests.json` passes all 24 groups and 36
fixture cases. Its SHA-256 is
`4a46f345caa61a2ea22c04173ab01f6025a72025e5ed645460ab3770ed16b998`, identical
to the owner's reported result. The initial replay refused its existing 1 GiB
reserve with 826,146,816 bytes free. That refusal and output remain in replay.log;
no reserve was bypassed. The successful rerun followed parent confirmation that
its separately owned storage compaction was complete.

The independent closure receipt is
`release-codec-independent-1/independent-receipt.json`, SHA-256
`581fc6f8a8b2bc79ae57b6b377e373adc0c6c66eb53396cde0d3511e9d2230ec`.
No real lock, currency, ABI, native renderer, decoder, GPU or compression-quality
acceptance was exercised. All modified test files are retained nondeployable
fixtures under the private review output.

## Reproduced corrections

1. **The stack helper's executed bytes are not bound before execution.**
   installation_context hashes capture_stack.py, then executes a separate
   read_bytes result. Its final disk rehash cannot establish which bytes compile
   actually consumed. The independent helper_read_reproducer.py substitutes that
   second read with an appended process-memory marker. The function executes it
   and accepts the context while both disk hashes remain equal. The exact changed
   compiled bytes have a different SHA. No disk helper or game file was changed.
   Hash one captured helper byte string against the plan export before compile,
   execute exactly that string, and retain disk/source/context before/end checks.
   A corrected negative control must prove the unreviewed marker never runs.

   Preserved RED receipt: helper-read-red.json, SHA-256
   `85c63c6fb3c99eecb0a39dc136a22b50e7015175f9723f02f5e4a5805e66ac26`.

2. **The owned-mask page frame proof lacks captured frame identity coverage.**
   Its rows must report passed/supplementalFailures and its count must match the
   producer's frameCount, but the reader does not compare those identities/counts
   to the captured original page's frames.tsv. The independent
   mask_frame_reproducer.py starts with a valid synthetic owned-mask package,
   duplicates its one retained frame row, changes frameCount to two and re-pins
   the report/proof/package hashes. The unchanged candidate DDS is accepted.
   Bind the original page's complete frame identities, order, uniqueness and
   count, with duplicate/reorder/subset controls. This reproduces a page-proof
   coverage gap; it does **not** establish a bypass of the separate mandatory
   whole-corpus quality gate.

   Preserved RED receipt: mask-frame-red.json, SHA-256
   `78df68973e42e99cbd3eac64e677f33f389a73dd8d2251838fbddc7ae98e5df1`.

Both findings were delivered promptly to the parent and source owner. Their
corrected source, controls, committed export and actual package acceptance need
a separate review; this report does not claim those future repairs passed.

## Reviewed guard behavior and limits

The frozen code dispatches provenance for all mapped roles and rejects relabeled
single-page mask proofs through distinct colour/source predicates. Official mask
selection binds six ordered encodes, strict settings, complete native choices,
same-offset 16-byte membership and unchanged headers. Owned patch replay binds
sorted unique native offsets, exact listed changes and unlisted equality. The
colour branch binds the complete original bank manifest/TSV, page context,
full/tiny/owned member identities, exact changed set, full/tiled decode evidence
and retained fixed-mask failure boundary.

Lossless proof archives have bounded one-member streaming, exact content/header/
CRC/length bindings, committed writer/runtime correspondence and before/end
checks. Builder preparation copies declared proof inputs and preserves separate
Git blob/archive hashes. The installation consumer uses the original capture
for art and explicitly selected current capture for protected/native preservation,
currency and rollback, including both exact runtime-log companion copies.

The suite proves these declared path/byte mechanics using synthetic receipts and
stubbed collector/process/ABI boundaries. Actual updated collector dispatch,
actual portable mask/colour proof packages, final full-corpus fidelity, candidate
provider fixtures, exact-plan review and author live acceptance remain pending.
No package, real stage, live installation, production source, canonical asset or
game state was changed by this review.

## Focused correction review (subsequent source; original evidence retained)

The two reproduced findings have a narrow **PASS** against the subsequently
frozen working transaction.py
`0310fbc147e3898b8c323216b191fab14018ed7d3f04cb0ba0422a4858844655` and
test_transaction.py
`f03f80cfdabf9cbbc27d6a5742e3c60491234398d4dd9953a5a7f3c28831c866`.
Updated README.md is
`6db9cb4932a40ac4d002f67b1ccfc3aee7a80fe691b74a62773668216cc9bed3` and
INPUT_SCHEMA.md is
`75f8c85a9d745b0a62405e45cb91a4da73f5b83b056a9d0187f48499944772d7`.
The reviewed build_plan.py/capture.py bytes remain those listed above.

The helper now reads one byte snapshot, verifies its length, source stat and SHA
against the plan before compile, executes that same snapshot, and retains its
disk/source/context checks afterwards. Same-length substituted bytes refuse
before the process-memory marker runs. A second-read substitution control verifies
the valid path consumes exactly one helper read.

Owned-mask proof admission now requires its named frames input to be the captured
original bank's frames.tsv and its source to have a canonical pageN_m.png name.
It validates original identities and selected-page geometry, then compares every
reported integer slot/alternate/page to the exact selected original order/count.
Re-pinned subset, reordered, duplicate and wrong-page reports refuse. It does not
invent geometry fields absent from the real mask report; geometry is checked in
the original table. The owner's separately supplied actual-table diagnostic
reports 2,500 matching selected page4 identities; that identity-fit observation
alone is not a DDS payload, package or compression-quality verdict.

The reviewer froze another exact raw source snapshot and independently replayed
the two actual focused fixture functions. All eight listed source/runner/pin
inputs and their copied snapshots stayed byte-identical before/end. Receipt:
`_work/bc7-dds-20261012/review/loader/release-codec-corrected-focus-1/receipt.json`,
SHA-256 `d18b05085f4d21acd9188f2f1e64612b81ad498b17cacc4f917af02ff5ea92e8`.
The source owner was notified that the final complete 24-group rerun may proceed.

This focused PASS closes the two demonstrated source gaps for these bytes. The
original six-file review and both independent RED receipts remain unchanged.
The corrected full suite, parent commit/archive, exported-source replay, actual
collector and actual codec packages still require their own final evidence.

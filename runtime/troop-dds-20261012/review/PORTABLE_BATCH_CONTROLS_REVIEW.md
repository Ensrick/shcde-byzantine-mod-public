# Independent portable batch-control review

Reviewer: Codex `/root/dds_loader_review`, 2026-10-13. This is a separate review
of six new test-only portable entry points. Production/composition review57b
remains PASS; no production algorithm or canonical file is changed here.

Final verdict: **PASS for the corrected frozen test-only producer fb616 and
consumer5c92 sources and focused controls below.** The earlier977e/088 wrapper
failures remain historical. This does not approve an actual committed-export
run, resource admission, native fitting, corpus quality or installation.

## Preserved first portable freezes

Producer handoff977e:
`_work/bc7-dds-20261012/conversion/resource-batch-portable-tests-1/HANDOFF.json`,
SHA-256 `977e485ac44624c3d3a3740a102edbadeda153b3fbc72383fb9c54e3362c1d27`.
It pins two future conversion entry points4eed/e1f and exact unchanged c072
producer/resource/engine source. Original fifteen-control class and two legacy
case bodies remain AST-identical. The new explicit baseline/selected-previous
path/hash, source-dir and output guards replace private-layout inference.

Consumer handoff088:
`_work/bc7-dds-20261012/review/perbatch-consumer-portable-1/HANDOFF.json`,
SHA-256 `088c64b00b3b19e950c3bddbd66f36b83ca73af7bfbf266260736d3a0a46fddb`.
It pins supportc7cd and ledger225b/metadataf9a5/semantics147a test roles, with
unchanged a633 guard,4482 transaction and8b3 trace. Explicit role/self/support,
source/runtime inventories and historical data are captured before owned module
execution. Exact source-parent and physical opened-path checks, fresh bounded C
output, assertion-preserving execution and verified handle closure are present.

**These first portable freezes are BLOCKED at the wrapper boundaries below.**
Their original source, positive/negative receipts and invalid earlier scaffold
receipt remain preserved. This is not an installed-game or production-source
failure verdict.

## Independently reproduced wrapper findings

1. Producer entries do not reject optimized Python. Their legacy assertions
   use plain `assert`; `-O` or `PYTHONOPTIMIZE` can disable those assertions.
   A negative-only actual legacy-entry replay under `-O` reaches the owned
   support-import tripwire instead of refusing at the CLI boundary. It runs no
   algorithm or native worker. This diagnostic alone does not assert that the
   full legacy suite passed with assertions disabled; the owner is reproducing
   that separately before a narrow successor.

2. Consumer support assigns `result = body.controls(...)` before ensuring the
   result is a dictionary. A controlled None return triggers the intended
   validation TypeError, then the finalizer calls `result.get` and masks that
   first cause with AttributeError. No durable RED receipt is written.

3. Consumer exact-count comparisons use numeric equality without integer type
   checks. A controlled `{passed:true,count:10.0}` return earns a ledger PASS.
   Actual immutable role bodies return integer dictionaries; this finding is
   the wrapper's result contract, not a claim that actual tests skipped work.

The consumer reproducer executes exact captured frozen support/body bytes and
changes only the controls-function return through a named double. It runs none
of the original assertions and claims no production-control pass. Declared
source/runtime inputs were read-sharing locked, unchanged before/end, and all
outer CloseHandle returns succeeded after cleanup. Source:
`_work/bc7-dds-20261012/review/loader/portable-cli-1/consumer_return.py`,
SHA-256 `d0ad8c26cf41670dd3259ff774d64e699cba17094e2aec2ed9a26c4866a76cb3`.

| Boundary evidence | SHA-256 |
|---|---|
| `consumer-none/INDEPENDENT_RETURN_BOUNDARY.json` | `503f8910a8960c42f7926fdc62195225d3e2fbc3d610d93b9180be96adac51f4` |
| `consumer-float/INDEPENDENT_RETURN_BOUNDARY.json` | `ca7148d96e08d5ea3abadc3efec3a2db2f2cae9554e70e3d49f950efd941f26b` |
| `producer-optimized-audit.json` | `f48be5ad9801f2e5db027aabe6f4c9c7c534f42f355988d4bb485c0535ae74f8` |

All table paths are under
`_work/bc7-dds-20261012/review/loader/portable-cli-1`.
The producer tripwire is retained diagnostic evidence; it is not described as a
complete initial/end read-lock execution envelope. The independent corrected
source/control replay must bind exact captured source bytes and relevant inputs.

## Narrow successor requirements

The coordinator authorized separate new test-only successors. Producer entries
must refuse optimization before owned imports/output. Consumer support must
validate dictionary type before assigning the result, require exact integer role
counts, preserve the first cause and emit bounded RED reporting when result or
receipt writing fails. The same old RED/new GREEN cases must be retained; source
and body deltas must stay within those wrapper boundaries.

The existing ten ledger,3042 metadata and44+26+18 semantic assertion bodies,
fifteen producer and two legacy bodies, production c072/beec/a633 source,
resource quotas, original-frame/native/quality algorithms and prior failures must
remain unchanged. Independently reviewed new wrappers and exact future committed
export execution remain pending. No actual fitter, encoder, original atlas,
D write, game, canonical edit or Git action occurred in this review. All current
reviewer-owned read handles are closed.

## Corrected producer source and controls

The new handoff is
`_work/bc7-dds-20261012/conversion/resource-batch-portable-tests-2/HANDOFF.json`,
SHA-256 `fb61628fa055faf37e71684912eaa813e89f954a775cc577b1d3c35fae8ca15d`.
It freezes43 source/control/documents. Apply candidates are only:

| Test-only role | SHA-256 |
|---|---|
| `conversion/perbatch_checks.py` | `4047e0498bee8ca49de39be16b7a22c44602436acf4e2376c1d71762de892738` |
| `conversion/perbatch_legacy_checks.py` | `3c257e575b4e2b738aab8023c05532246fa9962d7864b47035e5dae18873bb43` |

Paths in this and the consumer table are relative to
`runtime/troop-dds-20261012`. Each producer entry now refuses optimize>0
immediately after importing sys, before other imports or output, and records
optimize0 on successful receipts. Whole-file inverse reconstruction, normalizing
only CRLF/LF, proves this is the entire source delta from977e. The original15
class and two legacy assertion bodies remain AST-identical; producer9eee,
resource04e9 and enginea21a retain their exact reviewed bytes.

Independent captured-source pure-prefix replay passed26 controls: two correct
named-input cases,22 source/baseline/previous/output/digest refusals and two named
optimization-flag refusals. These invoke the exact stdlib pre-import guards,
not the original15+2 suite. Three digest faults and the optimize flag are
explicit named doubles. All83 source/baseline inputs remained read-sharing locked
and unchanged, and every owned CloseHandle call succeeded.

Receipt:
`_work/bc7-dds-20261012/review/loader/portable-cli-1/producer-prefix-2/RECEIPT.json`,
SHA-256 `1d49543871502220203db024c43ed616674d5d425be17811ac51557434e88d3f`.
Independent source/diff and owner real-process evidence readback:
`producer-source-2.json`,
SHA-256 `e3291e642eaa73942053770e0ce1830361160a6b505ff2fbbdb40786766e1f50`.
Its92 source/evidence inputs remained locked and unchanged, all handles closed.

The bound owner evidence supplies the actual interpreter behavior: historical
normal execution rejects a named bad manifest return with AssertionError, while
the same old source and return under-O falsely claim2 GREEN. It is preserved as
`optimization-controls-1/receipt.json`
(`69f1df1fca99403e416a1cdbfcac13452a6f299a642cc4bbc39eeeb09543729a`).
New-O/-OO/PYTHONOPTIMIZE1/2 cases reject before owned/decoder import/output;
isolated-I-S-B with environment2 records optimize0. Combined owner evidence is
`optimization-controls-3/receipt.json`
(`8b8b5aaea10f1c65dc37334d931a03d7f659f2a8287df2bf9e8cbb673219b39d`).
The missing-PIL bootstrap failure94b81 remains preserved; it was an execution
context error before tests ran. Owner34 CLI refusals and same15+2 controls are
bound by500ab752, not independently repeated here.

## Corrected consumer source and controls

The new handoff is
`_work/bc7-dds-20261012/review/perbatch-consumer-portable-2/HANDOFF.json`,
SHA-256 `5c92cc0c369a47de933dc3edab01f669cad2cca4ed442916c70b9dccf7f75168`.
It freezes15 source/control/documents. The only changed apply candidate is
`release/batch_control_support.py`,
SHA-256 `398d2c0b80f116130bdafca154d197e5efd9fd27e83bbb144774d06346797027`.
The three entry roles retain exact original bytes:

| Unchanged test-only role | SHA-256 |
|---|---|
| `release/test_batch_ledger_portable.py` | `225bc0592e0bf4ea293be9c4d786f1866c41d0c7ab17c5bd2af6f206b88a5171` |
| `release/test_batch_metadata_portable.py` | `f9a55dc2df9454f9a5b6da981ab54ea8ecaa571405c69dafc4074ca4bb87f690` |
| `release/test_batch_semantics_portable.py` | `147aebd436b190ad1e7ecab463101d479d7ebb5a8a5a0f9ea57382cb8970f25d` |

Trace 8b3, guard a633 and transaction4482 are unchanged. The entire initial input,
path, physical-capture and inventory prefix is unchanged. Captured-import and
filesystem-mutation audit function ASTs are unchanged. No private source-layout
redirect or overlay is introduced.

The helper now validates exactdict before assigning a returned result, checks
exact integer role counts, and records the first cause before error formatting.
Traceback/error strings and secondary faults are bounded. All closing identity
and handle failures affect the verdict. Normal receipts use exclusive pending
bytes, flush/fsync and replace; serialization/write failure sets PASS=false and
attempts a bounded exclusive failure receipt. If both writers fail, durable
receipt availability is explicitly UNKNOWN; bounded stderr and nonzero exit
remain. No fallback fabricates a successful receipt.

Independent four-case replay used exact captured support/entry bytes with only
named controls-return and receipt-writer doubles:

| Boundary | Corrected result | Independent receipt SHA-256 |
|---|---|---|
| None return | durable RED, original TypeError, exit1 | `02776f5a440154fea4ab6d1786bd8f61c07c19bfc40f5991d68e5c36bf7fd68e` |
| count10.0 | durable RED, exact-int refusal, exit1 | `916a7d77b8fec972c5e39042caae3e475e4f2ecf2cb67237a19eac886746dcc3` |
| count10 integer | controlled wrapper-contract positive | `e3b283a62f434eba7027ded1110dd9213e7a544bed85e699471c00b5c96998f2` |
| primary receipt writer throws | bounded FAILED_RECEIPT, RED, exit1 | `3621e6644c310ad421cf331d5b3e7c614e99aeff1d3031c9d1f03589bdfd2c88` |

These are the four
`consumer-successor-<mode>/INDEPENDENT_RETURN_BOUNDARY.json` artifacts under
`_work/bc7-dds-20261012/review/loader/portable-cli-1`. Each declared source/runtime
inventory remained read-sharing locked and unchanged, all inner and outer close
returns succeeded, and all four independent test processes exited zero after
checking the appropriate actual helper SystemExit1 or positive return. No
original ledger10, metadata3042 or semantic88 assertions execute in these doubles;
integer10 is specifically a wrapper result-contract positive.

Independent frozen-source and receipt readback:
`_work/bc7-dds-20261012/review/loader/portable-cli-1/consumer-source-2.json`,
SHA-256 `c9cd96d47448833d60894492d4d1833b14234cbf235cdea1f46133f34105371f`.
All67 frozen sources, protected inputs and relevant owner/independent evidence
files remained locked and unchanged, and every owned close succeeded. The source
audit initially expected a normal receipt SHA field in the deliberately smaller
FAILED_RECEIPT schema; that private runner error/source is preserved in
`consumer-source-failed-field.json`. Final readback binds the fallback's declared
entry to its actual outer captured entry hash. No production correction was
required for that runner mistake.

Owner direct10/3042/44+26+18 evidence8546, prior11 CLI refusalsdc2c and11 targeted
result/writer cases2d715 remain bound evidence. They include floats across all
roles, list/bool returns, serialization, both writer failures and retention of
the primary TypeError with at most two secondary records. Unchanged assertion
and production suites were not rerun in this independent wrapper review.

## Export context and final limits

Source-only test wrapper review is complete. The later actual committed-export
runner must use optimize0 and an explicitly bound import context. With-I-S-B,
NumPy/Pillow paths must be explicitly derived from their already-pinned package
inventory; normal site processing, .pth and sitecustomize must not be invoked.
Adding a package parent directory alone is not evidence that every resolved
module is declared: actual Python/native extension imports must remain within
the reviewed captured source/runtime/package closure. Exact owned entry bytes
must be compiled under their actual file path, or read under outer locks that
prevent source swaps. Interpreter/initial stdlib bootstrap remains explicitly
trusted. The outer context is separately assigned; this report does not assert
that its actual committed-export composition has run.

These six test-only roles may now be prepared for exact source promotion under
root authority. This review grants no execution/install GO. Production57b/c072/
beec/a633, quotas/reserves, whole-stage and publisher refusals, native/pixel/
quality obligations and historical RED evidence remain unchanged. Actual export,
resource and native/full-corpus gates remain pending. All independent review
processes have exited; **all reviewer-owned read handles are closed**.

# Independent batch consumer and composition review

Reviewer: Codex `/root/dds_loader_review`, 2026-10-13. The frozen producer source
review remains PASS. **Original `/3` consumer freeze1 is BLOCKED** by the three
reproduced all-retained-trace semantic omissions below. Canonical/published
source and all prior evidence remain unchanged. The separately frozen private
successor below now passes independent source, controls and bounded composition
review. Exact committed composition/export and applicable resource/native gates
remain required before promotion. This review provides no execution or
installation GO.

## Original frozen scope

Producer handoff: `c07268a7a41779e286d1bee0a88007e5307694b05d459191870a6a3675ace0f7`,
38 exact files. Its source/control/arithmetic review is recorded separately in
`BATCH_RESOURCE_PROTOTYPE_REVIEW.md`.

Original consumer handoff:
`_work/bc7-dds-20261012/review/perbatch-consumer-prototype-1/HANDOFF.json`,
SHA-256 `6618c1d028ce2a1a8887cf44da0ae3942666058adabdef5c2d48b982154dc445`.
It freezes 16 source/control/documents. Original guard:
`aec1698d34e3f994f6b59d3d7d09ce964b2d790c30d7d8588d7850bba3a4cb57`.
The actual preserved older guard is
`d607cdc481ece2cf4588f82b9fc82f3e4a80b4a047c6dbc62f64dd8635d1482b`.
The six changed original functions add only explicit `/3` dispatch/joins;
27 original declared functions/classes remain AST-identical and none is removed.
Ten added functions implement the new scope, batch, ledger and package closure.

## Reproduced blocker

`verify_all_batch_traces` chooses the first request and its first candidate, then
calls the preserved `check_batch`. The latter checks order/layout for all rows
but only verifies original source/paired-alpha hashes and native returned
membership for the chosen record. Its footer checks omit candidate totals and
fit-seconds equality with the worker log. Those omissions become a new coverage
gap when the `/3` helper is described as validating all retained batches,
including batches contributing no selected block.

The independent reproducer executes the actual frozen 44 trace controls first;
they pass. It then losslessly starts from the retained historical 63-record
worker batch and creates new controlled capsules. It changes one semantic
field, re-pins all raw output/receipt/log, manifest/archive and named controlled
ledger-cache bindings, and invokes the actual all-retained `/3` entry point.
These are helper-boundary tests, not fabricated complete native-page packages.

| Mutation | Original all-retained consumer |
|---|---|
| Non-first result source-RGBA SHA replaced by zero hash | Incorrectly ACCEPTED |
| Footer candidate count zero, actual rows/log unchanged | Incorrectly ACCEPTED |
| Footer fitSeconds 98765, real worker log unchanged | Incorrectly ACCEPTED |

Reproduction receipt:
`_work/bc7-dds-20261012/review/loader/batch-consumer-1/reproduction.json`,
SHA-256 `449d397ae3a2a3ff355bdf9effeffa08ca591eae42d7ed58258fc080135b07e8`.
Source `reproduce.py` is
`df48228f6e0ee7b9066d1b3ce7ec9ecb654bf3227dad448f9ad241d2bdf6f90b`.
The original 44-control receipt is
`f28b78da1b43d95bc33e4ae6ad367c6bdd56a8ef0f82fabc1d3cb2432942f08d`.
The retained batch has 63 requests and 189 candidates. An earlier narrative
incorrectly said 64 requests; the replay itself used every actual row. Original
report bytes and reproduction remain preserved. The derived raw-header/footer
correction receipt is
`_work/bc7-dds-20261012/review/loader/batch-consumer-1/narrative-count-correction.json`,
SHA-256 `24cc3e2413cae56b6039dc90939b6e624fc21937e1680ae78e5223a419f614b8`.
It rebinds the same input/output byte hashes, derives both counts, changes no
finding, performs no replay/native action, and records successful closure of
all six owned read handles after cleanup.
The three retained capsule hashes are:

- `b01f65d9f5e7492426d32acd7330ba3e9ac8d4e4ff54a70708e53cc1175df20b`
- `ab7baa1b8d67f57980be6175ceee9f65859a283f783456500a3b7aaeeb319fb8`
- `1c60c4ba86da56c1ba137139c7f9e7697dd0dc8239465c790887f3980afd3bef`

All 1007 source, host/dependency and closed-evidence inputs remain unchanged
before/end under read-sharing locks. The Python process exited zero, closed its
owned read handles in finally, and left no child process. There was no fitter,
encoder, native codec, atlas read, D write, canonical edit, Git or game action.

Severity: promotion-gate coverage blocker, high confidence from actual source
and controlled retained-byte acceptance. This is not evidence that an installed
sprite is wrong or that a complete adversarial page/package was accepted. The
required correction is a new `/3`-only all-record/candidate/raw-footer semantic
gate before cache publication; retain the failed freeze and prove the exact
negatives RED on it and refused on the successor. Original `/1` and `/2` behavior
and pixel/quality/native provenance algorithms must remain unchanged.

## Successor acceptance requirements

The coordinator authorized an independently reviewed private successor. It must
bind every retained request/result/candidate, exact original hashes, candidate
configuration/field grammar, nonempty bounded sets and footer/log totals before
any stored-trace cache hit. The ledger and package review must still join scope
and lease IDs, scope-relative batch index versus global fitter folder counter,
ordered ID digest, role/count/budget/caps, raw/archive coexistence, closed cache,
quota/free/reserves and terminal counters. Existing source, alias, full-frame,
mask B/A, raw-alpha, native membership and complete finalizer gates remain.

The 96 GiB quota, 16 GiB free/finalizer reserves and 512 MiB control reserve
remain unchanged. The old 100617926651-byte whole-fit refusal and independent
56373509234-byte page-publication bound remain required. The new smaller batch
admission is not a completion guarantee. Real Windows allocation, actual fitting,
complete producer/consumer packaging, committed export, native trial, installed
logs and author acceptance remain pending.

## Independently reviewed frozen successor

**PASS for the exact private source/control/composition scope below.** The
original freeze1 verdict remains BLOCKED. The correction does not alter the
canonical source, published releases, quotas/reserves, quality gates or installed
game. The successor handoff is
`_work/bc7-dds-20261012/review/perbatch-consumer-prototype-2/HANDOFF.json`,
SHA-256 `beec5acdba39ec92f347132d810dfe179c3bfa7bbf48bda4a603d225bb1e16a6`.
Its 14 exact raw source/control/documents reside in `frozen-source-1`.

The exact candidate consumer production paths and hashes are:

| Destination | Frozen candidate SHA-256 |
|---|---|
| `runtime/troop-dds-20261012/release/corpus_native_guard.py` | `a633056c0dddbbdf65a17543d2fcf11966b6d921923d59c1a6885eac07a4e0bd` |
| `runtime/troop-dds-20261012/release/transaction.py` | `4482ee6f7fd1f0ed4290e3b0162e1490f678dcb48cd0ffe32594b53ac2043b71` |

The matching seven consumer controls and private semantic fixtures are pinned by
that handoff; they must travel with the corresponding source/export controls.
The producer composition is exactly c072/38 files already reviewed in
`BATCH_RESOURCE_PROTOTYPE_REVIEW.md`: producer
`9eee795320b41d8305f1b1ae21dc52a52f83055c5fbc1d9625034e078678e630`,
resource ledger
`04e9eb079d373e6905df8aac2946aebccecfeea7e786edc4951fefdee1b79e18`,
and engine
`a21a2343e3319a99bb36d4d6038b29adb8f92a85a8f2ac1d8497b13682b29ae7`.
No mutable working-source import or global source override was used in the
independent replay.

The successor adds `batch_candidate_decode` and `batch_result_contract` and one
explicit `/3` call in `stored_trace`, before validated parsed bytes enter the
cache. Inverse reconstruction recovers the entire original aec file exactly;
every other original function/class remains byte-identical. Original `/1` and
`/2` skip the new helper. Inherited original-frame/alias/pixel/quality/native-page
and official intact-block membership functions are unchanged.

All retained rows now bind the ordered original request ID, RGBA and paired-alpha
hashes. Candidate fields are typed, bounded, unique and within the actual budget;
payload bytes, configuration, scalar decode, weighted objective and hard-alpha
metadata are checked for every candidate, including nonwinners. Footer totals
match all rows and the captured worker log; fit, batch and receipt timing fields
are finite and nonnegative. A stored cache hit reuses already validated bytes
under the original descriptor/recipe/fitter key. It is a single bounded entry,
not an unbounded corpus cache or a guarantee that no archive is read twice after
eviction.

The scalar restriction is scoped to returned worker fit candidates. Actual
worker8 Codec.cs supports modes 4/5 and all twelve reviewed rotation/selector
configurations; Program.cs invokes Encode without official-block passthrough.
Six retained tiny colour/mask cases cover all three budgets and all twelve
configurations. Official seed/page contributor replay remains separate and does
not acquire this restriction. Correct `hardAlpha.passed=false` candidates remain
legal unused outputs. `fitObjective` is finite/nonnegative, not equated to the
weighted objective: the worker adds fitting penalties to that score. This review
does not independently repeat the endpoint optimizer or prove every possible
candidate was returned.

## Independent replay and composition evidence

Exact frozen source replay passed **88 controls: 44 inherited trace controls,
26 semantic corruptions and 18 focused contract controls**. The three original
false acceptances now refuse at the actual `/3` all-retained entry point, using
the same malformed raw output hashes as the preserved 449d reproduction.
The real retained fixture has 63 requests/189 candidates; six additional closed
tiny role/budget fixtures supply the configuration coverage.

Receipt:
`_work/bc7-dds-20261012/review/loader/batch-consumer-1/successor-replay-1/receipt.json`,
SHA-256 `7507264ea0c1a01a4d731fd293bcb774c017108e208ec811719f1a3c1d344d63`.
Independent runner `replay_successor.py` is
`edeb9fa264677d1a0f4257a2f405d90a9ace54d44ebc89ea52241d31a884a598`.
The inherited 44-control receipt is
`6c785d9f23f22dd363908f2244e65942154075911ead2c97d028bbe5310f3ac3`.
All 1,110 frozen sources, protected files, declared host/dependencies and relevant
closed evidence inputs were read-sharing locked and hash/stat equal before/end.
Every owned source import compiled the captured SHA-checked bytes. The runner
denied subprocess creation. All 1,110 individual CloseHandle calls succeeded,
and the receipt records that fact after cleanup. The process exited zero.

The final exact consumer separately replayed the already-retained c072 producer
ledger: one closed cache scope, two settled fit batches and five settled leases.
Both charged ZIP_STORED raw4 seals, manifest/member hashes, raw request IDs,
ordered digest, role, count, budget, stage and byte caps match their admissions.
Terminal cache/non-ledger file hashes and the closed ledger pin match. The
reader verifies the ledger's self-accounted inventory prefix rather than
pretending its prefix descriptor is a whole-file hash.

Composition receipt:
`_work/bc7-dds-20261012/review/loader/batch-consumer-1/composed-ledger-receipt.json`,
SHA-256 `338d68b3951413a328dfb61affb6f8efa7645a80b273c0ea76b1fe7d6fb023c8`.
Runner `compose_ledger.py` is
`a37f310a47e0b6f70ebf1b18bbc1d61fabf515353f4f12a00001931a4cdd4a59`.
All 1,116 relevant inputs remained locked and unchanged, all 1,116 CloseHandle
returns succeeded after finally, and the process exited zero. The earlier
private runner incorrectly compared the ledger inventory-prefix descriptor with
the whole-file hash; its source/failure remain preserved in
`composed-ledger-failed-self-prefix.json`
(`a59021d7ce5177da90f695a41702e2853cddf7a9f8cc8464d85227934a878d23`).
That was a runner error, not a production defect.

The two-batch composition fixture uses manufactured mask4x8/four-context metadata,
VolumeDouble and a controlled 32 GiB/1 GiB policy; its codec placeholders are not
native page proof. It proves the producer ledger/cache/raw seal joins against
the actual corrected consumer. Native worker protocol semantics are separately
covered by the retained real 63/189 fixture above. The original owner10 ledger,
48 legacy, 3042 metadata and independent producer15+2/arithmetic receipts remain
bound evidence; unchanged suites were not repeated to inflate this verdict.

## Remaining promotion boundaries

The production 96 GiB quota, 16 GiB free/finalizer and 512 MiB control reserves,
100617926651-byte whole-stage refusal and 56373509234-byte publication bound
remain unchanged. Later publisher admission can still refuse; this source PASS
is not a completion guarantee. Current canonical guard298dc/transactioneb079
and published source review remain unchanged and HOLD pending coordinator action.

Interpreter/stdlib/bootstrap execution is trusted; the declared scoped host,
dependency, source and closed-evidence inventory is not all OS execution proof.
Mutable-cache interlease stamps and final closed SHA have the previously declared
boundary. This review executes no fitter/encoder/native codec, original atlas or
game and writes no D output. Complete portable producer/consumer package/export
execution, real Windows allocation/free-space behavior, bounded native trial,
all 983 final mapping/full-frame/mask/native gates, dependency currency/ABI,
installed log performance evidence and author acceptance remain separate pending
requirements. **All reviewer-owned read handles are closed.**

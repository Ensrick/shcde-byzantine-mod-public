# Independent private batch resource prototype review

Reviewer: Codex `/root/dds_loader_review`, 2026-10-13. Verdict: **PASS for the
frozen producer source, bounded controlled replay and prospective arithmetic**.
No blocking source defect was found in this scoped review. This is a private
proposal, not permission to apply source, execute a repair, publish a page,
install or claim native/game acceptance. The separate `/3` consumer, committed
export and actual bounded trial remain pending.

## Frozen source and evidence

The reviewed private handoff is
`_work/bc7-dds-20261012/conversion/resource-batch-prototype-1/HANDOFF.json`,
SHA-256 `c07268a7a41779e286d1bee0a88007e5307694b05d459191870a6a3675ace0f7`.
Its `frozen-source-1` holds 38 exact raw source/document/diff files. The three
changed implementation files are:

| File | SHA-256 |
|---|---|
| corpus_producer.py | `9eee795320b41d8305f1b1ae21dc52a52f83055c5fbc1d9625034e078678e630` |
| corpus_resource.py | `04e9eb079d373e6905df8aac2946aebccecfeea7e786edc4951fefdee1b79e18` |
| corpus_engine.py | `a21a2343e3319a99bb36d4d6038b29adb8f92a85a8f2ac1d8497b13682b29ae7` |

The independent replay copied all 38 files without changing CRLF/LF bytes into
the new private sibling `conversion/dds-review-batch-prototype-1`. It executed
the actual copied owned Python bodies from captured source bytes, with the
original layout required by the frozen controls. The frozen source, previous
freeze3, f705 inputs, declared package/host dependencies and protected current
source identities were read-locked before/end. It did not execute working
production files.

Independent outer receipt:
`_work/bc7-dds-20261012/review/loader/batch-prototype-1/receipt.json`, SHA-256
`b97cf1df05a6d0d0cf6e40f807c14cd14baa4fbd61db4a64e5a3bd090bf37217`.
All 1350 bound inputs remained identical. The replay passed 15 focused controls
and two actual older-adapter regressions, with zero actual subprocess attempts.
Subprocess launches were independently refused by an audit hook; named Popen
doubles only wrote manufactured protocol records.

| Independent control receipt | SHA-256 |
|---|---|
| 15 per-batch controls | `da5dec041e1f43c774d710993ed75b250658c40ed73ed4cf4743855342c84d74` |
| 2 raw `/1` and stage-stored `/2` adapter regressions | `fe1394cafbc9a70928733a11f7838d48cd793e0823fe3b85569ba9f80c3e6f4d` |

The owner results remain separate historical evidence: 15 controls
`1d688137e108c5b629a8ef2d1ed3b8f9039b90ec9d30fe9d3dd8fe0cf08084b0`;
two legacy controls
`b365c7cdfbc3a7d7e7f803e129238f4200ec5e25a872f7e689f384269a91ab6b`.
Previous failures and the old reviewed source are not overwritten.

## Source findings

The explicit `/3` recipe chooses `allocated_batch_stored_traces` and an owned
`BatchLedger`; `/1` raw and `/2` stage-stored routes keep their existing formats
and behavior. Native page, corpus receipt and disk-plan schemas change only for
the explicit new mode. The raw worker header/footer, stored trace descriptor
and ZIP_STORED manifest remain their existing `/1` contracts. The original
quality/scoring/header/native functions and fit-call arguments remain unchanged
in the guarded source comparison and independent replay.

A fit scope binds job SHA, stage, role, exact typed budget and conservative
request/batch ceilings. It grants no mutation permission by itself. The open,
batch and close leases are serial and scope-bound; batch indices are contiguous
within the scope. Ordered request IDs, role/count, budget-aware serialized input
and response ceilings are bound at actual FastFitter admission. The global
fitter folder counter continues across stages; the separate scope batch index
must be consumed as a scope-relative value, with lease and scope IDs providing
the join. The consumer must independently reconstruct these relationships.

The fitter first obtains allocation authority, writes and verifies its raw four
files, then preserves exact bytes in a closed ZIP_STORED container. It retains
the active batch lease when returning. The engine's callback settles only after
the original cache.put loop; native selection then runs without mutation
authority. Actual copied adapter/cache/sealer controls verify raw-member hashes,
manifest lease IDs, retained archives, put-before-settle ordering and unchanged
old/new request IDs, cache rows, selection options and pixels. Manufactured
colour/mask blocks are the stated boundary of those comparisons.

The cache constructor and each put/close require an active same-scope lease.
Before SQLite writes, the guard checks both observed allocation and allowance
for main growth and a bounded DELETE journal, including foreign loss of free
space after admission. Main/cache and journal ceilings remain unchanged;
WAL/SHM files remain refused. Between leases the cache has an explicitly mutable
observation with no SHA, plus length/allocation/classification and mutation
stamps. The next admission refuses detectable drift. This is not a full-content
hash claim for a live cache and cannot detect an adversarial byte substitution
that preserves all checked metadata. Immutable content hashing occurs at
admitted cache close; the existing complete final inventory rehash is preserved.

Tests demonstrate refusal before the next batch's writes on quota/free loss,
wrong context/order/role/count/hash/job/stage, overlaps, interlease drift and
invalid budgets/types. A scope cannot authorize generic/nonfit writes or a PASS
footer before closure. Guard/close failures release the actual SQLite handle,
retain the first stage cause and separately bound cleanup faults, leaving no
settled close scope or PASS. These are controlled exception paths; actual
worker/native allocator and full orchestration behavior remain unobserved.

## Independently checked arithmetic

The metadata-only review bound the previous source-backed census, new pending
recipe, exact frozen producer and prospective matrix. It checked all 5070 job
phase rows plus three globals. All 3042 open/batch/close rows recompute from the
unchanged byte grammar and independent integer allocation math; all 2028 nonfit
rows and the shared-tree/checkpoint/finalizer rows equal their previous values.

Receipt:
`_work/bc7-dds-20261012/review/loader/batch-prototype-1/metadata-receipt.json`,
SHA-256 `0dcc231f46537dfa823046f2b7e9bfb909dc5302adda71b48c5cdbec70204781`.
This is numerical/prospective evidence, not execution or a measured free-space
admission. The owner matrix remains
`949b07580c6fa2da8d488c4be09b5c154f2b33996a39b04a8819d08e2fa5b744`.

| Preserved or revised numerical ceiling | Bytes |
|---|---:|
| Additional quota |103079215104 (96 GiB)|
| Physical free reserve |17179869184 (16 GiB)|
| Finalizer reserve |17179869184 (16 GiB)|
| RED/control reserve |536870912 (512 MiB)|
| Old largest whole-stage allocation |100617926651|
| Largest prospective batch allocation |3619679202|
| Maximum retained allocation before that batch |81742795806|
| Minimum current free bytes before that batch |38516288482|
| Unchanged largest page-publication allocation |56373509234|

The old whole-stage bound still refuses at the same quota/reserves. The new
batch bound permits only the relevant next bounded work; later leases must
refuse as retained archives/cache/proofs accumulate or foreign free space falls.
The 56.37 GB publication ceiling remains unchanged and can still refuse at
roughly 28.99 GB retained allocation. **Completion within the quota is not
guaranteed.** The proposal does not permit relaxing finalizer, control, publisher,
source, original alpha/context, full-frame, complete mapping or native-membership
obligations to finish a run.

## Verification limits and next gate

The named VolumeDouble does not establish actual Windows allocation queries,
production free space or filesystem race behavior. Interpreter/stdlib/bootstrap
execution is trusted; declared package/host/source inputs are locked and hashed,
not a proof of all OS execution. No real fitter, encoder, original atlas/page,
D write, canonical edit, game or native SE action occurred in this review.

The independent `/3` consumer must still refuse missing/duplicate/reordered
scope/batch joins, altered request IDs/roles/budgets/raw ceilings, unclosed or
mutable caches, missing stored traces and inconsistent ledger counters/footer.
Exact producer/consumer composition, committed source export, real bounded trial
and all complete corpus/quality/native gates are required before promotion.
Startup performance, memory in the installed loader and the author's in-game
acceptance remain separate pending work.

# Independent supplemental mask source review

Reviewer: Sol (ChatGPT Codex), independent read-only review subagent,
2026-10-12. Root claim: `e5a70cb8efd3d5927c88ea9d42f23571ed98c82b`.

Result: **PASS for the corrected source contract; final corpus and promotion
remain pending.** This is not a final installation-plan review or a passing
encoded-corpus receipt. No builds, native/game entrypoints, production writes,
desktop operations or dependency changes were performed by the reviewer.

## Reviewed source bytes

| Input | SHA-256 |
| --- | --- |
| `conversion/mask_channels.py` | `102f366f88627ef72260ef2644f53e3f5de347a8f4fa7be6cbf9af490903e1f3` |
| `conversion/mask_channel_checks.py` | `415fc9a69364c347d88e828f8fb37e5956cc43f27e98d30496fd029578456838` |
| `conversion/MASK_CHANNELS.md` | `1dbe7c51bc381856ce1e09dab7d32ae281f303e29587739d5539c5418d5080f0` |
| Actual production-export `quality.py` | `325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492` |
| Immutable baseline index | `43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064` |

The production converter runs from the actual Git archive export of commit
`ce5af5dcddc16f6a08e445dc7db5e38fce18fa2f`. Its exported quality source has the
exact hash above. Git blob and archive bytes differ in this repository's line
ending representation; equivalent source text is not interchangeable in a
receipt claiming exact executed bytes.

The first supplemental source incorrectly pinned the other representation,
`5983e21677e63a6535976babc0dc0a9a6ab94c84d77f3290f4fb91aea458b49f`, which
would reject the documented production-export input. This finding was sent to
the root and corrected. Both gate and controls now use an explicit
`--quality-source`; the gate pins the actual export hash. The controls no longer
substitute their sibling working-checkout quality source. No numerical limit
was changed to resolve this binding error.

## Reviewed gates and bindings

- The gate hash-verifies the quality source and obtains its one literal `LIMITS`
  assignment through AST parsing, without executing it. It independently
  requires the existing values: visible weighted blue/alpha MAE 3 and p99 24;
  raw mask alpha maximum 64, MAE 2 and p99 24. Equality passes; an excess fails.
- Blue and alpha are consumed from the frozen converter's recorded
  `maskVisibleWeighted` metrics for every original frame and standing facing.
  The metric scope is original visible color pixels weighted by original color
  alpha. All four channel metrics must exist, use the same visible sample count,
  remain finite, fit their captured frame area and have internally valid ranges.
  The original frame must already pass its primary fidelity gate; original color
  alpha sample count must equal the complete captured rectangle area.
- Each of the 436 mask pages receives unweighted raw alpha checks on both
  `allPixels` and `nonzeroSourcePixels`. `allPixels` samples must equal logical
  width times height. The primary converter's mask nonzero region is any
  nonzero original RGBA channel, not an inferred native shader region. Physical
  padding does not substitute for logical source pixels.
- The completed map must have exactly the original 983 source paths, original
  PNG hashes, roles, logical dimensions and canonical DDS targets. The capture
  index binds original source records and all captured frame/standing tables.
  Exactly 296,442 frame identities and 888 standing identities must be consumed
  once. Duplicate, missing, extra or corrupt report identities are refused.
  Every mask's original PNG and final DDS bytes are fully hash-checked.
- The receipt binds the final map, raw frame/standing JSONL reports, baseline,
  frozen quality source, supplemental source and committed census. It also
  records exact table hashes, a canonical expected-identity digest, mask page
  byte/hash bindings, unchanged thresholds and hash-bound failure evidence.
  Raw reports, map, source, census and tables are rebound after streaming.
- Failed numerical checks retain a failing receipt and streamed evidence;
  structural refusal produces no passing receipt. No threshold weakening,
  implicit codec substitution, re-encoding or image/metadata/loader edit occurs.

The owner reports **41 passing focused controls** after correcting the source
pin. The reviewer inspected the controls rather than rerunning them. They cover
blue/alpha over-limit values, exact boundaries, raw alpha limits, missing/corrupt
metrics, nonfinite/duplicate JSON, sample areas, complete one-time identities,
report mutations, input path escape and mutated quality source refusal. Final
controls must be rerun from the exact committed supplemental export and bound
to its actual source bytes before promotion.

The separate captured control receipt reports 296,442 expected frames, 888
standing facings, 221 tables and zero supplemental failures on 645 previously
encoded representative frames. It explicitly says the final corpus gate was
not executed. That evidence cannot stand in for the final complete map's
supplemental receipt.

## Associated source review observations

The current transaction's supplemental receipt check compares all seven input
bindings to actual staged report/source and captured bytes, checks unchanged
thresholds, independently reconstructs the complete captured identity digest and
table bindings, checks every mask's original/candidate byte identity and requires
an empty hash-bound failure log. It refuses native/live claims. Final exported
transaction regression evidence and exact plan review remain pending.

A separate corpus provenance finding has been corrected at source level.
`fixtures/corpus_checks.py`, hash
`c951964bad04d839a858bd438238e927373dc1391de930c7efc5bde92a204e41`, now
snapshots fixture source inputs before building, requires execution from that
exact source directory, and rechecks the inventory afterwards. Provider modules
are hashed before each run, compared with the detailed report and post-run bytes,
required stable across samples and checked again at the end. Its receipt emits
`source_and_module_identities_stable=true`, which the current transaction now
requires. Exact final committed execution evidence remains pending.

The same repair was independently checked in `fixtures/entry_checks.py`, hash
`71cab113f72cdc7bbe5a97e8a6c4b1c9e1602651df483fa737b74f2197858440`.
It snapshots the complete source inventory before build, requires the exact
executed runner path, binds every provider DLL before/report/after execution,
checks the extra original Border material-order RED against the same original
baseline hash, and rechecks all source/module identities before producing its
receipt. The repair changes Python evidence provenance, without replacing
production C# bodies or invoking additional native hooks. The final transaction
must require the stable-identity field for this primary receipt as well.

The plan builder is corrected to use actual Git archive bytes while
retaining separate blob/export hashes. The inspected new implementation requires
the exact regular source-member set, no case collision or NUL, and source equality
after CRLF/LF normalization; it stages the actual archive bytes. This addresses
the source representation mismatch without weakening exact executed-byte pins.
An actual LF/CRLF archive regression is present: it rejects the old differently
represented census receipt, accepts the exact archive-byte receipt with separate
hashes, validates the exported guard's source contract, and refuses semantic
`export-subst` before output creation. The reviewed 22-group working-source suite
is `_work/bc7-dds-20261012/release/tests-20261013-0034/tests.json`, hash
`aa159e9d44fc4e724ff42df1afed09a4456fe415a9c6dc8bf6a7a10d8ad5062f`.
Its three recorded release source input hashes matched the executing sources at
review time. A later rerun requiring both runners' new stable-identity flags and
the final committed exported suite remain separate release gates.

## Limits and remaining acceptance

This gate consumes recorded offline metrics; it does not decode or recompute
them. The exact final primary reports must come from the reviewed frozen
converter operating on the exact encoded corpus. The receipt must agree with
the final packaged map, actual DDS bytes, committed tool sources and protected
capture. It establishes neither actual native TeamColour shader behavior nor
GPU upload/lifetime, Mono behavior, startup speed, physical I/O or live memory.
Native visuals and gameplay remain the author's controlled acceptance gates.

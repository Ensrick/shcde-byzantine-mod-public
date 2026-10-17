# Retained-copy ROOT5 time failure

Issue: [PERF-01 / #60](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/60).
State: **OBSERVED failure; correction and installation pending.**

The author resumed the DDS conversion on October 16 after other work finished.
The contract remains BC7 troop color pages and native masks with original
sprites, transparency and team colors preserved. Complete native validation,
author previews, memory/loading measurements and guarded installation remain
required. Scripts only; no desktop control or game launch.

## Preserved failed baseline

ROOT5 used converter `8a89e198d9655acf0fa86229eeca3593592445f6`, full recipe
`8756fae859671ec0c98e282e4fbb443c83728cfdafcb1cc3fb79ec8e2fb722bb`,
and continuation helper commit `cf4ff5eff536237526942bde78b8958d1c136b4c`.
Its retained-copy ledger source hash is
`f804bfa81216588b8f5c74854101e613727a4f0e28fc3082834cc6aaee0d69cc`.
The historical 139-job authority and all original inputs remain unchanged.
No DDS package from this run was installed.

The first retained-page import recorded **4,201.515 seconds** against its
unchanged **4,200-second** allowance. It had recorded 3,491 of 3,983 retained
history copy names before the import settled. Shared-tree settlement had
already succeeded. No current imported or newly executed job was accepted.
The primary exception is `ValueError: Final per-job/subject admission failed`
at `coordinator_support.py:382` / private `full_caps.py:90`.
The separate result field `KeyError: 'callSeams'` is a diagnostic failure,
not a replacement causal verdict. The failed namespace, output, six-event
ledger, raw log and result are retained unchanged.

Closed control-data audit:
`90a6403443ba51a93f32e095d43ae9685ef0d7bf705aaadf4c99a18836e2bd21`.
It checked 24 named stable closed inputs and 64 assertions. All 40 declared
source pins and five helper pins agree at the recorded boundaries; this does
not claim that every source role executed. Subject, supervisor and observer
handle audits record their actual typed integer-one close returns and complete
input-map closure. Audit PASS describes this finite readback; the run is RED.

The recorded memory observations do not identify a memory-limit exceedance.
The subject footer explicitly leaves its later exit peak unknown; separate
retained-handle observations record subject exit peaks of 1,012,133,888 bytes
working set and 1,002,479,616 bytes commitment. The recorded owned-job peak
commitment is 1,003,929,600 bytes. These apply only to their stated scopes.
Automated failed-subject cleanup records its owned Job active zero after
explicit stop. Overall observer-exit/active-zero acceptance remains false.
Root observed all four original process identities absent at
2026-10-17 00:19:10.534 UTC without manually stopping an actor. The durable
entry's later own exit/memory and a composed native-parent certificate remain
unknown or unaccepted.

## Performance investigation and verification gap

Source inspection establishes repeated complete metadata work during retained
copying. Each original per-copy guard rebuilds relative-key sets and observes
the growing tree; leaf metadata and allocation queries remain fresh. The
supervisor also completes full scans of four owned roots and repeats ancestor
checks. Its closed counters record 26,495 samples for each sampler pair.
Those are temporal logical-size observations, not physical I/O or memory
measurements. Source inspection alone does not allocate causal runtime cost.

Source-audit hashes:

- Worker: `324391c2e48a6f0fe44dc460a7785bf8b13ee15cb45d529b078f65141f6f53ed`.
- Supervisor: `3420b4af89c90edfa2c2d91878d25cb53e269b29eacffbaa6fd96582fc3fbb12`.

The prior small synthetic timing gate did not reproduce the complete retained
geometry, all 3,983 copies, supervisor coupling or end-to-end admission. It
therefore did not establish that this import would finish within its limit.
Bounded real-source worker and supervisor profiles are the next diagnostic
step. A narrow correction requires measured justification, old/new regression
and failure checks, independent source review, committed-source execution and
an actual full-size import under the original limit. No full-size speedup or
candidate acceptance is claimed here.

## Protected behavior and remaining gates

Every existing identity, fresh metadata/allocation, whole membership, source
hash, typed close, post-seal, phase, quota, reserve and timeout check remains
required. The 3,000-second stage, 3,600-second shared-fit, 4,200-second job,
43,200-second subject plus 300-second tail, 2 GiB process and 3 GiB owned-job
bounds remain unchanged. No metadata cache or reduced scan frequency is
authorized by this incident record.

Current completion is zero accepted ROOT5 imports/new jobs; 139 retained plus
199 fresh jobs and the complete 338-job mapping remain pending. So do native
mask/color QA, 13-palette previews, the CPU measurement, current provider and
whole ABI verification, guarded installation, game startup/memory observations
and the author's verdict. Preserve the current shared rebaseline, stats,
dialogue and audio quarantine. Issue #60 stays open; checkpoint 40 records the
[closed outcome](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/60#issuecomment-6227339064).

Review: independent closed-data audit above; private incident DATA draft
`ece9f9a1ed5a6237a9e2e6fa3899021f20dc1e8262e10785fbeacb2fcb194db1`
also received an independent finite DATA review. This shortened Markdown
promotion is root's self-review, not a new native or performance acceptance.

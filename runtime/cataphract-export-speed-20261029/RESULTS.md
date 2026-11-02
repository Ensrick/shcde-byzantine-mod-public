# Cataphract export speed investigation

**Current status, author-paused 2026-11-02:**233/1504poses retained(mace128closed/lance103/rest2). OwnrunSTOP ended the actual worker/controller, stateOWNED_STOP_OR_72H and writerlockreleased; no other process touched. The author requires the Blender-to-installed/verified-graphics process under45minutes with bounded RAM and preserved animation quality. The current layered/supersampled full-variant representation fails that budget; its measured render-operator work alone projects10.8hours. Increasing admission limits or splitting the same workload cannot solve the time budget. See [PIPELINE_BUDGET_20261102.md](PIPELINE_BUDGET_20261102.md) for original Ranger/Hobilar source comparison, actual multipliers, buffer defect findings, timing limits and acceptance requirements. No new renderer/stress test or implementation was started during this diagnosis. Sources/previous work preserved.


**Historical recovery status, 2026-11-02:** still232/1504 poses (15.4 percent), with lance_walk102/128. The prior queue started but stopped at2026-11-01T22:31:50Z on the4GiB physical reserve before completing another pose. The confirmed controller recovery defect is corrected in source `6c822c545`:79 tests and23 independent controls passed, both baseline failure reproductions retained, real owned Windows Job exit0 reproduced. All native rendering/quality inputs remain unchanged.

New immutable source qualification `83cfeca71ad085223efb3a952422b9c4e1cb2b9d54464fc6db320c9122a3169e` passed. Actual hidden controller40108 is alive, owns the bank lock and reports WAITING_FOR_RESOURCE_ADMISSION (9.083GiB free vs10.5 required at the recorded check). Wait/overall bounds72h, confirmed owned-stop retries/backoff with a3-stalled-checkpoint review limit; unknown failures remain terminal. Fresh storage and readiness are checked after waiting. Live pointer `_work/cataphract-speed-audit-20261029/root/FULL_LAUNCH6.json`; incident and limits: [RECOVERY_20261102.md](RECOVERY_20261102.md). No new phase or installation claimed. Remaining estimate18-23 productive render-hours remains conditional on the walking rate; action variation, resource pauses, closure/release/game verification are additional.


**Historical status, 2026-11-01 22:28 UTC:** 232/1504 poses (15.4 percent) retained: mace_walk128 closed, lance_walk102/128, mace_rest2/72. The resumed run stopped at20:55UTC under its explicit game-or-renderer guard, after five new phases averaging51.9406s. This was not a RAM-floor stop (minimum5.62GiB physical; floor4). Historical conflicting PID was not recorded. The controller stayed stopped because frozen retry checks reject exit0, including this owned Job termination despite known guard reason and forward progress; this recovery limitation remains open, with no source change.

Unchanged qualified export requeued as hidden controller9860 with its original two-hour admission bound. Actual admission/owned lock was verified; see `_work/cataphract-speed-audit-20261029/root/FULL_LAUNCH5.json` and `root/status_20261101T2225Z/STATUS_REQUEUED.json`. It resumes only after original source/storage/conflict/physical+commit gates pass. Conditional remaining estimate18-23 productive render-hours, based only on walking; other action rates, initialization/closure, resource pauses and release verification add uncertainty. No wall-clock finish time while waiting. Previous logs/checkpoints and installed game remain unchanged.


**Earlier restart status, 2026-11-01:** the full export has resumed from its retained
checkpoint with the same qualified source `fbd0d94dc` and receipt `d04fba11`.
Hidden controller PID11320 passed three native admission samples (10.111 GiB
physical, 26.671 GiB system commit), no game/renderer conflict and the 55-GiB
output plus 200-GiB C: reserve check. Its first new phase completed: lance_walk
98/128, about 49.906 seconds. All 64 samples and the frozen complete phase,
facing and appearance domain remain selected. Native rendering is continuing;
full closure, release integration, installation and game/author QA remain pending.
Live pointer: `_work/cataphract-speed-audit-20261029/root/FULL_LAUNCH4.json`;
first checkpoint proof: `root/resume_20261101/RESUME_VERIFIED.json` in that audit.
The prior two-hour admission expiry had zero attempts and remains preserved.


User request, 2026-10-29: find the cause of the 35–40-hour export estimate and
speed it up without reducing animation quality.

**Historical status, 2026-10-30 04:45 UTC:** source `fbd0d94dc` is qualified and
frozen; hidden controller PID59768 has passed its actual public startup and is
waiting for measured-action RAM admission. Lance remains 97/128; no new native
checkpoint is claimed yet. It automatically starts when eligible, with a two-hour
admission wait and a 72-hour overall bound. Live pointer and observed startup:
`_work/cataphract-speed-audit-20261029/root/FULL_LAUNCH3.json` and
`CONTROLLER_LAUNCH3_CHECK.json`. Read the live run's `ADMISSION.json` and action
progress for current status; this document is a timestamped observation.

## Preserved incident

The qualified cache-only full exporter stopped at lance_walk 97/128 after five
memory-reserve interruptions, the last without a new completed phase. The
closed mace_walk 128/128 bank and all completed lance packets remain protected.
The previous controller's historical ACTIVE entry is superseded by this stopped
state; its receipt and logs are retained unchanged.

The baseline producer is frozen core
`826179ba507e59334417179da7214797dd2d8a75`, qualified cache-only controller
`e9210c0c928fecb132ffac1bead78d7116cf19d7`.
The stable failure inventory is
`_work/cataphract-speed-audit-20261029/root/FAILURE_PRESERVED.json`.
No game installation is changed by this investigation.

## Observed baseline, before the new profile

- 21 complete phases took 2,394.858 seconds. Their Cycles-reported render
  intervals total 561.61 seconds, 23.45% of wall time. These intervals do not
  classify every other CPU, I/O or GPU operation.
- Earlier pilot snapshot time increased from 11.063 to 42.359 seconds; the
  remaining non-render time was about 48–49 seconds in both phases.
- Per-pose cleanup individually removes 2,936 temporary tile objects and 170
  posed copies, together with 415 derived meshes.
- Native CPU topology confirms the current two logical threads (mask 0xC000)
  share one physical core. Mask 0x5000 keeps two threads on separate cores.
- Five memory stops show abrupt caller-commit availability drops. Existing
  logs do not identify the source of those drops. A new probe distinguishes
  true system commit, caller availability and GPU commitment.
- There are 1,277 remaining phases across seventeen action banks. At the
  observed 116.484-second median this is about 41.3 productive hours, excluding
  startup/restarts. It is an animation/appearance render workload, not DDS
  conversion time.

## Acceptance contract

Keep source motions, every phase, eight facings, meshes, materials, camera,
resolution and 64 samples. Preserve the existing strict final-output contract:
exact masks, alpha, extents and shadows, with at most one byte of RGB variation.
Native precision diagnostics remain separately reported. Keep completed bank
prefixes, resource floors, foreign processes and installed files protected.

## Native profiling and candidate

The first diagnostic run (profiler `17175cede`, baseline_zip_smt) stopped with
native exit 11 at the first EXR load. The diagnostic image proxy retained
`bpy.data.images` before source-scene loading replaced Blender's Main database;
the stale RNA collection reached `BKE_image_load` and crashed at a null spinlock.
Its crash, logs, native stage and source identity are preserved under
`_work/cataphract-speed-audit-20261029/root/failures1`. This new instrumentation
failure is separate from the earlier production memory stops. It made no bank
writes. The correction must dynamically resolve the image collection after
scene loads and pass a database-replacement regression before another pilot.

The corrected native profiles below supersede the initial hypotheses. EXR
readback/removal takes about 1.5 seconds per phase, so it is not the priority.

## Closed native measurements

Corrected profiler `adeda09e8` completed both baseline and bulk-cleanup trials,
all 1,280 packets per arm, eight directions, 64 samples, unchanged native source
guards and ZIP float32 transport. Both exited zero; no resource floor triggered.

| Measurement | Original / one physical core | Bulk cleanup / two physical cores |
| --- | ---: | ---: |
| First phase 96 | 81.930 s | 76.993 s |
| Recurring phase 97 | 115.812 s | 80.456 s |
| Recurring snapshot | 43.117 s | 12.633 s |

The first candidate saves 20.38% over the two phases and 30.53% on the recurring
phase. In the original recurring snapshot, tile deletion alone took 27.804 s.
Original per-phase batch time was 56–58 s, including about 28 s in the blocking
render operator, 2.4 s encoding and 1.5 s EXR readback/removal; repeated shadow
work took 14 s. Inclusive timing scopes must not be summed.

The unchanged production comparator `6d64b96e` checked 26,496 complete
appearances. The first candidate's strict comparison is **FALSE**: raw alpha,
origins/extents and projected shadows match exactly, but 14,447 native depth
values differ by one millimetre and four native team values differ. Depth ties
produce six changed final mask bytes (maximum 52) and maximum RGB difference
four. This candidate is **not qualified or promoted**. The report and invocation
are preserved at `_work/cataphract-speed-audit-20261029/root/COMPARISON_BULK_ZIP*`.
An original-renderer repeat is required to distinguish known native quantization
variation from a policy effect; no output gate is silently relaxed.

## Combined candidate and original-repeat evidence

The separate `efficient_capture.py` composes the reviewed cleanup adapter with
scoped suppression of identical scalar/material assignments. It still calls the
original batch method and forwards every matrix and changed assignment. The
separate shadow worker projects shared objects once and combines binary 3x
silhouettes **before** the original Lanczos filter, alpha and packet encoding.

| Measurement | Original | Efficient cleanup and grouped shadows |
| --- | ---: | ---: |
| Phase 96 | 81.930 s | 60.224 s |
| Recurring phase 97 | 115.812 s | 63.102 s |
| Phase-96 shadow work | 14.003 s | 2.988 s |

The recurring phase is 45.51% faster; the two-phase total is 37.63% faster.
Candidate peak Blender working set is 4.468 GiB, private/commit 7.066 GiB.
Physical availability stayed above 6.241 GiB and caller/system commit headroom
above 19.942 GiB. All three budgets retained their 4-GiB stop floors. The earlier
production commit-collapse cause was **not reproduced or declared fixed**.

The fresh original-only repeat completed at 92.612/126.910 seconds. Its normal
output also differs from the first original: six mask bytes, maximum 52, and RGB
maximum four. The combined candidate's normal strict comparison remains
**FALSE** (18 mask bytes, maximum 64; RGB maximum six). Neither result is renamed
a strict pass.

The unchanged model2 mathematics, with a domain-only extension for the real
96/97 pair, reconstructs a legal original reference from original RGB/alpha and
only validated adjacent-half team inputs and integer-millimetre depth inputs.
Every changed pair order must have an original depth gap at most 1 mm. Across
**26,496 complete appearances in each arm**, both the original repeat and the
combined candidate have zero illegal changes and match that legal reference's
masks, alpha, extents and projected shadows exactly, with RGB at most one byte.
This explains every above-threshold normal-output difference through the
validated input/order ambiguity; it is not a general mask/RGB allowance.

The model's overall and both arm `passed` flags remain **FALSE** because its raw
RGB half-ULP diagnostic fails even for the unchanged original (maximum 896
steps near zero). Actual decoded radiance is finite and bounded by the pinned
production decoder. The separately named legal-original-field quality strategy
uses the final reconstructed-output predicate; it does not increase that raw
ULP diagnostic's threshold or rewrite its report.

Evidence: `root/VARIATION_EFFICIENT_UNION.json`,
`root/COMPARISON_EFFICIENT_UNION.json` and their invocation records under
`_work/cataphract-speed-audit-20261029`. Baseline, repeat and selected candidate
corpora have content-verified durable archives under the speed evidence's
`proof_archives/`, outside disposable reviews.

## Continuation status

All previously completed packet hashes were checked again before continuation:
closed mace_walk 128 phases, lance_walk 97 and mace_rest 2. The preserved prefix
inventory is `root/BANK_PREFIX_BEFORE_SPEED.json` under the audit directory.
Reviewed schema2 receipt emission and the first resumed production checkpoint
are tracked below. No game installation or full-bank completion is claimed.

The actual full consumer accepted the immutable schema2 receipt
`05c6cc69c4a83a0f2618276a5efd1d0b41eba6fd006f6a474890bb84b84cf218`
from source `018977346`. Its first public controller start exposed a separate
integration bug: `self.run` held a Path and shadowed the `run()` method. It
failed before creating a run directory, bank lock or renderer. Failure evidence
is retained in `root/CONTROLLER_START_FAILURE.json`; the correction requires an
actual constructed public-entrypoint regression and a fresh source-bound
receipt. This was caught programmatically before handoff.

A concurrent `VT2 General` publisher shell, PID47836, grew from about 1.2 to
3.5 GiB resident while resource admission was being prepared. It was an active
publication job and was not interrupted. It finished independently; available
physical memory then measured 9.651 GiB versus the 10-GiB launch requirement.
This later event does not establish the cause of earlier production stops.

The controller collision was corrected in source `821f0b3f5`; 47 controls,
including the three actual constructed public-entry regressions, passed with
independent review. The actual reissued source-bound receipt is
`c8597c0ae7c4182897bc92983e56ef1236b76eb0ed6305a40eaa7053edaf4bae`.
Its second public start (PID59652) reached real admission, acquired/released only
its own lock and produced no renderer or bank writes. Root intentionally stopped
that waiting controller through its own STOP while calibrating its obsolete
walking admission estimate. Its STOP/deadline status is an intentional queue
stop, not another render crash. The failed first start and both receipts remain
unchanged.

Measured-action admission uses the actual candidate's pinned native memory
samples: peak 4,797,587,456 bytes + unchanged 4-GiB physical stop reserve + 1-GiB
extra margin, rounded **up** to 0.5 GiB = **9.5 GiB**. It applies only to the
measured lance_walk action. Other actions retain 10 GiB; caller and system commit
admission both retain 13 GiB and all hard stop floors remain 4 GiB. This replaces
only that measured action's older peak estimate; it does not lower margins to
fit an arbitrary current reading. The source/receipt/start of this final opt-in
calibration passed the complete gate. Final immutable receipt:
`d04fba11b6a096e08f10ee2963fe20c52476eb2ae4d7cdd67730a6933e67000e`,
`root/QUALIFICATION_LEGAL_V2_MEASURED_MEMORY.json` under the audit directory.
All 57 controls and independent source review passed, including actual public
controller/admission-to-mocked-child boundaries for measured and unknown
actions. Actual controller startup/lock/admission was then verified again,
without launching a renderer below the resource threshold. Sources must remain
at their pinned versions while this controller is waiting/running.

All 5,120 expanded generated proof packets (221,332,134 bytes) were removed
only after byte-by-byte archive verification; their exact bytes and restoration
metadata remain outside disposable reviews. Five obsolete full-frame EXR
scratch files from the corrected profiler crash were removed with hashes,
retaining the crash/source/log evidence. Post-review retention passed. Native
production banks, original scenes/textures, approvals and frozen recipes were
not removed or reset.

At the measured 63.102-second recurring rate, the 1,277 remaining phases are
about **22.4 productive hours**, plus action startup/closure and resource pauses.
This is a walking-pose projection, not a measured forecast for every death or
combat bank. A further 9–11 seconds of snapshot evaluation per pose remains an
open optimization; its graph-rebuild share has not yet been isolated.

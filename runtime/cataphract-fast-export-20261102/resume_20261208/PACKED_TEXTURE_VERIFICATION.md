# Faster Cataphract texture verification

The previous closed 11-view film reported 183.08 seconds inside the worker.
Six full source checks accounted for 163.27 seconds. GPU sampling accounted
for 0.43 seconds. These spans are measured within that run. A separate
24-film full-phase trial recorded 9.17 seconds of GPU sampling. Improving
the small film's setup and source checks leaves substantial work per phase.

The saved phase 96 catalogue contains 59 packed textures and 1,522 graph
references to them. The original checks read and hash 1,789,054,546 bytes
across all references and root image records in a full pass. Only 81,282,742
bytes belong to distinct textures.

The revised [verification helper](../frozen_packed_payload.py) reads each
packed payload once per synchronous catalogue check. It rereads metadata at
every graph reference, checks that references still identify the same image
and packed payload, and clears the cache at the end of each check. Every
subsequent full check reads and hashes the payloads again. The render
settings, geometry, poses, physics, materials, palette inputs, packet codec
and established source comparison stay as originally configured.

An offline replay with the saved catalogue's exact reference counts and
payload sizes used synthetic bytes. It produced identical digests while
reducing that hashing and copying workload from 2.082 to 0.109 seconds.
This measures the replay of packed byte reads and hashing. Native Blender
verify time, resident memory and complete-bank throughput still need direct
measurements. All 156 focused tests passed from the actual checkout,
including the cold absolute worker import, shader graph and film tests,
and the native-log parser replay against its exact archived log.

The [scoped review](OPTIMIZED_ACTOR_FILM_RENDER_REVIEW.json) approves one
sealed phase 96 film after fresh resource checks. The [film comparison](../compare_actor_film.py)
validates the complete 11-view receipt, source settings, packet headers and
decoded fields, and compares HDR field hashes and canonical-check timings.
If a difference appears, keep both native receipts and classify it against
the existing renderer-repeat evidence before promotion.

Two earlier baseline retries entered canonical verification then stopped
when another renderer started. The first stop's conservative closure
marker was reconciled under a fresh full census and ownership lock. The
original stop and reconciliation records are under
`_work/cataphract-fast-export-20261102/root/actor_film_stage_20261209T203621Z`.
The second supervisor confirmed closure immediately. Neither run produced
a film or certified the phase 1 depth and team-color corrections.

Only one of 17 production action banks is complete. The existing game
installation still has the one-appearance test build. A complete full-variant
bank, actual-packet verification and silent installation verification remain
open.

## Native retry on December 9

Run `actor_film_stage_20261210T005653Z` completed the approved 11-view
scope from source `ade777db91` and stopped after one render. The controller
took 81.03 seconds. The six unchanged verification calls took 46.63 seconds
versus 163.27 in the retained baseline. GPU sampling took 0.407 seconds
versus 0.429. Peak owned Job commit was 4,463,001,600 bytes. Minimum
available physical memory was 10,249,138,176 bytes. Job/process closure and
exact original hold restoration passed. Two earlier entry checks deferred
on GPU utilization before spawning Blender.

The maintained checker authenticated the full receipts, all 11 packet
headers and payloads, and all four raw HDR rasters. Exact comparison failed.
Raw TEAM and weight were bit-identical. Packed alpha, TEAM, coverage and
bounds were exact for all views. The 96 changed RGB words differed by at
most 0.0004883, and the 702 changed covered depth words moved by exactly
one millimeter. The raw maximum Aid difference was 0.00002098 m, at the
same scale as the November 5 original-repeat control. That control used a
different film and cannot attribute these differences to a cause. There is
no quality or bank promotion from this run. Phase 1 shield TEAM remains
a separate test.

Evidence is in `_work/cataphract-fast-export-20261102/actor_film_stage_20261210T005653Z`.
`OPTIMIZED_FILM_COMPARISON.json` SHA-256 starts `cf4909860bb7`.
`FIELD_DIFFERENCES.json` SHA-256 starts `f86192c1c0ab`.
`SUPERVISION.json` SHA-256 starts `5befa91bc53c`.

The subsequent game cohort readback identified a changed
`MamelukVoiceTest.dll` and denied access to two LandscapeFramework DLLs
among the 244 pinned dependencies. The earlier qualification must be
refreshed against the readable current cohort before promotion.
## Matched native control prepared

The next control uses the same committed worker, executable, source snapshot,
11-view camera plan, texture witness code, sampling, independent owned Job,
and six source checks for both arms. The scoped hold selects uncached or
cached packed-byte reads for that worker. Each arm requires its own exact
independent review and fresh process, memory, GPU and storage admission.
The measured worker records the mode it actually used. The comparator
option `--matched-payload-policies` requires the expected arm order, exact
source and device identity, and all six completed checks before comparing
the headers, payloads and the four HDR rasters with the original strictness.
Keep each process's results even if the equality comparison fails.

The focused suite passed 154 tests including the preserved native-log replay.
Additional CPU checks exercised both hold-bound worker policies and rejected
missing mode, differing source/device, and omitted guards. Earlier broad
runs also exposed missing historical Git fixture objects and two stale
test harnesses for the separate same-film stage. Their logs are retained
under `_work/cataphract-fast-export-20261102/matched_film_20261209`.
The failed December 9 render comparison and its original inputs are intact.
The matched native arms await appropriate host conditions. No larger
phase, bank, or installation is qualified here.

Both independent one-film reviews are now committed. Run the unchanged
launcher at `fe06e79819ea68f6bbe38d805da309a2015fa3b3` with
`--payload-mode uncached` and
`--review runtime/cataphract-fast-export-20261102/resume_20261208/MATCHED_FILM_UNCACHED_REVIEW.json`.
After positive Job/process closure, repeat with `cached` and
`MATCHED_FILM_CACHED_REVIEW.json` if fresh admission passes. Record both
outer outcomes before the matched packet/HDR comparison. A mixed output
difference requires repeat evidence to determine its cause. On December 9
the uncached run deferred before spawn at 10.31 GiB physical headroom
against the 11.5 GiB requirement.

The authenticated retained frame 1 progress receipt (SHA-256 begins
`582781e8c6f7`) supplies dimensions for each separate TEAM capture.
Facing 4 group 1 is 1536×243 at (382, 321) for shield 10 black.
Facing 5 group 2 is 1536×328 at (332, 316) for shield 15 black.
Each is one unchanged 30-context film. Timing observations in that closed
resident window were 0.438 and 0.500 seconds for render plus direct
readback. This supports fixing the exact diagnostic scope. It grants
neither a fresh capture nor a memory/safety estimate for a cold worker.
## Matched native results

Both reviewed runs used source `fe06e79819`. The uncached run
`actor_film_stage_20261210T025634Z` closed in 234.84 seconds and the cached
run `actor_film_stage_20261210T030130Z` closed in 77.48 seconds. The six
source checks took 201.02 and 46.00 seconds, respectively. Sampling took
0.427 and 0.424 seconds. Peak owned Job commit was 4,535,586,816 and
4,459,900,928 bytes. Minimum host physical headroom was 9,644,101,632
and 9,663,954,944 bytes. Each run verified its process and Job closure,
source pins and exact restrictive hold restoration. Two earlier cached
entry attempts deferred before spawn on host and GPU admission.

The strict comparison accepted the matched source, device, plan, all
11 headers, alpha and TEAM. Raw weight and TEAM matched exactly. It still
found 101 changed RGB half-float words (maximum delta 0.0004883) and
650 depth words that differed by 1 mm. The old/current uncached
comparison independently exhibited 94 RGB and 682 depth differences.
The two cached runs, across revisions, exhibit 89 RGB and 656 depth
differences. Both same-policy comparisons have the same maximum packed
RGB and depth deltas as the matched pair. This rules out cache reuse as
a necessary condition for this class of variation. It does not isolate
the renderer mechanism or establish complete sprite equivalence.

The closed receipts and comparisons are in
`_work/cataphract-fast-export-20261102/matched_film_20261209`.
`MATCHED_RUN_AUDIT.json` SHA-256 starts `054a94ef15df`.
`MATCHED_FIELD_COMPARISON.json` SHA-256 starts `771d6de60801`.
The matched experiment measured the guard speedup. The strict export
failure, missing action banks and installation remain open. The next
discriminating native work is at the actual phase 1 shield samples and
at overlap-sensitive depth, under separate scope and review.

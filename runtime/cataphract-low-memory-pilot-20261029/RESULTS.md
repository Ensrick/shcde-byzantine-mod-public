# Low-memory export pilot — 2026-10-29

**Superseding status, 2026-10-30:** the e921 controller described below stopped
at lance phase 97/128 after five memory-reserve interruptions. Its evidence and
all completed work are preserved. The measured speed investigation and exact
replacement qualification/launch status are recorded in
[the speed results](../cataphract-export-speed-20261029/RESULTS.md).
The historical launch statements below are not a current process-status claim.

Status: **strict final-output qualification passed; guarded full export launched**.
The live run started at `2026-10-30T00:55:20Z` from the preserved 76-phase
lance checkpoint. Completed mace walk (128 phases) is reused. Forward progress was observed through **80/128 lance phases**. Independent
on-disk verification checked all **48,640 retained lance packets** against the
original before-pinned checkpoint indexes and all completed mace file hashes
(324 files / 5,588,498,361 retained bytes). The frozen writer discarded only
27,563,606 bytes of uncheckpointed old generation tails, with each tail length
and SHA retained in RESUME_TAILS.json. Proof: `_work/cataphract-low-memory-pilot-20261029/FULL_PREFIX_PROOF.json`.

## Selected implementation

`cache_capture.py` wraps only the original constructor and source-close guard
with clean packed-image buffer eviction. Snapshotting, all original tile
objects/materials/lights/collections, camera, render order, 64 samples, cropping,
AOVs and native packet encoding remain the frozen implementation. No animation,
pose, geometry, UV, skin or source texture was edited.

The earlier one-group `capture.py` prototype remains preserved as experimental
work. Its extra lifecycle changes gave little RAM benefit here, so it is not
selected for production. The smaller cache-only adapter is the approved path.
Frozen producer: `826179ba507e59334417179da7214797dd2d8a75`.
Actual cache pilot source: `7eeda88b835e8919ab73f8bb38460430bc61fc0d`.
Qualified full-run source: `e9210c0c928fecb132ffac1bead78d7116cf19d7`.

## Actual cache-only measurements

| Run | Phases, all eight facings | Phase seconds | Whole process seconds | Peak working set | Peak private | Peak commit |
|---|---|---|---|---|---|---|
| Lance walk | 74, 75 | 89.719, 114.516 | 318.577 | 4.876 GiB | 7.645 GiB | 7.660 GiB |
| Mace walk | 127 | 88.953 | 208.958 | 4.655 GiB | 7.325 GiB | 7.415 GiB |

Historical observations were 8.524 GiB working set / 11.557 GiB private peak
and a 121.105-second median phase. The new finite peak is about 43% lower for
working set and 34% lower for private allocation. These are historical
comparisons, not simultaneous A/B measurements or full-run bounds. Three phases
average 97.729 seconds; the remaining 1,300 phases imply roughly 35 productive
render hours at that sample rate, plus setup, verification and resource waits.

Counters cover the Blender parent, not summed process-tree or GPU memory.
The system watchdog includes all processes and preserves the original 4 GiB
physical/commit reserves. Both pilot jobs closed exit zero under those reserves.
Source geometry/UV/skin, shader graphs, actions, fists and scene hashes passed;
evaluated snapshot errors stayed below the original four-micrometre limit.

Original all-tile A/A2 controls additionally proved exact decoded float32 pixels
before/after cache eviction for **503 image descriptors per action**. One
256 MiB temporary array was the largest used; these extra proof reads are not
part of the normal production exporter.

## Actual strict output acceptance

The **unchanged** production-code comparator from
`50f4023709dc20fdbf05a8651b33ff02056feecf`, DLL `6d64b96e…`, compared the
cache-only candidate with a matched fresh frozen-renderer control:

- 1,920 actual packet pairs and 39,744 complete appearance/palette compositions.
- Exact raw origins/extents and alpha.
- Exact final masks, alpha, extents and projected shadows.
- Final RGB difference at most one byte, the original acceptance limit.
- Actual exit zero; comparison elapsed 143.849 seconds (144.118 whole process).

This certifies the finite pilot and exact input policy. It does not certify all
future frames, eliminate allocator growth, provide game acceptance, or assert
that intermediate HDR/half/depth fields are identical.

Qualification: `_work/cataphract-low-memory-pilot-20261029/qualification3.json`,
SHA256 `1320b92b28642cfd499199d073aa660538da4b0ad0073858d11f1dfc9756dbe9`.
The actual continuation consumer accepted that receipt and all eight committed
producer/helper sources before launch.

## Preserved failures and renderer controls

The first one-group comparison against historical retained packets failed:
84 final-mask bytes changed (maximum 64), RGB maximum 6. Raw alpha/extents and
shadows matched. Controlled A/A2/C/D renders then showed millimetre-depth changes
in repeated **unchanged** original renders. The worst historical depth tie was
not reproducible even by the original transport. No old failure was relabeled.

Full original A/A2 controls also showed eight adjacent-half team changes,
including team 0.9697265625 to 0.97021484375: production mask rounding changes
187 to 188. Model2 explicitly propagates only validated one-step non-endpoint
team values and one-millimetre legal depth-order changes through the production
compositor. Its original-repeat arm passes; final masks remain exact against
that legal reference.

**The model2 report remains overall FALSE and its cache-candidate diagnostic
remains FALSE:** 18 intermediate RGB values at seven component pixels exceed
its extra one-half-step threshold. The largest absolute linear difference is
0.000244140625; all affected samples have alpha one. The independent diagnostic
continuous display-influence bound is at most 0.80435 output-byte units. Their
cause is not established as cross-process variation. The primary unchanged
strict final-output comparator passes all visible results without expanding
its tolerance. Raw-precision failures remain visible diagnostic evidence.

Historical strict failure, model1 preflight failure, model2 failure and exact
executable bundles are retained under the owned `_work` evidence. The receipt
labels the passing primary output contract separately from the passing repeat
control and explicitly failed candidate diagnostics.

Blender's pre-existing 64-collection warnings were audited against official
4.4 source. Render-hidden nonanimated lights are excluded from the render graph;
intended batches enable 14 or 30 collections, while the viewport sees all 78.
No concrete active-render overflow was established. Direct render-graph count
instrumentation remains a separate evidence gap; no speculative lighting patch
was applied.

## Full continuation and remaining scope

A single hidden controller checks real physical/commit headroom, the old STOP,
writer lock, game/renderer conflicts, disk reserve and exact qualified sources.
Admission is **10 GiB free physical / 13 GiB free commit**. The 4 GiB stop floors,
one-renderer rule, per-phase checkpoints, four-hour child bounds and 72-hour
workload bound remain. Resource/game/timeout retries require forward progress;
unknown or zero-progress failures stop for review. A 55 GiB output/temp estimate
passed the 200 GiB C: reserve check. No completed corpus was copied.

The old producer STOP and paused heartbeat stay in place. The new controller
uses its own STOP; live source files must remain at the pinned versions.
Full bank closure has an explicit **not installed** state and requires later
release integration, complete asset/runtime verification and author review.
The installed game is unchanged.

Live launch/run pointers: `_work/cataphract-low-memory-pilot-20261029/FULL_LAUNCH.json`.
Candidate/control/job/source/proof evidence is under
`_work/cataphract-full-variants-20261028/low_memory_pilot_20261029/` and
`_work/ram-workflow-audit-20261029/`. Disposable packet copies stay in the bounded
review directory; original banks/scenes/recipes/approvals remain outside it.
Full-frame EXRs are removed by the original extractor.

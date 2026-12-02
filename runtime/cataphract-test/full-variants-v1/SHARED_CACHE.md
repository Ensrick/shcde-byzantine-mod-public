# Shared decoded-layer candidate

This is an offline candidate, not an installed or accepted full-pool build.
The packed-pixel experiments preserved output but slowed composition and were
left unpromoted. `NativeLayer.cs`, including its float compositor, is restored
to the original implementation.

`FrameCache` supplies one `NativeLayerCache` to its two workers. Each worker
still constructs and owns its own `NativeAssets` catalog/index reader. Only
validated layer pixels are shared; workers never share readers or Unity objects.
A single creator reads and decodes a missing key outside the cache lock. Other
callers wait for that result without invoking another worker's reader callback.
Reader callbacks cannot re-enter the cache.

Each composition holds three disposable layer leases. The 192 MiB decoded
budget counts cached layers, active leases, retired layers and decoded-size
reservations. A layer cannot disappear from this accounting while a lease holds
it. Header dimensions reserve its exact float payload before the unchanged
decoder runs. The controller permits two reader threads and three outstanding
acquisitions per reader; configured budgets must cover those maximum layers.

Read and decode scratch is separate: up to 64 MiB is reserved for a reader's
encoded input, and decode accounting includes both encoded arrays plus the
temporary 12-byte-per-pixel body. The conservative maximum tracked layer-payload
reservation is 472 MiB, including the decoded budget. This excludes shadow and
composed/ready frames, indices, object headers and uncollected garbage. Actual
process peak must be measured; 192 MiB is not a whole-process RAM limit.

The cache binds to a canonical root and authenticated catalog hash. A different
bank requires a new cache. Clear and dispose invalidate the epoch and wake
waiters; old publishers cannot enter the new epoch. Existing retired leases and
in-flight allocations remain counted until their owners finish. Read/decode
failures are terminal until an explicit clear or a new cache.

`StopWorkers` requests shutdown and performs bounded joins. Its return does not
prove completion if a creator is blocked in file I/O: a waiting worker may also
remain pending until that creator returns. The last worker disposes the shared
cache. Tests must observe actual worker exits and zero outstanding allocations
before reporting closure. No worker is aborted and no Unity object is released
from a worker thread.

Promotion requires the actual concurrent cache and reader lifecycle tests,
byte-identical old/new compositions, bank-identity and stale-publisher rejection,
and measured two-worker cache hits, execution cost and process peak. A RAM improvement
with a material CPU regression is not sufficient. Native full-pool game testing
and author acceptance remain separate.

## Closed offline verification (2026-11-04)

Production source `69186b004af9e9834e10208abb6acf5cbddec1c4` and harness
`7b5d3b2ecadc7cd12003c5accd74ba49d2f6632a` passed the bounded managed gates.
The original decoder/compositor remains byte-identical to its pre-experiment
source, SHA-256 `9b6c8352512b09078f789847b6c603517484b13027b65e9223c0e415bb17463b`.

The kernel passed 324 checks for reader ownership, single-flight, reservations,
leased/retired eviction, failure, reentry, clear/dispose races and bank identity.
The complete synthetic 17-action/80-part fixture passed 68,007 integration
checks. The 79 lifecycle checks include all six partial-start cases and an
observed blocked stop: workers remain pending before the creator is released,
then actually exit and dispose the cache with zero outstanding allocations.

Each of two actual old/private and new/shared readers produced 13,248
byte-identical real compositions across all 552 appearances, three owner-color
classes and eight facings, plus three valid non-real-slot checks. The hybrid
fixture contains one retained real animation phase, not a complete real unit.
The other action/phase packets are explicitly synthetic. Output comparison
covers color, team/shadow mask, crop and extent.

In separate processes, the fixed two-reader, 664-request-per-reader workload
retained 398,427,072 bytes of decoded pixels with private caches and 199,213,536
bytes with the shared cache. Each old reader decoded 592 layers; the shared
cache decoded those same 592 layers once. Managed live bytes were
409,088,560 versus 209,810,648; process peak working set was 652,447,744 versus
406,048,768 bytes. The same requests produced identical output digests.

The paired comparison observed aggregate reader-call elapsed time of 53.99435
seconds old versus 46.14055 seconds shared. The separate memory workloads took
1.88987 versus 1.52966 seconds. These are single ordered observations on two
CPU cores, not processor-time measurements or a statistical speed guarantee.
They found no material elapsed-time regression in this retained workload.

Evidence is under
`_work/cataphract-fast-export-20261102/shared-layer-cache-regression/`:
`small_20261104_1/kernel.json`, `small_20261104_2/RESULT.json` and
`real_20261104_1/RESULT.json`. The first runner path-collision failure and its
narrow correction are preserved separately. The production author's pin self-audit is
`SHARED_CACHE_CLOSED_AUDIT.json` (SHA-256
`883c40529cce95977dfdd589c198656b0ad868be2bdea2c5d6fb2d0e0a49f49b`).
An independent source/result review by `compact_pool_adapter` corroborated the
closed evidence. The partial-start cases directly observe thread exit; disposal
of each inaccessible failed-constructor cache is source-reviewed. Normal and
blocked-stop cases directly observe final cache disposal and zero reservations.
All 641 original corpus pins, 5,446 fixture paths, exported sources, executable,
resource helpers and persistent environment bookends remained unchanged. Every
child exited naturally under the 1 GiB job cap and 4 GiB host reserve floors;
all leases, readers and reservations closed. These .NET 9 managed tests made
zero graphics calls. Unity/Mono behavior, full-bank memory, game startup and
the fresh-unit 45-minute target remain unverified; this candidate is uninstalled.

## Optional decoded shadows

A shared shadow key includes the action, slot, armour style and shield shape.
The reader validates the packet against the same authenticated index before
decoding. A successful lease holds read-only alpha bytes until composition
finishes. A failed shadow read or decode reaches its requesting compositions
and leaves unrelated keys available.

Decoded shadows, including outstanding leases and reservations, occupy at most
2 MiB inside the existing shared decoded budget. Colour layers can reclaim
unleased shadow entries first. A shadow that cannot reserve space follows the
existing packet validation and decode path. Each worker holds at most three
colour layers and one optional shadow.

The retained phase-96 fixture supplies a two-reader repeat using different coats
and the same shadow. It compares frame bytes and hashes with the original
compositor. Separate measurement builds can count calls at the decoder entry
to verify actual reuse and distinguish it from a routing counter.

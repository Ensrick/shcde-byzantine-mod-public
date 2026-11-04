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
and measured two-worker cache hits, CPU time and process peak. A RAM improvement
with a material CPU regression is not sufficient. Native full-pool game testing
and author acceptance remain separate.

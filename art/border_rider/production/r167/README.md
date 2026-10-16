# Export queue recovery — 2026-10-15

The machine has about9GiB free, but the second base attempt also reached the
2GiB live reserve. Its partial output/logs remain preserved. No complete action
was credited. The forward512-pair pilot remains the sole completed base action.

The retry then stopped with “Original export worker is still alive” after
`Popen.wait()` had already returned. The old Windows probe interpreted a
successful `OpenProcess` as a running process. Windows can retain that process
object after termination while an observer still owns a handle. A real hidden
Python child, deliberately retaining its Popen handle after exit, reproduces
the erroneous true result. This boundary was missing from the earlier six
tests, which mocked PID liveness during archive checks.

The correction opens a synchronization handle and queries the process object's
signaled state with `WaitForSingleObject(handle,0)`. A terminated object is
false, an executing process true, unknown/access-denied states refuse output
mutation. Handles close in all cases. The same real-child regression and the
existing archive/live-owner/non-memory-stop/startup/cleanup checks must pass.

Both producers were stopped before changing their frozen controller/budget
records: R165 was already ended; only the proven own R166 Python waiter was
stopped, with no native child. Old scripts/plans/states/logs are hashed in
`INCIDENT.json` and preserved under `_work/failure`. The completed forward
pixels, all29 source scenes and camera/lighting/render/material recipes are
unchanged. Only queue control/launch budgets change; no runtime/game/desktop or
foreign process is touched.

Launch headroom rises from8to12GiB, stable30s; the live reserve remains2GiB and
CPU finishing floor3GiB. This is a conservative response to two observed
memory stops, not proof that every action will fit or that all consumption was
caused by our worker. The native Blender log reports about0.86GiB internal
memory plus1.13GiB render memory; it does not account for total Windows/GPU/
other-session consumption. Future native capacity remains to be observed.

The new attempt must archive only the ended owned failed partial and resume
from complete receipts. All6 coats/7 approved round shields and the complete
native export, visual/residency/package/deployment/author QA gates remain OPEN.

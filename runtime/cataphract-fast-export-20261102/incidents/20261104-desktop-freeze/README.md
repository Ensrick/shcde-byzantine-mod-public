# Desktop freeze during bounded CPU diagnostic — OPEN

The author reports a second whole-desktop freeze requiring a forced restart,
this time after trying to enable a VPN. Normal desktop use must remain available
while this project works. The fresh-unit 45-minute goal remains open and is
subordinate to that requirement. Do not ask the author to close ordinary apps
or reproduce another freeze.

## Preserved observations

- Owned run: `_work/cataphract-fast-export-20261102/pose_fanout_20261104T224950Z`.
  Source `112642dcc1813933636b787a7bb1c62d6bc3fbb6`, background Blender CPU1,
  two physical-core affinity, BelowNormal priority, 3.5 GiB hard Job limit,
  2.75 GiB physical estimate and the historical 4 GiB host reserve.
- All three numeric 96/97/96 pose rows passed, but final cleanup was interrupted.
  Overall completion is false. This is **not a closed native qualification**.
- Last durable sample: 2026-11-04 22:58:00 UTC, 489.314 seconds into supervision.
  Available physical memory 5,411,500,032 B; system commit 47,476,690,944 B of
  68,514,365,440 B. Owned working set 2,295,279,616 B; peak working set
  2,532,466,688 B; peak Job commit 2,567,659,520 B. The minimum recorded free
  physical memory was 5,085,167,616 B. These counters do not prove responsiveness.
- Last stage: `before_real_fanout_close`, 474.016 seconds. No later supervision
  or source/factory cleanup certificate survived. Samples stop about 103 seconds
  before the new boot, so the final interval is unobserved.
- New boot: approximately 22:59:43 UTC (16:59:43 America/Chicago).
  Kernel-Power 41 and EventLog 6008 confirm an unclean shutdown. Event 6008's
  embedded previous-shutdown time predates this run and is not used as the
  freeze time. No matching resource-exhaustion 2004 event was returned by the
  bounded query; absence of that event does not establish sufficient headroom.
- After reboot, no relevant Blender/Python/converter/.NET helpers remained.
  At 23:03:52 UTC, free physical memory was 18,869,202,944 B, system commit
  17,891,266,560 B, paged/nonpaged kernel pools 864,288,768/566,325,248 B.
  The preceding last sample's kernel pools were 2,598,612,992/1,209,315,328 B.
  Different apps and uptime prevent attributing that difference to this test.
- The root launcher unnecessarily ran `nvidia-smi` at 100 ms intervals during
  this CPU-only test. That monitor has been removed from CPU-only paths.
  Its contribution to the freeze is **unestablished**; do not label it a cause.

Hashed raw evidence and the interrupted freeze-marker copy are in
`_work/cataphract-fast-export-20261102/desktop_freeze_20261104/OBSERVATION.json`;
Windows excerpts are in `WINDOWS_EVENTS.json` there. Original run files remain
in place. The old ACTIVE source hold is marked interrupted, not successfully
closed. Editable sources, approved animations and installed game files remain
unchanged by this incident response.

## Independent source-only cleanup audit

`freeze_cleanup_audit` inspected the immediate arena close path without running
it. For 407 owned meshes, the existing implementation would perform 408 full
object-ownership passes, 407 whole-mesh absence scans, and 1,222 rebuilds of the
protected geometry set. `mesh_ownership_probe.ownership` materializes Main
objects before applying its 50,000-object count limit. The immediate close path
does not call `user_map`; that is a separate later source-cleanup operation.

These are concrete repeated-work and local time-bound defects, not an identified
cause of the desktop freeze. No source-established gigabyte allocation burst
was found; native deletion scratch requirements are unmeasured. A future
correction should preserve a fresh combined ownership census, exact native
identity/library/user checks and `do_unlink=False`, while retiring owned IDs in
bounded chunks with progress/cancellation checks. Do not substitute implicit
unlinking or remove foreign-ownership rejection to speed up cleanup. No such
native cleanup correction is qualified by this audit.

## Reviewed source protections; heavy work remains held

Source `440fe2e0c698cac8d7080a9ec113fdd4d672c482` adds fail-closed hold checks
to the maintained supervisor, finite action pilot and direct local CappedJob
construction. It preserves the underlying Job implementation and default-OFF
preSTART credit. Physical reserve is `max(8 GiB, ceil(total physical / 4))`;
commit reserve is `max(8 GiB, ceil(system commit limit / 5))`. Admission adds the
resident estimate/commit cap to those reserves. Slow, stale or incoherent
telemetry refuses work. An independent thread requests one owned Job close
after a two-second progress gap/deadline. Job close is attempted before log
teardown; closed-handle queries and cleanup-error loss are guarded.

All 73 targeted source/fake-boundary controls pass, independently reviewed.
Five production-flow controls fail on the preserved baseline and pass on the
candidate. No native job, graphics workload or pressure test qualified this
source. Source audit: `_work/cataphract-fast-export-20261102/desktop_safety_source/SOURCE_AUDIT.json`.

Root separately exercised six real Python launcher hold entrypoints (maximum
0.181 seconds) and the direct CappedJob hold (0.0002 seconds); all refused before
heavy/native child creation. The source-freeze marker and active hold stayed
unchanged. Pure historical replay through the committed reserve policy rejects
the original initial/preSTART samples and the last durable running sample.
The original run did issue START under the old policy. These results prove
changed admission arithmetic and hold enforcement, not the freeze's cause or
native watchdog cancellation. Receipts are `ROOT_HOLD_TESTS.json`,
`DIRECT_JOB_HOLD.json` and `POLICY_REPLAY.json` beside the observation evidence.

Root GPU telemetry is now off by default; explicit diagnostic polling is slowed
to one/two-second intervals. Root native wrappers have an outer deadline beyond
the maintained supervisor. Legacy direct DDS/witness/comparison loops remain
blocked: their old reserve loops must be migrated or retired before use after
any future hold release. A local Job hold gate alone does not apply the new
running reserve/watchdog policy to every historical caller.

The watcher still depends on OS scheduling, the GIL and native handle close.
It cannot guarantee recovery from a kernel/driver stall. Aggregate admission
outside the maintained supervisor and native cancellation remain unqualified.

## Safeguards and release gates

`RESOURCE_SAFETY_HOLD.json` blocks heavy work. Root launchers check it before
temporary outputs or GPU monitors. The maintained native supervisor must also
enforce it so a direct invocation cannot bypass the hold. No rendering, full
CPU export or game benchmark resumes simply because reboot restored free RAM.

The historical policy watched free physical memory, commit, a per-Job cap and
process conflicts. It did not establish desktop responsiveness, detect paging
or driver stalls, or guarantee a reserve for sudden ordinary-app allocations.
The observed freeze is a safety failure even though those old counters stayed
inside their limits.

Before releasing the hold:

1. Independently review global physical/commit reserves, aggregate job ownership,
   burst headroom, sampling stalls and cancellation. Keep build and GPU work
   serialized; remove unneeded monitoring and lower background scheduling/I/O
   impact where supported. Preserve active user applications.
2. Use deterministic source tests and tiny bounded helpers; never deliberately
   pressure the desktop to reproduce this failure. Invalid or stale telemetry
   must stop admission or cancel the owned job, without requiring user action.
3. Record a staged low-resource verification plan, exact permitted workload and
   abort limits. Keep the full export on hold until these protections are
   qualified. A successful build or a large post-reboot free-memory reading is
   not evidence that the freeze is fixed.

Root cause, final cleanup, safe runtime qualification, full-pool export and the
45-minute target all remain open. No change to the VPN, drivers, pagefile,
Windows configuration or other applications is authorized by this record.
## Adaptive correction and real production-start evidence, 2026-11-05

The author rejects fixed11GiB admission and repeated requests to close normal
apps. The reviewed adaptive policy starts with a bounded incremental bootstrap,
requests cooperative release at4GiB physical/commit headroom, and cancels the
owned Job at2GiB critical headroom or on stale telemetry/STOP/watchdog failure.
It waits only after actual process and Job closure. Recovery requires global
headroom5.5GiB plus projected post-reload headroom4.25GiB, stable2seconds.
Reload forecasts retain measured prior working-set and whole-Job commit peaks
as NEW allocation requirements; no fake current-resident credit or repeated
256MiB restart is allowed. Production cleanup grace is60seconds inside the
existing300second worker deadline, with100ms critical telemetry. CPU/Job caps
remain2 threads, BelowNormal and5.25GiB. C: is100GiB plus peak output.

Real tiny CPU qualification adaptive_safety_20261105T161129Z independently
passed86 closed checks: chunk1 saved, clean exit/Job close, fresh-session
automatic resume through chunks2-3 without repeating1. This used a controlled
logical signal, not deliberate RAM pressure, and does not qualify the renderer.

The first real actor run adaptive_export_20261105T165930Z is FAILED but CLOSED:
worker exit1, source inputs unchanged, no phase/packet/proof credit and no film
or controlled pause. Independent47-check closed audit0e7139eae4a4d82ffc132efbad63cb4c77b0868f7325416542004a209d78585b.
PeakWS2,580,111,360B/Job2,710,147,072B/minfree12,047,159,296B. It reproduced
Pillow13 shared-runtime drift against the original12.3 shadow requirement and
two partial-construction cleanup/source-witness defects. Supervisor teardown
passed; worker cleanup did not. Preserve that distinction. Canonical partial-
start correction8d11ae46 has2 causalRED then26GREEN source controls; dependency
isolation/pre-actor verification and actual renderer retry remain pending.

The hold remains active. A one-phase process lifetime is qualification only;
full production must keep the actor resident across durable phase prefixes and
release on pressure. Full17-action1504-phase/all-cosmetic quality, the45-minute
target, game installation and the desktop-freeze cause remain OPEN. No normal
apps, VPN, drivers, Windows settings or pagefile were changed.


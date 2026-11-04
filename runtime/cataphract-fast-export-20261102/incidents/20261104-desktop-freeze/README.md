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

# Safe staged verification — 2026-11-04

The author explicitly requests small safe safeguard tests, then continued work
on a fresh complete unit under 45 minutes. Approved graphics and normal desktop
use remain protected. No deliberate RAM/VRAM exhaustion or user-app closure.

Run one owned test at a time. Source and dependency pins, ownership, hard Job
caps, BelowNormal priority, finite deadlines and natural/forced exit evidence
are required. Use only scripts; no desktop input, focus changes or UI automation.
If admission fails, continue source work; do not ask the author to free memory.

## 1. Tiny Python cancellation qualification, hold stays active

Dedicated reviewed qualification code may use a fixed <=128 MiB Job and one
logical CPU. Parent and descendant touch <=1 MiB total then sleep. Each case
has a <=10 second deadline; the outer guardian is <=60 seconds. No Blender,
GPU query, asset import, conversion or system-pressure allocation.

Verify normal exit, stale-heartbeat cancellation and deadline cancellation.
Use the production reserve policy, watchdog, cancellation and exact native Job
limit/readback implementation. Confirm killed child/descendant handles signal,
an unrelated owned tiny canary survives, threads/handles close, and source and
active hold hashes remain unchanged. Report fake boundaries separately.

## 2. Tiny Blender CPU fixture

Only after stage 1 closes and its evidence is reviewed, permit a specifically
bounded background factory-startup Blender fixture: one thread, <=512 MiB hard
Job, <=30 seconds, no actor, GPU query or rendering. Test material rewrite and
bounded 33-triangle cleanup with cancellation/foreign ownership cases. Reserve
at least 8 GiB physical RAM and the policy's commit reserve throughout. Startup
exceeding this cap is a failed qualification, not permission to raise the cap.

Keep general export admission held until this stage is qualified. A dedicated
trial must not silently enable every historical runner.

## 3. Small render control

After CPU fixture closure, record a separate reviewed bounded render envelope
before launching: exact worker/input hashes, one small film, original quality
settings, finite memory/time limits, and desktop GPU headroom. No high-frequency
GPU polling. Defer when other GPU work occupies the required headroom. A tiny
render does not certify full-actor allocations or full-bank quality.

## 4. Measured full-actor slice, then complete bank

Advance from one finite film to one phase before a bank. Preserve all approved
phases, facings, geometry, 64-sample/2x shader recipe, team masks, depth, origins
and cosmetic coverage. Compare actual production compositor output. Measure
evaluation, mesh updates, sampling, transport, encoding and verification
separately, with source-check costs distinguished from steady export costs.

Any guard stop, missing telemetry, ownership failure, native error, desktop
problem or quality difference stops escalation and preserves the evidence.
Do not restart the old multi-hour bank unchanged. Release a broad hold only
after direct legacy reserve loops have been migrated or retired and aggregate
ownership and outer-guardian coverage are reviewed. Installed-game verification
remains a later separate stage, before author testing.

## Stage 1 closed; CPU-only authority activated

Native source2d20064 run020442 qualifies all three sleeping-helper cases.
Outer time6.026s, peak whole-owned-tree commit62005248B; each128MiB Job
readback, natural/forced exit provenance, stopped watcher and strict152-to-152
handle proof pass. Closed receipt independently audited. This does not prove
desktop responsiveness or the original freeze cause.

The canonical authority now permits only the two exact CPU fixture SHA values,
512MiB hardJob/256MiB measured-resident ceiling, CPU1 and at most30seconds.
Full/actor/GPU/legacy roles still refuse. Root trials use25s supervisor/30s
outer limits and child-only numeric-library thread limits1. No other stage is
authorized by this transition.

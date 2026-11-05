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

## Stage 2 closed; synthetic GPU-only authority

Source2687 cleanup020718 passes clean/cancel/foreign-owner/retry/factory checks
at4.748s, peakWS152068096B/Job156205056B. Material020740 passes exact shader
rewrite/interner/source/factory checks at12.059s, peakWS198524928B/Job213065728B.
Minimum recorded freeRAM15985119232/15829741568B. Closed receipts independently
audited, all15/89worker and7supervisor code pins exact at their source versions.
Material shutdown warns about2unfreedblocks/0.002670MB; do not claim zero native
allocations. Those receipts cover CLI1/OpenBLAS1 but OMP2; sourcee9 now sets
childOMP to the selected Blender count, leaving GPU2 unchanged.

The next authority admits only fixed synthetic gpu_safety_probe.py, six small
OptiX renders/no art inputs,4GiB hardJob/1.25GiB resident/45s maximum/CPU2 and
required bounded device logs. Root uses40s supervisor/45s outer, one-shot idle
GPU/freeVRAMpreflight (>=6GiB free,<=15%util), conservative4GiBphysicaladmission
plus desktopreserve. No continuousGPUmonitoring. Eleven old raw temporary
launchers are retired; GPUJobs also require one-use validated supervisor scope.
Full actors, banks, game tests and legacy rawJobs remain forbidden.
## Synthetic GPU and native read-receipt stages closed

Source5480 syntheticGPU run024121 completes six actual OptiX64-sample jobs,
stock/direct API agreement, exact native Z/team/weight, source/factory/owner and
preference closure. Supervisor5.587s, peakWS483442688B, peakJob2408009728B,
minimum freeRAM15254646784B. Independent closed-receipt audit passed. Two
initial busy-GPU admissions deferred before Blender; eventual7%util qualified
the unchanged threshold. This proves the small API fixture only; full actor,
production graphics and continuous VRAM/desktop responsiveness are not covered.

Sourcea354 nativeCPU pose_mesh025524 completes four Mesh/62-field fixture
with536 fresh native reads and536 same-observation one-use receipts. Typed
round trips, B/A inverse updates, foreign-owner refusal and source/factory
closure pass. Supervisor9.292s, peakWS174309376B, peakJob187281408B, minimum
freeRAM15503753216B; independent receipt audit passed. Injected exception
rollback is source/fake coverage, not this native fixture. Fresh reads, complete
pre/post checks, schemas, writes and guards remain unchanged.

The next proposed step is one original phase96 actor film, at most32 views,
with original64 samples/2x recipe and existing sealed input. It requires its
own exact worker SHA authority,5.25GiB hardJob/3GiB resident/CPU2/300s inner
and330s outer deadlines, at least8GiB desktop physical reserve plus commit
reserve, and a fresh one-shot GPU headroom check after CPU setup. No full
phase/bank, source-quality acceptance, desktop-freeze cause or under45-minute
export claim follows from the small successes. C: currently permits only
small outputs above its200GiB reserve; no original assets are cleanup targets.
## First real actor film closed, 2026-11-04

Authority65bb/source50cba+b914, actual actor_slice_20261105T032401Z closes
one original1024x836 film/11 color views from24films/592views. The32 limit
was a context cap, not fresh coverage. Worker183.084s, supervisor196.456s;
six complete canonical checks163.269s, none skipped. Stream4.0425s, native
OptiX64-sample tracing0.428981s; the native total-render log reports1.96806s.
These nested wall spans are not additive or a full-export throughput result.

PeakWS2368802816B, wholeJob4488527872B under5637144576B cap; minimum freeRAM
14471753728B, well above8589934592B desktop reserve. Entry refresh sees8721MiB
freeVRAM/7%util. Job close completed, exit0, no guard/watchdog/error/cleanup
failures; root source/HOLD/input bookends unchanged and freeze CLOSED. All
pool IDs, source Main/users/context, readback engine and device preferences
report exact cleanup. Independent closed-evidence audit pending at this row.
Output26083328 allocated bytes. No normal app was stopped or game installed.

Read-only packet diagnostics compare11fresh pairs against the preserved
reference: headers/alpha/team exact;84 RGB pixels differ, max linear0.00048828125;
653 covered depth codes differ by at most1mm. No compressed/raw payload pair
is byte-identical. Production C# compositor comparison remains pending and
quality_equivalence_verified remains false. A complete640-entry manifest
comparison must label11fresh/629reused and2346fresh-influenced of13248 total
compositions; it cannot claim640fresh render coverage. Full phase/bank, target
under45minutes, desktop responsiveness and original freeze attribution remain
open. The27-second guard timings are fixed diagnostic QA here, not proven
per-phase production export costs.
## Actor closed-audit pass; finite CPU compositor authority

First-film CLOSED_AUDIT.json7643e581100bdb24d8df60acb858ce65e100c215df09078af83134e51ee24ec7
passes2480 source/bookend/resource/lifecycle controls; complementary packet
audit verifies all7inputs,170points,24plans/rawHDR and11CLY re-encodings.
No complete fresh phase/bank or production-compositor quality is credited yet.

Next native role is CPU-only production C# QA through the existing supervisor,
fixed Python-I-B worker/START barrier, inherited wholeJob512MiB/resident512MiB,
75s inner/90s outer/one configured worker thread. It uses the unchanged pinned
historical Comparator.dll, two full640-entry/all80-part/all8-facing manifests,
11fresh/629reused packets and explicit2346fresh-influenced/13248 total
compositions. Runtime is fixed by immutable StagePolicy, never a CLI/JSON
executable selector; old Blender argv/START shape remain unchanged.

Bridgefa8e source168/independent111 controls pass, worker source peer required
before exactSHA activation. Root launcher666c3cd5 independently approved;
current actor-only authority refuses it before dirs/query/native. A separate
27-byte real NTFS same-volume hardlink fixture passes and both owned names
are removed; actual1280-link production proof remains the worker's job.
No normal app closes, game installation, broad bank/GPU release or quality
claim follows from this finite CPU authority.
## Production compositor subset passed and independently closed

Actual sourcef370b8a711850120da16a07d523e475032ffd23a CPU quality035720
completes: C#36.357s, worker43.989s, supervisor45.868s. WholeJob peak290209792B
under536870912B cap; minimum freephysical16487456768B, no resource/deadline/
watchdog/errors. Python fixed-I-B/START and actual currentJob512MiB/0x2230,
C#childexit0, ownedJobclose and Root source/input/tool/HOLD bookends pass.
Direct C# IsProcessInJob was not sampled: inheritance is source/API-backed
from the actual parent Job, no-breakaway flags and pinned child spawn.
Python executable path was recorded, not its pre/post binary hash.

All1280 same-volume hardlinks have actual shared-file-ID/link-count proof,
zero copied packet bytes or changed source attributes. All651 unique packet
files,5provider receipts and6tool/runtime identities independently rehashed.
Pinned unchanged C# processes640packet pairs and13248 compositions:12972
bit-exact, remaining finalRGB at most1byte; finalalpha/team masks/shadows/
extents unchanged, rawteam/alpha/origin exact. All653 rawdepth changes and
max0.001001358m remain visible; no universal native-depth tolerance inferred.
Freshcoverage stays11core packets/two facings,2346fresh-influenced compositions;
629companions/10902compositions reused. This is not a fresh592-color phase.

Independent CLOSED_RUNTIME_AUDIT.json42a45102085d7ef9b93f52a54c028985091d96d00babd76b7443ff3df00dff45
passes1567 runtime/source checks and binds the independent packet/tool/link
audit5eead6efa776d56490a9756f2f9033f9bfe52ff98f327f2ab4b28147858860df.
Next step is a separately bounded single original24-film/592-color phase,
with first/subsequent timing labels only. Full1504-phase/cosmetic export,
under45minutes, full-pool installation and desktop-freeze cause stay open.

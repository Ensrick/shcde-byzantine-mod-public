# CAT-EXPORT-RAM-01 — open

The author requested that the full Cataphract export continue with available RAM
and that its high memory demand be investigated. The accepted0.1.0 game build,
approved animations, original scenes/textures and frozen826179ba50 exporter remain
unchanged. This is an export-resource investigation, not a game-memory measurement.

## Observed failure and restart

The initial attempt plus eight bounded resumes retained99/128 mace-walk phases
(2,691,088,549 bytes), then stopped. The first attempt's recorded minimum system
commit reserve was919,482,368 bytes; later attempts crossed the4GiB physical
reserve. These were guard stops, not evidence of corrupt frames or a diagnosed
Blender leak. Exact job/tail/resume logs and prior root status hashes are preserved
in `_work/cataphract-full-variants-20261028/ram_investigation_20261029/`.

On2026-10-29 the unchanged producer resumed that checkpoint as Blender15244,
starting with15.50GiB available physical RAM and43.89GiB available commit. It had
reached111/128 phases before another physical-reserve stop. Neither the memory floors nor render
resolution, sampling, materials, masks, source motion or physics were weakened.

## Measurements and confidence

The read-only observer collected225 samples over20minutes, covering phases99–108:

| Process | Peak resident working set | Peak private committed memory |
|---|---:|---:|
| Blender |8.524GiB|11.557GiB|
| Shadow worker |0.123GiB|0.114GiB|

The lowest sampled system reserves were5.786GiB physical and29.078GiB virtual.
Blender's sampled private peak increased by roughly1GiB during this interval.
That warrants a longer cache/allocation test; it does not identify an allocator
leak or prove memory can grow without limit. GPU readings are whole-device values.

A separate0.11-second `VirtualQueryEx` metadata scan of the exact owned Blender
process found11,555,688,448 bytes in committed private regions,10,145,792 bytes in
mapped regions and810,827,776 bytes in image regions. It did not read page contents,
dump/suspend/inject into the process or identify allocation call stacks. Region
classifications are not physical residency. See Microsoft's
[region-query documentation](https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualqueryex).

## Findings

1. **Confirmed attribution:** the shadow rasterizer is small; Blender is the main
   measured consumer. Streaming output-bank verification reads one indexed packet
   at a time. The exported multi-gigabyte banks are not loaded wholesale by that
   code path. No claim is made about all other system allocations overnight.
2. **Confirmed decoded-buffer waste:** `tiled_capture.py:array` returns RGBA32
   arrays even for scalar passes. Taking `[:,:,0]` keeps the four-channel backing
   array alive. Raw `depth=array('z')[:,:,0]` is also assigned but unused in that
   production batch function. Color plus four scalar backing arrays retain80
   bytes/pixel; color plus three compact scalar arrays require28 bytes/pixel.
3. **Bounded equivalence control:** `field_buffer_check.py` used nine actual,
   checksum-verified native packets and four explicit coverage fixtures each.
   All36 controls retained exact normalized fields and identical encoded packets.
   This demonstrates65% lower retained decoded-pass buffers, **not65% lower total
   Blender memory**. The largest recorded static tile-pilot atlas,1536x673, would
   save about51.26MiB (78.87 to27.60MiB) in those retained arrays. That alone cannot
   explain the multi-gigabyte baseline. Fresh native render/AOV validation and a
   frozen production integration remain pending; the live exporter was not edited.
4. **Identified cost centers, not causal proof:** the exporter keeps74 appearance
   contexts plus four silhouette contexts, evaluated native meshes and shader
   copies, packed source textures and Cycles data. The frozen preset enables
   `persistent_data` and disables denoising. Blender documents retained render
   data as a speed/memory tradeoff in its
   [performance manual](https://docs.blender.org/manual/en/5.4/render/cycles/render_settings/performance.html).
   This is a candidate for a controlled test, not proof that it caused the stops.
5. **Continuation defect:** the old fixed eight-resume budget stranded an otherwise
   advancing export. The revised launcher bounds retries by unfinished phase count,
   requires forward progress for RAM/time retries, preserves unknown failures as
   stopped, uses separate session logs and retains the72-hour initiation bound.
   Game-session preemption remains separately recognized. Original guards persist.

## Qualified decoded-image policy

An isolated follow-up kept the render cache enabled and compared the same native
phases111/112 at four facings, including all74 component choices. Both processes
used the same explicit Python hash seed. Only the treatment of unused decoded
image buffers differed. Of529 loaded image buffers,61 were referenced by temporary
render shader/world trees. The candidate released468 other packed FILE-image
buffers using Blender's public `buffers_free()` method. It retained the image
datablocks, packed bytes, source files and material graphs; needed buffers can reload.

In that finite test peak private commitment fell from11,526,819,840 to9,770,639,360
bytes, about1.64GiB. Runtime was204.83 versus213.91seconds. Original mesh/UV/skin,
shader graph, action, fist and source-file guards passed in both runs. Raw packet
hashes are not all identical: decode checks found zero alpha changes, approximately
1.45e-8 mean opaque linear-RGB difference and2.39e-10 mean team-coverage difference.

Using the actual production compositor on all13,248 sampled combinations of
style/finish/coat/shield/palette class,12,732 color/mask/extent outputs were exactly
equal. The remaining outputs differed in570 color bytes total, each by1/255;
team-mask bytes and extents were identical throughout. This is a finite
two-phase/four-facing result with zero projected-shadow input, not full-action or
game acceptance. Scene geometry and the separate projected-shadow algorithm are
unchanged. Do not describe the raw render fields as byte-identical.

`run_memory_policy.py` adds a committed bootstrap before the frozen826 exporter.
It validates its exact source, records per-attempt source/phase ranges and buffer
evidence, and adds a hashed execution-policy ledger to the closed-bank provenance.
The existing core `recipe.json` and111 retained phases are not rewritten. The
release gate checks this additional ledger against committed policy source and
actual evidence. No scalar-buffer optimization or cache-off policy is adopted.
Full-run stability remains open until observed.

## Production follow-up (provisional)

Policy18318bc2ec was committed and production resumed from111. At
2026-10-29T17:31Z the first action had advanced to117/128 phases,3,180,484,609
encoded bytes.115 read-only samples over about ten minutes recorded a
5.837GiB resident peak,8.581GiB private peak and10.546GiB minimum available
physical RAM. No new guard stop occurred within that sample. Later complete
phase groups113–116 had private peaks7.623/7.665/7.676/7.795GiB. These few
groups neither prove a plateau nor diagnose a leak; keep the longer observer.
System conditions differ from the baseline. The controlled cache_ab_5 test,
not this cross-run comparison, establishes the finite1.64GiB policy saving.

The staging inventory illustrates why tiny final sprites need much more RAM
while rendered:78 appearance/shadow contexts,550 loaded objects and1770
materials become3812 evaluated/tile objects,789 meshes and2186 materials.
Temporary native NumPy pose arrays account for only19,546,572 bytes in the
measured snapshot. Blender/Cycles allocations and decoded textures dominate
outside that small array set; a complete allocation-by-call-stack breakdown is
not yet available. Do not blame multi-gigabyte output files or those19MiB
arrays for the entire process peak.

Evidence is frozen in `ram_investigation_20261029/policy_live_snapshot_1.json`;
active observer files continue separately. The full export remains incomplete,
the accepted0.1.0 installation is unchanged and no game was launched.

After verification,2368 disposable probe packets (114,180,365 bytes) were
removed from their exact owned review directories. All receipt/hash inventories,
failed helpers/logs, numeric results and a verified24-packet regression fixture
(2,065,156-byte archive) remain protected outside reviews. Manifest:
`ram_investigation_20261029/disposable_packet_cleanup.json`. Post-retention
passed; no original asset or production packet was deleted.

## Later two-hour observation and guarded recovery

The first longer observer ended2026-10-29T19:21Z with1341 samples, spanning
mace-walk111–128 and lance-walk initialization through37. Across that finite
window Blender peaked5.868GiB resident/9.990GiB private; minimum system
available physical memory was6.926GiB and virtual23.686GiB. The end-of-source
guard can reload image metadata/buffers; render-only and source-close peaks
must remain separate. No full-run stability claim follows from this sample.

Lance-walk attempt1 subsequently crossed the unchanged physical reserve at
2026-10-29T19:47Z:4,291,121,152 bytes available, slightly below4GiB, while
commit reserve remained21,342,916,608 bytes. The observer had already ended;
there is no sampled per-process attribution for that instant. This does not
identify a leak or another application's allocation.

The existing bounded continuation preserved all47 checkpoint phases and
resumed the same core/policy after fresh guards and source/prefix verification.
By the20:11Z collection it had advanced through additional phases; exact count,
source/attempt hashes and current identities are in
`ram_investigation_20261029/resource_resume_snapshot_20261029T2011.json`.
Original stopped job/log/tail and execution-policy evidence remain in place.
A second bounded two-hour read-only observer runs in `observe_policy_2/`.
This is successful checkpoint recovery, not closure of CAT-EXPORT-RAM-01.
No approved motion, source geometry/material, runtime or game file was changed.

## Startup failure and stricter admission (21:11Z review)

Lance-walk subsequently reached76 retained phases. Attempts2/3 were stopped by
the existing commit/physical reserves; attempt2 recorded only113,324,032 bytes
minimum available commit. Attempt4 began with12,743,163,904 bytes free physical
(11.87GiB) and stopped before completing another phase, with4,135,575,552 bytes
minimum free physical. Its bootstrap started but the unused-buffer release did
not complete. The continuation correctly stopped after this zero-progress boot.
No Blender allocation exception, corrupted frame or animation fault is inferred.
Exact jobs/logs/policy records, failed driver/observer source and installedfa8
proof were preserved under `ram_investigation_20261029/startup_recovery_2111/`.

Policy `d8d56750c3` adds a stricter launch gate: real available physical14GiB
and commit20GiB for30continuous seconds, both before the frozen supervisor and
before each owned Blender launch. Initial waiting is bounded at two hours and
per-child waiting at120seconds. Counters are not adjusted or forged. The core826
producer, actual buffer-release algorithm, render settings, original4GiB watchdog,
source actions, physics, fists, files and checkpoint recipe remain unchanged.
The original failed startup counters pass the old11.5/12GiB gate but are refused
by the candidate. Ten actual-function/command controls pass with explicit
synthetic clock/counter boundaries. This is stricter admission, not a proven
further reduction of Blender memory or a diagnosed leak.

The read-only observer also exited when a dying process exposed a null command
line. Its exact old predicate reproduces that error; the null-guarded predicate
passes six identity fixtures. Those are synthetic controls, not a completed new
observation. A new bounded observer uses `observe_policy_3/`.

A committed-source supervisor and bounded continuation are now queued under the
new gate, retaining76 lance-walk phases and the complete mace-walk bank. Read
`STRICT_ADMISSION.json` and actual processes: `JOB.json` can still show the
finished prior job while the admission supervisor waits. No render-progress
recovery is claimed until a new verified phase exists. Latest frozen queued
state is `startup_recovery_2111/QUEUED.json`; full17-action and game gates remain
pending. The hourly continuation prompt was updated to use this policy.

## Remaining acceptance

- Finish the complete frozen banks and verify every indexed packet; no full bank
  or full-pool installation is claimed here.
- Measure whether Blender's private allocations plateau across more phases with
  the qualified decoded-image policy. The cache-off and compact-scalar options
  remain separate proposals. Preserve the active bake; do not run a second competing GPU
  exporter or clear original assets to obtain a smaller number.
- Before adopting a memory optimization, retain the failed baseline, verify source
  guards and actual native component/composite equivalence across facings, and pin
  the exact revised recipe. The offline buffer controls do not replace that gate.
- Installation, supported silent native launch/cache/save checks and author
  full-pool acceptance remain pending. No game/dependency/desktop changes occurred.

Evidence: owned `observe1/samples.jsonl` and `summary.json`, `regions1.json`,
`field_buffer_check.json`, `cache_ab_5/`, `composition_comparison.json`,
`prior_failure_manifest.json`, and original bank job
records. Helpers use existing runtimes; no new package was installed. The existing
Python lacks psutil, so the observer uses Windows/.NET process counters instead.
Failed diagnostic attempts1/2/4 and their exact helpers/logs are retained: an
unmanaged review destination was refused before launch, an early metadata read
needed a pre-snapshot guard, and a Blender-specific helper import needed an explicit
module path. None changed production banks. The corrected helper import was tested
in an empty headless process before the successful image-policy run.

# PERF-02e: page buffers reused by size class; newest prefetches first (Units 0.1.77.6 / Preview 0.1.18.7)

Lead-directed (2026-11-27) after S1 run-20261127-163333 (PERF-02d installed 16:11, receipt `20261127-161116`; G0
run-20261127-162719 PASS 10/10): the Vanguard preview FAIL is gone and PERF-02 is down to one placement over 100 ms,
#42 Sentinel frame 146.1 ms (placement call 0.13 ms). Attribute it with the alloc/frame-phase rows (GC or not, who
filled the heap), count GCs in placement windows against PERF-02c, stage a fix if one is clear, otherwise propose an
acceptance.

Status: **staged, not installed**. Bundle `_work/perf02e-20261127/bundle` ([`new-files.json`](new-files.json)), six
rows, `replaces` = the installed PERF-02d set (Heraldry 0.1.7.2 stays):

| Plugin | Version | Branch / commit | Built on | DLL | Replaces |
|---|---|---|---|---|---|
| ByzantineUnits | 0.1.77.6 | `claude/units-01776-perf02e-20261127` `531e14a9` | 0.1.77.5 `cafbb68e` | `3597DEEE...` | `DC9174E8...` |
| ByzantinePreview | 0.1.18.7 | `claude/preview-01187-perf02e-20261127` `49c65051` | 0.1.18.6 `d70b11d6` | `5EE023CF...` | `A9ECD7B8...` |
| ByzantineCataphractTest | 0.1.1.6 | `claude/cataphract-01116-units-binding-20261127` `696897f8` | 0.1.1.5 `f613ade6` | `B69EB308...` | `01226D66...` |

## #42 Sentinel, 146.1 ms ([`attribution-163333.txt`](attribution-163333.txt), frame 7372)

| Part | ms | Source |
|---|---:|---|
| SetBodySprite hook, Byzantine share (26 paints) | 99.1 | `hook-covered` row |
| of which: page 21 colour + mask upload, synchronous | 29.0 | 2 `upload_call` rows |
| of which: Heraldry standing header/capture/upload, Units capture | 3.5 | art rows |
| of which: no art row, while a full collection ran | 66.6 | collection count moved in this frame (gen0/1/2 +1), heap after 1,018 MiB |
| Units driver-refresh | 10.5 | frame-phase row |
| engine and stock work outside our rows | 36.5 | remainder |

The Sentinel was already showing Byzantine art and needed page 21 (alert) 100.6 ms after placement, so the page was
uploaded in the paint (the in-game path never shows stock once art is shown). The frame before, the heap grew 32.8 MB
without a collection (`alloc-frame` 32,813,056 bytes): the two page-21 buffers the prefetch worker had just read. The
pump realized the older queued page 20 only at +145.9/+171.5 ms, after page 21 was already needed.

**Who fills the heap.** Our 1 MiB+ page files read during the 45 s of placements: 106 reads, 1,301 MiB (29 MiB/s).
25 of the 34 frames with 8 MiB+ heap growth sit within 100 ms of a 16 MiB page read. The 0.1.77.5 pool reused only
exact lengths, and this run read 20 different page sizes: replaying its read sequence, exact-length reuse served 6-13%
of reads.

**GCs in placement windows ([`gc-163333.txt`](gc-163333.txt); PERF-02c: `../0.1.77.5-perf02d/gc-153351.txt`).** Window
= placement start to the next placement start.

| | PERF-02c run-153351 | PERF-02d run-163333 |
|---|---:|---:|
| Collections during placements | 30 in 44 s | 26 in 45 s |
| Median interval during / after placements | 1.09 s / 2.36 s | 1.34 s / 2.61 s |
| Byzantine windows holding a collection | 26 of 39 | 21 of 39 |
| Stock windows holding a collection | 3 of 30 | 4 of 30 |
| Placement frames over 100 ms | 2 | 1 |

A stock placement window holds a collection about one time in eight, a Byzantine one more than one time in two: our
placements allocate 16-33 MB of page buffers right after the unit appears, which moves collections into our windows.
That part is ours, not the engine's.

## Fix

- **Page buffers by size class** (shared troop-dds loader): a page file takes the smallest free buffer at least its
  length; the pool records the file's own length per issued buffer (`DdsBufferPool.LogicalLength`), and the SHA-256,
  the header check and the upload use `[0, length)` only, so trailing bytes of an earlier page are never read. Up to
  six buffers are kept (the largest; at most about 100 MiB live, pointer-free arrays). Replay of the run-163333
  sequence: 82-92% of reads reuse a buffer, fresh page allocation 143-246 MiB instead of 1,301 MiB.
- **Newest prefetches first**: pages prefetched for a unit just armed or tagged go to the front of the realization
  queue (in their own order; ghost pages stay behind), so a new unit's next pages are realized before it needs them,
  as page 21 was not in #42.
- **`collector-mode` row** (Units, once at install): Unity's `GarbageCollector` mode, whether the incremental collector
  is on, its time slice, heap size. The game's `boot.config` carries `gc-max-time-slice=3`, which suggests the
  incremental collector is enabled [unverified until this row is logged]; with it on, a collection becomes blocking
  when allocation outruns the time-sliced marking, which large page buffers in bursts would cause.

Known cosmetic difference: ByzantineTeamHeraldry's `VerifiedDdsPage.ByteLength` (unchanged Heraldry code) reads the
array length, so a `capture` evidence row can show the reused buffer's length instead of the file's. Evidence only;
no check or identity uses it.

## Acceptance proposal

A full collection at a ~1 GB heap costs this machine 66-90 ms (#42 hook 66.6 ms; frames with a collection and no art
100-139 ms in this run, 118-122 ms in PERF-02c). Any frame that hosts one is at or over 100 ms, stock or Byzantine. A
hard "no frame over 100 ms" limit is therefore met only while no collection lands in a measured window. Proposal:

1. Keep the 100 ms limit for every frame that holds no collection.
2. A frame with a collection passes when (a) the frame minus that run's own collection cost (the median frame with a
   collection and no Byzantine rows) is under 100 ms, and (b) collections land in Byzantine windows no more often than
   twice the stock rate in the same run, same window definition (PERF-02d: 54% against 13%, fails (b)).
3. Backstop: no placement frame over 150 ms, collection or not.

If PERF-02e brings (b) within twice the stock rate and the remaining over-limit frames pass (a), PERF-02 can close at
that level: what remains is the runtime's collection pause, not our allocation timing.

## Checks

- [`first-use-checks`](../../../startup-art-20261012/first-use-checks/README.md): 38/38 PASS against the built DLLs,
  new: a smaller page reuses a larger free buffer, reports its own length, its bytes fill `[0, length)`, the trailing
  bytes are untouched, a foreign array reports its own length, a wrong hash is still refused in a reused buffer.
  Prefetch checks 24/24 PASS (byte comparisons over the logical length).
- Units and Preview built twice: byte-identical. ParityGate against 0.1.77.5 / 0.1.18.6: changes only in the loader
  (ReadCore, ReadVerified, Upload/UploadCore, LoadWithVerifiedBytes, DdsBufferPool incl. `Issued`, `LogicalLength`),
  DeferredArt (Prefetch, `EnqueueFirst`), `FramePhases.Install` and the version members. AbiCheck PASS x3 (pre-existing
  warnings only); the game's UnityEngine.CoreModule has the `GarbageCollector` members used.
- CataphractTest 0.1.1.6 accepts 0.1.77.1 to 0.1.77.6 under its 0.1.77 pin; binding checks 26/26 twice
  (`../../../cataphract-test/units-binding-0.1.77.1/checks-output-0.1.1.6*.txt`); lifecycle exit 0 x8
  (`lifecycle-regression-0.1.1.6.txt`). The pin finder lists only its own DLL as a Units dependent
  ([`dependency-pins.txt`](dependency-pins.txt)).

Not established: installation, G0/S1 with this bundle, the live collector mode, the live GC frequency and reuse rate.

# PERF-02e: page buffers reused by size class; newest prefetches first (Units 0.1.77.6 / Preview 0.1.18.7)

Lead-directed (2026-11-27) after S1 run-20261127-163333 (PERF-02d installed 16:11, receipt `20261127-161116`; G0
run-20261127-162719 PASS 10/10): the Vanguard preview FAIL is gone and PERF-02 is down to one placement over 100 ms,
#42 Sentinel frame 146.1 ms (placement call 0.13 ms). Attribute it with the alloc/frame-phase rows (GC or not, who
filled the heap), count GCs in placement windows against PERF-02c, stage a fix if one is clear, otherwise propose an
acceptance.

Status: **installed** 2026-11-27 17:25 (receipt `runtime/abi/receipts/20261127-172508.json`; G0 run-20261127-172552
PASS; S1 run-20261127-172740: PERF-02 not yet met, see "PERF-02e result" at the end). Bundle `_work/perf02e-20261127/bundle` ([`new-files.json`](new-files.json)), six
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

## PERF-02 acceptance (proposed here, accepted by the lead 2026-11-27)

1. Every Byzantine placement-window frame that holds no collection: at most 100 ms.
2. A window frame that holds a collection passes when (a) it is at most 100 ms after subtracting that run's own GC
   cost, and (b) collections land in Byzantine windows at most twice as often as in stock windows of the same run.
   **Amended by the lead 2026-11-27** after the collector-mode row of S1 run-20261127-172740 read `mode=Enabled
   incremental=true slice_ns=3000000`: (b) counts only collections in frames over 50 ms, the blocking ones the player
   feels; with incremental GC confirmed, a collection inside a frame under 50 ms costs the player nothing visible
   (14 of the 17 placement-phase collections of that run).
3. Backstop: no frame over 150 ms, collection or not: every Byzantine placement-window frame, and (lead amendment,
   2026-11-27) every other frame of the placement phase (stock windows and between windows) that holds any of our
   rows. A frame over 150 ms outside the Byzantine windows with none of our rows is reported, not counted.
   **Amended again by the lead 2026-12-03:** (3) counts a frame only when our rows are what push it over 150 ms (the
   frame minus our rows' time is under 150 ms) or our rows are at least half the frame; otherwise it is reported, not
   counted. It applies only outside the Byzantine windows: a Byzantine window frame over 150 ms fails (3) as before
   (lead, 2026-12-03; harness 0.1.26). Our rows' time is defined
   in `../0.1.77.9-engine-reads/README.md` and implemented in `gc_acceptance_dryrun.py` (run-20261203-165549: the stock
   tab click, 174.0 ms with our rows 6.3 ms, is reported).

**Correction to the proposal's rationale** (it said every frame hosting a collection reaches about 100 ms; the dry
run below shows otherwise): not every collection is expensive. In the 45 s of placements of
run-163333, 6 of the 25 GC rows fall in a frame over 50 ms (54.5-178.8 ms); the other 19 collections fit in frames
under 50 ms. The expensive ones sit on our 16-33 MB page-buffer bursts or our driver phases, except one GC-only frame
(89.2 ms, window 49). This matches an incremental collector that blocks only when allocation outruns it [unverified
until the collector-mode row is logged], and it is why (2b) measures collections per window-second.

### Exact definitions for the S1 check (handed to stress-harness)

Inputs are the BepInEx log events of source `Byzantine units`, read uncapped (not the capped window capture):

- **GC row:** `BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc=<emit> event=frame-phase stage=gc frame=<F>
  elapsed_ms=0 gen0=+a gen1=+b gen2=+c heap_bytes=<n>`. Match `stage=gc` exactly (`collector-mode` is a different
  stage). Written at Units' FrameBegin of Unity frame F whenever the collection counts moved since frame F-1, so the
  collections (c of them; all three counts move together on this runtime) ran during frame F-1: the harness interval
  whose `driver_interval` is F-1 (harness `frame` = F; harness frame numbers equal `Time.frameCount` in current runs,
  e.g. #42: GC row frame 7372, harness frame 7372, driver_interval 7371). The check should assert that equality or
  record `Time.frameCount` itself. Window of a GC row = the placement window open when it arrives (`LogCapture.Window`),
  i.e. its utc inside `[start_utc, start_utc + window_s]` of the placement summary.
- **Evidence present:** Units 0.1.77.6+ writes `stage=collector-mode` once at Awake (`mode=... incremental=...
  slice_ns=... heap_bytes=...`, or `unavailable=<exception>`). Units 0.1.77.4-0.1.77.5: any ByzantineUnits frame-phase
  row. Neither present (Units absent, older, or not loaded): the GC parts are INCOMPLETE with that reason, and every
  frame over 100 ms is judged by (1) alone; never PASS on missing evidence.
- **Our work in a frame:** frame-phase rows of ByzantineUnits/ByzantinePreview with stage `driver-panel`,
  `driver-refresh`, `driver-late`, `driver-menu`, `hook-covered`, `place-call`, `place-native`, and from Units 0.1.77.7
  `tab-click` (detail `tab=byzantine` or `tab=stock`) and `tab-native` (inside the Byzantine one), with `elapsed_ms` >= 2,
  assigned to their `frame` field, except `hook-covered`, which belongs to its `paint_frame`.
- **Run GC cost:** median of max(dt_ms, sw_ms) over harness long frames (over 50 ms, any window incl. -1) between the
  first window open and the last window close that hold a GC row and none of our work rows. None: (2a) is
  INCOMPLETE for each frame that needs it ("GC cost not measurable in this run").
- **(2b), as amended:** count only GC rows matched to a harness long-frame record (max(dt_ms, sw_ms) over 50 ms, the
  harness's own long-frame threshold), each in the window of that record (`window`). Byzantine rate = those
  collections (sum of gen2 deltas) in Byzantine windows / sum of their `window_s`; stock rate the same over stock
  windows, with the stock count floored at one collection (twice a zero rate is zero; the floor keeps one collection
  from failing a run on its own). Pass when Byzantine rate <= 2 x stock rate. Report both rates, the windows holding
  such a collection, and the all-collection rates for reference.
- **Placement phase:** from the first window open to the last window close (`start_utc` + `window_s`).
- **Our rows for (3) outside the Byzantine windows:** the work rows above; `alloc-frame` rows of ByzantineUnits
  (written at FrameBegin of frame F for heap growth during F-1, like the GC row, so assigned to F-1); and any
  `event=art-phase` row of a `Byzantine*` plugin whose `utc` (operation start) lies in the frame interval
  [frame_utc - max(dt_ms, sw_ms), frame_utc]. Art rows are Unity-thread operations: background prefetch reads write
  none (`ReadCore(..., evidence: false)`).
- **Verdict per Byzantine window frame over 100 ms:** over 150 ms -> FAIL (3); no matched GC -> FAIL (1); cost not
  measurable -> INCOMPLETE; frame minus cost over 100 -> FAIL (2a); (2b) failing -> FAIL (2b); else PASS (2). The
  placement call (`call_ms`) and the stock-baseline rules of the current check stay as they are.
- **Verdict per other placement-phase frame over 150 ms:** our rows in it and counted by (3) as amended -> FAIL (3),
  naming the rows; otherwise reported only (with our rows' time and the frame without them).

Reference implementation and test vectors (amended rule): [`gc_acceptance_dryrun.py`](gc_acceptance_dryrun.py) on
run-153351 ([`gc-acceptance-153351.txt`](gc-acceptance-153351.txt): #50 INCOMPLETE (2a), no GC-only frame; #67 FAIL
(1); (2b) 3 blocking collections in 23.5 s = 0.128/s vs floored 0.055/s, 2.31x, FAIL), run-163333
([`gc-acceptance-163333.txt`](gc-acceptance-163333.txt): GC cost 89.2 ms from one frame; #42 146.1 - 89.2 = 56.9 ms
passes (2a) and (3) but fails (2b), 0.213/s vs 0.055/s, 3.85x; frame
5641 between windows 29 and 30, 178.8 ms with a GC, 30.4 ms Units driver-refresh, 4.5 ms Preview driver-menu and
Units/Heraldry capture rows, FAIL (3)). PERF-02d therefore still FAILs under the accepted rule; PERF-02e targets (2b),
and frame 5641's page work is the same first-use upload path.

Pending: ByzantineTeamHeraldry `VerifiedDdsPage` logs the logical page length instead of the array length the next
time Heraldry is rebuilt (lead, 2026-11-27).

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

## PERF-02e result (S1 run-20261127-172740)

[`gc-acceptance-172740.txt`](gc-acceptance-172740.txt), [`attribution-172740.txt`](attribution-172740.txt). The new
row reads `mode=Enabled incremental=true slice_ns=3000000`: the incremental collector is on with 3 ms slices.

| Rule | Result | Detail |
|---|---|---|
| (1) | FAIL | #49 Cataphract 108.7 ms, no collection in that frame |
| (2a) | - | no window frame over 100 ms holds a collection; run GC cost 52.5 ms (one GC-only frame) |
| (2b) | PASS (amended) | blocking collections: Byzantine windows 2 in 23.5 s = 0.085/s, stock 0 in 18.1 s, floored 0.055/s: 1.54x. Before the amendment (all collections): 12 = 0.511/s vs 3 = 0.166/s, 3.07x (02d 5.13x) |
| (3) | FAIL | frame 5627, 243.1 ms between windows 29 and 30, with Preview rows (8.9 ms) |

**#49, frame 8420:** Units first-use step for Cataphract page0_m 26.2 ms (upload 23.1 ms); CataphractTest's own
synchronous first-use loads of four textures 59.1 ms (lance_rest_0 and mace_cheer_0 colour and mask: read 27.7, hash
20.5, upload 10.4 ms; the first pair inside Units' driver-refresh, which reaches CataphractTest through its
SetBodySprite hook [inferred from the timing], the second pair after it, outside our phases); about 22 ms engine. Without either upload set the frame stays under 100 ms (about 50 or 82
ms). Units cannot see CataphractTest's loads coming (they follow the pump step in the same frame). The fix is in
CataphractTest (Codex-owned): honour the shared one-first-use-upload-per-frame slot
(`ByzantineArt.FirstUseUploadFrame.v1`) and read and hash off the Unity thread.

**Collections:** 17 in the placement phase (26 in 02d); only 3 fall in frames over 50 ms (243.1 between windows,
55.9 in window 48 with 49.6 ms of Units driver-refresh, 52.5 GC-only in window 60). Heap spikes of 8 MiB or more in the
placement phase: 14 rows, 233 MiB (02d: 34, 610 MiB): the first Preview, Vanguard and Cataphract pages while the pools
are still empty or all buffers are in flight (5 rows, about 150 MiB), and nine 8 MiB spikes on CataphractTest's
unpooled 4 MiB pair reads (30 reads, 104 MiB).

**Frame 5627:** the S1 harness clicks the Byzantine editor tab (Units `EditorPanel.OnByzantineClick`, which calls the
native `hud.SetupNewBuildScreen(20)` and the page transition; not covered by a frame-phase row), the Mameluk voice test
plugin's probe runs in the same frame (two native unit creates and an exception), and a collection runs (heap 940
MiB). Our logged rows: Preview driver-menu 4.5 ms and hook-covered 4.4 ms. 02d's frame 5641 (178.8 ms) is the same
transition.

After the lead's decisions (2026-11-27): (2b) amended as above, now PASS on run-172740 ([`gc-acceptance-172740.txt`](
gc-acceptance-172740.txt)); #49 is CataphractTest's work and recorded as ISSUES CAT-PERF-01 for its owner (no change
to its loading code by Claude); frame 5627 gets tab-click rows in Units 0.1.77.7
([`../0.1.77.7-tabclick/README.md`](../0.1.77.7-tabclick/README.md)) and a stock-tab click baseline in S1. Left for
PERF-02: (1) #49 (CAT-PERF-01) and (3) frame 5627.

## PERF-02 met in automation (2026-11-28), pending the author's feel in play

Installed cohort: ByzantineUnits 0.1.77.7, ByzantinePreview 0.1.18.7, ByzantineCataphractTest 0.1.1.7,
ByzantineTeamHeraldry 0.1.7.2 (receipt `runtime/abi/receipts/20261127-174318.json`); S1 harness 0.1.23 judges the
accepted rule with both amendments.

| S1 run | Overall | PERF-02 | Worst Byzantine frame | (2b) blocking collections | Frames judged |
|---|---|---|---:|---|---|
| run-20261128-094538 | PASS, 0 FAIL | PASS | 62.7 ms | 1 in 23.5 s = 0.043/s vs floored stock 0.055/s, 0.77x | none |
| run-20261128-094844 | PASS, 0 FAIL | PASS | 66.0 ms | 1 in 23.5 s = 0.043/s vs floored stock 0.055/s, 0.77x | none |

Tab-click baseline (MEASURE, same pre-state): stock Bedouin tab 85.8 / 82.2 ms (the game's own handler, no tab-click
row of ours over 2 ms); first Byzantine open 13.7 / 18.0 ms (tab-click 3.1 / 3.9 ms); second Byzantine open 3.4 / 3.5
ms. The handler itself costs 3-4 ms, so most of frame 5627 of run-20261127-172740 (243.1 ms) lay outside it (that
frame also held a collection and the Mameluk voice probe).

Residuals:

- CAT-PERF-01 (Codex-owned): CataphractTest's synchronous first-use loads can still put a Cataphract window over
  100 ms when they meet a Units first-use upload in the same frame, as #49 in run-20261127-172740 (108.7 ms) showed;
  the two passing runs did not hit that coincidence.
- Optional follow-up: the first Byzantine tab open queues every editor ghost page at once; in 094844 the next 10
  frames peaked at 100.7 ms with a 31 MiB Units alloc-frame (48.5 ms in 094538). Spreading the tab-open ghost prefetch
  over frames would remove it. Not built.
- Pending since PERF-02e: ByzantineTeamHeraldry `VerifiedDdsPage` should log the logical page length at its next
  rebuild.

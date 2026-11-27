# ByzantineUnits 0.1.77.3 / ByzantinePreview 0.1.18.4: PERF-02b, first-use art pages over frames

Lead-directed (2026-11-27) after S1 run-20261127-141859 still failed PERF-02 with the 0.1.77.1/0.1.18.2 prefetch
installed: attribute every millisecond of the failing frames from the art-phase rows, fix the dominant part, give
an offline estimate, stage the next bundle, and say whether batch-mode S1 represents windowed play.

Status: **staged, not installed**. Bundle `_work/perf02b-20261127/bundle` ([`new-files.json`](new-files.json)),
six rows, `replaces` = the installed identity bundle (installed 14:43):

| Plugin | Version | Branch / commit | Built on | DLL | Replaces |
|---|---|---|---|---|---|
| ByzantineUnits | 0.1.77.3 | `claude/units-01773-perf02b-first-use-20261127` `a42568ad` | 0.1.77.2 `01775edf` | `28E13B34...` | `C1ECA5D8...` |
| ByzantinePreview | 0.1.18.4 | `claude/preview-01184-perf02b-first-use-20261127` `897e3210` | 0.1.18.3 `6c81fc5b` | `B7B062C2...` | `60AF9D20...` |
| ByzantineCataphractTest | 0.1.1.3 | `claude/cataphract-01113-units-binding-20261127` `d5d505bd` | 0.1.1.2 `4069f815` | `1701756F...` | `7E35F53A...` |

Each carries everything before it (prefetch, voice route, APIShared identities). Not carried forward: the Preview
0.1.19 and Units 0.1.78/0.1.79 candidates.

## Attribution (S1 run-20261127-141859, [`attribution-141859.txt`](attribution-141859.txt))

The plugins' art-phase rows carry their start time and duration; [`attribute.py`](attribute.py) sums every row's
self time (minus logged children) inside each harness frame counter. Frames over 100 ms in the placement windows:

| Window | Frame ms | 16 MiB uploads (n, ms) | Unity-thread read+hash ms | Heraldry ms | Rest ms |
|---|---:|---:|---:|---:|---:|
| #42 Sentinel | 182.3 | 4, 125.1 | 0.0 | 13.3 | 43.8 |
| #50 Cataphract | 148.8 | 4, 32.9 | 98.5 | 1.6 | 15.9 |
| #48 Cataphract | 138.0 | 4, 28.6 | 78.4 | 1.2 | 29.8 |
| #30 Vanguard | 129.6 | 2, 49.4 | 39.7 | 8.6 | 31.8 |
| #66 Hoplite | 125.4 | 4, 25.4 | 41.5 | 14.4 | 44.1 |
| #34 Vanguard | 118.9 | 2, 43.5 | 0.0 | 13.0 | 62.3 |
| #63 Border Rider | 101.9 | 4, 22.2 | 33.4 | 2.7 | 43.5 |

- **Uploads** (`Texture2D` + `LoadRawTextureData` + `Apply` of one 16 MiB BC7 page or mask, 6 to 45 ms each) are in
  every failing frame: one to two page pairs realized in a single frame. Sprite creation (about 0.015 ms per sprite)
  and the seven materials per page (under 0.1 ms) are negligible.
- **Unity-thread read+hash** remained wherever the first draw followed the arm or placement within a frame
  ([`windows-141859.txt`](windows-141859.txt): realization starts 0 to 30 ms after the call, the editor cursor at
  arm even earlier): the prefetch request had not started, so `TryTake` withdrew it and the colour file was read and
  hashed on the Unity thread (26 to 72 ms). Pages whose bytes were ready show 0.
- **Heraldry**: ByzantineTeamHeraldry's standing preview (`header-read`, 5 to 10 ms per file) runs when our sprite
  is first applied.
- **Rest**: the frame's own work before our first row and unlogged gaps (up to 82 ms before our first row in the
  later run-20261127-144633, cause not logged).

## Fix

`runtime/startup-art-20261012/FirstUseBudget.cs` (new, pure .NET) and `DeferredArt.cs`, compiled into both plugins;
`DdsTexture.PrefetchState` (troop-dds loader):

- A unit or editor cursor that has **not shown Byzantine art yet** asks `DeferredArt.TryReady(frame)` first. If the
  page is not realized, it is queued, its files are (re)requested from the prefetch workers, and the paint keeps the
  native frame; the plugin driver repaints it when ready. The Unity thread never reads or hashes a first-use file.
- At most **one first-use texture upload per Unity frame**, process-wide: an AppDomain slot shared by Units and
  Preview (each compiles its own copy). Colour in one frame, mask and the seven materials in a later one.
- Pages prefetched on arm/tag are realized the same way by `DeferredArt.Pump()` (driver, once per frame), so a
  Garrison recruit's pages are normally ready before its transformation.
- Units **already showing Byzantine art** keep the synchronous path (no held or stock frames mid-animation); a
  synchronous realization uses the frame's slot. After 45 frames a waiting page is realized synchronously as before.
- `[Performance] FirstUseArtBudget = false` (both plugins) restores 0.1.77.2 / 0.1.18.3 behaviour.

**Visible change for review:** the first time a page is needed by a unit or the cursor that has no Byzantine art on
screen yet, the carrier's stock frame shows for a few frames (estimate below). Pages stay resident afterwards.

## Offline estimate ([`estimate.py`](estimate.py), [`estimate-output.txt`](estimate-output.txt), [`estimate-output-144633.txt`](estimate-output-144633.txt))

Each slow frame is cut into its measured segments (game work before our first row, each page's colour step and
mask step, the work after); under PERF-02b each colour or mask step lands in its own frame (minus read/hash, which
move to the workers) next to that frame's own work.

| Run | Today worst | Estimated worst | Windows still estimated over 100 ms | Stock frames per new page |
|---|---:|---:|---|---|
| run-20261127-141859 | 182.3 | 92.8 (#34 Vanguard) | none | 2 to 6 at S1's frame rate |
| run-20261127-144633 | 186.1 | 104.4 (#34 Vanguard) | #30 102.1, #34 104.4, #38 100.2 | 2 to 6 |

The residual over-limit estimates are not art realization: 69 to 82 ms of unlogged time before our first row
(#30, #38) and ByzantineTeamHeraldry standing header reads at first apply (73.6 ms in run-144633 #35). Those are
the next parts to address (Heraldry header reads off the Unity thread; the unlogged gaps need attribution, possibly
GC from 16 MiB allocations [unverified]). Estimates, not live frames.

## Batch-mode S1 versus windowed play

S1 runs `-batchmode` with single-threaded rendering (`GfxDevice: creating device client; threaded=0`); G0 is
windowed with a render thread (`threaded=1`). The Unity-thread cost of a 16 MiB upload is about the same: G0
run-20261127-141408 median 10.2 ms (n = 6, 5.6 to 14.1) against S1 median 9.6 ms (n = 68, 5.9 to 41.0); the
read/hash part is CPU work and the same in both. So S1 represents windowed play for the Unity-thread share; it does
not show the render thread's own upload time or present waits. To measure windowed, run the S1 placement plan in a
windowed launch like G0's (`GraphicsStartup`, private desktop): the same art-phase rows and frame counters then
attribute windowed frames, including any wait on the render thread.

## Checks

- [`runtime/startup-art-20261012/first-use-checks`](../../../startup-art-20261012/first-use-checks/README.md):
  27/27 PASS: every `Decide` case, the frame slot inside one assembly and across the two real built DLLs,
  `PrefetchState` on the real loader with real installed pages (absent, pending, ready, taken, failed), and a frame
  replay with never more than one first-use upload per frame.
- Existing `prefetch-checks` 24/24 PASS on the changed loader.
- Each DLL built twice: byte-identical. ParityGate against 0.1.77.2 / 0.1.18.3: changes only in DeferredArt (new
  pump members, EnsureFrame, Prefetch, DisposePage), `DdsTexture.PrefetchState`/`DdsPrefetch.State`, the two
  hooks, their Refresh, and the plugins' config/version. AbiCheck PASS for all three (pre-existing warnings only).
- CataphractTest 0.1.1.3: binding checks 26/26 with 0.1.77.3 plus 0.1.77.2 or 0.1.77.1 accepted; the check now
  compares `UnitSprites/Binding` by the two fields the bridge reads (Units added `ArtShown` there); lifecycle exit 0.
- `find_dependency_pins.py`: only CataphractTest's DLL pins the replaced Units hash ([`dependency-pins.txt`](dependency-pins.txt)).

Not established: installation, G0/S1 with this bundle, live frame times, how the stock frames look in play.

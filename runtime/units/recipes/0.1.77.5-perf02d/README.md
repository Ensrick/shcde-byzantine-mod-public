# PERF-02d: editor preview never stock; page buffers reused (Units 0.1.77.5 / Preview 0.1.18.6)

Lead-directed (2026-11-27) after S1 run-20261127-153351 (PERF-02b+c installed 15:28): PERF-02 down to two
placements over 100 ms (#50 Cataphract 132.6 ms, #67 Hoplite 111.4 ms) from 7-9 (worst 186), but a new functional
FAIL, "S1 editor placement preview (#2)": the Vanguard placement-preview pixie showed the stock Skirmisher frame in 4
of 9 samples. Fix the preview (never stock), cover the two windows from the frame-phase rows, stage one bundle with
the CataphractTest re-binding.

Status: **installed** 2026-11-27 16:11 (receipt `runtime/abi/receipts/20261127-161116.json`; G0 run-20261127-162719
PASS 10/10, S1 run-20261127-163333 one window over 100 ms, see `../0.1.77.6-perf02e/README.md`). Bundle `_work/perf02d-20261127/bundle` ([`new-files.json`](new-files.json)), six
rows, `replaces` = the installed PERF-02c set (Heraldry 0.1.7.2 stays):

| Plugin | Version | Branch / commit | Built on | DLL | Replaces |
|---|---|---|---|---|---|
| ByzantineUnits | 0.1.77.5 | `claude/units-01775-perf02d-20261127` `cafbb68e` | 0.1.77.4 `2b266fc9` | `DC9174E8...` | `42FE5134...` |
| ByzantinePreview | 0.1.18.6 | `claude/preview-01186-perf02d-20261127` `d70b11d6` | 0.1.18.5 `9f9da025` | `A9ECD7B8...` | `84422C6C...` |
| ByzantineCataphractTest | 0.1.1.5 | `claude/cataphract-01115-units-binding-20261127` `f613ade6` | 0.1.1.4 `ebb72a5d` | `01226D66...` | `28907BEF...` |

## (1) Editor preview: cause and fix

PERF-02b deferred every renderer that had not shown Byzantine art yet, the editor cursor and the placement-preview
pixie included; the pump then needed several frames, so the S1 preview sampler saw the stock frame. Now:

- The cursor and the pixie (`ghost` in both hooks) **never defer**. A ghost page that is not realized yet is realized
  synchronously in its first paint, exactly as before PERF-02b.
- So that this rarely happens: when the Byzantine editor tab opens (EditorPanel.Update, false -> true), every Units
  variant's ghost frame (`EditorGhostFrame.IdleSlot` of its default bank) is queued with the new
  `DeferredArt.PrefetchFrame` for realization over the next frames (one upload per frame); when Preview's editor menu
  opens, its Hoplite and Border Rider ghost pages are queued the same way.
- Placed units keep the PERF-02b path; the in-game unit path is unchanged.

## (2) The two remaining windows, from the frame-phase rows

[`attribution-153351.txt`](attribution-153351.txt) (gap report at the end):

| Window | Frame ms | Not covered by art rows | Our frame-phase rows inside | GC |
|---|---:|---:|---|---|
| #50 Cataphract | 132.6 | 109.9 | Units driver-refresh 53.3 (pump upload 20.8 ms logged inside), hook-covered 37.3 (34 paints) | full collection, heap 943 MiB |
| #67 Hoplite | 111.4 | 111.2 | Preview driver-refresh 92.6 (only 13 ms of art rows inside) | full collection, heap 891 MiB |

Every remaining over-limit frame sits on a full collection (Mono's Boehm collector: gen0/1/2 counts move together):
frames with a collection and no art at all took 118-122 ms (frames 15 and 5623), so one collection costs about 85-90
ms at this heap size. [`gc-153351.txt`](gc-153351.txt): 30 collections in the 44 s of placements (median interval 1.09
s) against a 2.36 s median afterwards, with 0-11 (typically 2-7) freshly allocated 16 MiB-class page buffers between
consecutive collections.

**Fix:** the shared troop-dds loader reuses page buffers of 1 MiB or more (`DdsBufferPool`, at most four kept). A
buffer goes back only when its last reader is done: after Unity copied it (`DdsTexture.Upload`, the callback
ByzantineTeamHeraldry's VerifiedDdsPage calls after dropping its own reference), when its read or hash failed, or when
an untaken prefetch expired. `LoadWithVerifiedBytes` callers keep their bytes (never pooled). Arrays the pool did not
issue are ignored. Page sizes vary (12.8 to 16.7 MiB), so exact-length reuse applies to part of them: replaying the
S1 read sequence, the pool reuses 45-56% of the page buffers and cuts our fresh page allocation from 1,292 to about
570-730 MiB per S1.

**Remaining risk, measured next:** the other allocations between collections are not ours to see yet. Frame-phase
rows now carry `alloc_bytes` (heap growth during each driver phase and placement call, `gc` when a collection ran
inside), and Units writes `alloc-frame` rows when the heap grew 8 MiB or more between two frames without a collection.
The next S1 shows whether our phases or something else fill the heap, and how often a collection still lands in a
window.

## Checks

- [`runtime/startup-art-20261012/first-use-checks`](../../../startup-art-20261012/first-use-checks/README.md):
  33/33 PASS against the new built DLLs, including the pool: reuse for the same length, a double return handed out
  once, foreign and small arrays ignored, at most four kept, and a refused read returning its buffer so the next
  verified read reuses it with the file's exact bytes. Existing prefetch checks 24/24 PASS on the changed loader.
- Units and Preview built twice: byte-identical. ParityGate against 0.1.77.4 / 0.1.18.5: changes only in
  DeferredArt.PrefetchFrame, the loader (ReadCore, Upload/UploadCore, LoadWithVerifiedBytes, Expire, DdsBufferPool),
  FramePhases, the two hooks, EditorPanel.Update, PrepareEditorGhosts and the Preview driver lambda. AbiCheck PASS
  (pre-existing warnings only).
- CataphractTest 0.1.1.5 accepts 0.1.77.1 to 0.1.77.5 under its 0.1.77 pin; binding checks 26/26 twice (with 0.1.77.4
  and 0.1.77.1); lifecycle exit 0. The pin finder lists only its own DLL as a Units dependent.

Not established: installation, G0/S1 with this bundle, the preview check in a live run, live GC frequency.

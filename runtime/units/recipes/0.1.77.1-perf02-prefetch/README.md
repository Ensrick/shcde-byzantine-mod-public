# Units 0.1.77.1 + Preview 0.1.18.2: PERF-02 first-use page prefetch (staged 2026-11-27, not installed)

State: PROPOSED, one bundle for both plugins staged for the lead's install and S1 rerun. Design approved by the
lead on 2026-11-27. Owner of the change: Claude (startup-perf agent). Canonical `runtime/units`,
`runtime/preview` and the shared loader folders on main are untouched; the uninstalled Units 0.1.78/0.1.79 and
Preview 0.1.19 candidates must carry this change forward.

## Why

S1 run-20261127-130606 failed PERF-02: seven Byzantine placements had one frame over 100 ms. Each first use of an
art page read 16 MiB, checked its SHA-256 and uploaded it, colour and mask, on the Unity thread (about 20 ms read,
20 ms hash and 20-35 ms upload per page pair, from the run's art-phase rows inside each stall frame):

| S1 window | Frame | Pages in the frame | Unity-thread read+hash in it |
|---|---:|---|---:|
| #30 Vanguard | 125 ms | 1 pair | 40 ms |
| #42 Sentinel | 151 ms | pages 2 + 21 | 82 ms |
| #48 Cataphract | 103 ms | page 0 + CataphractTest lance pair | 33 ms (+ 33 ms CataphractTest, not ours) |
| #49 Cataphract | 127 ms | 2 pairs | 69 ms |
| #63 Border Rider | 126 ms | coat + top | 60 ms |
| #64 Border Rider | 106 ms | 1 pair | 69 ms |
| #68 Hoplite | 144 ms | body + alert + rest | 95 ms |

## Change

Shared loader, identical in both plugins:

- `runtime/troop-dds-20261012/loader/DdsTexture.cs`: `DdsPrefetch`, a bounded background verify store (two
  below-normal threads, at most six files plus two urgent, untaken results expire after 30 s). Its threads run the
  same read-and-verify body (`ReadCore`) with no evidence rows. `ReadVerified` takes a finished result for the
  identical path, manifest hash and size, waits for a started one, and withdraws an unstarted one to read it
  itself; a miss or a background failure reads exactly as before. The upload therefore still receives exactly the
  bytes that were hashed. A taken result is logged as a `prefetch-take` art-phase row.
- `runtime/startup-art-20261012/DeferredArt.cs`: pages indexed by loader directory and page number (own lock,
  never held during Unity work); `Prefetch(context, pages)` callable from any thread; on a miss the mask is queued
  urgently so it is verified while the colour is read.

Triggers:

- Units: an editor button arming a variant (its base bank), and a unit being tagged by placement or a paid
  reservation (its own bank; a Vanguard also queues the shield bank its owner's bags deal next, peeked without
  dealing or shuffling). First-use pages from S1: Sentinel 2, 21, 20; Fire Siphoner 1, 0; Cataphract 0, 2, 1;
  Vanguard, Icon Bearer and Varangian 0.
- Preview: a Hoplite or Border Rider button arming (default appearance; Bay coat and the shared top layer) and a
  unit being tagged (its appearance's body, alert and rest page 0; its coat's page 0 and the top layer).

Unchanged: art, pixels, rectangles, pivots, materials, identities, bags, saves, stats, voices, every integrity
refusal and its message.

## Source and build

| Plugin | Branch | Commit | Base | DLL | Replaces |
|---|---|---|---|---|---|
| ByzantineUnits 0.1.77.1 | `claude/units-01771-perf02-prefetch-20261127` | `bcd53564b5bf` | installed 0.1.77 `b9413082` | `9B16AF35...` | `442AE56E...` |
| ByzantinePreview 0.1.18.2 | `claude/preview-01182-perf02-prefetch-20261127` | `0f52e3e4ee4d` | installed 0.1.18.1 `0cb3051d` | `65256C0B...` | `5B0434A5...` |

Each built twice with `tools/abi/build_plugin_from_commit.py` (SDK 9.0.311; Units `--with` shared, startup-art,
startup-hash, troop-dds, fire-siphoner-flame and the installed Heraldry reference; Preview as for 0.1.18.1 with
the same page index `e9a8e791` and Heraldry inputs): byte-identical. Control: unchanged 0.1.77 rebuilt the same
way differs from the installed DLL only by the SHCDESE reference. ParityGate against the baselines: changes only
in DeferredArt (Create, EnsureFrame, new members), DdsTexture (ReadVerified, ReadCore, Prefetch, DdsPrefetch),
Units UnitPlacement (Arm, the tag callback, TryTagPaidReservation, PeekVanguardBank), UnitSprites (Install,
prefetch members), the two Vanguard bag states (TryPeekNext) and the versions; Preview SpriteSwap (Install,
prefetch members), Hoplite/Border Rider placement (Arm, tag callbacks, paid reservation), HopliteAppearanceArt.All
and the version. Read-only AbiCheck against SE 2.14.6: both OK; warnings are the pre-existing shared native sites.

Bundle: `_work/perf02-20261127/bundle/` (`new-files.json`, 4 rows with `replaces`; copy here).

## Offline evidence (`prefetch-checks-output.txt`)

`runtime/troop-dds-20261012/loader/prefetch-checks` on both branches (the actual DdsTexture, DdsHeader and
FastHash against real installed pages): 24 checks PASS. ESTIMATE on this desktop CLR with a warm cache, Unity-
thread read+hash per S1 case: today 27-58 ms, prefetched take 0.02-0.03 ms, a miss with the mask in parallel
16-37 ms.

Estimated S1 frames (observed frame minus that frame's Unity-thread read+hash, upload kept):

| Window | Now | Prefetched | Miss with parallel mask (about 40 % of read+hash saved) | Lead time in S1 |
|---|---:|---:|---:|---|
| #30 Vanguard | 125 | ~85 | ~110 | own bank only at tag time (first Vanguard): partial |
| #42 Sentinel | 151 | ~69 | ~118 | single bank, from arming: full |
| #48 Cataphract | 103 | ~70 | ~90 | base bank from arming; another coat at tag time |
| #49 Cataphract | 127 | ~58 | ~100 | as #48 |
| #63 Border Rider | 126 | ~66 | ~102 | Bay and top from arming; other coats at tag time |
| #64 Border Rider | 106 | ~37 | ~78 | as #63 |
| #68 Hoplite | 144 | ~49 | ~106 | appearance known at tag time: partial |

The windows that depend on tag-time prefetch have only the time between the placement call and the first draw;
the next S1's `prefetch-take` rows show how much was hidden. Not covered offline: DeferredArt's index and the
arm/tag triggers in game, Mono timing, GPU upload.

## Bundle 2 (2026-11-27): with CataphractTest 0.1.1.1

The first bundle installed cleanly but G0 run-20261127-134657 failed: CataphractTest 0.1.1 pins the exact Units
0.1.77 hash and refused 0.1.77.1. The replacement bundle `_work/perf02-20261127/bundle-combined` carries the same
Units and Preview rows plus CataphractTest 0.1.1.1 (DLL `B2E48C96...` replaces `E50623DF...`), requalified in
`runtime/cataphract-test/units-binding-0.1.77.1/`. `tools/abi/find_dependency_pins.py` finds no other installed
file pinning the Units or Preview hashes.

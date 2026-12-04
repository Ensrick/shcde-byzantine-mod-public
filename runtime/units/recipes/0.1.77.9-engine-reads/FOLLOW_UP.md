# Engine reads: results, remaining Preview waits, and the already-drawn-unit decision

The engine-reads bundle was installed 2026-12-03 17:17 (receipt `runtime/abi/receipts/20261203-171738.json`). G0
run-20261203-171841 PASS 10/10.

| S1 | Result | Worst Byzantine frame | engine-wait | engine-hold |
|---|---|---:|---|---|
| warm run-20261203-172042 | OVERALL PASS 107/0 | 5.9 ms | 338.9 ms in 142 frames, all Preview (was 2,155 ms) | 81.9 ms (Units 75.5) |
| read delay 50 ms, run-20261203-172407 | FAIL: #38 Vanguard 137.0 ms, rule (1), no GC | - | 461.2 ms (Preview 459.1) | - |

In the warm run the stock tab click took 77.7 ms, with no rows of ours. In the read-delay run both plugins
acknowledged the delay (`event=read-delay delay_ms=50 gate=on`).

## 1. #38 Vanguard, 137.0 ms (run-20261203-172407, frame 7921)

As expected, this is the synchronous new-page path for an already-drawn unit, twice in one frame:
- **Rows:** two `hook-slow` paints of two Vanguards already showing Byzantine art: 66.0 and 64.9 ms, `draw_ms`
  65.8 / 62.2. Each was realizing its shield variant's page1 (alert idle, 5,243,028 bytes) on the Unity thread.
- **Per paint:** colour read 51.1 / 51.5 ms (the 50 ms delay plus 1 ms), hash 3.3 / 2.8 ms, uploads 2.4 + 1.9 /
  1.8 + 1.8 ms.
- **Masks:** both came from the background prefetch (`prefetch-take`). Only the colour files were read on the Unity
  thread: they were never requested beforehand.
- **Why page1 was not prefetched:** Vanguard's first-use list is page 0 only
  (`UnitSprites.firstUsePages["byzantine:vanguard"] = { 0 }`).
- **The same page dominated the real cold run:** four of the five Unity-thread page reads in run-20261203-155841 were
  Vanguard shield page1.

**Possible fix (not built; it changes Units, so CataphractTest would need its re-binding):** list page1 for Vanguard
(`{ 0, 1 }`). A placed or tagged Vanguard would then read its shield variant's alert page in the background, about
2 x 5.2 MB per Vanguard. This is no visual change. It would have removed both reads of #38 and four of the five cold
reads.

## 2. The remaining Preview waits

Warm run-20261203-172042:
- **When:** 136 of the 142 engine-wait rows (325 of 339 ms) come after the Byzantine placements, from the first
  Hoplite placement on, while Hoplites and Border Riders stay on the map. Only 6 rows (14 ms) fall in the placement
  phase.
- **How:** each row is one short wait of about 2 ms (max 11.0 ms) among 30-33 lock uses per frame, 2-4 of which were
  served from the cache.

By code, these Preview reads still took EngineInterface.threadLock directly on the Unity thread each frame:
- **Lord tag read:** `LordAppearanceRoute.TryRead`, called from every Lord paint, refresh and interpolation in
  SpriteSwap.
- **Hoplite combat playback slot:** `HopliteCombatRuntime.TryPlayback`, called from the Hoplite paint.

The voice and reservation checks (`IsLocalVoiceIdentity`, `IsTaggedLocalReservation`) also take the lock on the Unity
thread, but only while a voice line or Garrison recruit is pending. The other lock users run on the engine thread
(unit create/delete hooks, the PikemanUpdate detour, save handlers), or already use TryEnter (the ladder route).

**Staged (not installed):** ByzantinePreview 0.1.18.11, bundle `_work/engine-reads2-20261203/bundle`, two rows,
`replaces` = the installed 0.1.18.10 `0232C311...`:
- branch `claude/preview-011811-engine-reads-20261203` `693de15f` on 0.1.18.10 `7c3cde96`;
- DLL `89E86DFF...`.

What it changes:
- the Lord tag read and the combat playback slot go through `TryReadCached` / `TryPlaybackCached`, like the 0.1.18.10
  wrappers; the originals are unchanged;
- engine-wait rows name the method of the frame's longest single wait (`max_wait_site=`), so the next S1 shows any
  remainder by name.

`max_wait_site` lives in the shared FramePhases; ByzantineUnits picks it up at its next build. Units is unchanged in
this bundle, so CataphractTest needs no re-binding.

Checks:
- two builds identical; AbiCheck PASS;
- ParityGate against the installed 0.1.18.10: the new wrappers and caches, their call sites, and every EngineScope
  caller (each now passes its method name as a compile-time string), plus the version members;
- engine-read-checks 14/14 (new: the longest wait names its method);
- first-use 43/43 with Units 0.1.77.9;
- spear-audio-checks PASS, on 65c587aa, whose spear sources are identical to 693de15f.

## 3. Already-drawn unit needing a new page: decision for the author

**Today.** A unit already showing Byzantine art that switches to an action on a page not yet loaded loads it
synchronously in that paint: read, hash and upload colour and mask. The whole game pauses for that time, and the unit
never shows stock art. (A unit that has not shown Byzantine art yet keeps its stock frame for a few frames instead;
that path already waits for background reads.)

**Option: hold the last frame.** The unit keeps its last drawn Byzantine frame (its pose pauses) until the page is
ready. The page is read in the background, then uploaded one texture per frame (colour, then mask), sharing the
one-upload-per-frame budget with every other first-use page. The rest of the game keeps moving.

Measured costs for a 5.2 MB page (Vanguard page1) from the S1 rows, with 16 MiB pages roughly three times larger:
- Unity-thread read: warm 1.4-5.5 ms, cold NVMe 9.9-17.1 ms, 50 ms delay 51 ms.
- Hash: about 3 ms.
- Upload: about 2 ms per texture (16 MiB: about 10 ms, 20-36 ms seen cold).

Slow-disk figures assume about 100-150 MB/s with a 10 ms seek. They are an estimate; this machine only has NVMe.
"Frames" are at 60 fps (16.7 ms):

| Disk | Today: the whole game pauses (per unit, in one frame) | Hold: this unit's pose pauses |
|---|---|---|
| Page already prefetched | 4-6 ms (uploads only) | 2 frames (about 33 ms) |
| NVMe, warm cache | about 9-13 ms: not visible | about 3 frames (about 50 ms) |
| NVMe, cold cache | about 17-24 ms: barely visible | 3-4 frames (50-67 ms) |
| 50 ms per read (the S1 delay test) | about 65 ms; two units at once gave 137 ms | 4-5 frames (70-85 ms) |
| Slow hard disk (estimate) | about 55-75 ms (5 MB) to 150-210 ms (16 MiB) | 5-13 frames (85-215 ms) |

What the player would notice:
- **Fast NVMe:** today's cost is invisible. Holding would add a short pose freeze (2-4 frames) where none is seen now,
  so it is no better there.
- **Slow disks, or many units changing action at once:** holding removes the whole-game hitch. The cost is that the
  affected units visibly pause in their previous pose. With N pages waiting, the last one waits about 2N frames.
- **Very short actions:** a hold can skip the first frames of a short action, such as a quick attack swing.

**Recommendation:**
1. Keep the default synchronous.
2. First make the path rarer without any visual change, by prefetching the pages an already-drawn unit is likely to
   need next: Vanguard page1 above.
3. Offer the hold as an opt-in setting (`[Performance] HoldFrameForNewPage`, default off) only if the author wants to
   try it, for example on a slow disk. Not built.

**Second measured case, #42 (2026-12-03, read-delay S1 run-20261203-181405, Units 0.1.77.10):** Sentinel frame 8364,
121.3 ms. The Sentinel was placed at frame ~8359 and drew its first frame at 8362; at 8364 the drawn unit needed alert
page 21. That page is already in Sentinel's first-use set (`{2, 21, 20}`) and was queued at placement, but under the
50 ms per-file stress delay its read was still in flight about 25 ms later, so the Unity thread waited for it
(prefetch-wait 51.4 ms) and then uploaded two textures (54.4 ms). More prefetching cannot remove this case; only the
hold would. On this NVMe nothing waits. Lead decision: record as evidence, no change (Units 0.1.77.11 has none).

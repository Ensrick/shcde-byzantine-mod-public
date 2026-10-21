<!-- byzantine-defect: PERF-02 -->
## Report

**CRITICAL (author, 2026-10-12).** "Placing certain units such as the Vanguard causes a massive freeze and delay that
lasts for a couple seconds. In a game where you may produce hundreds of a type of unit, this is unacceptable."

## Evidence (author session 2026-10-12 19:06-19:11 CDT, Units 0.1.71)

Preserved: `_work/critical-20261012/evidence-1906/` (LogOutput.log sha256 215198668d55..., Player.log 318a2be1...).
Installed ByzantineUnits.dll sha256 178aedb3bfcd... (receipt runtime/startup-hash-20261012/INSTALL.json); version
strings in info.json and the log disagree, so cite the hash.

- Vanguard: the first 7 placements (units 8-14, player 1) were each followed by a main-thread realization of a different
  shield bank's page 0: 832, 910, 840, 840, 834, 874, 869 ms (LogOutput lines 1340-1499), 5,999 ms total. Six page 1
  realizations (251-334 ms, 1,681 ms total) followed on first movement.
- Fire Siphoner: page 1 (514 ms) on first placement, page 0 (711 ms) after the 7th.
- Realization notices stop after 16 (DeferredArt.cs `readyNotices++ >= 16`), so later stalls are unlogged. The Icon
  Bearer heartbeat (fires once 10 s have passed, main thread) shows a further gap of at least 0.587 s at 19:10:47.9,
  after the cap.

## Second author session (2026-10-12 20:43-21:33 CDT, same installed bytes)

Preserved: `_work/critical-20261012/evidence-2043/` (LogOutput.log sha256 0ADBC14B..., Player.log C72A940D...; clean
quit 21:33:37, no game crash dump). Units 178aedb3 and Preview 4f4908f8 unchanged since the 19:06 session. Editor
placements logged: Varangian 67, Fire Siphoner 20, Vanguard 16, Sentinel 7, Icon Bearer 2, plus Hoplites (Preview).

| Art realized on the main thread (log line) | elapsed_ms | Total |
|---|---|---|
| Vanguard page 0, 6 shield banks (1492-1577) | 1463, 1330, 1417, 1394, 1600, 1392 | 8,596 |
| Vanguard page 1, 3 banks (1596-1609) | 384, 358, 326 | 1,068 |
| Sentinel pages 2, 21, 1, 0, 18, 17 (1655-1676) | 890, 878, 794, 816, 839, 799 | 5,016 |
| Icon Bearer page 0 (1181) | 748 | 748 |
| Hoplite (Preview) body page 0, 6 banks (1850-1901) | 1274, 1238, 1109, 1327, 1399, 1367 | 7,714 |
| Hoplite alert/rest/run pages (1852-1916) | 93-167 each | - |

- Each Vanguard page 0 took 1.33-1.60 s here against 0.83-0.91 s at 19:06 on the same bytes; the cause of the
  difference is not established.
- PERF-02 is not Vanguard-only: Sentinel, Icon Bearer and Preview's Hoplite stall the same way.
- Both notice caps were hit (Units and Preview each stop after 16, `reads=32`), so later realizations are unlogged.
- Decoded art kept resident, as each plugin estimates it after its 16 logged pages: Units 1,845,493,760 bytes, Preview
  957,087,744 bytes. A Vanguard page 0 adds about 131.6 MB.
- Diagnostic gaps: the label leaves out the bank (all Vanguard shield banks log as `Vanguard_body_skirmisher_page0`),
  realization lines carry no timestamp, and there is no per-stage split.

## Mechanism (from installed code)

Units 0.1.70 (installed 2026-10-12 14:01, PERF-01 startup fix, commit 2acfd54b "Defer troop artwork allocation until
first use") moved all troop art decoding from startup to first use. `DeferredArt.EnsureFrame` reads, hashes and
`LoadImage`-decodes the colour and mask PNGs (20-21 MB per Vanguard page 0) on the main thread, then creates materials.
The Vanguard has 18 shield banks (R138, installed 2026-10-10) chosen per placement from a shuffled per-player bag, so
successive placements hit unloaded banks. Pages are kept for the session. Before 0.1.70, all 520 PNG references were
decoded at startup (PERF-01's 3-minute launch).

Leads, not established: TeamHeraldry hashes each texture twice more (managed SHA-256); GPU upload on the render
thread is outside the stopwatch; first throw/death loads the 6-page legacy base bank; GC from 15-21 MB allocations.
The BC7/DDS work (runtime/troop-dds-20261012) is not installed and keeps load-on-first-use.

### 2026-10-13 offline cost split (read/hash only)

`runtime/perf-02/ReadHashProbe.csproj` verified all 18 **installed** Vanguard
shield-bank page-zero colour/mask pairs against their manifest SHA-256 hashes.
The .NET 9 host ran one warmup and two measured passes (54 paired samples).
Across the 36 measured pairs, median read was 21.36 ms, median verification
18.30 ms, median combined 41.41 ms; the largest combined sample was 67.79 ms.
All source hashes matched. Raw receipt:
`_work/perf-02-read-hash-20261013.json` SHA-256
`4A7B8783A1D6C6EEB74F1DC146C3B032FE79C2F14E7B2CCA6167EEE1F8938174`.

This is a **different runtime and cache state** from the game's Mono/Unity
session. It is not a measured component of the 1.33–1.60 s live total and is not
proof of how much time `Texture2D.LoadImage`, heraldry capture, material/sprite
creation, or GPU upload takes. It does establish a repeatable exact-asset
read/hash baseline for rejecting a fix that only reduces those two stages.
Production per-stage timing and live frame timing remain required.

The installed Vanguard shield variants contain 18 manifests / 36 pages (two
pages per variant). At RGBA32 for both colour and mask, their theoretical page
payload is 3,121,872,896 bytes (2.907 GiB), excluding Unity object, sprite,
driver and extra white-artwork costs. All 36 colour hashes differ; only 5 of 36
mask hashes repeat. Sharing identical installed pages cannot remove most of
this burden, and eagerly decoding all variants would reintroduce major startup
and memory pressure. This is why a production candidate needs both compressed
residency and low first-use latency, not merely a change in when loading occurs.

Source audit also found a separate cold path outside the deferred page notice:
`runtime/team-heraldry/SpriteArtwork.cs` loads and decodes the paired white
artwork on the first displayed-yellow sprite (`White` from `Resolve`), while
`StandingPreview.Ready` can load another colour/mask pair for standing artwork.
These paths may contribute to stalls on selection, team-colour changes or
movement. No isolated live timing exists yet; include all displayed teams and
these paths in production instrumentation rather than attributing every stall
to the one `DeferredArt` stopwatch.

No silent live run was attempted for this update. The existing batch-mode
self-test's only recorded S0 run (`_work/selftest/run-20261013-011246`) failed
before a placement scenario and hit a 7.03 GB job peak; its summary cannot
establish #61. At this inspection, available physical RAM was about 3.1 GiB,
below `tools/selftest`'s 7 GiB starting floor, while other art jobs ran. Even
a later successful batch-mode run excludes rendering/GPU upload and several
audio hooks, so it remains a subset of the author's full game.

## Required diagnostics

Uncapped realization logging; per-stage stopwatch inside EnsureFrame (read, hash, decode colour, decode mask, capture,
materials, upload); a frame logger for every frame over 100 ms with UTC and `Time.unscaledDeltaTime`; per placement:
unit type, player, bank. Same coverage for paid Garrison recruitment.

## Acceptance

1. Fresh launch, Map Editor: place 25+ Vanguards quickly for 2+ players and 10 each of every Byzantine unit; no visible
   freeze on placement, first move, first throw, first death or first climb.
2. The same for paid Garrison recruitment in a skirmish.
3. The uncapped log of that run shows no Byzantine-art frame over the agreed threshold (proposed 100 ms; author to
   confirm).
4. No PERF-01 regression (startup, memory).
5. Installed under the lock with a receipt; closes only on the author's in-game ACCEPTED.

Full evidence: [EVIDENCE.md](../vanguard-legacy-art-20261012/EVIDENCE.md). Related: PERF-01 / #60 (startup), V-15 (same 18-bank art architecture), DDS work (Codex).

## 2026-10-19 shield fingerprint factory correction

DDS transport and the five follow-up loaders are now installed from `e612ad4e`.
The earlier statements that DDS is not installed describe the historical PNG
sessions above. Current placement and action latency still need measurement.

An instrumented DDS scenario recorded 112 `SpriteArtwork.Hash` calls over
1,077,007,984 bytes, with 9,640.0823 ms summed method time and a 207.3169 ms
maximum. These nested timings are not independent frame costs and do not prove
the cause of a particular placement freeze. Two remaining capture fingerprint
methods still selected the default SHA-256 factory, while the existing merged
library already carried the qualified faster implementation.

The source correction routes exactly those two calls to the existing FastHash
factory. It retains verification, digest results, geometry, object lifetime,
cache keys and team colors; it introduces no alternate crypto implementation.
The transform exception binds the exact original provider hash, both private
method identities, tokens, body hashes and factory call sites. Namespace-wide
permissions and hash-body replacement remain forbidden. File version becomes
0.1.3.0 and informational version 0.1.3; assembly identity stays 0.1.0.0.

Private actual-method checks show the original routing fails and the corrected
two-call candidate passes 145 checks, including 73 hash/factory checks. Scope
checks preserve all 186 other method bodies; ten negative controls reject
changes outside the two calls. The existing Mono/CNG implementation's prior
qualification is reused unchanged. Evidence:
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/performance/heraldry-fast-hash-source-1/`.
See `ACTUAL_PRIVATE_QA_CLOSED.json` and
`maintained-route-source-candidate/CANONICAL_SOURCE_ADMISSION.json`.

The maintained Tool was then built from committed `0d80dd39` and ran the
one-provider audit, reference, patch, deterministic repeat and test actors.
All passed: 47 maintained negative-control pass records plus four exact factory
recipe refusals. Candidate and repeat are the same 68,608-byte DLL, SHA-256
`0ca2ac2190247908802038971d4e68f599542abf805d31ad9329d7ac6f7443e6`.
The unchanged helper's captured compiler inputs match the committed source;
the concurrent working-copy FastHash changes were not included. All 414
explicit input pins remained stable. The run produced 9.64 MB and did not copy
the artwork corpus or rebuild all five providers. Evidence:
`../heraldry-fast-hash-committed-actor-1/ACTUAL_COMMITTED_HERALDRY_ACTOR_CLOSED.json`
relative to the private evidence directory above.

This establishes the maintained committed transform, not runtime performance.
Dependency qualification, deployment and live timing comparison remain gates.
Official SE 2.14.3 has just released; its different exact time-provider identity
also requires the five DDS diagnostic helpers to be requalified. The installed
2.14.2 stack remains unchanged. No startup, RAM or per-action performance
improvement is claimed from the source and actor checks alone.
## 2026-10-20 idle Fire snapshot source cleanup

State: one-line maintained source cleanup, ordinary compile completed; not
installed. When there are no bursts, FireSiphonerCombat reuses
Array.Empty<RenderStop>(); active snapshots remain fresh arrays. Initialization
and Clear already use the same empty-array policy. Root reviewed TryGetAim,
TryGetStop and TryGetEmission: each only enumerates. Publication order and all
other combat, native and audio behavior remain unchanged by the source diff.

The private ordinary net481 build returned0. Its actual88 Csc source operands
equal the evaluated Compile map and contain the candidate exactly once while
excluding the original Fire file.141 declared inputs were unchanged; the owned
job closed. No extra test was added for this mechanical allocation cleanup.

The first private overlay failed MSBuild evaluation before compilation; its
log is retained. The corrected overlay moved item batching inside its existing
CoreCompile predecessor target. The second build compiled successfully, while
its wrapper still reported FAIL because ordinary Build added103 framework
facades beyond a31-reference prediction. That FAIL is retained. The additional
facades are first-postbuild observations, not invented before/consumed proof.
This is an ordinary compile qualification, not a new release/coexistence gate.

Evidence: `_work/startup-resume-20261020-1/fire-idle-snapshot-source-1`,
closed readback09d5c868 (53,566 bytes); sourcefa89e871, private DLLca48e77c.
Current installation, frozen C1 selection, versions and sound quarantine remain
unchanged. No game or native execution occurred and no loading/GC/frame-time
improvement is measured. The reported unit placement freezes remain OPEN.

## 2026-10-20 current DDS placement reproduction

A completed maintained S1 run reproduces PERF-02 on unchanged installed e612/SE 2.14.2: **27 of 39 Byzantine placement windows exceeded 100 ms**. These are exactly the 27 windows realizing new pages; the 12 page-reuse windows stayed below the limit. All 30 stock windows had no recorded frame above 50 ms (slowest placement call 8.556 ms). Worst Byzantine frame: Sentinel, 1,485.891 ms.

A fully logged Vanguard example records 832.609 ms, dominated by 751.296 ms of Heraldry capture around the two DDS textures. Reads total 9.549 ms, loader hashes 19.925 ms and SE factory calls 31.415 ms. Capture includes its nested hashes; do not add overlapping intervals or extrapolate capped logs. The source/candidate FastHash correction already targets this path, so the next meaningful runtime experiment is the coordinated candidate followed by the same S1 test. It remains uninstalled and no improvement is measured yet.

The game ended normally, all restoration/hash/ABI/lock checks passed, and raw QA stayed FAIL (100 PASS / 9 FAIL / 5 SKIP). This is CPU/batch coverage, without presented graphics or audio acceptance. [Closed per-kind evidence](../../../_work/startup-resume-20261020-1/s1-current-placement-validation-1/CLOSED_READBACK.json), [full startup/test context](../startup-performance-20261012/REPORT.md#2026-10-20-current-installed-s1-placement-test). Issue remains open.

## 2026-10-20 historical issue-board detail

The following notes were retained when the active issue-board row was shortened. Current state and acceptance remain in the sections above.

<details>
<summary>Earlier PERF-02 board notes</summary>

open. Author session 2026-10-12 19:06 (Units 0.1.71, DLL 178aedb3; logs preserved in
_work/critical-20261012/evidence-1906): the first 7 Vanguard placements were each followed by an
832-910 ms main-thread shield-bank page decode (5,999 ms); page 1 251-334 ms on first move; Fire
Siphoner 514/711 ms; realization notices capped at 16. Strong lead: first-use art decoding since
Units 0.1.70 (PERF-01 deferral) across 18 Vanguard shield banks. Owner Claude; DDS (Codex) is a
dependency, not installed. [Report and acceptance](../../../docs/issues/placement-freeze-20261012/REPORT.md),
[GitHub #61](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/61).  2026-10-19 UTC: DDS
e612 is installed; historical not-installed statement above is superseded. One instrumented DDS
scenario measures112 Heraldry fingerprint calls/1077007984B/sum9640.0823ms/max207.3169ms, not proof
of frame causality. Maintained source now routes exactly two fingerprint factories to existing
qualified FastHash, preserving verification/digests/other186bodies; actual-method
RED/GREEN145checks/10scope negatives PASS. Version file0.1.3.0/assembly0.1.0.0. Maintained
committed0d80 one-provider Tool/patch/repeat/test now PASS47+4factory refusals,
candidate0ca2ac21/repeat exact/414inputs stable; actual runtime performance remains pending; no
install/launch, issue OPEN. [Source
correction](../../../docs/issues/placement-freeze-20261012/REPORT.md#2026-10-19-shield-fingerprint-factory-correction).
2026-10-20 closed current S1 reproduces27/39 new-page hitches (worst Sentinel1485.891ms), with12/39
reused-page windows below100ms. One fully logged window attributes751.296ms of832.609ms to Heraldry
capture; held FastHash runtime improvement remains unmeasured. All restoration checks pass; issue
remains open. [Current
reproduction](../../../docs/issues/placement-freeze-20261012/REPORT.md#2026-10-20-current-dds-placement-reproduction).

</details>
## October21 actual SE2.14.3/main18 placement observation

The new installed cohort includes Preview6d904c3e/C1 metadata indexing and
Heraldry79277508/FastHash. The earlier statements that those corrections were
uninstalled are historical; later digest reuse remains uninstalled.
Single maintained batch S1 byz-20261021-163110-5eb3a9 (f93 harness,100ms limit)
completed30 stock and39 Byzantine placements. Both readback phases found all69
units with no identity, owner or HP mismatches. No placement fallback/refusal,
art-stat failure or positive DeferredArt failure window was recorded.

Fourteen of39 Byzantine windows exceeded100ms:14/26 new-page windows and0/13
reused-page windows. Largest recorded frames were Border Rider276.5832ms,
Vanguard250.9949ms and Sentinel205.6086ms. Stock windows recorded no over-limit
frame; largest stock call was8.3187ms. Zero in a slow-frame record is not a
zero-duration stock-frame claim. Twenty capped window logs limit phase coverage.
Heraldry's150 logged capture scopes had median5.44055ms/max45.1873ms;183 hashes
had median0.092ms/max19.1165ms. Capture is inclusive and sampled; do not sum
nested timers or claim whole-run phase totals. The worst placement capture was
38.8393ms. These scopes do not explain the entire276.6ms worst frame.

Natural exit0 after123.667s;9.95714GiB peak commitment/12GiB cap,
4.61855GiB game working-set peak. Full restoration/ABI/lock/process checks pass.
Raw QA remains102PASS/2FAIL/10 optional SKIP: Animals refusal and PERF-02;
Border Rider's rejected-art guard is known. A native read-null report/dump is
preserved despite exit0. This is one uncontrolled-cache CPU/batch observation,
not interactive rendering, audio, input or author acceptance. PERF-02 stays OPEN.

Evidence: `_work/startup-resume-20261020-1/resume-20261021-2017-1/s1-main18-1/`
`CLOSED_READONLY_ANALYSIS.json` (c72fb6b5) and `NATIVE_DIAGNOSTIC_ADDENDUM.json`
(d5232ca8). Earlier27/39 and1,485.891ms are a different cohort, not a causal
comparison or a new repeated median.
## October21 S1 raw phase attribution and graphics correction

This appendix refines the observation above without changing the preserved raw
verdict, acceptance conditions or closed receipts. All 14 over-limit windows were
reconstructed from `captured-log.txt`, using owner SHA, operation/parent IDs and
recorded placement/frame boundaries. The JSON window copies stop at 200 rows in
20 windows; their uncapped captured-log counterparts retain the phase records.

| Placement window | Recorded worst frame | New-page realization roots | Direct read / hash / upload / capture totals |
| --- | --- | --- | --- |
| #63 Border Rider | 276.5832 ms | Chestnut body page0: 105.4291 ms; rider top page0: 145.5819 ms | 42.9600 / 39.2697 / 91.3870 / 75.2519 ms |
| #30 Vanguard | 250.9949 ms | triangular/chevrons_gold page0: 163.1188 ms | 38.9945 / 23.6177 / 37.8708 / 62.2406 ms |
| #42 Sentinel | 205.6086 ms | body_archer page2: 89.4118 ms; page21: 99.7554 ms | 27.2681 / 37.3094 / 44.8767 / 76.0359 ms |

These are inclusive CPU scopes. The four columns are same-owner direct children;
`upload_call` is inside `upload`, and cross-assembly Heraldry capture/hash work is
already inside the caller's `capture`. Do not add those children again. Direct
children leave only 1.9391 ms across Border Rider's two page roots, 0.2601 ms in
Vanguard's root and 0.4232 ms across Sentinel's two roots. Material setters and
publication therefore are not an evidence-based target for these large pauses.
Vanguard also realizes its standing companion in 12.6063 ms. Page roots do not
cover the entire frame: other scripts, same-owner scalar-log dispatch after the
root stops, scheduling and native/Unity work remain outside those timers. The
current recording cannot assign that residual to a particular cause.

**Window labels are not unit-only attribution.** In #50, labelled Cataphract, its
Black coat page0 root is 80.5447 ms in the earlier 85.6905 ms frame. The window's
later maximum, 141.2534 ms, contains an already-present Fire Siphoner's page0
root of 117.0585 ms. Owner counters can increase for other existing units drawn
inside the same window. Keep the measured 14/39 window count, without claiming
14 newly placed units individually caused each worst frame. `art_rgba_delta`
remains theoretical RGBA width*height*8, not DDS/process/GPU residency.

**Graphics correction:** the actual S1 launch did not use `-nographics`.
`unity.log` lines 9-15 records Direct3D11 level11.1, RTX3080Ti, threaded=0 and
jobified=0; line43 independently identifies Direct3D11. The old harness detail
claiming batch means "no render or GPU upload cost" is too broad. `upload_call`
times the real public SE texture factory CPU call with that graphics backend.
Successful loader returns validate format, dimensions, one mip and non-readable
textures; no art refusal/failure or native fallback was recorded. Explicit BC7
capability values were not logged. These facts establish neither hardware upload
completion nor presented interactive frame latency, appearance, input or audio.
The native report/dump and raw QA failure remain open.

The loader is demand-driven, not frame-budgeted. `DeferredArt.GetSprite` and
`GetMaterials` hold their gate while `EnsureFrame` synchronously completes both
textures, captures, seven materials and the first sprite before publication.
There is no stage yield or frame scheduler. `ArtTimeCapability` reads guarded
already-constructed time fields for diagnostics; it does not schedule artwork.
Two page roots can therefore consume the same frame, as Border Rider shows.

Next, use the existing phase coverage for the separately prepared digest-reuse
release; no duplicate hash correction or broad preloading is proposed. If roots
still exceed the budget, the justified next investigation is the measured
read/allocation and SE `upload_call` boundaries, after metadata-only qualification
of the exact current factory/Pfim/Unity contracts. Do not guess the parser,
buffer-copy, allocation, native upload or Apply split from this inclusive timer.
A bounded diagnostic should also account for its own dispatch outside the root
and join absolute Stopwatch intervals to frame boundaries. No production/harness
source, asset, build, installation or native run changed in this investigation.

Frozen readout: `_work/startup-resume-20261020-1/resume-20261021-2017-1/`
`s1-phase-attribution-1/READONLY_ATTRIBUTION.json` SHA256 e6fa8b821845ebeb369a973a7b9dbf1b3ea5c4006e1cf96bce068fbb80914df0.
It records all14 windows, raw line numbers, page trees and stable input bookends.
PERF-02 remains OPEN; this is an analysis of one existing run, not a new benchmark.

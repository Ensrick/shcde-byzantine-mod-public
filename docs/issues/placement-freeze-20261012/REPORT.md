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
## October21 installed Heraldry 0.1.4: actual fixed033 comparison

Heraldry0.1.4 is now installed from committed owning source28be1944, carrying
the qualified930ec11e call-local identity digest reuse. The maintained locked ABI
transaction receipt20261021-173609 replaces only Heraldry79277508 with53bda65a;
all107other DLLs,233configurations, original artwork and metadata-presence state
are preserved. Source release keeps AssemblyVersion0.1.2.0 and FileVersion0.1.4.0.
Native ABI after installation and both silent runs is32targets/0broken/14known
warnings. Earlier statements that digest reuse is held/uninstalled are historical.

The actual baseline and candidate use fixedFramework0.3.3/SE2.14.3/main18, the
same committedf4/f93 harness and100ms limit, batch/nosound on a never-activated
private desktop. Both runs complete30stock+39Byzantine placements and both69-unit
identity/owner/HP readbacks without mismatches, fallback, refusal or art failures.

| Observation | Fixed033 baseline, Heraldry79277508 | Candidate, Heraldry53bda65a |
| --- | --- | --- |
| Byzantine windows over100ms |21/39:21of27newpage,0of12reuse |8/39:8of25newpage,0of14reuse |
| Worst recorded frame |263.3891ms BorderRider |218.7016ms BorderRider |
| Driver result |103PASS/2FAIL/9optionalSKIP |106PASS/2FAIL/6optionalSKIP |
| Peak Job commitment |9.9206467GiB |9.8945618GiB |
| Peak game working set |4.4735909GiB |4.4947281GiB |

These are single uncontrolled-cache observations. Vanguard shield/coats, page
requests and other units' actions differ; a lower window count or small memory
difference does not establish an isolated causal saving. Absolute8over-limit
windows remain a PERF-02 failure. Stock has no recorded over-limit frame; its
largest call is8.0709ms in the candidate. Zero slow-frame fields are not a claim
of zero-duration stock frames. Window labels identify the newly placed unit,
not ownership of all work during that window: candidate#48's FireSiphoner page0
loads in85.0683ms during a later91.6287ms frame, separately from the new
Cataphract's101.9735ms root/115.946ms frame. Full phase records retain this split.

### Matched concrete page-pair evidence

Thirty-two page pairs match provider owner, both normalized DDS file paths,
protected before/after SHA256 and byte counts;26pairs occur inside placement
windows in both runs. Matching does not use a unit/window label or requested
sprite slot. Every matched capture sum is lower. Across32pairs, median summed
caller capture falls35.4938→17.23395ms; median paired difference is-17.3192ms
(range-40.4565 to-1.88ms). For26pairs placed in both sessions, medians are
36.49255→17.06715ms and median paired difference-18.5802ms. These are descriptive
inclusive CPU intervals; the sum is not disjoint wall time or a frame saving.

Independent preupload verification remains two hash operations per matched
page pair,64matching paths in total. Across the whole candidate there are80
successful owner verification hashes (56Units/24Preview). Actual Heraldry
library bootstrap binds full53bda65a hash and informational version
0.1.4+28be1944, owner_kind=library, identity_known1; unchanged Units9a/Preview6d
remain active. The source-qualified mechanism shares one identity digest within
a capture transaction. There is no explicit live digest-reuse counter, so global
hash-count subtraction does not prove how many dynamic calls were eliminated.

Read and upload intervals also vary. Across32matched pairs, median read is
11.53205→8.1617ms, independent verification18.10045→16.9172ms, and upload
23.26135→20.9104ms. Preserve these confounds when interpreting the much smaller
capture scopes. Candidate#63 still spends185.9783ms in its two page roots,
including33.0277ms read,35.6891ms verification,76.9348ms upload and35.2635ms
capture, inside the218.7016ms frame. Remaining large costs merit bounded
read/allocation and public SE factory investigation, not tiny material setters
or speculative whole-bank preloading.

### Runtime, diagnostics and qualification limits

Both runs exit naturally0, fully restore all six steps/30actions,5011protected
hashes/5111other listings and Saves, then release the lock. Actual source/cohort/
config/tool readback and owned-process closure pass. Candidate runtime is
109.7223815s, baseline127.0066331s; these durations include different scenario
work and are not startup/menu measurements. No loading-time saving is claimed.

Both use actual D3D11/RTX3080Ti, not a Null graphics backend. All146candidate
public SE upload_call scopes returnok. They measure CPU calls, not hardware
completion or presented interactive pixels/input/audio. Explicit pertexture
BC7/DXT hardware capabilities are not logged. Candidate18/baseline20JSONwindow
copies are capped at200rows; raw captured-log survives. Publication summaries
report zero drops/suppression/faults but partial-preinit/full_art_tick_coverage0,
and are not process-final counter snapshots. Nested/cross-assembly scopes must
not be added twice. Full interactive appearance/feel acceptance remains pending.

Raw QA stays FAIL for Animals' SE refusal and PERF-02. The BorderRider changed-
Preview guard remains a known refusal. Both full logs retain three earlier SE
missing-info.json metadata errors for CombatAudio/HopliteBalance/TeamHeraldry.
The candidate's native read-null AV report28e5411a and dumpbe2a458f are preserved;
cause, managed owner and exception disposition remain unestablished despite
natural0. Neither installation nor this phase improvement closes those issues.

The production capsule retains its raw limits: original-project build has zero
warnings; raw installed parity exits2 with five intentional deltas and qualified-
private parity exits2 with one version-attribute delta. Projected32ABI warnings
have the same sites after explicit mode-suffix normalization, while raw warning
objects are not identical. Eleven terminal framework references were observed
after compilation, rather than preheld as equivalent NuGet inputs; full SDK
import/runtime closure is not claimed. Historical failed Job active-count/PID
gaps remain recorded. These are separate from the successful actual installed
native ABI and silent run. See the [closed production capsule](../../../_work/startup-resume-20261020-1/heraldry014-production-release-1/CLOSED_READBACK.json)
and [owning source changelog](../../../runtime/team-heraldry/CHANGELOG.md).

Frozen local evidence under `_work/startup-resume-20261020-1/`
`resume-20261021-2017-1/`: baseline
`s1-framework033-baseline-1/CLOSED_BASELINE_BUNDLE.json` (79c79ba2), candidate
`s1-heraldry014-candidate-1/CLOSED_CANDIDATE_BUNDLE.json` (e3743636), exact matched
comparison54194275 and installed readback `heraldry014-install-1/`
`CLOSED_INSTALL_READBACK.json` (e06b2eb2). All underlying frozen evidence bookends
match. PERF-02 remains OPEN; this is a measured installed phase improvement with
residual hitches and author acceptance pending, not a game-ready handoff.
### 2026-10-22: current direct DDS placement observation

Current source `9fdc82888df12728c27995b2ccb0a478991f817a` is installed: Heraldry0.1.7 (`15f73a3d`), Units0.1.76 (`710d47b5`), Preview0.1.17 (`823f4bdd`), retaining Framework0.3.4. After actual S0 startup verification, the matched default-OFF S1 completed all69placements (30stock,33Units,6Preview). **Three windows still exceeded100ms**: Sentinel112.6447ms, Cataphract105.2557ms, BorderRider120.3737ms. PERF-02 remains **OPEN**.

The trace records80 successful verified read/hash/upload/capture paths,1,091,644,992 full DDS bytes, independent integrity hashes and no redundant verified-capture hash children.38ordinary captures retain38identity hashes. Inclusive metadata, SHA, upload and read totals are1,023.9/597.4/506.7/372.5ms; nested intervals cannot be added as exclusive CPU or attributed directly to a slow frame. No dropped/suppressed records or sink/clock faults were reported by Units/Preview; partial preinitialization/tick limits remain.

Raw result:102PASS/2FAIL(Animals+PERF02)/10optionalSKIP/0requiredSKIP. The additional second-hover Varangian axe/stock Knight skips are retained, not attributed or converted to passes. Natural game exit0, all actors closed, full restoration and protected source/install/environment bookends passed. Whole-run peak game working set4.5303GiB/Job commitment9.9091GiB and menu17.3s after arming are distinct scopes. Three observations with differing pages/variants/cache conditions do not establish a controlled speedup or material RAM saving. Native AV, known Border Rider refusal and interactive appearance/feel acceptance remain OPEN.

Exact installation, phase limits and all three comparisons are in the [startup report](../startup-performance-20261012/REPORT.md#2026-10-22-direct-dds-payload-upload-installed-matched-s1). Closed S1 receipt: `_work/startup-resume-20261020-1/resume-20261021-2017-1/mono013-after-directdds-s1-1/CLOSED_S1.json`, SHA `83e974cdaf8f79cfa6913bafbca3e060352a4941031d5dcb3dcdc1ea58a12f74`. Exact comparison: `mono013-after-directdds-analysis-1/COMPARISON.json`, SHA `374f9ca92f4e9a854cf6b5d46af8ea1ae61fcce01f5c20e1b222a4f86a573389`.

### 2026-10-22: PRIVATE four-pair BR compressed-block trial

<!-- PRIVATE-BR-BLOCK-TRIAL-20261022 -->

One bounded synthetic fixture passed8groups, followed by one actual read-only-source trial of `ByzantinePreview/units/BorderRider/body_horse_archer_top`. Both actions exited0. The **private output must never be installed**: no producer promotion, successor layout contract, compiled Preview index, production build, native/shader qualification or installed performance test is credited. Current installed status is unchanged; PERF-02 remains **OPEN**.

The original single4096×3584 BC7 colour/mask pair contains29,360,424DDS bytes and1296frames (1168normal/128alternate). The typed private planner copied whole4×4 blocks covering each frame and its2px neighborhood, retained native texel phase and source-edge Clamp behavior, and placed four paired2048-square pages. All256normal idle frames1200–1455 fit page0. One touched pair is8,388,904bytes (about71.43% fewer bytes); the complete bank is33,555,616bytes (about14.29% more). More fully realized pages add up to six textures and21materials. These are layout/byte counts, not measured frame-time or RAM improvements.

Final readback compared972,391copied blocks per channel with their original blocks;76,185unused blocks per channel repeat an existing admitted source block. Colour and mask use the same layout. Complete source hashes and terminal disk hashes match; originals remain unchanged. Frame slot/alternate/size/literal pivot/PPU and all other manifest semantics remain identical; only frame page/x/y, page declarations and their hashes change. The eight synthetic groups include corners, aliases, modulo4origins, exhaustive symbolic clamped neighborhoods, malformed headers/preimages/metadata/bounds and corrupted final output. No encoder, decoder, rendering or GPU was invoked. Integer neighborhood equality does not prove shader dimension independence or GPU UV rounding; current Point/Clamp/single-mip and `linear=false` remain required.

The actual fixture/trial took0.328/3.047s (4.078s aggregate). Job commitment peaks were26,710,016/95,031,296bytes; all Jobs ended active0, recorded handles closed1, creation-typed actors were absent, and source/environment/registry bookends matched. Final closure recorded45files,33,812,276logical bytes and36,372,480bytes under conservative64KiB allocation accounting. Source/control/receipt hashes, all eight output hashes and scope limits are retained in [source and receipt pins](br-block-trial-20261022-source-and-receipt-pins.json). Raw local evidence stays under `_work/startup-resume-20261020-1/resume-20261021-2017-1/br-rider-block-repack-audit-1/`; closed qualification SHA`1776d3b17afa3c9a4f7cf2d38dbf7c4cafc31257765bebe828374d159275b349`, final readback SHA`9719bfaf363bd9d68a78d9d41c12f2399af29804925ff6d5673147b2621821b3`.

**Next source/tool route, separately authorized:** promote only the reviewed typed producer, independent transport checks and synthetic fixture as an owned tool, then define a narrow successor layout receipt binding the original pair/frame-table/manifest preimages to these eight DDSs and two changed metadata hashes. Keep the old frozen983DDS conversion/census and `unchangedFrameTables=true` claims unchanged. A successor validator must explicitly admit this one page/x/y delta and reject changes to all other protected frames and cohort members before generating a prospective Preview index with `generate_preview_trusted_index` in `runtime/troop-dds-20261012/transform/release.py`. The current `trusted_preview_registrations` predicate counts324 **DDS identity rows** and162 **page-path pair keys**, not banks or metadata files; replacing2rows/1pair with8rows/4pairs implies330rows/165pair keys only for that successor contract. Bank, manifest and physical metadata-file counts need not grow. The total DDS census would be989for this exact six-file increase. No such generator/contract change has occurred.

This bank has no current white companion, standing registry or global hash-inventory binding. Its concrete migration is the old two DDS identities, manifest/frame-table hashes and two generated Preview index entries; eight new index identities would replace those two. Existing strict generators and runtime lookup correctly refuse unregistered pages. After successor source/recipe/index qualification, any production build/install and matched silent launch remain Root work. No full-corpus copy or asset migration was performed. The separate scheduling source audit found no guaranteed useful worker lead interval before synchronous exact-frame demand; no worker architecture was added. The separately qualified35group paired-callback source also remains PRIVATE.

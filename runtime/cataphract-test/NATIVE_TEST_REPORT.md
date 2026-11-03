# Cataphract first test0.1.1 — installed2026-11-03; native QA pending

Current state: **INSTALLED_NATIVE_QA_PENDING**. The accepted single appearance
now uses the committed0.1.1 lazy BC7 loader and sibling `art_dds` bank: all17
source tracks/12032 facing-pose records,106color/mask pairs and212DDS files.
Saved mace/lance choices and original animation inputs are retained. The original
232-file PNG `art` bank remains byte-for-byte intact. Full cosmetic pools are a
separate candidate; this installation does not establish the under45-minute goal.

The maintained locked transaction wrote235files (233new art files and2replacements)
from source `23010213592674f1af108d102e726c2bbe78bfef`. Installed DLL SHA-256:
`e50623df2acd67edba180638e640d99d3e97785581bd0323919d66f1f4f0e4b0`.
Actual managed278checks/8cases and shipping qualification passed. Whole-install
native ABI passed before/after:34assemblies,0broken/0errors,14existing warnings,
370/370SEpatterns. This proves the offline/installation boundaries only.

Receipt: `_work/cataphract-first-test-dds-20261103/install_20261103T180400Z/receipts/20261103-120117.json`.
Independent audit: `_work/cataphract-dds-20261103/release_source/INSTALL_230102_AUDIT.json`.
All235installed hashes,232originalPNG hashes,234config hashes and243dependency
DLL hashes match the expected post-install state. Both replaced originals are
preserved and hash-verified for the maintained rollback recorded in `INSTALLED.json`.

The actual silent graphics startup attempt
`_work/cataphract-first-test-dds-20261103/benchmark_dds_g0_1/run-20261103-120406`
is **OVERALL FAIL**: the RAM watchdog killed the game with exit123 when available
RAM fell to3.9GiB, below the unchanged4GiB reserve. The run also retains5Unity
exception blocks and2native crash artifacts; their attribution requires diagnostic
review. This is not successful startup or DDS-upload proof. Game peak working set
was4,526,837,760bytes and job peak commitment8,872,685,568bytes. All6restoration
steps/32actions succeeded,5490protected hashes matched, no file/list differences
remained, the lock was released and the post-run ABI passed. No user-desktop
window hits were reported. The exact failed run remains available for investigation.

A fresh PNG baseline was not admitted for availableRAM; historical0.1.0measurements
below are from a separate cohort. No loading-time or RAM improvement is claimed.
Native DDS upload/page/placement coverage and successful startup remain pending,
followed by the author's visual/feel review. The candidate is not ready for handoff.

## Historical accepted PNG installation0.1.0

The following records belong to the previous DLL/PNG bank and do not verify0.1.1.

---

# Cataphract first test0.1.0 — installed2026-10-22

One appearance: regular steel full-scale rider/horse armor, Black horse,
small round white-flower shield. Mace/lance follow the existing saved choice.
All17 source tracks/12032 facing-pose pairs preserve approved native animation
curves and original fists. Source approval and author in-game acceptance remain
separate. Full cosmetic pools are deferred; existing saved axes are untouched.

## Actual installed-candidate verification

The committed e09e59fd2c executable (SHAfa8e2cc339cc36033e48987c80dde70f1d01d7faac836033c06a75e5c107249b)
was launched on an isolated private desktop, with no input or desktop control.
All three games exited normally, all6 restore steps succeeded each time,
5251 plugin/config hashes matched afterwards, no game window appeared on the
user's desktop, and whole-install native ABI remains PASS (33assemblies,
0errors,14baseline warnings). The install added only234 owned files and
preserved5017 other plugin/config files. See INSTALLED.json for exact receipts.

| Session | Actual covered result | Limits and raw verdict |
|---|---|---|
| G0 graphics startup | Menu18.4s;81Unity Updates and60later Present-hook callbacks; exact new plugin constructor/contracts load | Whole run FAIL: existing Animals refusal and Border Rider exception blocks retained. No unit pixel proof. |
| S1 batch editor |3/3 Cataphracts placed through the existing editor button, exact identities retained; actual saved mace/lance source banks and rare idle/cheers selected; no Cataphract errors | Whole run105PASS/2FAIL/7optionalSKIP. Cold Cataphract placement window138.57ms/3frames over100ms, cause not isolated from shared legacy art. Post-camera callback samples absent; strict camera gate remains unmeasured/FAIL. Ghost hover also unmeasured for Cataphract and stock controls. |
| S2 batch movement |8clean Cataphract travel legs, Knight-relative pace1.000, arrivals and speed-field consistency PASS; actual lance_canter bank selected while moving; no Cataphract errors | Whole run76PASS/1FAIL/8requiredSKIP: Animals and other-unit pace/gait coverage remain. Not visual/feel/audio/input acceptance. |

No errors, required skips or broad harness FAILs were hidden or reclassified as
whole-mod success. No foreign runtime or sound repair was attempted. The
100ms placement-performance work remains open; this is an installed first art
test, not whole-unit completion. The native tests establish considerably more
than a build or plugin-ready line, while author pixel/feel acceptance is pending.

## Author review

Place several new Cataphracts so both weapons appear. Review their idle and rare
head shake, all8 facings, walking/canter, melee and complete ordinary/arrow deaths.
Check team tint, shield grip, cape/plume, shadows and corpse blood. The source
clips are unchanged; report runtime transitions or visual issues against0.1.0.
No forced preview approval or additional source redesign is required first.

The editor uses the existing Byzantine troop button. No original Knight identity,
shared Units/Preview/SDK DLL, stat, dialogue, sound or DDS asset was replaced.
The first bank uses the regular neutral3D team recipe; the extra Black-owner
depth bank belongs to the deferred full appearance/owner-bank expansion.

## Evidence and rollback

- Export: art/cataphract/production/first_test_20261022/EXPORT_RESULT.json.
- Installation: _work/cataphract-first-test-20261022/install1/receipts/20261022-223427.json.
- Actual G0/S1/S2 runs: _work/cataphract-first-test-20261022/native/run-20261022-223703,
  run-20261022-224038 and run-20261022-224820. Raw logs/dumps remain local.
- Rollback: `py -3 tools/abi/rollback_abi_migration.py --receipt
  _work/cataphract-first-test-20261022/install1/receipts/20261022-223427.json`.
  It checks every owned current hash before moving only this candidate aside.
<!-- CAT-DDS-NATIVE-EVIDENCE-20261103 -->

## November3: DDS0.1.1 startup and requested native page coverage

The installed source23010213592674f1af108d102e726c2bbe78bfef/DLLe50623df remains
`INSTALLED_NATIVE_QA_PENDING`. The original accepted PNG bank stays preserved;
this records bounded DDS runtime observations, not new visual approval, whole
unit completion or the deferred cosmetic pools.

G0 `byz-20261103-160200-90a7de` exited naturally0 with driverEND and successful
graphics progress:68UnityUpdates/60later same-thread Present-hook callbacks over
17.813s. External menu polling bounds were29.825–30.089s after launch. Collector
completed146samples with exact source/mode bindings. Peak gameWS was4,061,577,216B
(3.783GiB), job-wide polledWS4,018,089,984B and jobcommit8,547,418,112B. There was
no memory-floor abort or user-desktop window. Cat stayed at its original-art
readiness wait, so G0 establishes no Cat page upload or sprite/pixel coverage.
RawOVERALLFAIL remains: Animals plus existing Border Rider exception-gate blocks;
the five recorded blocks include one original exception and four requotations.
The known-error-line exclusion and exception gates remain separate and unchanged.

S1 `byz-20261103-163243-833aca` also exited naturally0/END. It placed69units,
including3exact tagged Cats through the ordinary editor button. The Cat bank
reached art-route-ready and checked212DDS headers. Strictly parsed records bind
to the installed DLL and contain28successful reads,28hashes,28upload calls,
28upload returns and28texture-load returns:14distinct colour/mask pairs across
mace_rest, lance_rest, mace_cheer and lance_rare_rest. Reads/hash inputs total
100,667,440B; compressed uploaded payload totals100,663,296B (96MiB). No Cat error
or failed/invalid-clock Cat phase was observed. The212header records remain
preinit/tickunknown;140load-phase records are ready. This is requested indexed
bank/upload-return evidence, not all106pair upload, terminal diagnostic-completeness,
GPU completion, post-camera pixels or audio/input acceptance. Camera callbacks
produced no Cat post-camera witness/counter records in this batch session.

S1 rawEND is106PASS/2FAIL/6optionalSKIP/0requiredSKIP. Animals and PERF-02 stay
open. The four windows over100ms were Sentinel#42 148.823ms, Cat#48 153.9309ms,
Cat#50 167.5849ms and BorderRider#63 160.5356ms. Their source/cause is not isolated;
the harness's legacy Units art deltas are distinct from companion Cat DDS records.
Whole-run gameWS peaked5,071,343,616B (4.723GiB), job-wide polledWS4,997,201,920B
and jobcommit10,855,321,600B; no memory floor or user-desktop window occurred.

Both runs restored all6steps/32actions, independently matched5490before/after
hashes including all235install targets, and passed5111other listing checks with
no differences. Locks released; native ABI before/after remained34assemblies,
0errors/14existing warnings. Native null-read report/dump pairs were retained;
clean continuation establishes nonfatality for these runs, without cause or method
attribution. Restoration preserves the DDS candidate; no rollback to0.1.0 occurred.
The earlier watchdog-aborted G0 remains preserved. Fresh PNG trials never launched,
so no causal loading/RAM improvement is claimed.

A separate same-run Stopwatch10MHz/thread1 join uses the maintained interval
reader and clipped union, without adding nested stage durations. In Cat window48,
frame8561 (153.9309ms) has no observed Cat DDS scope overlap; frame8563
(151.4922ms) contains15.1300ms of Cat texture-load union, leaving136.3622ms
unattributed. Window50 frame8772 measures167.5723ms on Stopwatch (the Unity maximum
was167.5849ms) and has no observed Cat DDS scope overlap. This does not exclude
uninstrumented Cat sprite/material or other work and identifies no sole cause.
Across all28loads, inclusive texture-load time totals231.3227ms/max18.7613ms;
read127.4631ms/max14.7082ms, hash61.3694ms/max3.3732ms and upload_call33.8149ms/
max1.7937ms. These nested totals must not be added. The212header checks total
124.6128ms/max1.8019ms outside these placement windows. Exact bounds/sequence:
`native_dds_s1_2/INDEPENDENT_CAT_TIMING_READBACK.json`, SHAe48433ccd0ab80678903110ab6de45c86b315be67798d04d66961ed22449338c.

Exact audit evidence and input pins:

- `_work/cataphract-first-test-dds-20261103/benchmark_dds_g0_3/INDEPENDENT_CLOSED_READBACK.json`, SHA964b1db013fb21b4086504dd82f28227bb4f2c2e7cde027ac5598d0fa23ca86f.
- `_work/cataphract-first-test-dds-20261103/native_dds_s1_2/INDEPENDENT_CLOSED_READBACK.json`, SHAc088acb601b4d062beac0024362302092da61a7a92e986d30dc041f1cacd3a78.

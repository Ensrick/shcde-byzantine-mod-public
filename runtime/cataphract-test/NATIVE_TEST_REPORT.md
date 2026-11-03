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
## 2026-11-03 paired PNG/DDS observations — same 0.1.1 DLL, QA pending

The later paired run now supplies a fresh PNG observation; earlier notes saying
no fresh PNG launch existed describe the earlier sessions only. Coordinator
source `7a9e5e0e825c8bb02d471556eb0e70d2c3752888` completed exactly four launches:
PNG G0/S1, followed by DDS G0/S1. Cat runtime stayed source `23010213592674f1af108d102e726c2bbe78bfef`/
DLL `e50623df...`; selftest stayed source `15950157...`/DLL `7eb7fc50...` and SE2.14.3
stayed `5cb1c33b...`. The first f179 attempt's import failure occurred before
withdrawal or game dispatch and remains preserved; it is not a native test.

Only the 233 DDS bank files were withdrawn through the maintained locked rollback;
DLL/info, original 232 PNG files and other plugins/configs stayed protected. The
maintained installer restored the exact bank before the DDS runs. All four games
exited naturally with code0 and restored all six runner steps, with no memory-floor
abort or user-desktop window. Independently compared before/after hash maps match
all 5257 PNG-route files and 5490 DDS-route files; 5111 other listing entries match.
The final independent bank readback matches all 233 hashes/833,275,485B/no extras,
DLL/info remain exact and the lock is free. Final static native ABI is 34 targets,
0 broken/0 errors/14 existing warnings with 370/370 SE patterns matched.

| Observed metric | PNG | DDS |
|---|---:|---:|
| G0 launch→first-menu polling bounds |29.048–29.313s|28.887–29.151s|
| G0 game peak OS working set |4.010GiB|3.916GiB|
| G0 job peak committed memory |8.471GiB|8.358GiB|
| S1 game peak OS working set |4.662GiB|4.581GiB|
| S1 job peak polled working set |4.443GiB|4.337GiB|
| S1 job peak committed memory |10.326GiB|9.965GiB|
| S1 placement windows over100ms |11|4|
| S1 worst Byzantine window |256.343ms|152.653ms|

The menu polling intervals overlap; the bounded PNG-minus-DDS interval is
−0.103 to +0.426 s, not a confidence interval or resolved startup improvement.
Whole-process peak WS was lower 2.33% in this DDS G0 and 1.74% in this DDS S1.
These are single ordered observations, **not established DDS memory savings**:
G0 requests no observed Cat pages, and host/cache/order/random action work differs.

Both S1 runs placed 69 units, including three Cats. DDS logged 212 successful header
checks and 24 successful reads, hashes, upload calls/returns and texture-load returns:
12 colour/mask pairs across lance_rest (5), mace_rest (3), lance_cheer (1) and
mace_rare_rest (3). Uploaded payload was85,983,232B (82MiB); read/hash input each
85,986,784B. Inclusive outer texture-load sum/max was216.244/21.670ms; read
123.521/17.964ms, hash58.475/5.796ms and upload-call31.571/2.028ms. Do not add
nested totals. This proves those requests/returns, not all 106 pairs uploaded,
GPU completion or pixels.

The PNG path has no equivalent per-page phase instrumentation: its page/byte
counts are **unknown**, not zero. The third Cat changed mace_rest→lance_rest;
PNG also observed mace_cheer whereas DDS did not. Legacy Units horse coats and
body pages varied, with 25,952,552 B fewer unrelated legacy reads in DDS. Cat window
maxima were228.449/240.665/256.343ms in PNG and93.389/149.514/84.333ms in DDS.
No compression-only benefit or sole frame cause follows. The four actual DDS
slow windows were Sentinel#42 152.653ms, Cataphract#49 149.514ms, Border Rider#63 110.599ms, Hoplite#68 113.858ms; all raw windows remain in the audit.

Raw QA stays **FAIL**: Animals in every run; both G0 gates still count the five
known BR exception/quotation blocks; PERF-02 remains failed in both S1 runs.
PNG S1 ended 106 PASS/2 FAIL/6 optional SKIP; DDS 105 PASS/2 FAIL/7 optional SKIP, with
0 required SKIP. DDS added Cataphract and IconBearer preview(#2) skips and removed
the Knight preview(#2) skip; this does not establish a DDS-caused preview change.
Native null-read reports/dumps were retained despite clean continuation, without
cause or method attribution. No verdict filter or resource guard was relaxed.

Root's User/Machine PATH and two DOTNET-setting type/hash snapshots were unchanged
from 23:36:47 UTC to 23:48:36 UTC. This bounded observation does not cover the first
withdrawal build, which preceded the first snapshot. No environment values are
published. Runtime status remains `INSTALLED_NATIVE_QA_PENDING`; author appearance,
feel, input and audio acceptance remain pending.

Evidence under `_work/cataphract-first-test-dds-20261103/paired_actual_20261103_2/`:

- `INDEPENDENT_PAIRED_CLOSED_READBACK.json`, SHA`efcea0833fc22b7f4a95a9007570de8880df94bcc46e55f5c54cb233f5f61741`; exact inputs, all slow windows, raw failures and skip details.
- `INDEPENDENT_FINAL_STATE.json`, SHA`febd0c4bbb5c0d9cd3b0c0d460f7f4f5251210d867ba7aeaf996e95b2e00feed`; independent final233 hashes and actual native ABI.
- `restore-receipts/20261103-174017.json`, SHA`1b02d94aa5f351412843800bccb35f2a43f4721b8382802e29aac63d7a8b9acb`; actual233-file restoration.
